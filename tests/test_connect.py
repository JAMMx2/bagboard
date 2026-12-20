"""Phone pairing test: Wi-Fi sharing on, a phone opens the computer's network address, the computer
goes away and comes back (new link token), and the phone carries on without losing work.

Needs: pip install playwright && playwright install chromium, plus Ruby
Run:   python3 tests/test_connect.py
Set CHROME=/path/to/chrome to use an installed browser instead of Playwright's.
"""
import json, sys, os, pathlib, socket, subprocess, time, tempfile, shutil
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
home=tempfile.mkdtemp(prefix="bbhome-"); port="8797"
env=dict(os.environ, HOME=home, BB_NO_OPEN="1", BB_SHARE="Y", BB_PORT=port)
def start():
    pr=subprocess.Popen(["ruby",str(ROOT/"server.rb")], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(1.5); return pr
def lan_ip():
    s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.168.0.1",1)); return s.getsockname()[0]
    finally: s.close()
fails=[]
def check(name, cond, got=None):
    print(("PASS " if cond else "FAIL ")+name+("" if cond else "  got: "+json.dumps(got)[:500]))
    if not cond: fails.append(name)
proc=start(); ip=lan_ip(); LAN=f"http://{ip}:{port}/"
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pc=b.new_context(viewport={"width":1200,"height":850}).new_page()
    pc.goto(f"http://localhost:{port}/"); pc.wait_for_timeout(800)
    pc.evaluate("""()=>{ S.callWindow={start:0,end:24}; importText('First,Last,Mobile,Email\\nAnn,One,2105550001,ann@example.com\\nBob,Two,2105550002,'); save(); render(); connectSheet(); }""")
    pc.wait_for_timeout(600)
    shown=pc.locator(".sheet [data-copynum]").first.get_attribute("data-copynum")
    check("computer shows the address to open on the phone", shown==LAN, [shown,LAN])
    check("the pairing screen shows a QR code", pc.locator(".sheet svg.qr").count()==1)
    pc.evaluate("closeSheet()"); pc.wait_for_timeout(900)
    ctx=b.new_context(viewport={"width":390,"height":844}, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1")
    ph=ctx.new_page(); perr=[]; ph.on("pageerror", lambda e: perr.append(str(e)[:300]))
    ph.goto(shown); ph.wait_for_timeout(1500)
    check("phone opens that address and gets the leads", sorted(ph.evaluate("S.leads.map(l=>l.first)"))==["Ann","Bob"], ph.evaluate("S.leads.map(l=>l.first)"))
    check("phone says it is linked", "Linked to your computer" in ph.locator(".notice").first.inner_text())
    ph.evaluate("()=>{ window.callLead=function(l){ (window.__calls=window.__calls||[]).push(l.first); }; }")
    ph.evaluate("startSession({})"); ph.wait_for_timeout(300)
    check("phone starts dialing the list", len(ph.evaluate("window.__calls"))==1)
    ph.click("[data-oc=contacted]"); ph.wait_for_timeout(1500); ph.evaluate("endSession()"); ph.wait_for_timeout(1500)
    pc.wait_for_timeout(5500)
    check("the call logged on the phone reaches the computer", pc.evaluate("S.calls.length")==1 and pc.evaluate("S.leads.filter(l=>l.stage==='contacted').length")==1, pc.evaluate("S.calls"))
    # the computer goes away
    proc.terminate(); proc.wait(); ph.wait_for_timeout(6000)
    check("phone says it can't reach the computer", "Can't reach your computer" in ph.locator(".notice").first.inner_text(), ph.locator(".notice").first.inner_text() if ph.locator(".notice").count() else "")
    ph.evaluate("""()=>{ importText('First,Last,Mobile\\nCy,Three,2105550003'); save(); render(); }"""); ph.wait_for_timeout(500)
    # ...and comes back with a new link token
    proc=start(); ph.wait_for_timeout(16000)
    check("after the restart the phone relinks by itself", ph.evaluate("_net")=="ok" and ph.locator(".notice.warn").count()==0, ph.evaluate("_net"))
    pc.wait_for_timeout(9000)
    check("the computer relinks too and has the phone's offline lead", pc.evaluate("_net")=="ok" and "Cy" in pc.evaluate("S.leads.map(l=>l.first)"), [pc.evaluate("_net"),pc.evaluate("S.leads.map(l=>l.first)")])
    check("nothing was lost across the restart", sorted(ph.evaluate("S.leads.map(l=>l.first)"))==["Ann","Bob","Cy"] and ph.evaluate("S.calls.length")==1 and pc.evaluate("stateSig(S)")==ph.evaluate("stateSig(S)"))
    check("no page errors on the phone", not perr, perr)
    b.close()
finally:
    proc.terminate(); shutil.rmtree(home, ignore_errors=True)
print("\nFAILED: %d %s" % (len(fails), fails) if fails else "\nALL PASS")
sys.exit(1 if fails else 0)
