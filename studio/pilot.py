import math, wave, subprocess, os, textwrap
from PIL import Image, ImageDraw, ImageFont
from ema_lightning import EMA
import numpy as np
os.makedirs("output",exist_ok=True)
W,H,FPS=1920,1080,30
def font(n,b=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
scenes=[
("DENİZİN ALTINDA","İstanbul Boğazı'nın derinliklerinde, trenler her gün denizin altından geçiyor. Peki, Marmaray tüneline neden su girmiyor?"),
("BATIRMA TÜP YÖNTEMİ","Tünelin deniz altındaki bölümü, önceden üretilen büyük beton elemanlardan oluşuyor. Bu elemanlar yüzdürülerek yerlerine taşınıyor ve hazırlanan deniz tabanına kontrollü biçimde indiriliyor."),
("SU GEÇİRMEZ BAĞLANTILAR","Her tünel elemanı komşu parçaya özel sızdırmazlık contalarıyla bağlanıyor. Su basıncı, uygun tasarlanmış bağlantının sıkışmasına yardımcı oluyor. Beton yapı ve ek sızdırmazlık önlemleri birlikte çalışıyor."),
("BASINÇ VE DAYANIM","Derinlik arttıkça su basıncı da artıyor. Tünelin duvarları bu yükleri taşıyacak şekilde tasarlanıyor. Tünel boyunca yapısal dayanım, bağlantılar ve drenaj sistemleri birlikte değerlendiriliyor."),
("MÜHENDİSLİĞİN GÜCÜ","Marmaray'ın deniz altındaki yolculuğunu mümkün kılan şey tek bir malzeme değil. Hesaplamalar, sızdırmaz bağlantılar ve dikkatli inşaat tekniklerinin bir araya gelmesi. Nasıl mümkün? Bir sonraki keşifte görüşmek üzere.")
]
tts=EMA()
def run(args): subprocess.run(args,check=True)
def draw_scene(i,t,duration):
    p=min(1,t/duration)
    im=Image.new("RGB",(W,H),(8,24,42)); d=ImageDraw.Draw(im)
    for y in range(180,780,5):
        q=(y-180)/600; d.rectangle((0,y,W,y+5),fill=(int(12-5*q),int(80-47*q),int(109-52*q)))
    for k in range(12):
        y=220+k*42; pts=[(x,y+int(5*math.sin(x/110+t*1.3+k))) for x in range(0,W+20,20)]
        d.line(pts,fill=(20,82,108),width=2)
    d.polygon([(0,720),(400,760),(960,795),(1500,750),(1920,690),(1920,900),(0,900)],fill=(43,53,57))
    d.text((92,55),"NASIL MÜMKÜN?   /   MÜHENDİSLİK",font=font(30,True),fill=(85,216,216))
    d.text((92,106),scenes[i][0],font=font(54,True),fill="white")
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
    d.text((95,830),"Şematik gösterim • Ölçekli değildir",font=font(25),fill=(160,185,195))
    d.rectangle((0,895,W,H),fill=(7,19,33))
    words=scenes[i][1].split(); chunks=[]; cur=""
    for word in words:
        nxt=(cur+" "+word).strip()
        if len(nxt)>72: chunks.append(cur);cur=word
        else: cur=nxt
    if cur:chunks.append(cur)
    cap=chunks[min(len(chunks)-1,int(p*len(chunks)))]
    d.text((W/2,965),cap,font=font(36),anchor="mm",fill="white")
    d.rectangle((90,1040,1830,1045),fill=(34,58,72));d.rectangle((90,1040,90+int(1740*(i+p)/len(scenes)),1045),fill=(78,217,209))
    return im
for i,(_,script) in enumerate(scenes):
    wav=f"output/s{i}.wav";tts.say(script,speed=0.95,seed=0,path=wav)
    with wave.open(wav) as f: dur=f.getnframes()/f.getframerate()
    frames=math.ceil(dur*FPS)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,"-c:v","libx264","-preset","ultrafast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-shortest",f"output/s{i}.mp4"]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for frame in range(frames): proc.stdin.write(draw_scene(i,frame/FPS,dur).tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("ffmpeg failed")
with open("output/list.txt","w") as f:
    for i in range(len(scenes)): f.write(f"file 's{i}.mp4'\n")
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i","output/list.txt","-c","copy","-movflags","+faststart","output/marmaray-pilot-v2.mp4"])
run(["ffprobe","-v","error","-show_format","-show_streams","output/marmaray-pilot-v2.mp4"])
