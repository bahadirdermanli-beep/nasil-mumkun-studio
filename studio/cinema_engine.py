"""Render validated visual assets and narration into a 1080p documentary."""
import argparse
import json
import subprocess
from pathlib import Path

def ff(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True)

def render(manifest, assets, audio, output):
    assets=Path(assets).resolve()
    audio=Path(audio).resolve()
    output=Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    visuals=json.loads(Path(manifest).read_text(encoding="utf-8"))
    report=json.loads((audio/"narration_report.json").read_text(encoding="utf-8"))
    clips=[]
    for scene in report["scenes"]:
        index=scene["scene"]
        matches=[v for v in visuals if v["scene"]==index]
        if not matches:
            raise ValueError(f"Missing visual for scene {index}")
        visual=(assets/matches[0]["file"]).resolve()
        narration=(audio/scene["file"]).resolve()
        if not visual.is_relative_to(assets) or not narration.is_relative_to(audio):
            raise ValueError("Unsafe media path")
        seconds=float(scene["seconds"])
        if not 0<seconds<=120:
            raise ValueError("Invalid narration duration")
        clip=output/f"scene-{index:03d}.mp4"
        still=visual.suffix.lower() in {".jpg",".jpeg",".png",".webp"}
        if still:
            inputs=["-loop","1","-framerate","30","-i",visual]
            vf="scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,zoompan=z='min(1.08,1+on*0.00012)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1920x1080:fps=30"
        else:
            inputs=["-stream_loop","-1","-i",visual]
            vf="scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30"
        ff(*inputs,"-i",narration,"-map","0:v:0","-map","1:a:0","-vf",vf+",setsar=1,format=yuv420p","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-t",f"{seconds:.6f}","-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-ar","48000","-ac","2",clip)
        clips.append(clip)
    if not clips:
        raise ValueError("No scenes")
    listing=output/"concat.txt"
    listing.write_text("".join("file '"+p.name+"'\n" for p in clips),encoding="utf-8")
    ff("-f","concat","-safe","1","-i",listing,"-c","copy","-movflags","+faststart",output/"video.mp4")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("manifest","assets","audio","output"):
        p.add_argument(name)
    a=p.parse_args()
    render(a.manifest,a.assets,a.audio,a.output)
