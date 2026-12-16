import math,subprocess,sys,zipfile,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from package_episode import ff,stamp
def make(out,vertical=False):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    w,h=(1080,1920) if vertical else (1920,1080)
    duration=0.8 if vertical else 3
    with zipfile.ZipFile("kesif-v7-assets.zip") as z:
        import io
        logo=Image.open(io.BytesIO(z.read(next(n for n in z.namelist() if Path(n).name=="logo.png")))).convert("RGBA")
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",72 if not vertical else 48)
    small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30 if not vertical else 24)
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r","30","-i","-","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t",str(duration),"-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac",str(out)],stdin=subprocess.PIPE)
    for i in range(round(duration*30)):
        t=i/30;p=min(1,t/(duration*.45));ease=p*p*(3-2*p)
        im=Image.new("RGB",(w,h),(7,20,35));d=ImageDraw.Draw(im)
        for x in range(0,w,80):d.line((x,0,x,h),fill=(12,37,52))
        for y in range(0,h,80):d.line((0,y,w,y),fill=(12,37,52))
        cx,cy=w//2,int(h*.42)
        for j,r in enumerate((230,270,310)):
            d.arc((cx-r,cy-r,cx+r,cy+r),i*2+j*80,i*2+j*80+110,fill=(30,130+j*30,165+j*20),width=3)
        l=logo.copy();l.thumbnail((int(410*(.8+.2*ease)),int(410*(.8+.2*ease))),Image.Resampling.LANCZOS)
        im.paste(l,(cx-l.width//2,cy-l.height//2),l)
        d.text((cx,int(h*.72)),"KEŞİF MEKANİĞİ",font=font,anchor="mm",fill=(235,247,255))
        d.text((cx,int(h*.79)),"BİLİM • TEKNOLOJİ • MÜHENDİSLİK",font=small,anchor="mm",fill=(90,205,225))
        d.line((int(w*.2),int(h*.85),int(w*(.2+.6*ease)),int(h*.85)),fill=(55,200,225),width=4)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError("Intro rendering failed")
def insert(video,vertical=False,hook=5):
    video=Path(video);intro=video.with_name("brand-intro.mp4");make(intro,vertical)
    out=video.with_name("intro-combined.mp4")
    ff("-i",video,"-i",intro,"-filter_complex",f"[0:v]trim=end={hook},setpts=PTS-STARTPTS,setsar=1[v0];[0:a]atrim=end={hook},asetpts=PTS-STARTPTS[a0];[0:v]trim=start={hook},setpts=PTS-STARTPTS,setsar=1[v2];[0:a]atrim=start={hook},asetpts=PTS-STARTPTS[a2];[1:v]setsar=1[v1];[v0][a0][v1][1:a][v2][a2]concat=n=3:v=1:a=1[v][a]","-map","[v]","-map","[a]","-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-ar","48000","-movflags","+faststart",out)
    out.replace(video)
    srt=video.with_name("captions.srt")
    if srt.exists():
        def shift(m):
            h,mi,s,ms=map(int,re.split("[:,]",m.group(0)));t=h*3600+mi*60+s+ms/1000
            return stamp(t+(0.8 if vertical else 3) if t>=hook else t)
        srt.write_text(re.sub(r"\d\d:\d\d:\d\d,\d\d\d",shift,srt.read_text()))
if __name__=="__main__":make(sys.argv[1])
