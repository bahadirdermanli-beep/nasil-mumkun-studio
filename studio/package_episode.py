import argparse,json,subprocess,zipfile
from pathlib import Path

def ff(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True)
def stamp(t):
    ms=round(t*1000); h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
def package(root):
    root=Path(root).resolve()
    render=root/"render"
    # Avoid applying branding or shifting captions twice on a completed package.
    from brand_intro import BRAND_TAG
    from final_audio import master
    existing=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-of","json",str(render/"video.mp4")],text=True))
    if existing["format"].get("tags",{}).get("comment")==BRAND_TAG:
        if not all(p.exists() for p in (render/"captions.srt",render/"description.txt",root/"short/video.mp4",root/"short/description.txt")):
            raise RuntimeError("Incomplete branded package; restore unbranded render before retry")
        master(render/"video.mp4");master(root/"short/video.mp4")
        return
    episode=json.loads((root/"episode.json").read_text())
    scenes=json.loads((root/"brief/storyboard.json").read_text())
    audio=json.loads((root/"audio/narration_report.json").read_text())
    credits=json.loads((root/"assets/visual_credits.json").read_text())
    with zipfile.ZipFile("kesif-v7-assets.zip") as z:
        names=[n for n in z.namelist() if Path(n).name=="logo.png"]
        if len(names)!=1: raise ValueError("Original logo missing or ambiguous")
        (render/"logo.png").write_bytes(z.read(names[0]))
    t=0; lines=[]; index=1
    for scene,report in zip(scenes,audio["scenes"],strict=True):
        words=scene["narration"].split()
        chunks=[words[i:i+9] for i in range(0,len(words),9)]
        duration=report["seconds"]
        for j,chunk in enumerate(chunks):
            lines.extend([str(index),f"{stamp(t+duration*j/len(chunks))} --> {stamp(t+duration*(j+1)/len(chunks))}"," ".join(chunk),""])
            index+=1
        t+=duration
    (render/"captions.srt").write_text("\n".join(lines),encoding="utf-8")
    ff("-i",render/"video.mp4","-i",render/"logo.png","-filter_complex","[1:v]scale=160:-1[logo];[0:v][logo]overlay=W-w-36:36[v]","-map","[v]","-map","0:a","-c:v","libx264","-preset","fast","-crf","20","-c:a","copy","-movflags","+faststart",render/"branded.mp4")
    (render/"branded.mp4").replace(render/"video.mp4")
    short=root/"short";short.mkdir(exist_ok=True)
    ff("-i",render/"video.mp4","-t","30","-vf","scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1","-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-movflags","+faststart",short/"video.mp4")
    from brand_intro import insert
    insert(render/"video.mp4",hook=0)
    insert(short/"video.mp4",vertical=True,hook=0)
    sources=episode["sources"]
    description=episode["hook"]+"\n\nGörseller yapay zekâ ile oluşturulmuş temsili illüstrasyonlar içerebilir.\n\nKaynaklar:\n"+"\n".join(s["url"] for s in sources)
    if credits: description+="\n\nGörsel kredileri:\n"+"\n".join(f"{c['title']} — {c['creator']} — {c['license']} — {c['source_url']} — {c['license_url']} — {c['changes']}" for c in credits)
    footer="\n\n🎬 Video Sponsoru: Kartvizit Marketim\nProfesyonel kartvizit tasarımları ve premium baskı çözümleri için: https://www.kartvizitmarketim.com/"
    for folder in (render,short):
        (folder/"description.txt").write_text(description[:5000-len(footer)]+footer,encoding="utf-8")
    report=[master(render/"video.mp4"),master(short/"video.mp4")]
    (root/"audio-final.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root");package(p.parse_args().root)
