"""Two-device sync test: a computer and a phone work one list through server.rb and must end up identical.

Needs: pip install playwright && playwright install chromium, plus Ruby
Run:   python3 tests/test_sync.py
Set CHROME=/path/to/chrome to use an installed browser instead of Playwright's.
"""
import json, sys, os, pathlib, subprocess, time, tempfile, shutil
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
home=tempfile.mkdtemp(prefix="bbhome-"); port="8799"
env=dict(os.environ, HOME=home, BB_NO_OPEN="1", BB_SHARE="N", BB_PORT=port)
proc=subprocess.Popen(["ruby",str(ROOT/"server.rb")], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
time.sleep(1.5)
URL=f"http://127.0.0.1:{port}/"
fails=[]
def check(name, cond, got=None):
    print(("PASS " if cond else "FAIL ")+name+("" if cond else "  got: "+json.dumps(got)[:500]))
    if not cond: fails.append(name)
SNAP="""()=>({leads:S.leads.map(l=>[l.first,l.stage,(l.fields||{}).Budget||'', (l.notes||[]).length]).sort(), calls:S.calls.map(c=>c.outcome).sort(), agent:S.agent, sig:stateSig(S)})"""
try:
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    posts=[]
    def mk(mobile):
        ctx=b.new_context(viewport={"width":390,"height":844}, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1") if mobile else b.new_context(viewport={"width":1200,"height":850})
        pg=ctx.new_page(); pg.errs=[]
        pg.on("pageerror", lambda e: pg.errs.append(str(e)[:300]))
        pg.on("request", lambda r: posts.append((time.time(), "phone" if mobile else "pc")) if r.method=="POST" else None)
        return pg
    pc=mk(False); pc.goto(URL); pc.wait_for_timeout(800)
    check("server injects the shared store", pc.evaluate("SYNC")==True)
    pc.evaluate("""()=>{ S.callWindow={start:0,end:24}; importText('First,Last,Mobile\\nAnn,One,2105550001\\nBob,Two,2105550002\\nCy,Three,2105550003'); save(); render(); }""")
    pc.wait_for_timeout(1500)
    ph=mk(True); ph.goto(URL); ph.wait_for_timeout(1500)
    ph.evaluate("()=>{ window.callLead=function(){}; }")
    check("1. phone opens with the computer's leads", [x[0] for x in ph.evaluate(SNAP)["leads"]]==["Ann","Bob","Cy"], ph.evaluate(SNAP))
    # 2. both work at once: phone in a session, computer imports + edits
    ph.evaluate("startSession({})"); ph.wait_for_timeout(300)
    who=ph.evaluate("S.leads.find(x=>x.id===session.ids[session.idx]).first")
    ph.click("[data-oc=contacted]"); ph.wait_for_timeout(1500)
    pc.evaluate("""()=>{ importText('First,Last,Mobile\\nDee,Four,2105550004'); const b=S.leads.find(l=>l.first==='Bob'); b.fields.Budget='5000'; save(); render(); }""")
    pc.wait_for_timeout(6000)
    ph.evaluate("endSession()"); ph.wait_for_timeout(9000); pc.wait_for_timeout(5000)
    a,c=pc.evaluate(SNAP),ph.evaluate(SNAP)
    check("2. both devices hold the same data after working at once", a["sig"]==c["sig"], [a["leads"],c["leads"],a["calls"],c["calls"]])
    check("2. the phone's call survived", "contacted" in a["calls"] and any(l[0]==who and l[1]=="contacted" for l in a["leads"]), a)
    check("2. the computer's import and edit survived", any(l[0]=="Dee" for l in c["leads"]) and any(l[0]=="Bob" and l[2]=="5000" for l in c["leads"]), c)
    # 3. delete on the computer
    pc.evaluate("""()=>{ S.leads=S.leads.filter(l=>l.first!=='Cy'); save(); render(); }"""); pc.wait_for_timeout(1200); ph.wait_for_timeout(9500); pc.wait_for_timeout(4500)
    a,c=pc.evaluate(SNAP),ph.evaluate(SNAP)
    check("3. a delete reaches the phone and stays deleted", all(l[0]!="Cy" for l in c["leads"]) and all(l[0]!="Cy" for l in a["leads"]) and a["sig"]==c["sig"], [a["leads"],c["leads"]])
    # 4. undo on the phone after it already synced
    ph.evaluate("startSession({})"); ph.wait_for_timeout(300); ph.click("[data-oc=appt]"); ph.wait_for_timeout(2500)
    n_before=len(ph.evaluate("S.calls"))
    ph.evaluate("undo()"); ph.wait_for_timeout(1500); ph.evaluate("endSession()"); ph.wait_for_timeout(9500); pc.wait_for_timeout(5000)
    a,c=pc.evaluate(SNAP),ph.evaluate(SNAP)
    check("4. an undone call stays undone on both", "appt" not in a["calls"] and "appt" not in c["calls"] and a["sig"]==c["sig"], [n_before,a["calls"],c["calls"]])
    # 5. settings edited on the computer are not reverted by the phone dialing
    pc.evaluate("""()=>{ S.agent='Chris'; save(); render(); }"""); pc.wait_for_timeout(700)
    ph.evaluate("startSession({})"); ph.wait_for_timeout(300); ph.click("[data-oc=contacted]"); ph.wait_for_timeout(2000); ph.evaluate("endSession()")
    ph.wait_for_timeout(9500); pc.wait_for_timeout(5000)
    a,c=pc.evaluate(SNAP),ph.evaluate(SNAP)
    check("5. a settings change survives the phone dialing", a["agent"]=="Chris" and c["agent"]=="Chris" and a["sig"]==c["sig"], [a["agent"],c["agent"]])
    # 6. once level, the devices go quiet (no endless re-sending)
    t0=time.time(); pc.wait_for_timeout(13000)
    late=[x for x in posts if x[0]>t0+1]
    check("6. no re-sending once both are level", len(late)==0, late)
    # 7. the shared file is valid and holds everything
    d=json.load(open(os.path.join(home,"BagBoard-data.json")))
    check("7. shared file holds the merged list", sorted(l["first"] for l in d["leads"])==sorted(x[0] for x in a["leads"]) and d["v"]==4, [l["first"] for l in d["leads"]])
    # 8. a device that was closed keeps its unsent work and merges on reopen
    ph.evaluate("""()=>{ window.fetch=()=>Promise.reject(new Error('offline')); importText('First,Last,Mobile\\nEve,Five,2105550005'); save(); }"""); ph.wait_for_timeout(800)
    pc.evaluate("""()=>{ importText('First,Last,Mobile\\nFay,Six,2105550006'); save(); render(); }"""); pc.wait_for_timeout(1500)
    ph.reload(); ph.wait_for_timeout(7000); pc.wait_for_timeout(5000)
    a,c=pc.evaluate(SNAP),ph.evaluate(SNAP)
    names=lambda s: [l[0] for l in s["leads"]]
    check("8. offline work on the phone merges in when it reconnects", "Eve" in names(a) and "Fay" in names(c) and a["sig"]==c["sig"], [names(a),names(c)])
    check("no page errors", not pc.errs and not ph.errs, [pc.errs,ph.errs])
    # token gate
    import urllib.request
    try: urllib.request.urlopen(URL+"api/state"); code=200
    except Exception as e: code=getattr(e,"code",0)
    check("the data endpoint refuses requests without the token", code==403, code)
    b.close()
finally:
    proc.terminate(); shutil.rmtree(home, ignore_errors=True)
print("\nFAILED: %d %s" % (len(fails), fails) if fails else "\nALL PASS")
sys.exit(1 if fails else 0)
