import json,os,urllib.request,urllib.error,time,sys
from pathlib import Path
from narration_engine import render
def main(root):
    root=Path(root)
    p=root/"episode.json"
    original=json.loads(p.read_text())
    report=json.loads((root/"audio/narration_report.json").read_text())
    if os.environ.get("GEMINI_FREE_PLAN_CONFIRMED")!="true": raise RuntimeError("Free plan not confirmed")
    draft=original
    for attempt in range(3):
        targets=[max(45,round(len(s["narration"].split())*25/r["seconds"])) for s,r in zip(draft["scenes"],report["scenes"],strict=True)]
        prompt={"instruction":"Expand Turkish documentary narration using only supplied source evidence. Preserve scene order and visual subject. Return JSON object with narrations array, one string per scene. Each string must meet its target word count within 10 percent. No repetition or filler.","sources":original["sources"],"scenes":[{"narration":s["narration"],"visual":s["visual"],"source_indices":s["source_indices"],"target_words":w} for s,w in zip(original["scenes"],targets)]}
        body={"contents":[{"parts":[{"text":json.dumps(prompt,ensure_ascii=False)}]}],"generationConfig":{"responseMimeType":"application/json","maxOutputTokens":8192,"responseSchema":{"type":"OBJECT","required":["narrations"],"properties":{"narrations":{"type":"ARRAY","items":{"type":"STRING"}}}}}}
        req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",data=json.dumps(body).encode(),headers={"x-goog-api-key":os.environ["GEMINI_API_KEY"],"Content-Type":"application/json"})
        for retry in range(4):
            try:
                with urllib.request.urlopen(req,timeout=120) as f: result=json.load(f)
                break
            except urllib.error.HTTPError as e:
                if e.code not in (500,502,503,504) or retry==3: raise
                time.sleep(30*2**retry)
        narrations=json.loads("".join(x["text"] for x in result["candidates"][0]["content"]["parts"] if "text" in x and not x.get("thought")))["narrations"]
        if len(narrations)!=len(original["scenes"]): raise ValueError("Scene count changed")
        draft=json.loads(json.dumps(original))
        for s,n in zip(draft["scenes"],narrations): s["narration"]=n
        p.write_text(json.dumps(draft,ensure_ascii=False,indent=2))
        storyboard=root/"brief/storyboard.json"
        storyboard.write_text(json.dumps(draft["scenes"],ensure_ascii=False,indent=2))
        try:
            render(storyboard,root/"audio")
            return
        except RuntimeError as e:
            if "outside long documentary target" not in str(e): raise
            report=json.loads((root/"audio/narration_report.json").read_text())
            print(str(e),flush=True)
    raise RuntimeError("Narration duration still outside target")
if __name__=="__main__": main(sys.argv[1])
