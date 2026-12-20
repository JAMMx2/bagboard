"""Browser tests for BagBoard: CSV import, client profiles, auto-call on phones.

Needs: pip install playwright && playwright install chromium
Run:   python3 tests/test_app.py
Set CHROME=/path/to/chrome to use an installed browser instead of Playwright's.
"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
URL=ROOT.joinpath("index.html").as_uri()
SHOTS=os.environ.get("BB_SHOTS")  # folder for screenshots, optional
fails=[]
def check(name, cond, got=None):
    print(("PASS " if cond else "FAIL ")+name+("" if cond else "  got: "+json.dumps(got)[:400]))
    if not cond: fails.append(name)
IMP="""(csv)=>{ S.leads=[]; S.calls=[]; const res=importText(csv); return {res, leads:S.leads.map(l=>({first:l.first,last:l.last,phone:l.phone,value:l.value,stage:l.stage,company:l.company,profile:l.profile,fields:l.fields,notes:(l.notes||[]).map(n=>n.body),tags:l.tags,apptAt:l.apptAt}))}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":1280,"height":900}); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(500)
    imp=lambda csv: pg.evaluate(IMP, csv)
    L=lambda r: r["leads"][0]
    r=imp("Name,Phone 1 - Value,Phone 2 - Value\nJohn Smith,210-555-0101,210-555-0102")
    check("google contacts: phone not read as value", L(r)["value"]==0 and L(r)["phone"]=="210-555-0101", L(r))
    check("google contacts: second phone kept in profile", L(r)["profile"].get("phone2")=="210-555-0102", L(r))
    r=imp("Last Dispo,First Name,Last Name,Phone\nAppointment Set,Maria,Lopez,2105550103")
    check("Last Dispo is not the last name", L(r)["first"]=="Maria" and L(r)["last"]=="Lopez", L(r))
    check("Last Dispo kept as own field", L(r)["fields"].get("Last Dispo")=="Appointment Set", L(r))
    r=imp('Name,Phone\n"Smith, John",2105550104')
    check("Last, First name order", L(r)["first"]=="John" and L(r)["last"]=="Smith", L(r))
    r=imp('Name,Phone\n"John Smith, Jr.",2105550104')
    check("suffix stays in order", L(r)["first"]=="John", L(r))
    r=imp("Name,Phone,Deal Date\nAnn Lee,2105550105,2024-01-15")
    check("date is not a deal value", L(r)["value"]==0 and L(r)["fields"].get("Deal Date")=="2024-01-15", L(r))
    r=imp('First,Last,Mobile,Email,Company,Job Title,Street Address,City,State,Zip,Birthday,Deal Value,Status,Tags,Notes,Budget,Decision Maker\nDana,Reyes,(210) 555-0111,dana@example.com,Reyes Roofing,Owner,12 Main St,San Antonio,TX,78249,03/14,"$4,500",Appointment Set,"vip; referral",Wants a callback after 3,5000,Yes')
    l=L(r)
    check("full row: core fields", l["first"]=="Dana" and l["last"]=="Reyes" and l["phone"]=="210-555-0111" and l["company"]=="Reyes Roofing" and l["value"]==4500 and l["stage"]=="appt", l)
    check("full row: profile", l["profile"]=={"email":"dana@example.com","title":"Owner","address":"12 Main St","city":"San Antonio","state":"TX","zip":"78249","birthday":"03/14"}, l["profile"])
    check("full row: custom fields", l["fields"]=={"Budget":"5000","Decision Maker":"Yes"}, l["fields"])
    check("full row: tags + note", l["tags"]==["vip","referral"] and l["notes"]==["Wants a callback after 3"], l)
    r=imp("Company Name,Contact Phone,Lead Source\nAcme Co,2105550120,Facebook")
    check("company name is not a person's name", L(r)["first"]=="Lead" and L(r)["company"]=="Acme Co", L(r))
    r=imp("Maria, Lopez, 555-201-7788, Premium Plan, 1200\nJoe,Day,555-201-7789,Basic,2105550199")
    check("no-header rows still import", r["res"]["added"]==2 and r["leads"][0]["value"]==1200 and r["leads"][1]["value"]==0, r)
    for s,v in [("$1,850",1850),("1200.00",1200),("2.5k",2500),("210-555-0101",0),("2024-01-15",0),("9:30",0),("abc",0),("",0),("999999999999",0)]:
        got=pg.evaluate("s=>parseMoney(s)", s); check(f"parseMoney({s!r})=={v}", got==v, got)
    # export -> import round trip keeps profile + custom fields
    rt=pg.evaluate("""()=>{ S.leads=[]; importText('First,Last,Mobile,Email,City,Value,Budget,Decision Maker\\nDana,Reyes,2105550111,dana@example.com,Austin,1200,"5,000","Dana, the owner"'); const csv=leadsToCSV(S.leads); S.leads=[]; importText(csv); const l=S.leads[0]; return {csv:csv.split('\\n')[0], first:l.first,last:l.last,profile:l.profile,fields:l.fields}; }""")
    check("round trip keeps profile and fields", rt["profile"].get("email")=="dana@example.com" and rt["profile"].get("city")=="Austin" and rt["fields"]=={"Budget":"5,000","Decision Maker":"Dana, the owner"} and rt["first"]=="Dana", rt)
    # legacy v3 data migrates
    mg=pg.evaluate("""()=>{ const st=normalize({v:3,leads:[{id:'L1',first:'A',last:'B',phone:'2105550001',stage:'new',notes:[],tags:[]}],calls:[]}); return {v:st.v,profile:st.leads[0].profile,fields:st.leads[0].fields,tomb:st.tomb,settingsAt:st.settingsAt}; }""")
    check("v3 data upgrades to v4", mg=={"v":4,"profile":{},"fields":{},"tomb":{"leads":{},"calls":{}},"settingsAt":0}, mg)
    # ---- profile UI on the lead view ----
    pg.evaluate("""()=>{ S.leads=[]; S.calls=[]; importText('First,Last,Mobile,Email\\nDana,Reyes,2105550111,dana@example.com'); save(); openLeadId=S.leads[0].id; go('lead'); }""")
    pg.wait_for_timeout(200)
    check("lead view shows profile card", pg.locator(".prof .prow").count()==1 and "dana@example.com" in pg.locator(".prof").inner_text())
    pg.click("[data-adddetail]"); pg.fill("#d-key","Budget"); pg.fill("#d-val","5000 <b>x</b>"); pg.click("[data-savedetail]"); pg.wait_for_timeout(200)
    check("custom detail saved and escaped", pg.evaluate("S.leads[0].fields.Budget")=="5000 <b>x</b>" and pg.locator(".prof b").count()==0 and pg.locator(".prof .prow").count()==2)
    pg.click("[data-adddetail]"); pg.fill("#d-key","birthday"); pg.fill("#d-val","March 14"); pg.click("[data-savedetail]"); pg.wait_for_timeout(200)
    check("standard label goes to the profile", pg.evaluate("S.leads[0].profile.birthday")=="March 14")
    pg.click("[data-adddetail]"); pg.fill("#d-key","Budget"); pg.fill("#d-val",""); pg.click("[data-savedetail]"); pg.wait_for_timeout(200)
    check("empty value removes the detail", pg.evaluate("'Budget' in S.leads[0].fields")==False)
    pg.click("[data-edit]"); pg.wait_for_timeout(150)
    check("edit form carries profile", pg.input_value("#f-p-email")=="dana@example.com" and pg.input_value("#f-p-birthday")=="March 14")
    pg.fill("#f-p-city","Austin"); pg.fill("#f-fields","Renewal month: March\nno colon line\nDecision maker: Dana"); pg.click("[data-act=updatelead]"); pg.wait_for_timeout(200)
    st=pg.evaluate("({p:S.leads[0].profile,f:S.leads[0].fields})")
    check("edit form saves profile + own fields", st["p"].get("city")=="Austin" and st["f"]=={"Renewal month":"March","Decision maker":"Dana"}, st)
    pg.evaluate("go('leads')"); pg.wait_for_timeout(150); pg.fill("#lead-search","austin"); pg.wait_for_timeout(200)
    check("search finds profile text", pg.evaluate("leadListData().length")==1)
    pg.fill("#lead-search","zzzz"); pg.wait_for_timeout(100); check("search excludes non-matches", pg.evaluate("leadListData().length")==0)
    if SHOTS: pg.screenshot(path=os.path.join(SHOTS,"desktop.png"))
    check("no page errors (desktop)", not errs, errs)
    pg.close()
    # ---- phone: auto-call in a Power Session ----
    ctx=b.new_context(viewport={"width":390,"height":844}, user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1", is_mobile=True, has_touch=True)
    ph=ctx.new_page(); perr=[]; ph.on("pageerror", lambda e: perr.append(str(e)[:300]))
    ph.goto(URL); ph.wait_for_timeout(400)
    ph.evaluate("""()=>{ window.__calls=[]; window.callLead=function(l,o){ window.__calls.push(l.first); }; window.textLead=function(){ window.__texted=(window.__texted||0)+1; };
      S.leads=[]; S.calls=[]; S.callWindow={start:0,end:24}; importText('First,Last,Mobile,Email\\nAnn,One,2105550001,ann@example.com\\nBob,Two,2105550002,\\nCy,Three,2105550003,\\nDee,Four,2105550004,'); save(); startSession({}); }""")
    ph.wait_for_timeout(300)
    calls=lambda: ph.evaluate("window.__calls")
    check("session start dials the first lead", len(calls())==1, calls())
    first=calls()[0]
    check("dialer shows the profile and the auto-call switch", ph.locator(".dialer .prof").count()==1 and "On" in ph.locator("[data-autodial]").inner_text())
    if SHOTS: ph.screenshot(path=os.path.join(SHOTS,"phone.png"))
    ph.evaluate("renderDialer()"); ph.wait_for_timeout(100)
    check("re-drawing the screen does not dial again", len(calls())==1, calls())
    ph.click("[data-oc=contacted]"); ph.wait_for_timeout(1200)
    check("after an outcome the next lead dials itself", len(calls())==2 and calls()[1]!=first, calls())
    ph.click("[data-oc=vm]"); ph.wait_for_timeout(1000)
    check("voicemail offers a text first", ph.locator("[data-suggestsend]").count()==1 and len(calls())==2, calls())
    ph.click("[data-suggestsend]"); ph.wait_for_timeout(300)
    check("sending the text does not start a call on top of it", len(calls())==2 and ph.evaluate("window.__texted")==1, calls())
    ph.click("[data-autodial]"); ph.wait_for_timeout(150)
    check("auto-call switches off", "Off" in ph.locator("[data-autodial]").inner_text() and ph.evaluate("devGet().autoDial")==False)
    ph.click("[data-act=skiplead]"); ph.wait_for_timeout(300)
    check("off: skipping does not dial", len(calls())==2, calls())
    ph.evaluate("""()=>{ endSession(); devSet('autoDial',true); const h=leadLocal(S.leads[0]).h; S.callWindow={start:(h+1)%24,end:(h+1)%24+1}; S.leads.forEach(l=>{ l.stage='new'; }); save(); startSession({}); }"""); ph.wait_for_timeout(300)
    check("outside calling hours it does not auto-dial", len(calls())==2, calls())
    check("no page errors (phone)", not perr, perr)
    b.close()
print("\nFAILED: %d %s" % (len(fails), fails) if fails else "\nALL PASS")
sys.exit(1 if fails else 0)
