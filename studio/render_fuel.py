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
for i,(name,script) in enumerate(CHAPTERS):
    wav=out/f"s{i}.wav"
    tts.say(script,speed=.95,seed=0,path=str(wav))
    with wave.open(str(wav)) as f: dur=f.getnframes()/f.getframerate()
    count=math.ceil(dur*FPS)
    original=ImageOps.fit(Image.open(assets/name).convert("RGB"),(W,H),Image.Resampling.LANCZOS)
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",str(wav),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-ac","1","-shortest",str(out/f"s{i}.mp4")],stdin=subprocess.PIPE)
    for j in range(count):
        p=j/max(1,count-1)
        inv=1/(1+.045*p*p*(3-2*p))
        im=original.transform((W,H),Image.Transform.AFFINE,(inv,0,(W-W*inv)/2,0,inv,(H-H*inv)/2),resample=Image.Resampling.BICUBIC)
        im.paste(logo,(W-136,126),logo)
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((35,1008,680,1060),radius=12,fill=(5,22,40))
        d.text((55,1034),"TEMSİLİ YAPAY ZEKÂ GÖRSELİ",font=font,anchor="lm",fill=(200,238,242))
        d.rectangle((35,1070,35+int((W-70)*p),1076),fill=(80,224,235))
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait(): raise RuntimeError("Render failed")
(out/"list.txt").write_text("".join(f"file 's{i}.mp4'\n" for i in range(len(CHAPTERS))))
target=out/"fuel-jettison.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(out/"list.txt"),"-c","copy","-movflags","+faststart",str(target)],check=True)
subprocess.run(["ffprobe","-v","error","-show_format","-show_streams",str(target)],check=True)
(out/"description.txt").write_text(LONG_TITLE+"\n\nGörseller yapay zekâ ile hazırlanmış temsili sahnelerdir.\n\nKaynaklar:\n"+"\n".join(SOURCES)+"\n\n"+SPONSOR,encoding="utf-8")
