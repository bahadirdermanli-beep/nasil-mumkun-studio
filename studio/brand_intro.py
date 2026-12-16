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
        from PIL import ImageFilter
        im=Image.new("RGB",(w,h),(5,10,19))
        glow=Image.new("RGB",(w,h));g=ImageDraw.Draw(glow)
        cx,cy=w//2,int(h*.44)
        g.ellipse((cx-w*.32,cy-h*.27,cx+w*.32,cy+h*.27),fill=(9,46,65))
        im=Image.blend(im,glow.filter(ImageFilter.GaussianBlur(180)),.7)
        d=ImageDraw.Draw(im)
        l=logo.copy();l.thumbnail((int(w*.36*(.94+.06*ease)),int(h*.40*(.94+.06*ease))),Image.Resampling.LANCZOS)
        opacity=min(1,t/max(.15,duration*.22))
        l.putalpha(l.getchannel("A").point(lambda v:int(v*opacity)))
        im.paste(l,(cx-l.width//2,cy-l.height//2),l)
        d=ImageDraw.Draw(im)
        y=int(h*.74)
        d.text((cx,y),"KEŞİF MEKANİĞİ",font=font,anchor="mm",fill=tuple(int(v*opacity) for v in (235,247,255)))
        d.text((cx,y+int(h*.065)),"BİLİM  /  TEKNOLOJİ  /  MÜHENDİSLİK",font=small,anchor="mm",fill=(105,160,180))
        length=int(w*.12*ease)
        d.line((cx-length,y-int(h*.065),cx+length,y-int(h*.065)),fill=(80,190,215),width=2)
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
