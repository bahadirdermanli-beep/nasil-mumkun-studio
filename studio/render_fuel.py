import math, os, subprocess, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from ema_lightning import EMA
from fuel_jettison_episode import CHAPTERS, LONG_TITLE, SOURCES, SPONSOR
W,H,FPS=1920,1080,30
assets=Path("fuel-assets")
out=Path("output-fuel"); out.mkdir(exist_ok=True)
required={name for name,_ in CHAPTERS}|{"logo.png"}
missing=[name for name in required if not (assets/name).is_file()]
if missing: raise SystemExit("Missing aviation assets: "+", ".join(sorted(missing)))
font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",24)
logo=Image.open(assets/"logo.png").convert("RGBA"); logo.thumbnail((112,112))
tts=EMA()
import hashlib, urllib.request, urllib.parse
def media(name):
    h=hashlib.md5(name.encode()).hexdigest()
    url=f"https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/"+urllib.parse.quote(name)
    dest=assets/name
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"KesifMekanigiStudio/1.0 (educational video; attribution preserved)"}),timeout=90) as f:
        dest.write_bytes(f.read())
    return dest
photo=media("FuelDumpA340-600.JPG")
clip=media("Flight_landing.webm")
subprocess.run(["ffmpeg","-v","error","-y","-ss","2","-i",str(clip),"-t","8","-an","-vf","scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30","-pix_fmt","yuv420p",str(out/"landing-clip.mp4")],check=True)
credits="Fotoğraf: Bobmil42, FuelDumpA340-600.JPG, CC BY 3.0, https://commons.wikimedia.org/wiki/File:FuelDumpA340-600.JPG — https://creativecommons.org/licenses/by/3.0/ (yeniden boyutlandırıldı, kadrajlandı).\\nVideo: Flight landing.webm, Wikimedia Commons, CC0, https://commons.wikimedia.org/wiki/File:Flight_landing.webm — https://creativecommons.org/publicdomain/zero/1.0/ (kısaltıldı, ses kaldırıldı, yeniden boyutlandırıldı)."

for i,(name,script) in enumerate(CHAPTERS):
    wav=out/f"s{i}.wav"
    tts.say(script,speed=.95,seed=0,path=str(wav))
    with wave.open(str(wav)) as f: dur=f.getnframes()/f.getframerate()
    count=math.ceil(dur*FPS)
    original=ImageOps.fit(Image.open(assets/name).convert("RGB"),(W,H),Image.Resampling.LANCZOS)
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",str(out/f"s{i}.mp4")],stdin=subprocess.PIPE)
    reader=None
    if i==9:
        reader=subprocess.Popen(["ffmpeg","-v","error","-i",str(out/"landing-clip.mp4"),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    if i==0:
        original=ImageOps.fit(Image.open(photo).convert("RGB"),(W,H),Image.Resampling.LANCZOS)
    for j in range(count):
        p=j/max(1,count-1)
        inv=1/(1+.045*p*p*(3-2*p))
        im=original.transform((W,H),Image.Transform.AFFINE,(inv,0,(W-W*inv)/2,0,inv,(H-H*inv)/2),resample=Image.Resampling.BICUBIC)
        real=False
        if reader and j<240:
            data=reader.stdout.read(W*H*3)
            if len(data)==W*H*3:
                im=Image.frombytes("RGB",(W,H),data)
                real=True
        im.paste(logo,(W-136,126),logo)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((35,1008,680,1060),radius=12,fill=(5,22,40))
        d.text((55,1034),("Bobmil42 • CC BY 3.0" if i==0 else "Wikimedia Commons • CC0" if real else "TEMSİLİ YAPAY ZEKÂ GÖRSELİ"),font=font,anchor="lm",fill=(200,238,242))
        d.rectangle((35,1070,35+int((W-70)*p),1076),fill=(80,224,235))
        if i in (1,2,5,6,8):
            d.rounded_rectangle((50,470,850,950),radius=24,fill=(5,22,40),outline=(80,224,235),width=3)
            labels={1:("KALKIŞ AĞIRLIĞI","Yakıt tüketildikçe ağırlık azalır"),2:("İNİŞ AĞIRLIĞI","Tasarım sınırları uçak tipine bağlıdır"),5:("YAKIT SİSTEMİ","Depolama ve kontrollü boşaltma"),6:("SERTİFİKASYON","Güvenlik ve kontrol edilebilirlik"),8:("ATMOSFERDE DAĞILIM","Buharlaşma koşullara bağlıdır")}
            title,subtitle=labels[i]
            d.text((90,515),title,font=font,fill="white")
            d.text((90,565),subtitle,font=font,fill="white")
            d.text((90,910),"ŞEMATİK • ÖLÇEKSİZ",font=font,fill=(160,190,210))
            if i in (1,2):
                for k,label in enumerate(("Uçak + yük","Yakıt")):
                    y=640+k*105
                    d.text((90,y),label,font=font,fill="white")
                    d.rounded_rectangle((90,y+35,780,y+65),radius=12,outline="white")
                    d.rounded_rectangle((90,y+35,90+max(1,int(690*(.65 if k==0 else .85-.55*p))),y+65),radius=12,fill=(80,224,235))
            else:
                for k in range(12):
                    x=120+k*54
                    y=730+int(75*math.sin(k*.7+p*3))
                    d.ellipse((x,y,x+12,y+12),fill=(80,224,235))
        proc.stdin.write(im.tobytes())
    if reader:
        reader.stdout.close()
        reader.terminate()
        reader.wait()
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("Render failed")
(out/"list.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in range(len(CHAPTERS))))
target=out/"fuel-jettison.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(out/"list.txt"),"-c","copy","-movflags","+faststart",str(target)],check=True)
subprocess.run(["ffprobe","-v","error","-show_format","-show_streams",str(target)],check=True)
(out/"description.txt").write_text(LONG_TITLE+"\n\nGörseller yapay zekâ ile hazırlanmış temsili sahnelerdir.\n\nKaynaklar:\n"+"\n".join(SOURCES)+"\n\n"+credits+"\n\n"+SPONSOR,encoding="utf-8")

subprocess.run(["ffmpeg","-v","error","-y","-i",str(target),"-t","55","-vf","scale=1080:608,pad=1080:1920:0:656:color=0x05192d,setsar=1","-c:v","libx264","-preset","fast","-c:a","aac",str(out/"fuel-shorts-preview.mp4")],check=True)
thumb=ImageOps.fit(Image.open(assets/"opening.jpg").convert("RGB"),(1280,720))
d=ImageDraw.Draw(thumb)
d.rectangle((0,480,1280,720),fill=(5,22,40))
big=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",60)
d.text((50,505),"NEDEN YAKIT BOŞALTIR?",font=big,fill="white")
thumb.save(out/"thumbnail.jpg",quality=90)
