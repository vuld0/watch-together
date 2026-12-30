"""Two-browser sync test. PeerJS is swapped for fake-peer.js, so no network is needed.

Needs: playwright (with chromium) and ffmpeg on PATH.
Run:   python tests/test_sync.py
"""
import asyncio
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
