import math,subprocess,sys,zipfile,re,json,wave,tempfile,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from package_episode import stamp

BRAND_TAG = "kesif-mekanigi-intro-v1"

def ff(*args):
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True)

def duration_for(vertical=False):
    return 0.8 if vertical else 3.0

def sonic_logo(path, duration):
    """Original synthetic sound: quiet ascending harmonic tones, no external recordings."""
    rate=48000
    data=bytearray()
    for i in range(round(duration*rate)):
        t=i/rate
        p=t/duration
        env=min(1,t/0.08)*min(1,(duration-t)/0.14)
        # Three staggered, overlapping tones with a gentle onset and release.
        v=0.0
        for j,hz in enumerate((261.626,392.0,523.251)):
            u=p-j*0.18
            if u>=0:
                e=min(1,u/0.08)*math.exp(-2.8*u)
                v+=e*(math.sin(2*math.pi*hz*t)+0.15*math.sin(4*math.pi*hz*t))/3
        sample=round(32767*0.20*env*v)
        data.extend(struct.pack("<hh",sample,sample))
    with wave.open(str(path),"wb") as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate);f.writeframes(data)

def make(out,vertical=False):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    w,h=(1080,1920) if vertical else (1920,1080)
    duration=duration_for(vertical)
    with zipfile.ZipFile("kesif-v7-assets.zip") as z:
        import io
        logo=Image.open(io.BytesIO(z.read(next(n for n in z.namelist() if Path(n).name=="logo.png")))).convert("RGBA")
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",72 if not vertical else 48)
    small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30 if not vertical else 24)
    audio=out.with_suffix(".sound.wav");sonic_logo(audio,duration)
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r","30","-i","-","-i",str(audio),"-t",str(duration),"-c:v","libx264","-preset","fast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(out)],stdin=subprocess.PIPE)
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
    result=proc.wait();audio.unlink(missing_ok=True)
    if result:raise RuntimeError("Intro rendering failed")
def insert(video,vertical=False,hook=0):
    """Prepend the bumper before narration; never split speech. Idempotent via MP4 tag."""
    if hook != 0:
        raise ValueError("Insert at beginning only; avoid cutting narration")
    video=Path(video)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(video)],text=True))
    tags=probe["format"].get("tags",{})
    if tags.get("comment")==BRAND_TAG:
        return False
    stream=next(s for s in probe["streams"] if s["codec_type"]=="video")
    if not any(s["codec_type"]=="audio" for s in probe["streams"]):
        raise ValueError("Video audio missing")
    w,h=stream["width"],stream["height"]
    if (w,h)!=((1080,1920) if vertical else (1920,1080)):
        raise ValueError("Unexpected video dimensions")
    duration=duration_for(vertical)
    srt=video.with_name("captions.srt")
    def shift(m):
        hh,mi,ss,ms=map(int,re.split("[:,]",m.group(0)))
        return stamp(hh*3600+mi*60+ss+ms/1000+duration)
    updated=re.sub(r"\d\d:\d\d:\d\d,\d\d\d",shift,srt.read_text(encoding="utf-8")) if srt.exists() else None
    with tempfile.TemporaryDirectory(dir=video.parent) as temp:
        intro=Path(temp)/"intro.mp4";out=Path(temp)/"combined.mp4"
        make(intro,vertical)
        ff("-i",intro,"-i",video,"-filter_complex",
           "[0:v]fps=30,setsar=1,setpts=PTS-STARTPTS[v0];[1:v]fps=30,setsar=1,setpts=PTS-STARTPTS[v1];"
           "[0:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a0];"
           "[1:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a1];"
           "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]",
           "-map","[v]","-map","[a]","-c:v","libx264","-preset","fast","-crf","20",
           "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000",
           "-metadata",f"comment={BRAND_TAG}","-movflags","+faststart",out)
        out.replace(video)
    if updated is not None:
        srt.write_text(updated,encoding="utf-8")
    return True

if __name__=="__main__":make(sys.argv[1])
