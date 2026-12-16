"""V13 resumable stage runner. Commands are trusted repository configuration."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import time

STAGES = ("research","script","assets","narration","animation","render","qc","thumbnail","publish","analytics")

def run(plan_path, state_path):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    fingerprint = hashlib.sha256(plan_path.read_bytes()).hexdigest()
    commands = plan["commands"]
    for stage in STAGES:
        cmd = commands.get(stage)
        if not isinstance(cmd,list) or not cmd or not all(isinstance(x,str) and x for x in cmd):
            raise ValueError("Missing executable adapter: "+stage)
    state = json.loads(state_path.read_text()) if state_path.exists() else {"plan_sha256":fingerprint,"stages":{}}
    if state["plan_sha256"] != fingerprint:
        raise RuntimeError("Plan changed; use a new episode state")
    def save():
        state_path.parent.mkdir(parents=True,exist_ok=True)
        tmp=state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding="utf-8")
        tmp.replace(state_path)
    for stage in STAGES:
        previous=state["stages"].get(stage,{})
        if previous.get("status")=="success":
            continue
        if stage=="publish" and previous.get("status") in ("running","failed"):
            raise RuntimeError("Reconcile previous publish with YouTube before retry")
        for attempt in range(1, (1 if stage=="publish" else 3)+1):
            state["stages"][stage]={"status":"running","attempt":attempt}
            save()
            try:
                subprocess.run(commands[stage],check=True,timeout=3600)
            except (subprocess.SubprocessError,OSError) as exc:
                state["stages"][stage]={"status":"failed","attempt":attempt,"error":str(exc)}
                save()
                if stage=="publish" or attempt==3:
                    raise
                time.sleep(10*attempt)
            else:
                state["stages"][stage]={"status":"success","attempt":attempt}
                save()
                break

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--plan",type=pathlib.Path,required=True)
    p.add_argument("--state",type=pathlib.Path,required=True)
    args=p.parse_args()
    run(args.plan,args.state)
