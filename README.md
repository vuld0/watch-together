# watch-together

[![test](https://github.com/vuld0/watch-together/actions/workflows/test.yml/badge.svg)](https://github.com/vuld0/watch-together/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Watch movies together, miles apart. Each person plays their own local video file, and play, pause and seek stay in sync. No uploads.

The app is called **Popcorn Door Se** ("popcorn from afar").

![The player with its sync controls](docs/screenshot.png)

## Features
- Synced play, pause, seek and ±10/20 second skips, from either side
- Gradual drift correction
- Local files only: video is never uploaded
- `.srt` and `.vtt` subtitles
- Optional video call in a movable window over the movie, with mic and camera toggles
- Chat, emoji reactions and quick messages
- Keyboard shortcuts: `Space`/`K` play or pause, `←`/`→` 10s (with `Shift`, 20s), `F` full screen
- Rejoins after a reload or a dropped connection

## Use
1. Open the site and press **Create room**.
2. Send the invite link to your partner.
3. Both choose the same movie file, then press Play.

MP4 with H.264 video and AAC audio works best. Many browsers can't play HEVC video or AC3 audio.

## How it works
One static file, `index.html`, with no build step. The two browsers connect over a WebRTC data channel, using [PeerJS](https://peerjs.com) to find each other. Playback state, file name and length, chat messages and, if you join the call, your camera and mic are sent to your partner. The movie file is not.

The room creator is the host. Every change carries a revision number: the newest wins, and the host wins a tie. The host also resends the state every 2 seconds.

## Run locally
```sh
python -m http.server 8000
```
Open http://localhost:8000.

## Test
```sh
pip install playwright && playwright install chromium   # also needs ffmpeg
python tests/test_sync.py
```
The tests replace PeerJS with a local stand-in, so they check the sync and call logic, not real network connectivity or real audio and video transfer.

## Limitations
- Two people per room
- Some mobile and office networks block direct connections
- Relies on the free public PeerJS server

## Keywords
Watch party, watch movies together online, long-distance relationship, sync video playback, synchronized video player for local files, WebRTC, PeerJS, Teleparty alternative for downloaded movies.

`#watchparty` `#watchtogether` `#longdistance` `#videosync` `#webrtc` `#peerjs`

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License
[MIT](LICENSE)
