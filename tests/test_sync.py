"""Two-browser sync test. PeerJS is swapped for fake-peer.js, so no network is needed.

Needs: playwright (with chromium) and ffmpeg on PATH.
Run:   python tests/test_sync.py
"""
import asyncio
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright

TESTS = Path(__file__).resolve().parent
APP = TESTS.parent / "index.html"
URL = "https://app.test/"   # camera access needs a secure origin


async def main(video: str, screenshot: str | None):
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        ])
        ctx = await browser.new_context(viewport={"width": 1000, "height": 950})
        fake = (TESTS / "fake-peer.js").read_text()
        await ctx.route("**/peerjs.min.js", lambda r: r.fulfill(body=fake, content_type="application/javascript"))
        await ctx.route(URL, lambda r: r.fulfill(path=APP, content_type="text/html"))
        errors = []

        # a stand-in for the local AI server
        ai = {"sockets": [], "messages": asyncio.Queue()}

        def ai_server(ws):
            ai["sockets"].append(ws)
            ws.on_message(lambda m: ai["messages"].put_nowait(json.loads(m)))

        await ctx.route_web_socket("ws://127.0.0.1:8765/", ai_server)

        async def new_page():
            page = await ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            return page

        host = await new_page()
        await host.goto(URL)
        await host.click("#create")
        guest = await new_page()
        await guest.goto(host.url)
        await host.set_input_files("#file", video)
        await guest.set_input_files("#file", video)
        await asyncio.sleep(1)

        async def check(label, paused):
            await asyncio.sleep(1.5)
            a, b = [await x.evaluate("[v.paused, v.currentTime]") for x in (host, guest)]
            assert a[0] == b[0] == paused, f"{label}: paused host={a[0]} guest={b[0]}"
            assert abs(a[1] - b[1]) < 0.5, f"{label}: host={a[1]:.2f} guest={b[1]:.2f}"
            print("ok", label)

        async def seeing_partner(page):
            await page.wait_for_function("them.srcObject && them.videoWidth > 0", timeout=10000)

        await host.click("#callBtn")
        await guest.click("#callBtn")
        await seeing_partner(host)
        await seeing_partner(guest)
        print("ok video call both ways")
        await guest.click("#micBtn")
        assert await guest.evaluate("local.getAudioTracks()[0].enabled") is False, "mic not muted"
        print("ok mic mute")
        await guest.click("#callBtn")
        await asyncio.sleep(1)
        assert await host.evaluate("them.srcObject") is None, "call not ended"
        await guest.click("#callBtn")
        await seeing_partner(host)
        await seeing_partner(guest)
        print("ok leave and rejoin call")

        await host.click("#play")
        await check("play", False)
        await guest.click('[data-skip="20"]')
        await check("skip forward", False)
        await host.click('[data-skip="-10"]')
        await check("skip back", False)
        if screenshot:
            await host.screenshot(path=screenshot)
        await guest.click("#play")
        await check("pause", True)

        await guest.fill("#msg", "<img src=x>")
        await guest.press("#msg", "Enter")
        await asyncio.sleep(0.5)
        assert await host.locator("#log img").count() == 0, "chat rendered HTML"
        print("ok chat is plain text")

        await host.click("#play")
        await guest.reload()
        await asyncio.sleep(2)
        await guest.set_input_files("#file", video)
        await asyncio.sleep(1)
        await check("rejoin after reload", True)
        await guest.click("#callBtn")
        await seeing_partner(host)
        await seeing_partner(guest)
        print("ok call after reload")

        async def ai_next():
            return await asyncio.wait_for(ai["messages"].get(), 5)

        async def ai_cmd(number, name, **args):
            ai["sockets"][-1].send(json.dumps({"type": "cmd", "id": number, "name": name, "args": args}))
            reply = await ai_next()
            assert reply["id"] == number, reply
            return reply

        assert not ai["sockets"], "AI companion connected without being turned on"
        await host.click("summary")
        await host.fill("#aiToken", "made-up-token")
        await host.click("#aiBtn")
        assert await ai_next() == {"type": "hello", "token": "made-up-token"}
        ai["sockets"][-1].send(json.dumps({"type": "ready"}))
        await host.wait_for_function("aiStatus && document.getElementById('aiStatus').textContent === 'On'")
        print("ok AI off by default, then on")

        status = (await ai_cmd(1, "status"))["data"]
        assert set(status) == {"playing", "position", "duration", "movie_loaded",
                               "partner_connected", "partner_has_movie"}, status
        assert (await ai_cmd(2, "seek", position=40))["ok"]
        await check("AI seek", True)
        assert (await ai_cmd(3, "play"))["data"]["playing"] is True
        await check("AI play", False)
        assert (await ai_cmd(4, "pause"))["data"]["playing"] is False
        await check("AI pause", True)
        assert (await ai_cmd(5, "delete_everything"))["ok"] is False
        print("ok AI unknown command refused")

        await guest.reload()   # the partner now has no movie, so play must be refused
        await asyncio.sleep(2)
        refused = await ai_cmd(6, "play")
        assert refused["ok"] is False and "partner" in refused["error"], refused
        print("ok AI told why play was refused")

        await host.click("#aiBtn")
        assert await host.text_content("#aiStatus") == "Off"
        print("ok AI turned off")
        await host.click("#aiBtn")
        await ai_next()
        await ai["sockets"][-1].close(code=4401)
        await host.wait_for_function("document.getElementById('aiStatus').textContent.includes('wrong token')")
        print("ok AI wrong token message")

        assert not errors, errors
        await browser.close()


with tempfile.TemporaryDirectory() as tmp:
    clip = str(Path(tmp) / "clip.webm")
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=d=90:s=320x180:r=15",
         "-c:v", "libvpx", "-b:v", "100k", clip],
        check=True,
    )
    asyncio.run(main(clip, sys.argv[1] if len(sys.argv) > 1 else None))
