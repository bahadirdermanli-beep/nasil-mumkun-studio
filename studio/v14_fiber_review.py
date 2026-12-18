"""Fiber-specific V14 review renderer; no publication side effects."""
import sys, json, math, subprocess, urllib.request, hashlib, zipfile, io, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
from cinema_engine import ff
from final_audio import master
from brand_intro import insert
from package_episode import package, stamp
import v14_edit

FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
@lru_cache(None)
def font(size,bold=False):
    return ImageFont.truetype(FONT+("-Bold" if bold else "")+".ttf",size)
C="#4be6f5";G="#ffd166";WHITE="#e8f4fa";B="#102d4b";BG="#08182c"
titles=["FİBERİN KATMANLARI","TAM İÇ YANSIMA","OPTİK SİNYAL","IŞIK HIZI VE MESAFE","TEK MOD / ÇOK MOD","SİNYAL KAYBI","DALGA BOYU ÇOĞULLAMA","OPTİK YÜKSELTEÇ","FİBER EKİ","AĞ BAĞLANTISI"]
def draw_frame(k,p,vertical=False):
    w,h=(720,1280) if vertical else (1280,720)
    im=Image.new("RGB",(w,h),BG);d=ImageDraw.Draw(im)
    def t(x,y,s,n=27,c=WHITE,b=False):
        d.text((x,y),s,font=font(n,b),fill=c,anchor="mm")
    def line(pts,c=C,width=7):
        d.line(pts,fill=c,width=width,joint="curve")
    def dot(x,y,color=C,r=11):
        d.ellipse((x-r,y-r,x+r,y+r),fill=color)
    def pulse(pts,phase,c=C,r=12):
        lengths=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
        dist=(phase%1)*sum(lengths)
        for a,b,L in zip(pts,pts[1:],lengths):
            if dist<=L:
                f=dist/max(L,1);dot(a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1]),c,r);return
            dist-=L
    for x in range(0,w,48):d.line((x,0,x,h),fill="#10243a")
    for y in range(0,h,48):d.line((0,y,w,y),fill="#10243a")
    t(w//2,80,titles[k],34 if vertical else 42,WHITE,True)
    y0=int(h*.48);left=75;right=w-75;span=right-left
    d.rounded_rectangle((35,140,w-35,h-130),22,fill=B,outline="#2e7894",width=2)
    if k==0:
        cx=w//2; cy=y0
        for r,col in [(175,"#50647c"),(130,"#1b7090"),(75,"#9ce0f5")]:
            d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=col,outline=WHITE,width=2)
        a=p*math.tau
        dot(cx+45*math.cos(a),cy+45*math.sin(a),G,13)
        t(cx,cy+215,"ÇEKİRDEK • OPTİK KILIF • KAPLAMA",23 if vertical else 31)
        t(cx,cy+265,"Işık taşıyan bölüm: cam çekirdek",22,C)
    elif k in (1,4):
        def guide(y,offset=0):
            d.rounded_rectangle((left,y-85,right,y+85),12,fill="#244c70",outline="#4f86a0",width=3)
            d.rectangle((left,y-39,right,y+39),fill="#0e738f")
            pts=[(left+i*span/6,y+((-1)**i)*34) for i in range(7)]
            if offset:pts=[(left+i*span/6,y+((-1)**i)*offset) for i in range(7)]
            line(pts,G,4);pulse(pts,p,G,12)
        if k==1:
            guide(y0);t(w//2,y0+146,"n çekirdek > n kılıf",32,G,True)
            t(w//2,y0+195,"Yansıma için uygun geliş açısı",23)
        else:
            guide(y0-122,4);guide(y0+122,30)
            t(w//2,y0-225,"Tek mod • tek yayılma modu",23)
            t(w//2,y0+225,"Çok mod • farklı yayılma modları",23)
    elif k in (2,9):
        y=y0; x1=left+75;x2=right-75
        for x,label in [(x1,"VERİCİ"),(x2,"ALICI")]:
            d.rounded_rectangle((x-65,y-70,x+65,y+70),12,fill="#183e62",outline=C,width=3);t(x,y,label,22,WHITE,True)
        line([(x1+65,y),(x2-65,y)],C,10)
        for i in range(4):pulse([(x1+65,y),(x2-65,y)],p+i/4,G,9)
        bits=["1","0","1","1","0","1"]
        for i,b in enumerate(bits):
            x=left+span*(i+.5)/6
            t(int(x),y+145,b,35,G if int((p*6)%6)==i else WHITE,True)
        t(w//2,y-135,"Elektrik → ışık → elektrik",24,C)
    elif k==3:
        y=y0;line([(left+20,y),(right-20,y)],C,8)
        x=left+20+(span-40)*p;dot(x,y,G,16)
        t(w//2,y-110,"1000 km (örnek hat)",30,WHITE,True)
        t(w//2,y+110,f"{5*p:.2f} ms",52,G,True)
        t(w//2,y+170,"Yalnızca yayılma gecikmesi",22)
    elif k==5:
        y=y0+90;line([(left,y),(right,y)],WHITE,2);line([(left,y),(left,y-245)],WHITE,2)
        pts=[(left+span*i/100,y-215*math.exp(-2*i/100)) for i in range(101)]
        line(pts,C,6);x=left+span*p;dot(x,y-215*math.exp(-2*p),G,13)
        t(w//2,y+90,"Mesafe arttıkça optik güç azalır",25)
        t(w//2,y-290,"Temsili güç eğrisi",23,C)
    elif k==6:
        colors=["#ff7979","#65e7a1","#60afff"];a=left+120;b=right-120;y=y0
        for i,col in enumerate(colors):
            yy=y+(i-1)*110
            pts=[(left,yy),(a,y),(b,y),(right,yy)]
            line(pts,col,4);pulse(pts,p+i*.15,col,11)
        d.rounded_rectangle((a-34,y-53,a+34,y+53),8,outline=WHITE,width=3)
        d.rounded_rectangle((b-34,y-53,b+34,y+53),8,outline=WHITE,width=3)
        t(w//2,y+205,"Bir fiber • farklı dalga boyları",26)
        t(w//2,y+255,"Renkler temsili",23,C)
    elif k==7:
        y=y0; cx=w//2
        line([(left,y),(cx-65,y)],"#3a829c",5)
        d.rounded_rectangle((cx-65,y-55,cx+65,y+55),10,fill="#173c60",outline=C,width=3)
        t(cx,y,"EDFA",26,WHITE,True)
        line([(cx+65,y),(right,y)],C,12)
        for i in range(3):pulse([(left,y),(right,y)],p+i/3,G,10)
        t(w//2,y+130,"Optik güç yükseltilir",27)
    else:
        y=y0;gap=max(0,60*(1-p))
        line([(left,y),(w//2-gap,y)],C,15);line([(w//2+gap,y),(right,y)],C,15)
        dot(w//2-gap,y,G,9);dot(w//2+gap,y,G,9)
        t(w//2,y+125,"Hizalama ve düşük ek kaybı",25)
    t(w//2,h-65,"Teknik canlandırma • ölçekli değildir",21,"#a3c2d6")
    return im

def render_clip(k,out,seconds,vertical=False):
    w,h=(720,1280) if vertical else (1280,720)
    frames=max(1,round(seconds*30))
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r","30","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",str(out)],stdin=subprocess.PIPE)
    for i in range(frames):proc.stdin.write(draw_frame(k,i/frames,vertical).tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError("Fiber animation failed")

def footage(root):
    out=root/"footage";out.mkdir(exist_ok=True)
    url="https://upload.wikimedia.org/wikipedia/commons/e/e3/Video_of_optical_fiber_splicing_-_01.ogv"
    raw=out/"original.ogv"
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 educational documentary"}),timeout=90) as r:
            data=r.read(20_000_001)
        if not 0<len(data)<=20_000_000:raise ValueError("Unexpected footage size")
        raw.write_bytes(data)
        # Low-resolution archival footage is displayed as an inset, not falsely presented as HD.
        ff("-ss","12","-i",raw,"-t","12","-an","-vf","scale=640:480:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x102d4b,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Gercek fiber ekleme arsivi - CC0':fontcolor=white:fontsize=34:x=(w-tw)/2:y=900,fps=30,setsar=1","-c:v","libx264","-pix_fmt","yuv420p",out/"fiber-splice.mp4")
    except Exception as exc:
        (out/"status.json").write_text(json.dumps({"passed":False,"error":str(exc)}))
        print("Footage acquisition unavailable; preview allowed, publication blocked.",flush=True)
        return False
    credit={"title":"Video of optical fiber splicing - 01.ogv","creator":"Anna Frodesiak","source_url":"https://commons.wikimedia.org/wiki/File:Video_of_optical_fiber_splicing_-_01.ogv","license":"CC0 1.0","license_url":"https://creativecommons.org/publicdomain/zero/1.0/","changes":"12 saniyelik kesit, sesi kaldırıldı, arşiv görüntüsü küçük çerçevede gösterildi","sha256":hashlib.sha256(raw.read_bytes()).hexdigest()}
    (out/"status.json").write_text(json.dumps({"passed":True,"credit":credit},ensure_ascii=False,indent=2))
    credits=root/"assets/visual_credits.json";credits.write_text(json.dumps(json.loads(credits.read_text())+[credit],ensure_ascii=False))
    raw.unlink();return True

def plan(root):
    episode=json.loads((root/"episode.json").read_text());report=json.loads((root/"audio/narration_report.json").read_text())
    v14_edit.LABELS=[s["label"] for s in episode["scenes"]]
    v14_edit.render_clip=render_clip
    actual=footage(root)
    mapping={0:2,1:0,2:1,3:2,4:3,5:4,6:5,7:6,8:7,9:8,10:9,11:2}
    shots=[]
    for s in report["scenes"]:
        i=s["scene"];n=math.ceil(s["seconds"]/5)
        for j in range(n):
            kind="illustration";file=f"assets/ai-scene-{i:03d}.jpg"
            if i==9 and actual and j==1:kind="footage";file="footage/fiber-splice.mp4"
            elif j in (2,3) or (n<4 and j==1):kind="motion";file=f"motion/motion-{mapping[i]}.mp4"
            elif j%2:kind="detail"
            shots.append(dict(scene=i,kind=kind,file=file,seconds=s["seconds"]/n,shot=j))
    if len(shots)<48 or len({s["file"] for s in shots if s["kind"]=="motion"})<7:raise RuntimeError("Visual diversity gate failed")
    (root/"shot-plan.json").write_text(json.dumps(shots,indent=2))
    v14_edit.main(root)
    package(root)

def independent_short(root):
    from ema_lightning import EMA
    ep=json.loads((root/"episode.json").read_text());short=root/"short"
    short.mkdir(exist_ok=True);audio=short/"narration.wav"
    EMA().say(ep["short"]["narration"],speed=.95,seed=0,path=str(audio))
    with wave.open(str(audio),"rb") as f:duration=f.getnframes()/f.getframerate()
    if not 19.2<=duration<=34.1:raise RuntimeError(f"Actual short narration {duration:.2f}s outside target")
    pieces=[]
    for i,k in enumerate((0,1,2,6,9)):
        f=short/f"clip-{i}.mp4";render_clip(k,f,duration/5,True);pieces.append(f)
    listing=short/"clips.txt";listing.write_text("".join(f"file '{f.name}'\n" for f in pieces))
    # Logo is extracted by common package; portrait framing is native, never cropped from long video.
    ff("-f","concat","-safe","1","-i",listing,"-i",audio,"-i",root/"render/logo.png","-filter_complex","[0:v]scale=1080:1920,setsar=1[bg];[2:v]scale=120:-1[logo];[bg][logo]overlay=W-w-30:20[v]","-map","[v]","-map","1:a","-t",duration,"-c:v","libx264","-preset","fast","-crf","20","-c:a","aac","-ar","48000","-ac","2","-pix_fmt","yuv420p","-movflags","+faststart",short/"video.mp4")
    words=ep["short"]["narration"].split();chunks=[words[i:i+7] for i in range(0,len(words),7)]
    (short/"captions.srt").write_text("\n".join(f"{i+1}\n{stamp(duration*i/len(chunks))} --> {stamp(duration*(i+1)/len(chunks))}\n{' '.join(c)}\n" for i,c in enumerate(chunks)),encoding="utf-8")
    (short/"title.txt").write_text(ep["short"]["title"],encoding="utf-8")
    insert(short/"video.mp4",vertical=True);master(short/"video.mp4")
    for f in pieces:f.unlink()
    audio.unlink();listing.unlink()

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2 and sys.argv[2]=="--short":independent_short(root)
    else:plan(root)
