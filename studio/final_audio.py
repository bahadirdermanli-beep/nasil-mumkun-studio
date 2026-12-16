"""Measured, conservative final audio mastering, with verification after AAC encoding."""
import json, math, subprocess, re, tempfile, sys
from pathlib import Path

def measure(path):
    proc=subprocess.run(["ffmpeg","-nostdin","-hide_banner","-i",str(path),"-vn","-af","loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True,check=True)
    values=re.findall(r'\{\s*"input_i".*?\}',proc.stderr,re.S)
    if not values:raise RuntimeError("Loudness measurement missing")
    data=json.loads(values[-1]);i=float(data["input_i"]);tp=float(data["input_tp"])
    if not math.isfinite(i) or not math.isfinite(tp):raise RuntimeError("Invalid loudness or no audible signal")
    return {"integrated_lufs":i,"true_peak_dbtp":tp}
def master(path):
    path=Path(path)
    before=measure(path)
    if -19<=before["integrated_lufs"]<=-13 and before["true_peak_dbtp"]<=-1.5:
        return {"file":str(path),"before":before,"after":before,"changed":False}
    gain=-16.5-before["integrated_lufs"]
    limit=-2.8
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        result=Path(temp)/"master.mp4"
        for attempt in range(3):
            # Oversampled limiter prevents inter-sample overshoot; no automatic gain.
            vf=f"volume={gain:.3f}dB,aresample=192000,alimiter=limit={10**(limit/20):.6f}:attack=5:release=60:level=false:latency=true,aresample=48000"
            subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(path),"-map","0:v:0","-map","0:a:0","-map_metadata","0","-c:v","copy","-af",vf,"-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart",str(result)],check=True)
            after=measure(result)
            if -19<=after["integrated_lufs"]<=-13 and after["true_peak_dbtp"]<=-1.2:
                result.replace(path)
                return {"file":str(path),"before":before,"after":after,"changed":True,"attempts":attempt+1}
            if after["true_peak_dbtp"]>-1.2:limit-=max(.5,after["true_peak_dbtp"]+1.8)
            if after["integrated_lufs"]<-19:gain+=min(3,-17-after["integrated_lufs"])
            elif after["integrated_lufs"]>-13:gain-=after["integrated_lufs"]+16.5
    raise RuntimeError(f"Final audio did not meet measured target: {after}")
if __name__=="__main__":
    print(json.dumps([master(p) for p in sys.argv[1:]],indent=2))
