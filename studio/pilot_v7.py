import math, os, subprocess, wave, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from ema_lightning import EMA
W,H,FPS=1920,1080,30
out=Path("output-"+os.environ.get("EPISODE_MODE","long"));out.mkdir(exist_ok=True)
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
from marmaray_episode import CHAPTERS, LONG_TITLE, SHORT_TITLE, SOURCES, SPONSOR
mode=os.environ.get("EPISODE_MODE","long")
if mode=="long":
    scenes=[(name,script) for name,kind,script in CHAPTERS]
    kinds=[kind for name,kind,script in CHAPTERS]
else:
    kinds=list(range(len(scenes)))
logo=Image.open(assets/"logo.png").convert("RGBA");logo.thumbnail((112,112),Image.Resampling.LANCZOS)
# Independent schematic overlays, not annotations of actual tunnel geometry.
from functools import lru_cache
font=lru_cache(maxsize=32)(font)
def smooth(v):
    v=max(0,min(1,v))
    return v*v*(3-2*v)
def technical_overlay(im,i,p):
    if i not in (0,2,3,4,5): return im
    alpha=smooth(p/.13)*smooth((1-p)/.12)
    if alpha<=0: return im
    # Render a compact, independent diagram over the moving image.
    layer=Image.new("RGBA",(1000,460),(0,0,0,0))
    d=ImageDraw.Draw(layer)
    cyan=(80,224,235,255); white=(239,249,255,255); muted=(155,190,205,255)
    d.rounded_rectangle((4,4,996,456),radius=30,fill=(5,24,42,225),outline=(60,170,190,220),width=2)
    titles={0:"SU ALTI MÜHENDİSLİĞİ",2:"BATIRMA TÜP YÖNTEMİ",3:"SIZDIRMAZ BAĞLANTI",4:"DERİNLİK VE BASINÇ",5:"ÜÇ TEMEL İLKE"}
    d.text((40,32),titles[i],font=font(34,True),fill=white)
    d.text((960,432),"ŞEMATİK GÖSTERİM • ÖLÇEKSİZ",font=font(18),fill=muted,anchor="rs")
    def arrow(x,y,yy):
        d.line((x,y,x,yy),fill=cyan,width=5)
        d.polygon([(x-10,yy-14),(x+10,yy-14),(x,yy)],fill=cyan)
    q=smooth((p-.12)/.68)
    if i==2:
        d.rectangle((42,132,958,332),fill=(12,65,92,210))
        d.line((42,132,958,132),fill=cyan,width=3)
        d.line((42,332,958,332),fill=muted,width=4)
        y=155+q*110
        d.rounded_rectangle((350,y,650,y+60),radius=10,fill=(125,156,170,255),outline=white,width=3)
        for x in (300,700): arrow(x,150,210+q*95)
        d.text((500,378),"Hazırlanan tüp elemanı deniz tabanına indirilir.",font=font(26),fill=white,anchor="mm")
    elif i==3:
        gap=90*(1-q)+14
        d.rounded_rectangle((80,150,500-gap/2,300),radius=12,fill=(100,136,155),outline=white,width=3)
        d.rounded_rectangle((500+gap/2,150,920,300),radius=12,fill=(100,136,155),outline=white,width=3)
        d.rounded_rectangle((490,144,510,306),radius=7,fill=cyan)
        for x in (450,550):
            d.line((x,125,500,144),fill=muted,width=2)
        d.text((500,105),"Conta bölgesi",font=font(25,True),fill=cyan,anchor="mm")
        d.text((500,365),"Bağlantı ve conta birlikte su geçişini sınırlar.",font=font(26),fill=white,anchor="mm")
    elif i==4:
        for j in range(4):
            y=130+j*62
            d.line((55,y,945,y),fill=(38,88,110),width=2)
            length=(18+j*9)*smooth((p-.08-j*.12)/.30)
            for x in range(180,900,150):
                if length>2: arrow(x,y-length,y)
        d.text((500,378),"Derinlik arttıkça su basıncı artar.",font=font(28,True),fill=white,anchor="mm")
    else:
        for j,label in enumerate(("Yapısal dayanım","Sızdırmazlık","Kontrollü inşaat")):
            x=40+j*310
            f=smooth((p-.08-j*.12)/.30)
            d.rounded_rectangle((x,145,x+290,300),radius=16,outline=muted,width=2)
            d.rectangle((x+18,267,x+18+254*f,275),fill=cyan)
            d.text((x+145,218),label,font=font(24,True),fill=white,anchor="mm")
    layer.putalpha(layer.getchannel("A").point([int(v*alpha) for v in range(256)]))
    im.paste(layer,(48,510),layer)
    return im

import hashlib, urllib.parse, urllib.request
footage = {
  0: ("Bosforo Istambul.webm", "ErikaGuetti / Wikimedia Commons • CC0"),
  5: ("Marmaray tüneli.webm", "Kayra / Wikimedia Commons • CC BY 4.0")
}
def download_clip(name):
    name=name.replace(" ","_")
    h=hashlib.md5(name.encode("utf-8")).hexdigest()
    url="https://upload.wikimedia.org/wikipedia/commons/"+h[0]+"/"+h[:2]+"/"+urllib.parse.quote(name)
    dest=assets/name
    req=urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 (educational video production; Wikimedia attribution preserved)"})
    with urllib.request.urlopen(req,timeout=90) as response, dest.open("wb") as f:
        import shutil
        shutil.copyfileobj(response,f)
    return dest
def prepare_clip(i,count):
    name,credit=footage[i]
    source=download_clip(name)
    length=min(5.0,max(1.0,count/FPS*.55))
    clip=out/f"clip{i}.mp4"
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(source),"-t",str(length),"-an","-vf","scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30","-c:v","libx264","-preset","veryfast",str(clip)])
    reader=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-i",str(clip),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    return reader,credit,int(length*FPS)

for i,(name,script) in enumerate(scenes):
    kind=kinds[i]
    wav=out/f"s{i}.wav";tts.say(script,speed=.95,seed=0,path=str(wav))
    with wave.open(str(wav)) as f: dur=f.getnframes()/f.getframerate()
    count=math.ceil(dur*FPS)
    original=ImageOps.fit(Image.open(assets/name).convert("RGB"),(W,H),Image.Resampling.LANCZOS)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",str(out/f"s{i}.mp4")]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    clip_key=({0:0,14:5}.get(i) if mode=="long" else (i if i in footage else None))
    clip_info=prepare_clip(clip_key,count) if clip_key is not None else None
    clip_start=int(count*.22)
    for frame in range(count):
        t=frame/FPS
        p=frame/max(1,count-1)
        # Continuous subpixel camera transform; no integer crop or flickering particles.
        ease=p*p*(3-2*p)
        z=1+(.045 if kind in (0,2,3,4,5) else 0)*ease
        inv=1/z
        im=original.transform((W,H),Image.Transform.AFFINE,
            (inv,0,(W-W*inv)/2,0,inv,(H-H*inv)/2),
            resample=Image.Resampling.BICUBIC)
        real=False
        if clip_info and clip_start<=frame<clip_start+clip_info[2]:
            data=clip_info[0].stdout.read(W*H*3)
            if len(data)==W*H*3:
                shot=Image.frombytes('RGB',(W,H),data)
                blend=smooth((frame-clip_start)/12)*smooth((clip_start+clip_info[2]-frame)/12)
                im=Image.blend(im,shot,blend)
                real=True
        if not real: im=technical_overlay(im,i,p)
        im.paste(logo,(W-136,126),logo)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((35,1008,880,1060),radius=12,fill=(5,22,40))
        d.text((55,1034),clip_info[1] if real else "TEMSİLİ YAPAY ZEKÂ GÖRSELİ • YAYIN ÖNCESİ TEKNİK KONTROL",font=font(21,True),anchor="lm",fill=(200,238,242))
        if kind==6:
            d.rounded_rectangle((1310,960,1880,1048),radius=16,fill=(7,36,55),outline=(62,210,225),width=3)
            d.text((1595,1004),"HYPE • BİLDİRİMLERİ AÇ",font=font(30,True),anchor="mm",fill="white")
        fade=min(1,t/.25,max(0,(dur-t)/.25))
        if fade<1: im=Image.blend(Image.new("RGB",(W,H),(5,19,35)),im,fade)
        proc.stdin.write(im.tobytes())
    if clip_info:
        clip_info[0].stdout.close()
        clip_info[0].terminate()
        clip_info[0].wait()
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("render failed")
(out/"list.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in range(len(scenes))))
target=str(out/"marmaray.mp4")
run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(out/"list.txt"),"-c","copy","-movflags","+faststart",target])
run(["ffprobe","-v","error","-show_format","-show_streams",target])

if mode=="short":
    # Fit the complete landscape frame within a vertical canvas; avoid cropping technical labels.
    run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",target,"-vf","scale=1080:608,pad=1080:1920:0:656:color=0x05192d,setsar=1","-c:v","libx264","-preset","fast","-crf","20","-c:a","copy","-movflags","+faststart",str(out/"marmaray-shorts.mp4")])
title=LONG_TITLE if mode=="long" else SHORT_TITLE
credits="Gerçek çekimler (kısaltıldı, yeniden kadrajlandı ve sesleri kaldırıldı):\nErikaGuetti, Bosforo Istambul, Wikimedia Commons, CC0: https://commons.wikimedia.org/wiki/File:Bosforo_Istambul.webm — https://creativecommons.org/publicdomain/zero/1.0/\nKayra, Marmaray tüneli, Wikimedia Commons, CC BY 4.0: https://commons.wikimedia.org/wiki/File:Marmaray_t%C3%BCneli.webm — https://creativecommons.org/licenses/by/4.0/\nTeknik çizimler ve bazı görseller temsilidir."
(out/"description.txt").write_text(title+"\n\nMarmaray'ın su altındaki geçişinde batırma tüp yöntemi, su basıncı ve sızdırmazlık ilkelerini keşfedin.\nKeşif Mekaniği kanalına abone olun.\n\nKaynaklar:\n"+"\n".join(SOURCES)+"\n\n"+credits+"\n\n#Marmaray #Mühendislik #KeşifMekaniği\n\n"+SPONSOR,encoding="utf-8")
