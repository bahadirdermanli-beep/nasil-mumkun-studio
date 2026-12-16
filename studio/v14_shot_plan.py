import json,sys,math
from pathlib import Path
def plan(root):
    root=Path(root)
    report=json.loads((root/"audio/narration_report.json").read_text())
    footage=json.loads((root/"footage/credits.json").read_text())
    motion={1:0,2:0,3:1,4:1,5:2,7:3,8:4}
    shots=[]
    for scene in report["scenes"]:
        i=scene["scene"];seconds=scene["seconds"];n=math.ceil(seconds/5)
        for j in range(n):
            kind="illustration";file=f"assets/ai-scene-{i:03d}.jpg"
            if i in motion and j in (1,2):
                kind="motion";file=f"motion/motion-{motion[i]}.mp4"
            elif i in (0,6,8,10) and j in (1,2):
                idx={0:0,6:1,8:2,10:3}[i]%len(footage)
                kind="footage";file="footage/"+footage[idx]["file"]
            elif j%3==2:kind="detail"
            shots.append({"scene":i,"kind":kind,"file":file,"seconds":seconds/n,"shot":j})
    if len(shots)<50 or len({s["file"] for s in shots if s["kind"]=="motion"})<5:raise RuntimeError("Visual diversity gate failed")
    for s in shots:
        if not (root/s["file"]).is_file():raise RuntimeError("Missing shot asset")
    (root/"shot-plan.json").write_text(json.dumps(shots,indent=2))
if __name__=="__main__":plan(sys.argv[1])
