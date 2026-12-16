"""Validate durable production requests submitted through repository commits."""
import argparse
import json
import re
from pathlib import Path

def load(path):
    path=Path(path)
    request=json.loads(path.read_text(encoding="utf-8"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}",request["id"]):
        raise ValueError("Invalid request ID")
    if path.stem!=request["id"]:
        raise ValueError("Request ID must match filename")
    if not isinstance(request["topic"],str) or not 5<=len(request["topic"].strip())<=300:
        raise ValueError("Invalid topic")
    if request.get("publish") is not True:
        raise ValueError("Explicit publication intent required")
    if request.get("budget",0)!=0:
        raise ValueError("Paid production not enabled")
    return {"id":request["id"],"topic":request["topic"],"publish":True,"budget":0,"status":"accepted"}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("request")
    a=p.parse_args()
    print(json.dumps(load(a.request),ensure_ascii=False))
