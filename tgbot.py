# Telegram control bot for Smart Exam Academy automation. Owner-only.
import os, json, time, urllib.request, urllib.parse, subprocess
T=os.environ["TG_TOKEN"]; OWNER=os.environ.get("OWNER_CHAT","").strip()
REPO=os.environ.get("GITHUB_REPOSITORY","sonukumarbank979858-cloud/yt-comment-bot")
API="https://api.telegram.org/bot"+T+"/"
WF={"seo":"auto.yml","comments":"bot.yml","copy":"copywatch.yml"}
def tg(m,**p):
    d=urllib.parse.urlencode(p).encode()
    with urllib.request.urlopen(API+m,d,timeout=70) as f: return json.loads(f.read())
def say(c,t):
    for k in range(0,len(t),3800): tg("sendMessage",chat_id=c,text=t[k:k+3800],disable_web_page_preview="true")
def gh(*a):
    r=subprocess.run(["gh",*a,"-R",REPO],capture_output=True,text=True); return (r.stdout+r.stderr).strip()
def load(p):
    subprocess.run(["git","pull","-q","--rebase"],capture_output=True)
    try: return json.load(open(p))
    except Exception: return {}
def state(w):
    o=gh("workflow","view",w,"--json","state"); 
    try: return "चालू" if json.loads(o)["state"]=="active" else "बंद"
    except Exception: return "?"
HELP="""SEA सहायक बॉट — आदेश:
/status — सब कुछ एक नज़र में
/last — आख़िरी 5 SEO वीडियो
/copies — कॉपी करने वाले संदिग्ध वीडियो
/seo_off  /seo_on — ऑटो SEO रोकें/चालू
/comments_off  /comments_on — कमेंट बॉट रोकें/चालू
/run_seo — SEO अभी चलाएँ
/run_comments — कमेंट जाँच अभी
/run_copy — कॉपी जाँच अभी
/link_run — विवरण में ऐप लिंक अभी जोड़ें (120 वीडियो)
/link_status — कितने वीडियो में लिंक लगा"""
def handle(c,txt):
    cmd=txt.split()[0].split("@")[0].lower()
    if cmd in("/start","/help"): return say(c,HELP)
    if cmd=="/status":
        a=load("docs/auto_log.json"); cm=load("docs/comments.json"); cp=load("docs/copies.json")
        n=len(a.get("items",[])); new=[i for i in cp.get("items",[]) if i.get("status")=="new"]
        return say(c,f"ऑटो SEO: {state('auto.yml')} | कमेंट बॉट: {state('bot.yml')} | कॉपी जाँच: {state('copywatch.yml')}\nSEO हो चुके वीडियो: {n} (अपडेट {a.get('updated','?')})\nकमेंट लॉग: {len(cm.get('items',cm) if isinstance(cm,dict) else cm)} एंट्री\nसंदिग्ध कॉपी: {len(new)}")
    if cmd=="/last":
        it=load("docs/auto_log.json").get("items",[])[:5]
        return say(c,"\n\n".join(f"• {i.get('title')}\n  {i.get('time')} | {i.get('status')} | {i.get('playlist','')}\n  https://youtu.be/{i['id']}" for i in it) or "कुछ नहीं")
    if cmd=="/copies":
        it=load("docs/copies.json").get("items",[])[:10]
        return say(c,"\n\n".join(f"• {i.get('title')}\n  चैनल: {i.get('channel')}\n  {i.get('url')}\n  {i.get('where','')}" for i in it) or "अभी कोई संदिग्ध कॉपी नहीं मिली।")
    if cmd=="/link_run":
        o=gh("workflow","run","desc.yml","--ref","main","-f","mode=link"); return say(c,"लिंक जोड़ना शुरू ✅ (~2 मिनट में 120 वीडियो) "+o[:150])
    if cmd=="/link_status":
        d=load("docs/link_log.json"); return say(c,f"लिंक लगा: {d.get('withLink','?')} / {d.get('total','?')} वीडियो\nअपडेट: {d.get('updated','?')}")
    for k,w in WF.items():
        if cmd==f"/{k}_off": gh("workflow","disable",w); return say(c,f"{k} बंद किया ✅")
        if cmd==f"/{k}_on": gh("workflow","enable",w); gh("workflow","run",w,"--ref","main"); return say(c,f"{k} चालू किया ✅")
        if cmd==f"/run_{k}": o=gh("workflow","run",w,"--ref","main"); return say(c,f"{k} शुरू ✅ {o[:200]}")
    say(c,"समझा नहीं। /help भेजें।")
def main(secs):
    end=time.time()+secs; off=None
    while time.time()<end:
        try: r=tg("getUpdates",timeout=50,**({"offset":off} if off else {}))
        except Exception as e: print("poll",e); time.sleep(10); continue
        for u in r.get("result",[]):
            off=u["update_id"]+1; m=u.get("message") or {}; c=str(m.get("chat",{}).get("id","")); t=(m.get("text") or "").strip()
            if not c or not t: continue
            if c!=OWNER:
                print("unauthorized chat",c); say(c,f"यह बॉट निजी है। आपका chat id: {c}"); continue
            try: handle(c,t)
            except Exception as e: say(c,f"गड़बड़: {e}")
main(int(os.environ.get("SECS","20400")))
