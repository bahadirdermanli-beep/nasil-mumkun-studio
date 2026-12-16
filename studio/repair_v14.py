"""Replace actual static engineering blocks in the approved branded V14 cut.
Retain all other footage, voice, existing intro, captions and timestamps.
"""
import json, re, subprocess, tempfile, sys
from pathlib import Path
from v14_dam_motion import render_clip
from brand_intro import BRAND_TAG, insert
from final_audio import master
FPS=30
def ff(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True)
def probe(path):
    return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)],text=True))
def freezes(path):
    p=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",str(path),"-an","-vf","freezedetect=n=-60dB:d=3","-f","null","-"],capture_output=True,text=True,check=True)
    intervals=[];start=None
    for tag,value in re.findall(r"freeze_(start|end):\s*([0-9.]+)",p.stderr):
        if tag=="start":start=float(value)
        elif start is not None:intervals.append((start,float(value)));start=None
    if start is not None:intervals.append((start,float(probe(path)["format"]["duration"])))
    return intervals
def groups_for(shots,offset=3.0):
    groups=[];t=offset
    for s in shots:
        start=t;t+=s["seconds"]
        if s["kind"]!="motion":continue
        kind=int(Path(s["file"]).stem.split("-")[-1])
        if groups and groups[-1]["kind"]==kind and abs(groups[-1]["end"]-start)<.001:
            groups[-1]["end"]=t
        else:groups.append({"start":start,"end":t,"kind":kind})
    return groups

def replace_motion(path,shots):
    info=probe(path)
    assert info["format"].get("tags",{}).get("comment")==BRAND_TAG,"Expected branded source"
    video=next(x for x in info["streams"] if x["codec_type"]=="video")
    if video["r_frame_rate"]!="30/1":raise RuntimeError("Expected constant 30 fps")
    total=int(video["nb_frames"])
    groups=groups_for(shots)
    detected=freezes(path)
    if not detected:raise RuntimeError("Expected static intervals in source; inspect input")
    for a,b in detected:
        overlap=lambda g: max(0,min(g["end"]+.7,b)-max(g["start"]-.7,a))
        g=max(groups,key=overlap)
        if overlap(g)<.85*(b-a):
            raise RuntimeError(f"Frozen interval {a:.3f}-{b:.3f} does not match planned engineering motion")
        g["start"]=min(g["start"],a-.1);g["end"]=max(g["end"],b+.1)
    cursor=0;parts=[]
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        temp=Path(temp)
        encode=["-an","-c:v","libx264","-threads","4","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-r","30"]
        def original(a,b):
            if b<=a:return
            dest=temp/f"part-{len(parts):03d}.mp4"
            ff("-ss",f"{a/FPS:.9f}","-threads","2","-i",path,"-frames:v",b-a,"-vf","setsar=1",*encode,dest)
            parts.append(dest)
        for number,g in enumerate(groups,1):
            a=round(g["start"]*FPS);b=round(g["end"]*FPS)
            if a<cursor or b>total or b<=a:raise RuntimeError("Invalid replacement range")
            original(cursor,a)
            clip=temp/f"motion-{number}.mp4"
            render_clip(g["kind"],clip,(b-a)/FPS,branded=True)
            dest=temp/f"part-{len(parts):03d}.mp4"
            ff("-threads","2","-i",clip,"-frames:v",b-a,"-vf","scale=1920:1080:flags=lanczos,setsar=1",*encode,dest)
            parts.append(dest);cursor=b
        original(cursor,total)
        listing=temp/"concat.txt";listing.write_text("".join(f"file '{part.name}'\n" for part in parts))
        out=temp/"repaired.mp4"
        ff("-f","concat","-safe","1","-i",listing,"-i",path,"-map","0:v:0","-map","1:a:0","-map_metadata","1","-c","copy","-movflags","+faststart",out)
        final=probe(out)
        final_stream=next(s for s in final["streams"] if s["codec_type"]=="video")
        if int(final_stream["nb_frames"])!=total:raise RuntimeError(f"Frame count changed: {total} != {final_stream['nb_frames']}")
        if final["format"].get("tags",{}).get("comment")!=BRAND_TAG:raise RuntimeError("Brand marker lost")
        out.replace(path)
    return {"original_freeze_intervals":detected,"replaced_motion":groups,"frames":total}

def rebuild_short(long,short):
    # Preserve the existing 30-second excerpt, now taken from the corrected cut.
    with tempfile.TemporaryDirectory(dir=short.parent) as temp:
        temp=Path(temp);out=temp/"video.mp4"
        ff("-ss","3","-i",long,"-t","30","-map_metadata","-1","-vf",
           "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
           "-c:v","libx264","-preset","veryfast","-crf","18","-c:a","aac","-b:a","192k","-movflags","+faststart",out)
        assert insert(out,vertical=True)
        out.replace(short)

def main(root,plan):
    root=Path(root);shots=json.loads(Path(plan).read_text())
    long=root/"render/video.mp4";short=root/"short/video.mp4"
    report=replace_motion(long,shots)
    rebuild_short(long,short)
    report["audio"]=[master(long),master(short)]
    report["final_freezes"]={str(p):freezes(p) for p in (long,short)}
    report["final_durations"]={str(p):float(probe(p)["format"]["duration"]) for p in (long,short)}
    (root/"repair-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    if any(report["final_freezes"].values()):raise RuntimeError("Freeze remains; inspect report before publication")
if __name__=="__main__":main(*sys.argv[1:])
