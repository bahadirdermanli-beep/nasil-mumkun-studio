"""Technical QC for long documentary exports; does not certify editorial accuracy."""
import argparse
import json
import re
import subprocess
from pathlib import Path

def check(video, report, vertical=False):
    video=Path(video)
    report=Path(report)
    errors=[]
    warnings=[]
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(video)],text=True))
    seconds=float(probe["format"]["duration"])
    streams=probe["streams"]
    v=next((s for s in streams if s["codec_type"]=="video"),{})
    a=next((s for s in streams if s["codec_type"]=="audio"),{})
    if vertical:
        if not 20<=seconds<=35: errors.append("Short duration outside 20–35 seconds")
        if (v.get("width"),v.get("height"))!=(1080,1920): errors.append("Expected vertical Full HD")
    else:
        if not 240<=seconds<=360: errors.append("Duration outside 4–6 minutes")
        if (v.get("width"),v.get("height"))!=(1920,1080): errors.append("Expected Full HD")
    if not a: errors.append("Missing audio")
    def scan(args):
        p=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",str(video),*args,"-f","null","-"],capture_output=True,text=True)
        if p.returncode: errors.append("Media decode or filter failed")
        return p.stderr
    visual=scan(["-an","-vf","blackdetect=d=0.5:pix_th=0.10,freezedetect=n=-60dB:d=3"])
    black=re.findall(r"black_duration:([0-9.]+)",visual)
    freezes=re.findall(r"freeze_duration:\s*([0-9.]+)",visual)
    if black: errors.append("Black segment detected")
    if freezes or "freeze_start:" in visual: warnings.append("Possible static or frozen scene; review required")
    audio=scan(["-vn","-af","silencedetect=n=-45dB:d=2,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json"]) if a else ""
    if "silence_start:" in audio: warnings.append("Extended silence detected")
    loudness={}
    matches=re.findall(r'\{\s*"input_i".*?\}',audio,re.S)
    if matches:
        loudness=json.loads(matches[-1])
        try:
            if not -19<=float(loudness["input_i"])<=-13: errors.append("Integrated loudness outside target")
            if float(loudness["input_tp"])> -1: errors.append("True peak above -1 dBTP")
        except (ValueError,KeyError): errors.append("Invalid loudness measurement")
    elif a: errors.append("Missing loudness measurement")
    result={"passed":not errors and not warnings,"errors":errors,"review_required":warnings,"duration_seconds":seconds,"black_segments":black,"freeze_segments":freezes,"loudness":loudness}
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))
    if not result["passed"]: raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("report")
    p.add_argument("--vertical",action="store_true")
    a=p.parse_args()
    check(a.video,a.report,a.vertical)
