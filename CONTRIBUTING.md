# Contributing

## Setup
Clone the repo and serve it with `python -m http.server 8000`. There is no build step.

## Making a change
1. Branch from `main`.
2. Keep the app a single static `index.html`.
3. Run `python tests/test_sync.py`.
4. Try it between two real devices if you touched the connection code.
5. Open a pull request saying what changed and how you checked it.

Set text from the other person with `textContent`, never `innerHTML`.

## Reporting bugs
Open an issue with your browser, device, network type (Wi-Fi or mobile), video format and the steps to reproduce.

## Releases
1. Add the version to `CHANGELOG.md`.
2. Tag it: `git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z`
3. Publish a GitHub release from the tag.

Versions follow [Semantic Versioning](https://semver.org).
