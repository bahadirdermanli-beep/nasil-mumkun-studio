"""Validate a researched episode brief and export narration and source records."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

def prepare(brief, output):
    data=json.loads(Path(brief).read_text(encoding="utf-8"))
    sources=data["sources"]
    if len(sources)<2:
        raise ValueError("At least two documented sources required")
    for source in sources:
        if urlparse(source["url"]).scheme!="https" or not urlparse(source["url"]).hostname:
            raise ValueError("Invalid source URL")
        if not source.get("title") or not source.get("evidence"):
            raise ValueError("Missing source evidence")
    scenes=data["scenes"]
    if len(scenes)<4:
        raise ValueError("At least four scenes required")
    total=0
    for scene in scenes:
        if not scene.get("narration") or not scene.get("visual"):
            raise ValueError("Missing narration or visual direction")
        refs=scene.get("source_indices",[])
        if not refs or any(type(i)!=int or not 0<=i<len(sources) for i in refs):
            raise ValueError("Scene needs valid source references")
        seconds=scene["seconds"]
        if not isinstance(seconds,(int,float)) or not 0<seconds<=30:
            raise ValueError("Invalid scene duration")
        total+=seconds
    if not 240<=total<=360:
        raise ValueError("Long documentary target is 4–6 minutes")
    if not data.get("hook") or not data.get("title"):
        raise ValueError("Missing hook or title")
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    (output/"narration.txt").write_text("\n\n".join(s["narration"] for s in scenes),encoding="utf-8")
    (output/"storyboard.json").write_text(json.dumps(scenes,ensure_ascii=False,indent=2),encoding="utf-8")
    (output/"sources.json").write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Brief structure validated; factual verification remains required.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("brief")
    p.add_argument("output")
    a=p.parse_args()
    prepare(a.brief,a.output)
