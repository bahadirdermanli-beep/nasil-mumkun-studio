import math, os, subprocess, wave, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from ema_lightning import EMA
W,H,FPS=1920,1080,30
out=Path("output-v7");out.mkdir(exist_ok=True)
assets=out/"assets";assets.mkdir(exist_ok=True)
names=["opening.jpg","immersion.jpg","seals.jpg","pressure.jpg","final.jpg","outro.jpg","logo.png","banner.jpg"]
with zipfile.ZipFile("kesif-v7-assets.zip") as z:
    for name in names:
        (assets/name).write_bytes(z.read(name))
def font(size,bold=False):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
def run(args): subprocess.run(args,check=True)
tts=EMA()
# Image plates are concept art, not verified engineering drawings.
# Omit unverified pressure illustration and road-tunnel cross sections in preview.
scenes=[
("opening.jpg","Marmaray tüneline neden su girmiyor? İstanbul Boğazı'nın altında yapılan bu yolculuğun arkasında etkileyici mühendislik yöntemleri var."),
("banner.jpg","Yeni keşifleri kaçırmamak için kanalımıza abone olmayı unutmayın."),
("immersion.jpg","Tünelin deniz altındaki bölümünde batırma tüp yöntemi kullanıldı. Önceden hazırlanan beton elemanlar deniz tabanındaki yerlerine kontrollü olarak indirildi."),
("seals.jpg","Tünel elemanları arasındaki bağlantılarda özel sızdırmazlık contaları kullanılır. Beton yapı ve bağlantılar birlikte suya karşı koruma sağlar."),
("opening.jpg","Derinlik arttıkça suyun uyguladığı basınç da artar. Tünel duvarları ve bağlantıları bu yükleri taşıyabilecek şekilde tasarlanır."),
("final.jpg","Marmaray gibi bir projenin başarısı hesaplamalara, sızdırmazlık önlemlerine ve dikkatli inşaat tekniklerine dayanır."),
("outro.jpg","Videomuzu beğendiyseniz beğeni bırakmayı, kanalımıza abone olmayı ve bildirimleri açmayı unutmayın. Hype özelliği kullanılabiliyorsa Hype vererek destek olabilirsiniz. Bir sonraki keşfimizi yorumlarda önerin ve videoyu arkadaşlarınızla paylaşın.")
]
logo=Image.open(assets/"logo.png").convert("RGBA");logo.thumbnail((112,112),Image.Resampling.LANCZOS)
for i,(name,script) in enumerate(scenes):
    wav=out/f"s{i}.wav";tts.say(script,speed=.95,seed=0,path=str(wav))
    with wave.open(str(wav)) as f: dur=f.getnframes()/f.getframerate()
    count=math.ceil(dur*FPS)
    original=ImageOps.fit(Image.open(assets/name).convert("RGB"),(W,H),Image.Resampling.LANCZOS)
    if i==4:
        # Avoid generated pressure numbers entirely.
        d=ImageDraw.Draw(original)
        d.rectangle((0,0,W,H),fill=(5,25,45))
        for j in range(5):
            y=220+j*145
            d.line((120,y,1740,y),fill=(20,76,100),width=2)
            for x in range(400,1600,220):
                d.line((x,y-65,x,y-10),fill=(48,208,228),width=4+j*2)
                d.polygon([(x-12,y-19),(x+12,y-19),(x,y)],fill=(48,208,228))
        d.text((960,90),"DERİNLİK VE SU BASINCI",font=font(62,True),anchor="mm",fill="white")
        d.text((960,915),"Derinlik arttıkça hidrostatik basınç artar.",font=font(42),anchor="mm",fill=(132,230,240))
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",str(out/f"s{i}.mp4")]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for frame in range(count):
        t=frame/FPS;p=t/dur
        # Small camera movement preserves text at the edges.
        z=1+.016*(.5-.5*math.cos(math.pi*p))
        cw,ch=int(W/z),int(H/z);x=(W-cw)//2;y=(H-ch)//2
        im=original.crop((x,y,x+cw,y+ch)).resize((W,H),Image.Resampling.BICUBIC)
        d=ImageDraw.Draw(im)
        for k in range(20):
            x=int((k*173+12*math.sin(t*.6+k))%W);y=int((k*251-t*(6+k%4))%H)
            if 220<y<850: d.ellipse((x,y,x+2,y+2),fill=(62,186,208))
        im.paste(logo,(W-136,126),logo)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((35,1008,880,1060),radius=12,fill=(5,22,40))
        d.text((55,1034),"TEMSİLİ YAPAY ZEKÂ GÖRSELİ • YAYIN ÖNCESİ TEKNİK KONTROL",font=font(21,True),anchor="lm",fill=(200,238,242))
        if i==6:
            d.rounded_rectangle((1310,960,1880,1048),radius=16,fill=(7,36,55),outline=(62,210,225),width=3)
            d.text((1595,1004),"HYPE • BİLDİRİMLERİ AÇ",font=font(30,True),anchor="mm",fill="white")
        fade=min(1,t/.25,max(0,(dur-t)/.25))
        if fade<1: im=Image.blend(Image.new("RGB",(W,H),(5,19,35)),im,fade)
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("render failed")
(out/"list.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in range(len(scenes))))
target=str(out/"marmaray-pilot-v7.mp4")
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(out/"list.txt"),"-c","copy","-movflags","+faststart",target])
run(["ffprobe","-v","error","-show_format","-show_streams",target])
