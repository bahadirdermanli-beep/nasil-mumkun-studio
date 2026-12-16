"""Retrieve topic-related reference excerpts; editorial verification remains necessary."""
import argparse,json,urllib.request,urllib.parse
from pathlib import Path

def research(topic):
    results=[]
    seen=set()
    queries=[("tr",topic),("tr",topic.split("?")[0]),("tr"," ".join(topic.split()[:2]))]
    if "baraj" in topic.lower():
        queries.extend([("tr","Baraj"),("en","Dam"),("en","Hydrostatic pressure"),("en","Arch dam"),("en","Gravity dam")])
    for lang,query in queries:
        params={"action":"query","generator":"search","gsrsearch":query,"gsrlimit":5,"prop":"extracts|info","exintro":1,"explaintext":1,"inprop":"url","format":"json"}
        url=f"https://{lang}.wikipedia.org/w/api.php?"+urllib.parse.urlencode(params)
        req=urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 (educational documentary research)"})
        with urllib.request.urlopen(req,timeout=45) as response:
            data=json.load(response)
        for page in data.get("query",{}).get("pages",{}).values():
            if page.get("fullurl") in seen: continue
            evidence=page.get("extract","").strip()
            if len(evidence)>=250 and page.get("fullurl","").startswith("https://"):
                seen.add(page["fullurl"])
                results.append({"title":page["title"],"url":page["fullurl"],"evidence":evidence[:5000],"verification":"retrieved encyclopedia excerpt; not independently fact checked"})
        if len(results)>=5: break
    if len(results)<2:
        raise RuntimeError("Insufficient reference material")
    return results

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("topic")
    p.add_argument("output")
    a=p.parse_args()
    out=Path(a.output)
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(research(a.topic),ensure_ascii=False,indent=2),encoding="utf-8")
