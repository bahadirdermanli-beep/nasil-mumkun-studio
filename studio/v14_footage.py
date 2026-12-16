import time,urllib.error
import json,sys,urllib.request,urllib.parse,re,html,hashlib,subprocess
from pathlib import Path
def fetch(url,limit):
    if urllib.parse.urlparse(url).hostname not in {"commons.wikimedia.org","upload.wikimedia.org"}:raise ValueError("Unexpected host")
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 educational documentary"}),timeout=90) as r:
        b=r.read(limit+1)
    if len(b)>limit:raise ValueError("Download too large")
    return b
def main(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    records=[];used=set()
    for query in ["2020三峡水库今年首次开闸泄洪.webm","dam spillway","hydroelectric dam","dam reservoir","dam construction","Hoover Dam","Grand Coulee Dam","Oroville Dam","hydropower","dam"]:
        params={"action":"query","generator":"search","gsrsearch":query+" filetype:video","gsrnamespace":6,"gsrlimit":50,"prop":"imageinfo","iiprop":"url|size|mime|extmetadata","format":"json"}
        data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params),20000000))
        print(query, "candidates",len(data.get("query",{}).get("pages",{})),flush=True)
        for page in data.get("query",{}).get("pages",{}).values():
            if page["pageid"] in used:continue
            info=page.get("imageinfo",[{}])[0];meta=info.get("extmetadata",{})
            def field(k):return html.unescape(re.sub("<[^>]+>","",meta.get(k,{}).get("value",""))).strip()
            license=field("LicenseShortName");url=field("LicenseUrl").replace("http://creativecommons.org/","https://creativecommons.org/")
            print("candidate",page["title"],license,url,info.get("mime"),info.get("size"),flush=True)
            if license not in {"CC BY 4.0","CC BY 3.0","CC BY 2.0","CC BY 2.5","CC0","CC0 1.0"} or not url.startswith("https://creativecommons.org/") or not field("Artist"):continue
            if info.get("mime") not in {"video/webm","video/ogg","application/ogg","video/mp4"} or info.get("size",0)>180000000:continue
            raw=root/"download.tmp";out=root/f"footage-{len(records)}.mp4"
            try:
                raw.write_bytes(fetch(info["url"],80000000))
                subprocess.run(["ffmpeg","-v","error","-y","-i",str(raw),"-t","12","-an","-vf","scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30","-c:v","libx264","-pix_fmt","yuv420p",str(out)],check=True)
                duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(out)]))
                if duration<5:continue
            except urllib.error.HTTPError as exc:
                if exc.code==429:
                    (root/"credits.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
                    raise RuntimeError("Wikimedia rate limit: stop downloads; use independently licensed alternate provider") from exc
                print("Rejected HTTP",page["title"],exc.code,flush=True);continue
            except (OSError,ValueError,subprocess.CalledProcessError) as exc:
                print("Rejected download",page["title"],str(exc),flush=True);continue
            finally:raw.unlink(missing_ok=True)
            records.append({"file":out.name,"query":query,"title":page["title"],"creator":field("Artist"),"license":license,"license_url":url,"source_url":info["descriptionurl"],"changes":"Kısaltıldı, yeniden kadrajlandı, sesi kaldırıldı","sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"seconds":duration})
            used.add(page["pageid"])
            if len(records)>=4:break
        if len(records)>=4:break
        (root/"credits.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
    (root/"credits.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
    if len(records)<3:raise RuntimeError("Insufficient licensed footage; publication blocked")
if __name__=="__main__":main(sys.argv[1])
