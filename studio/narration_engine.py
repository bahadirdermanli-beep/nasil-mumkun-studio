"""Render Turkish narration for a validated storyboard using EMA."""
import argparse
import hashlib
import json
import wave
from pathlib import Path

def duration(path):
    with wave.open(str(path),"rb") as f:
        seconds=f.getnframes()/f.getframerate()
    if seconds<=0:
        raise ValueError("Empty narration")
    return seconds

def render(storyboard, output):
    from ema_lightning import EMA
    scenes=json.loads(Path(storyboard).read_text(encoding="utf-8"))
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    model=None
    report=[]
    for index, scene in enumerate(scenes,1):
        text=scene["narration"].strip()
        if not text:
            raise ValueError("Empty scene narration")
        key=hashlib.sha256(("ema-lightning-1.1.2|0.95|0|"+text).encode()).hexdigest()
        target=output/f"scene-{index:03d}.wav"
        stamp=target.with_suffix(".sha256")
        valid=False
        if target.exists() and stamp.exists() and stamp.read_text()==key:
            try:
                duration(target)
                valid=True
            except (wave.Error,EOFError,ValueError):
                pass
        if not valid:
            if model is None:
                model=EMA()
            temp=target.with_suffix(".tmp.wav")
            model.say(text,speed=.95,seed=0,path=str(temp))
            duration(temp)
            temp.replace(target)
            stamp.write_text(key)
        report.append({"scene":index-1,"file":target.name,"seconds":duration(target),"target_seconds":scene["seconds"]})
    total=sum(r["seconds"] for r in report)
    (output/"narration_report.json").write_text(json.dumps({"scenes":report,"total_seconds":total},indent=2),encoding="utf-8")
    if not 240<=total<=360:
        raise RuntimeError(f"Narration duration {total:.1f}s outside long documentary target; revise script")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("storyboard")
    p.add_argument("output")
    a=p.parse_args()
    render(a.storyboard,a.output)
