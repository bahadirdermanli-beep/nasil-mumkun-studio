"""Acquire Commons images with explicit attribution; fail closed on missing assets."""
import argparse,hashlib,json,re,urllib.request,urllib.parse,html
from pathlib import Path
LICENSES={"CC BY 4.0":"CC-BY-4.0","CC BY 3.0":"CC-BY-3.0","CC BY 2.0":"CC-BY-2.0","CC0":"CC0-1.0"}
def fetch(url,limit=20000000):
    if urllib.parse.urlparse(url).hostname not in {"commons.wikimedia.org","upload.wikimedia.org"}:
        raise ValueError("Unexpected asset host")
    req=urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 educational media"})
    with urllib.request.urlopen(req,timeout=60) as r:
        data=r.read(limit+1)
    if len(data)>limit: raise ValueError("Asset too large")
    return data
def clean(s):
    return html.unescape(re.sub(r"<[^>]+>","",s)).strip()
def acquire(storyboard,root,manifest):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    records=[];used=set()
    for i,scene in enumerate(json.loads(Path(storyboard).read_text())):
        query=scene.get("visual_search",scene["visual"])[:180]
        queries=list(dict.fromkeys([query," ".join(query.split()[:3])," ".join(query.split()[-3:])]))
        found=False
        for term in queries:
            params={"action":"query","generator":"search","gsrsearch":term+" filetype:bitmap","gsrnamespace":6,"gsrlimit":50,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","iiurlwidth":1600,"format":"json"}
            data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)))
            for page in data.get("query",{}).get("pages",{}).values():
                if page["pageid"] in used: continue
                info=page.get("imageinfo",[{}])[0]
                meta=info.get("extmetadata",{})
                def field(k): return clean(meta.get(k,{}).get("value",""))
                license=LICENSES.get(field("LicenseShortName"))
                if not license or not field("LicenseUrl").startswith("https://creativecommons.org/") or not field("Artist"): continue
                if info.get("mime") not in {"image/jpeg","image/png"} or info.get("width",0)<1280 or info.get("height",0)<720: continue
                url=info.get("thumburl",info.get("url",""))
                try: blob=fetch(url)
                except (OSError,ValueError): continue
                ext=".jpg" if blob.startswith(b"\xff\xd8") else ".png" if blob.startswith(b"\x89PNG") else None
                if not ext: continue
                name=f"scene-{i:03d}"+ext
                (root/name).write_bytes(blob)
                records.append({"scene":i,"file":name,"sha256":hashlib.sha256(blob).hexdigest(),"origin":"external","license":license,"license_url":field("LicenseUrl"),"creator":field("Artist"),"title":page["title"],"source_url":info["descriptionurl"],"license_evidence":field("LicenseShortName"),"changes":"Resized and potentially cropped for video"})
                used.add(page["pageid"]);found=True;break
            if found: break
        if not found: raise RuntimeError(f"No suitable licensed image for scene {i}: {query}")
    Path(manifest).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("storyboard","root","manifest"): p.add_argument(arg)
    a=p.parse_args();acquire(a.storyboard,a.root,a.manifest)
