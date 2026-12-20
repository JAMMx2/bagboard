"""QR code test: BagBoard draws its own pairing QR code; an independent decoder (OpenCV) must read back
exactly the address that went in, at every size the encoder supports. The decoder is ZXing (zxing-cpp).

Needs: pip install playwright zxing-cpp opencv-python-headless numpy && playwright install chromium
Run:   python3 tests/test_qr.py
Set CHROME=/path/to/chrome to use an installed browser instead of Playwright's.
"""
import json, os, pathlib, sys
import cv2, numpy as np, zxingcpp
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
fails=[]
def check(name, cond, got=None):
    print(("PASS " if cond else "FAIL ")+name+("" if cond else "  got: "+json.dumps(got)[:300]))
    if not cond: fails.append(name)
CASES=["http://10.0.0.5:8753/","http://192.168.1.20:8753/","http://192.168.100.200:8753/","A","http://[fe80::1ff:fe23:4567:890a]:8753/",
       "http://my-office-computer.local:8753/?note=caf\u00e9", "x"*17, "x"*18, "y"*32, "y"*33, "z"*53, "z"*54, "w"*78, "w"*79, "v"*106,
       "http://192.168.1.20:8753/"+"a"*60]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg=b.new_page(viewport={"width":700,"height":700}); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(ROOT.joinpath("index.html").as_uri()); pg.wait_for_timeout(400)
    for text in CASES:
        info=pg.evaluate("""(t)=>{ document.body.innerHTML='<div id="q" style="display:inline-block;padding:20px;background:#fff">'+qrSvg(t,330)+'</div>'; const m=qrMatrix(t); return m?m.length:0; }""", text)
        png=pg.locator("#q").screenshot()
        img=cv2.imdecode(np.frombuffer(png,np.uint8), cv2.IMREAD_GRAYSCALE)
        found=zxingcpp.read_barcodes(img); got=found[0].text if found else ""
        check(f"{len(text.encode()):3d} bytes, {info}x{info} modules: decodes to the same text", got==text, got)
    check("sizes step up exactly at the capacity limits", [pg.evaluate("t=>qrMatrix(t).length", "x"*k) for k in (17,18,32,33,53,54,78,79,106)]==[21,25,25,29,29,33,33,37,37])
    check("too long for a code: none is drawn (the address is still shown as text)", pg.evaluate("qrSvg('x'.repeat(107),200)")=="" and pg.evaluate("qrMatrix('x'.repeat(107))") is None)
    check("no page errors", not errs, errs)
    b.close()
print("\nFAILED: %d %s" % (len(fails), fails) if fails else "\nALL PASS")
sys.exit(1 if fails else 0)
