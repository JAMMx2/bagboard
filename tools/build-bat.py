#!/usr/bin/env python3
"""Rebuild BagBoard.bat so the one-file Windows launcher carries the current index.html.

BagBoard.bat is a tiny batch stub followed by a base64 PowerShell script; that script
holds a copy of index.html in a here-string. Run this after every change to index.html:

    python3 tools/build-bat.py          # rewrite BagBoard.bat
    python3 tools/build-bat.py --check  # exit 1 if BagBoard.bat is out of date
"""
import base64, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK = "::BBDATA::"
OPEN, CLOSE = "$html = @'\n", "\n'@\n"

def build():
    bat = (ROOT / "BagBoard.bat").read_bytes().decode("utf-8")
    stub, payload = bat.split(MARK, 1)
    ps = base64.b64decode(payload.strip()).decode("utf-8-sig").replace("\r\n", "\n")
    a = ps.index(OPEN) + len(OPEN)
    b = ps.index(CLOSE, a)
    html = (ROOT / "index.html").read_text(encoding="utf-8").replace("\r\n", "\n").strip("\n")
    if any(line.startswith("'@") for line in html.split("\n")):
        sys.exit("index.html has a line starting with '@, which would end the PowerShell here-string.")
    ps = ps[:a] + html + ps[b:]
    encoded = base64.b64encode(b"\xef\xbb\xbf" + ps.encode("utf-8")).decode("ascii")
    tail = "\r\n" if bat.endswith("\r\n") else ("\n" if bat.endswith("\n") else "")
    nl = "\r\n" if "\r\n" in stub else "\n"
    return (stub + MARK + nl + encoded + tail).encode("utf-8")

if __name__ == "__main__":
    new = build()
    path = ROOT / "BagBoard.bat"
    if "--check" in sys.argv:
        if path.read_bytes() != new:
            sys.exit("BagBoard.bat is out of date. Run: python3 tools/build-bat.py")
        print("BagBoard.bat matches index.html.")
    else:
        path.write_bytes(new)
        print("BagBoard.bat rebuilt (%d bytes)." % len(new))
