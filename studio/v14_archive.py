import json,sys,urllib.request,urllib.parse,subprocess,hashlib
from pathlib import Path
ID="gov.ntis.ava19490vnb1.3"
SOURCE="https://archive.org/details/"+ID
def main(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen("https://archive.org/metadata/"+ID,timeout=60) as r:data=json.load(r)
    meta=data["metadata"];license=meta.get("licenseurl","")
    if "creativecommons.org" not in license or "publicdomain" not in license:raise RuntimeError("Archive rights not verified")
    files=[f for f in data["files"] if f["name"].lower().endswith(".mp4") and 0<int(f.get("size",0))<500000000]
    if not files:raise RuntimeError("No downloadable archival MP4")
    f=max(files,key=lambda x:int(x["size"]))
    url="https://archive.org/download/"+ID+"/"+urllib.parse.quote(f["name"])
    raw=root/"archive-source.mp4"
    with urllib.request.urlopen(url,timeout=120) as r,raw.open("wb") as out:
        import shutil
        shutil.copyfileobj(r,out)
    records=[]
    for i,(start,duration,subject) in enumerate([(19.3,12,"Spillway water"),(41,5,"Industrial machinery"),(448,6,"Aerial spillway")]):
        dest=root/f"footage-{i}.mp4"
        subprocess.run(["ffmpeg","-v","error","-y","-ss",str(start),"-i",str(raw),"-t",str(duration),"-an","-vf","scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30","-c:v","libx264","-pix_fmt","yuv420p",str(dest)],check=True)
        seconds=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(dest)]))
        if seconds<4:raise RuntimeError("Archive clip too short")
        records.append({"file":dest.name,"title":"Powering One Corner of the World (1987): "+subject,"creator":"Bureau of Reclamation / Internet Archive FedFlix","license":"Public domain","license_url":license,"source_url":SOURCE,"changes":"Arşiv görüntüsü, kısaltıldı ve sesi kaldırıldı","seconds":seconds,"sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"review_required":True})
    raw.unlink()
    (root/"credits.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
if __name__=="__main__":main(sys.argv[1])
