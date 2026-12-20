# Contributing to BagBoard

Thanks for your interest! BagBoard is intentionally **one file** (`index.html`) of
vanilla HTML/CSS/JS — no framework, no build step, no dependencies. Please keep it
that way: no npm packages, no CDN includes, no external calls.

## Run it
Open `index.html` in any browser. That's the whole dev loop. (On Windows you can
also double-click `Start-BagBoard-Windows.bat` to run it at http://localhost:8753.)

## After changing `index.html`
- `python3 tools/build-bat.py` so the one-file Windows launcher (`BagBoard.bat`) carries the same app.
- `python3 tests/test_app.py`, `python3 tests/test_sync.py`, `python3 tests/test_connect.py` and `python3 tests/test_qr.py` (the last also needs `pip install zxing-cpp opencv-python-headless numpy`). They need Playwright (`pip install playwright && playwright install chromium`); the sync and pairing tests also need Ruby. They are for development only and are never loaded by the app.

## Guidelines
- Keep it dependency-free and offline-only. All data stays in the browser's localStorage.
- Escape every piece of user-controlled data with `esc()` before putting it in `innerHTML`.
- Match the existing style: flat, restrained, one accent color, hairline dividers.
- Test in a browser before opening a PR: add leads, run a Power Session, import/export a CSV, restore a backup.

## Reporting bugs
Open an issue with steps to reproduce and your browser/OS.
