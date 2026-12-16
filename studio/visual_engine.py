"""Validate episode media manifests before rendering."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.parse import urlparse

LICENSES={"CC0-1.0","CC-BY-4.0","CC-BY-3.0","CC-BY-2.0","Public Domain"}

def validate(storyboard, manifest, root):
    scenes=json.loads(Path(storyboard).read_text(encoding="utf-8"))
    assets=json.loads(Path(manifest).read_text(encoding="utf-8"))
    root=Path(root).resolve()
    covered=set()
    credits=[]
    for asset in assets:
        index=asset["scene"]
        if type(index)!=int or not 0<=index<len(scenes):
            raise ValueError("Invalid scene index")
        path=(root/asset["file"]).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Missing or unsafe asset path")
        digest=hashlib.file_digest(path.open("rb"),"sha256").hexdigest()
        if digest!=asset["sha256"]:
            raise ValueError("Asset hash mismatch")
        if asset["origin"]=="external":
            if asset["license"] not in LICENSES:
                raise ValueError("Unsupported license")
            for key in ("source_url","license_url"):
                u=urlparse(asset[key])
                if u.scheme!="https" or not u.hostname:
                    raise ValueError("Missing source or license URL")
            for key in ("creator","title","license_evidence","changes"):
                if not asset.get(key):
                    raise ValueError("Incomplete attribution")
            credits.append({k:asset[k] for k in ("creator","title","source_url","license","license_url","changes")})
        elif asset["origin"]=="original":
            if not asset.get("production_record"):
                raise ValueError("Missing original production record")
        else:
            raise ValueError("Unknown origin")
        info=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)],text=True))
        if not any(s.get("codec_type")=="video" and s.get("width",0)>=720 and s.get("height",0)>=480 for s in info["streams"]):
            raise ValueError("Visual asset resolution too low")
        covered.add(index)
    if covered!=set(range(len(scenes))):
        raise ValueError("Not every scene has a visual asset")
    (root/"visual_credits.json").write_text(json.dumps(credits,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Asset manifest validated; license evidence requires independent verification.")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("storyboard")
    p.add_argument("manifest")
    p.add_argument("root")
    a=p.parse_args()
    validate(a.storyboard,a.manifest,a.root)
