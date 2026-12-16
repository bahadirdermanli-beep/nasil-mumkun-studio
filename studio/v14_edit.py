import json,sys,subprocess,math
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
from cinema_engine import ff
from v14_dam_motion import render_clip
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
LABELS=["BARAJLAR NASIL ÇALIŞIR?","DERİNLİK VE BASINÇ","HİDROSTATİK BASINÇ","AĞIRLIK BARAJI","YAPISAL DENGE","KEMER BARAJI","DOLGU BARAJI","TEMEL VE DRENAJ","SU TAHLİYESİ","TASARIM YÜKLERİ","İZLEME VE BAKIM","MÜHENDİSLİĞİN GÜCÜ"]
def still(path,out,s,detail):
    original=ImageOps.fit(Image.open(path).convert("RGB"),(1920,1080),Image.Resampling.LANCZOS)
    count=round(s["seconds"]*30)
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080","-r","30","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",str(out)],stdin=subprocess.PIPE)
    fnt=ImageFont.truetype(FONT+"-Bold.ttf",34);small=ImageFont.truetype(FONT+".ttf",23)
    for f in range(count):
        p=f/max(1,count-1);z=(1.22 if detail else 1)+.045*p*p*(3-2*p);inv=1/z
        im=original.transform((1920,1080),Image.Transform.AFFINE,(inv,0,960*(1-inv),0,inv,540*(1-inv)),resample=Image.Resampling.BICUBIC)
        layer=Image.new("RGBA",im.size);d=ImageDraw.Draw(layer)
        a=int(230*min(1,f/12,(count-f)/12))
        d.rounded_rectangle((45,820,940,1005),22,fill=(5,24,42,a),outline=(55,195,210,a),width=2)
        d.text((75,850),LABELS[s["scene"]],font=fnt,fill=(240,250,255,a))
        d.text((75,920),"Temsili yapay zekâ illüstrasyonu",font=small,fill=(170,220,230,a))
        d.rectangle((75,974,int(75+800*p),981),fill=(55,220,235,a))
        if s["scene"]==11:
            d.rounded_rectangle((1100,880,1850,980),20,fill=(5,24,42,a),outline=(55,195,210,a),width=2)
            d.text((1475,930),"ABONE OL • BEĞEN • HYPE",font=fnt,anchor="mm",fill=(255,255,255,a))
        proc.stdin.write(Image.alpha_composite(im.convert("RGBA"),layer).convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError("Shot render failed")
def main(root):
    root=Path(root).resolve();out=root/"render";out.mkdir(exist_ok=True)
    shots=json.loads((root/"shot-plan.json").read_text());report=json.loads((root/"audio/narration_report.json").read_text())
    clips=[]
    for scene in report["scenes"]:
        i=scene["scene"];parts=[]
        scene_shots=[x for x in shots if x["scene"]==i]
        # Render adjacent identical technical views as one continuous visual explanation.
        grouped=[]
        for shot in scene_shots:
            if grouped and shot["kind"]=="motion" and grouped[-1]["kind"]=="motion" and shot["file"]==grouped[-1]["file"]:
                grouped[-1]["seconds"]+=shot["seconds"]
            else:grouped.append(dict(shot))
        for j,s in enumerate(grouped):
            dest=out/f"shot-{i}-{j}.mp4";path=root/s["file"]
            if s["kind"] in ("illustration","detail"):still(path,dest,s,s["kind"]=="detail")
            elif s["kind"]=="motion":
                raw=dest.with_name(dest.stem+"-motion.mp4")
                render_clip(int(path.stem.split("-")[-1]),raw,s["seconds"])
                ff("-i",raw,"-an","-vf","scale=1920:1080:flags=lanczos,setsar=1,fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20",dest)
                raw.unlink()
            else:ff("-stream_loop","-1","-i",path,"-t",s["seconds"],"-an","-vf","scale=1920:1080,setsar=1,fps=30,format=yuv420p","-c:v","libx264","-preset","veryfast","-crf","20",dest)
            parts.append(dest)
        listing=out/f"shots-{i}.txt";listing.write_text("".join(f"file '{p.name}'\n" for p in parts))
        clip=out/f"scene-{i}.mp4"
        ff("-f","concat","-safe","1","-i",listing,"-i",root/"audio"/scene["file"],"-map","0:v","-map","1:a","-c:v","copy","-af","loudnorm=I=-16:TP=-1.5:LRA=11","-c:a","aac","-ar","48000","-ac","2","-t",scene["seconds"],clip)
        clips.append(clip)
    listing=out/"v14-concat.txt";listing.write_text("".join(f"file '{p.name}'\n" for p in clips))
    ff("-f","concat","-safe","1","-i",listing,"-c","copy","-movflags","+faststart",out/"video.mp4")
if __name__=="__main__":main(sys.argv[1])
