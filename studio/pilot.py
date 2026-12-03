import math, wave, subprocess, os, textwrap
from PIL import Image, ImageDraw, ImageFont
from ema_lightning import EMA
import numpy as np
os.makedirs("output",exist_ok=True)
W,H,FPS=1920,1080,30
from functools import lru_cache
@lru_cache(maxsize=32)
def font(n,b=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
scenes=[
("DENİZİN ALTINDA","İstanbul Boğazı'nın derinliklerinde, trenler her gün denizin altından geçiyor. Peki, Marmaray tüneline neden su girmiyor?"),
("BATIRMA TÜP YÖNTEMİ","Tünelin deniz altındaki bölümü, önceden üretilen büyük beton elemanlardan oluşuyor. Bu elemanlar yüzdürülerek yerlerine taşınıyor ve hazırlanan deniz tabanına kontrollü biçimde indiriliyor."),
("SU GEÇİRMEZ BAĞLANTILAR","Her tünel elemanı komşu parçaya özel sızdırmazlık contalarıyla bağlanıyor. Su basıncı, uygun tasarlanmış bağlantının sıkışmasına yardımcı oluyor. Beton yapı ve ek sızdırmazlık önlemleri birlikte çalışıyor."),
("BASINÇ VE DAYANIM","Derinlik arttıkça su basıncı da artıyor. Tünelin duvarları bu yükleri taşıyacak şekilde tasarlanıyor. Tünel boyunca yapısal dayanım, bağlantılar ve drenaj sistemleri birlikte değerlendiriliyor."),
("MÜHENDİSLİĞİN GÜCÜ","Marmaray'ın deniz altındaki yolculuğunu mümkün kılan şey tek bir malzeme değil. Hesaplamalar, sızdırmaz bağlantılar ve dikkatli inşaat tekniklerinin bir araya gelmesi. ")
]
tts=EMA()
def run(args): subprocess.run(args,check=True)
@lru_cache(maxsize=2)
def base_background(water=False):
    yy,xx=np.mgrid[0:270,0:480].astype(np.float32)
    glow=np.exp(-(((xx-270)/170)**2+((yy-110)/105)**2))
    rim=np.exp(-(((xx-435)/95)**2+((yy-35)/70)**2))
    rgb=np.stack([5+8*glow+3*rim,14+49*glow+34*rim,32+67*glow+50*rim],axis=-1)
    return Image.fromarray(np.uint8(rgb)).resize((W,H),Image.Resampling.BICUBIC)
def cinematic(t,water=False):
    im=base_background(water).copy()
    d=ImageDraw.Draw(im)
    if not water:
        d.ellipse((1450,-330,2390,610),fill=(5,17,36),outline=(38,145,188),width=5)
        d.arc((1430,-350,2410,630),70,220,fill=(50,195,224),width=5)
        d.ellipse((-360,720,390,1470),fill=(6,24,47),outline=(27,110,148),width=4)
    cx,cy=(960,515) if not water else (1500,450)
    for j,r in enumerate((230,300,410,520,660)):
        box=(cx-r,cy-r,cx+r,cy+r)
        a=(t*(9 if j%2 else -6)+j*53)%360
        d.arc(box,0,359,fill=(15,49,73),width=2)
        d.arc(box,a,a+65,fill=(29,122,151),width=3)
        d.arc(box,a+140,a+166,fill=(60,185,206),width=4)
        for k in range(0,360,15):
            q=math.radians(k+a*.2)
            d.line((cx+math.cos(q)*(r-9),cy+math.sin(q)*(r-9),cx+math.cos(q)*r,cy+math.sin(q)*r),fill=(28,80,103),width=2)
    for k in range(95):
        x=int((k*173+math.sin(t*.3+k)*22)%W)
        y=int((k*251-t*(3+k%5))%H)
        b=int(75+45*math.sin(t+k))
        rr=1+k%3
        d.ellipse((x,y,x+rr,y+rr),fill=(b//3,b,min(255,b+35)))
    return im
def draw_scene(i,t,duration):
    p=min(1,t/duration)
    im=cinematic(t,water=True); d=ImageDraw.Draw(im)
    for k in range(12):
        y=220+k*42; pts=[(x,y+int(5*math.sin(x/110+t*1.3+k))) for x in range(0,W+20,20)]
        d.line(pts,fill=(20,82,108),width=2)
    d.polygon([(0,720),(400,760),(960,795),(1500,750),(1920,690),(1920,900),(0,900)],fill=(43,53,57))
    emblem(d,48,69,28,t)
    d.text((92,55),"KEŞİF MEKANİĞİ   /   MÜHENDİSLİK",font=font(30,True),fill=(85,216,216))
    d.text((92,106),scenes[i][0],font=font(54,True),fill="white")
    d.rounded_rectangle((1600,65,1825,126),radius=24,fill=(20,48,65))
    d.text((1712,95),f"BÖLÜM {i+1:02d} / 05",font=font(24,True),anchor="mm",fill=(145,220,224))
    for k in range(36):
        x=int((k*173+37*math.sin(t*.7+k))%W)
        yy=int(210+(k*79-t*(9+k%5))%490)
        rr=2+k%4
        d.ellipse((x-rr,yy-rr,x+rr,yy+rr),fill=(45,109,131))
    d.line((92,190,1828,190),fill=(57,100,119),width=2)
    if i==1:
        y=int(280+340*min(1,p*1.4)); d.line((750,205,750,y),fill=(235,189,89),width=4); d.line((1170,205,1170,y),fill=(235,189,89),width=4)
        d.rounded_rectangle((650,y,1270,y+130),radius=16,fill=(150,165,170),outline=(220,230,230),width=5)
        d.rounded_rectangle((675,y+26,1245,y+105),radius=10,fill=(12,31,48))
    else:
        d.rounded_rectangle((220,550,1700,770),radius=40,fill=(146,162,170),outline=(225,232,232),width=6)
        d.rounded_rectangle((245,578,1675,743),radius=28,fill=(12,28,43))
        for x in (620,960,1300):
            d.rectangle((x-7,552,x+7,770),fill=(48,208,198) if i==2 else (90,105,113))
        if i==2:
            d.ellipse((900,490,1020,825),outline=(250,200,85),width=6)
            d.text((1050,475),"Sızdırmaz bağlantı",font=font(34,True),fill=(255,216,118))
        elif i==3:
            for x in range(350,1700,230):
                y=int(350+30*math.sin(t*2+x)); d.line((x,y,x,520),fill=(80,220,230),width=8);d.polygon([(x-15,500),(x+15,500),(x,530)],fill=(80,220,230))
            d.text((110,310),"Su basıncı",font=font(36,True),fill=(120,230,240))
        else:
            x=int(270+1050*p)
            d.rounded_rectangle((x,635,x+290,715),radius=18,fill=(225,230,235))
            for j in range(4): d.rectangle((x+20+j*64,650,x+68+j*64,676),fill=(35,111,150))
    labels=[("Deniz suyu","Beton tünel"),("Yüzdürme ve indirme","Hazırlanan taban"),("Elastik conta","Beton eleman"),("Hidrostatik yük","Taşıyıcı yapı"),("Hesaplama","Sızdırmazlık")]
    for j,label in enumerate(labels[i]):
        x=95+j*420
        d.rounded_rectangle((x,235,x+390,302),radius=16,fill=(10,42,62),outline=(75,192,210),width=2)
        d.ellipse((x+20,260,x+34,274),fill=(250,200,85))
        d.text((x+50,268),label,font=font(28,True),anchor="lm",fill=(220,239,242))
    if i==1:
        d.line((1270,y+65,1450,y+65,1450,420),fill=(250,200,85),width=3)
        d.text((1460,420),"Tüp elemanı",font=font(25,True),fill=(255,216,118))
    if i==4 and p>.68:
        d.rounded_rectangle((380,345,1540,515),radius=30,fill=(9,30,48),outline=(85,216,216),width=3)
        d.text((960,401),"KEŞİF MEKANİĞİ",font=font(62,True),anchor="mm",fill="white")
        d.text((960,472),"Merak et. Keşfet. Anla.",font=font(32),anchor="mm",fill=(85,216,216))
    d.text((95,830),"Şematik gösterim • Ölçekli değildir",font=font(25),fill=(160,185,195))
    d.rectangle((0,895,W,H),fill=(7,19,33))
    words=scenes[i][1].split(); chunks=[]; cur=""
    for word in words:
        nxt=(cur+" "+word).strip()
        if len(nxt)>72: chunks.append(cur);cur=word
        else: cur=nxt
    if cur:chunks.append(cur)
    cap=chunks[min(len(chunks)-1,int(p*len(chunks)))]
    d.rounded_rectangle((160,920,1760,1010),radius=18,fill=(12,32,49),outline=(37,89,110),width=2)
    d.text((W/2,965),cap,font=font(36),anchor="mm",fill="white")
    d.rectangle((90,1040,1830,1045),fill=(34,58,72));d.rectangle((90,1040,90+int(1740*(i+p)/len(scenes)),1045),fill=(78,217,209))
    fade=min(1,t/.35,max(0,(duration-t)/.35))
    if fade<1: im=Image.blend(Image.new('RGB',(W,H),(7,19,33)),im,fade)
    return im
def emblem(d,x,y,r,t):
    cyan=(82,216,212)
    d.ellipse((x-r,y-r,x+r,y+r),outline=cyan,width=max(2,int(r*.045)))
    d.arc((x-r-8,y-r-8,x+r+8,y+r+8),t*35,t*35+95,fill=(132,237,249),width=max(2,int(r*.025)))
    for k in range(12):
        a=k*math.pi/6+t*.5
        pts=[(x+math.cos(a+b)*r*q,y+math.sin(a+b)*r*q) for b,q in [(-.12,.78),(-.12,.96),(.12,.96),(.12,.78)]]
        d.polygon(pts,fill=(225,240,245))
    rr=r*.72
    d.ellipse((x-rr,y-rr,x+rr,y+rr),outline=cyan,width=max(2,int(r*.03)))
    a=-math.pi/4
    pts=[(x+math.cos(a+b)*r*q,y+math.sin(a+b)*r*q) for b,q in [(0,.64),(math.pi/2,.15),(math.pi,.64),(-math.pi/2,.15)]]
    d.polygon(pts,fill=(236,248,251))
    d.ellipse((x-r*.07,y-r*.07,x+r*.07,y+r*.07),fill=cyan)
def make_intro():
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-f","lavfi","-i","anullsrc=r=48000:cl=mono","-t","3","-c:v","libx264","-preset","ultrafast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","output/intro.mp4"]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for n in range(90):
        t=n/FPS
        im=cinematic(t); d=ImageDraw.Draw(im)
        for k in range(65):
            x=(k*137)%W;y=(k*211)%H
            rr=2+k%3
            d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=(25,72,92))
        emblem(d,960,370,int(145+12*math.sin(t)),t)
        d.text((960,620),"KEŞİF MEKANİĞİ",font=font(88,True),anchor="mm",fill="white")
        d.text((960,730),"MERAK ET. KEŞFET. ANLA.",font=font(38,True),anchor="mm",fill=(82,216,212))
        fade=min(1,t/.4,(3-t)/.35)
        im=Image.blend(Image.new("RGB",(W,H),(8,24,42)),im,max(0,fade))
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("intro render failed")
make_intro()
CTA_START="Yeni keşifleri kaçırmamak için kanalımıza abone olmayı unutmayın."
CTA_END="Videomuzu beğendiyseniz beğeni bırakmayı, kanalımıza abone olmayı ve bildirimleri açmayı unutmayın. Bir sonraki videoda neyi keşfedelim? Yorumlarda bize yazın. Hype özelliği videoda kullanılabiliyorsa Hype vererek de bize destek olabilirsiniz. Videoyu meraklı arkadaşlarınızla paylaşabilirsiniz. Bir sonraki keşifte görüşmek üzere!"
def make_cta(name,script,ending=False):
    wav=f"output/{name}.wav"
    tts.say(script,speed=0.95,seed=0,path=wav)
    with wave.open(wav) as f: dur=f.getnframes()/f.getframerate()
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,"-c:v","libx264","-preset","ultrafast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",f"output/{name}.mp4"]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    items=["BEĞEN","ABONE OL","BİLDİRİMLERİ AÇ","YORUM YAZ","HYPE","PAYLAŞ"] if ending else ["ABONE OL"]
    for n in range(math.ceil(dur*FPS)):
        t=n/FPS
        im=cinematic(t);d=ImageDraw.Draw(im)
        for k in range(70):
            x=(k*137)%W;y=int((k*211-t*8)%H)
            d.ellipse((x,y,x+3,y+3),fill=(38,92,112))
        emblem(d,960,240,112,t)
        d.text((960,408),"KEŞİF MEKANİĞİ",font=font(72,True),anchor="mm",fill="white")
        d.text((960,500),"Merak et. Keşfet. Anla.",font=font(38),anchor="mm",fill=(82,216,212))
        active=min(len(items)-1,int(t/dur*len(items)))
        for j,label in enumerate(items):
            width=278 if ending else 480
            gap=18
            x=int((W-(len(items)*width+(len(items)-1)*gap))/2+j*(width+gap))
            selected=j==active
            d.rounded_rectangle((x,615,x+width,710),radius=24,fill=(190,39,53) if selected and label=="ABONE OL" else ((27,113,122) if selected else (23,48,65)),outline=(82,216,212) if selected else (57,100,119),width=3)
            d.text((x+width/2,662),label,font=font(23 if ending else 40,True),anchor="mm",fill="white")
        d.text((960,830),"Bir sonraki keşifte görüşmek üzere!" if ending else "Yeni keşifleri kaçırma!",font=font(40),anchor="mm",fill=(210,232,237))
        if ending:
            d.text((960,915),"Bir sonraki videonun konusunu yorumlarda öner.",font=font(30),anchor="mm",fill=(145,220,224))
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("CTA render failed")
make_cta("cta-start",CTA_START)
make_cta("cta-end",CTA_END,True)
for i,(_,script) in enumerate(scenes):
    wav=f"output/s{i}.wav";tts.say(script,speed=0.95,seed=0,path=wav)
    with wave.open(wav) as f: dur=f.getnframes()/f.getframerate()
    frames=math.ceil(dur*FPS)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,"-c:v","libx264","-preset","ultrafast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",f"output/s{i}.mp4"]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for frame in range(frames): proc.stdin.write(draw_scene(i,frame/FPS,dur).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("ffmpeg failed")
with open("output/list.txt","w") as f:
    for i in range(len(scenes)):
        f.write(f"file 's{i}.mp4'\n")
        if i==0:
            f.write("file 'intro.mp4'\n")
            f.write("file 'cta-start.mp4'\n")
    f.write("file 'cta-end.mp4'\n")
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i","output/list.txt","-c","copy","-movflags","+faststart","output/marmaray-pilot-v6.mp4"])
# Original procedural ambient bed; no external music assets.
src="output/marmaray-pilot-v6.mp4"
mixed="output/mixed.mp4"
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",src,"-f","lavfi","-i","aevalsrc=0.025*(sin(2*PI*55*t)+0.4*sin(2*PI*82.5*t))*(0.65+0.35*sin(2*PI*0.12*t)):s=48000","-filter_complex","[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[voice][1:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.85[a]","-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",mixed])
os.replace(mixed,src)
run(["ffprobe","-v","error","-show_format","-show_streams","output/marmaray-pilot-v6.mp4"])
