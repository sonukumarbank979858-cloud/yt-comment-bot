# Weekly: look for re-uploads of Smart Exam Academy videos on other channels.
import os, json, time, random, re, urllib.parse
from desc import http, token, gemini_key, all_videos, CH, Y
OUT="docs/copies.json"
def dur(d):
    m=re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?",d or "")
    return 0 if not m else int(m.group(1) or 0)*3600+int(m.group(2) or 0)*60+int(m.group(3) or 0)
def ask_gemini(key,vid):
    body={"contents":[{"parts":[{"file_data":{"file_uri":"https://www.youtube.com/watch?v="+vid}},
      {"text":"Does this video show the text/logo/banner 'Smart Exam Academy' (or 'स्मार्ट एग्जाम एकेडमी') anywhere on screen or in audio? Answer only JSON: {\"branding\":true/false,\"where\":\"short note\"}"}]}],
      "generationConfig":{"responseMimeType":"application/json"}}
    for m in ["gemini-3.1-flash-lite","gemini-2.5-flash"]:
        try:
            j=http(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={key}",body)
            return json.loads(j["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e: print("gemini",m,e); time.sleep(5)
    return None
def main():
    H={"Authorization":"Bearer "+token()}; key=gemini_key()
    st=json.load(open(OUT)) if os.path.exists(OUT) else {"items":[]}
    known={i["id"] for i in st["items"]}
    mine=all_videos(H); full=[]
    for k in range(0,len(mine),50):
        full+=http(Y+"videos?part=snippet,status,contentDetails&id="+",".join(v["id"] for v in mine[k:k+50]),headers=H)["items"]
    pub=[v for v in full if v["status"]["privacyStatus"]=="public"]
    queries=[("Smart Exam Academy",None)]+[(v["snippet"]["title"][:90],v) for v in random.sample(pub,min(3,len(pub)))]
    cand={}
    for q,src in queries:
        try: r=http(Y+"search?"+urllib.parse.urlencode({"part":"snippet","q":q,"type":"video","maxResults":25}),headers=H)
        except Exception as e: print("search fail",e); break
        for it in r.get("items",[]):
            vid=it["id"].get("videoId"); sn=it["snippet"]
            if not vid or sn["channelId"]==CH or vid in known: continue
            cand.setdefault(vid,{"id":vid,"title":sn["title"],"channel":sn["channelTitle"],"channelId":sn["channelId"],"query":q,"src":src["id"] if src else ""})
    if not cand: print("no candidates"); return
    det={}
    ids=list(cand)
    for k in range(0,len(ids),50):
        for v in http(Y+"videos?part=contentDetails&id="+",".join(ids[k:k+50]),headers=H)["items"]: det[v["id"]]=dur(v["contentDetails"]["duration"])
    mydur={dur(v["contentDetails"]["duration"]):v["id"] for v in pub}
    checked=0
    for c in cand.values():
        d=det.get(c["id"],0); c["duration"]=d
        near=[mid for md,mid in mydur.items() if md and d and abs(md-d)<=max(5,md*0.03)]
        if not near and c["query"]!="Smart Exam Academy": continue
        if checked>=6: break
        o=ask_gemini(key,c["id"]); checked+=1; time.sleep(4)
        if o and o.get("branding"):
            c.update({"status":"new","where":o.get("where",""),"likelyOriginal":(near[0] if near else c["src"]),
                      "found":time.strftime("%Y-%m-%d",time.gmtime()),"url":"https://www.youtube.com/watch?v="+c["id"]})
            st["items"].insert(0,c); print("SUSPECT",json.dumps(c,ensure_ascii=False))
    st["updated"]=time.strftime("%Y-%m-%d %H:%M UTC",time.gmtime())
    json.dump(st,open(OUT,"w"),ensure_ascii=False,indent=0)
main()
