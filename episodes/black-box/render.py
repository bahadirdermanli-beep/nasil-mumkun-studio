import json
import math
from pathlib import Path
import subprocess
import textwrap
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "media"
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK, WHITE, CYAN, ORANGE = "#091521", "#f2f6f8", "#62dbe7", "#ff8b3d"
with ZipFile(ROOT.parents[1] / "kesif-v7-assets.zip") as archive:
    with archive.open("logo.png") as source:
        LOGO = Image.open(source).convert("RGBA")
LOGO.thumbnail((100, 100))

def ffmpeg(*args, **kwargs):
    return subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                           "-filter_threads", "2", "-filter_complex_threads", "2",
                           *map(str, args)], check=True, **kwargs)

def font(size):
    return ImageFont.truetype(FONT, size)

def overlay(size, title, attribution, index, vertical):
    layer = Image.new("RGBA", size)
    w, h = size
    draw = ImageDraw.Draw(layer)
    x, y = (92, 1205) if vertical else (110, 840)
    if attribution.startswith("NOAA"):
        y = 85
    words = textwrap.wrap(title, 31 if vertical else 46)
    for line in words:
        draw.text((x, y), line, font=font(49 if vertical else 67),
                  fill=WHITE, stroke_width=5, stroke_fill=INK)
        y += 62 if vertical else 76
    if attribution:
        draw.rounded_rectangle((x, y + 9, x + (470 if attribution.startswith("NOAA") else 282), y + 52), 9, fill=INK)
        draw.text((x + 12, y + 13), attribution, font=font(24), fill=CYAN)
    if index == 1 or index == (12 if vertical else 60):
        layer.alpha_composite(LOGO, (x, 170 if vertical else 78))
    return layer

def smooth(progress):
    return progress * progress * (3 - 2 * progress)

def diagram(kind, progress, vertical):
    w, h = (540, 960) if vertical else (960, 540)
    image = Image.new("RGB", (w, h), INK)
    d = ImageDraw.Draw(image)
    for x in range(0, w, 30):
        d.line((x, 0, x, h), fill="#132534")
    for y in range(0, h, 30):
        d.line((0, y, w, y), fill="#132534")
    cx, cy = w // 2, 425 if vertical else 235
    if kind in {"housing", "thermal"}:
        spread = int(25 + 84 * smooth(progress))
        for i, (name, color) in enumerate((("Metal gövde", ORANGE),
                                            ("Isı yalıtımı", "#dbd7bd"),
                                            ("Bellek", CYAN))):
            x, y = cx - 110 + (i - 1) * spread, cy + (i - 1) * 77
            d.polygon([(x,y),(x+165,y-38),(x+236,y-13),(x+70,y+25)], fill=color)
            d.polygon([(x,y),(x+70,y+25),(x+70,y+50),(x,y+25)], fill="#293645", outline=color)
            d.polygon([(x+70,y+25),(x+236,y-13),(x+236,y+12),(x+70,y+50)], fill="#475360", outline=color)
            d.text((x+10, y+27), name, font=font(15), fill=WHITE)
    elif kind in {"ping", "survey"}:
        for i in range(4):
            r = 24 + int(((progress * 3 + i / 4) % 1) * 164)
            d.ellipse((cx-r,cy-r,cx+r,cy+r), outline=CYAN if i % 2 else "#3d8093", width=2)
        d.rounded_rectangle((cx-55,cy-23,cx+55,cy+23), 9, fill=ORANGE)
        d.rectangle((cx+31,cy-13,cx+67,cy+13), fill=WHITE)
        if kind == "survey":
            x = int(w * (.18 + progress * .65))
            d.line((x,cy-130,x,cy+130), fill=WHITE, width=4)
    elif kind in {"split", "bus", "loop", "timeline"}:
        labels = {
            "split": ("FDR", "CVR"),
            "bus": ("Sensörler", "Veri toplama", "Bellek"),
            "loop": ("Eski veri", "Yeni veri", "Bellek"),
            "timeline": ("Uyarı", "Kumanda", "Tepki"),
        }[kind]
        positions = [int(w * ((i+1)/(len(labels)+1))) for i in range(len(labels))]
        d.line((positions[0],cy,positions[-1],cy),fill=CYAN,width=5)
        for x, label in zip(positions, labels):
            d.rounded_rectangle((x-62,cy-27,x+62,cy+27),9,fill="#17334b",outline=CYAN,width=2)
            d.text((x,cy),label,anchor="mm",font=font(16),fill=WHITE)
        x = positions[0] + ((progress * 2) % 1) * (positions[-1]-positions[0])
        d.ellipse((x-6,cy-50,x+6,cy-38),fill=ORANGE)
    else:
        x0, width = int(w * .13), int(w * .74)
        for row, color in enumerate((CYAN, ORANGE)):
            points = []
            for i in range(121):
                t = i / 120
                signal = math.sin(t * (65 if kind == "wave" else 8) + row) * (20 + 15 * math.sin(t*13))
                points.append((x0+t*width,cy-45+row*90+signal))
            d.line(points[:max(2, int(progress * 120))], fill=color, width=4)
            if kind == "sample":
                for x,y in points[:int(progress * 120):10]:
                    d.ellipse((x-5,y-5,x+5,y+5),fill=WHITE)
        if kind == "replay":
            x = x0 + progress * width
            d.polygon([(x-30,cy-85),(x+35,cy-72),(x-30,cy-63),(x-20,cy-74)],fill=WHITE)
    return image

def exact_frames(source, overlay_path, frames, output, vertical, index):
    w, h = (1080,1920) if vertical else (1920,1080)
    encoder = ["-frames:v",frames,"-an","-c:v","libx264","-preset","veryfast",
               "-crf",19,"-pix_fmt","yuv420p","-threads",3,output]
    if source.startswith("@"):
        proc = subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y",
             "-filter_complex_threads","2","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{w//2}x{h//2}","-r","15","-i","-","-i",str(overlay_path),
             "-filter_complex",f"[0:v]scale={w}:{h},fps=30,tpad=stop_mode=clone:stop_duration=0.1[b];[b][1:v]overlay",
             *map(str,encoder)],stdin=subprocess.PIPE)
        assert proc.stdin is not None
        for i in range(math.ceil(frames/2)):
            try:
                proc.stdin.write(diagram(source[1:],i/max(1,math.ceil(frames/2)-1),vertical).tobytes())
            except BrokenPipeError:
                break
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"Diagram failure {source}")
    else:
        path = MEDIA / source
        if path.suffix == ".mp4":
            graph = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                     "fps=30,tpad=stop_mode=clone:stop_duration=0.08")
            inputs = (["-ss", "20", "-i", path] if source == "noaa-d2.mp4"
                      else ["-stream_loop", "-1", "-i", path])
        else:
            progress = f"(on/{max(1,frames-1)})"
            ease = f"({progress}*{progress}*(3-2*{progress}))"
            zoom = f"1.025+0.085*{ease if index % 2 else f'(1-{ease})'}"
            pan = f"0.40+0.20*{ease if index % 3 else f'(1-{ease})'}"
            graph = (f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},"
                     f"zoompan=z='{zoom}':x='(iw-iw/zoom)*({pan})':"
                     f"y='(ih-ih/zoom)/2':d={frames}:s={w}x{h}:fps=30")
            inputs = ["-i", path]
        ffmpeg(*inputs,"-i",overlay_path,"-filter_complex",
               f"[0:v]{graph},setsar=1[base];[base][1:v]overlay",*encoder)

def render(kind):
    vertical = kind == "shorts"
    size = (1080,1920) if vertical else (1920,1080)
    manifest = ROOT / ("short-shots.txt" if vertical else "shots.txt")
    shots = [line.split("|",1) for line in manifest.read_text().splitlines()]
    entries = json.loads((ROOT/"audio"/f"{kind}.json").read_text())
    cuts = 1 if vertical else 3
    captions = (ROOT / "shorts.txt").read_text().strip().split("\n\n") if vertical else None
    assert len(shots) == len(entries) * cuts
    natural = sum(entry["seconds"] for entry in entries)
    high = 56 if vertical else 596
    low = 46 if vertical else 480
    factor = natural / min(high, max(low, natural))
    folder = OUT/kind
    folder.mkdir(exist_ok=True)
    video_files, audio_files, report = [], [], []
    frame_start = 0
    elapsed = 0
    for chapter, entry in enumerate(entries):
        elapsed += entry["seconds"] / factor
        target = round(elapsed * 30)
        audio_files.append(ROOT/"audio"/entry["file"])
        for cut in range(cuts):
            index = chapter * cuts + cut
            end = frame_start + round((target-frame_start)/(cuts-cut))
            source,title = shots[index]
            on_screen = captions[index] if captions else title
            attribution = ("Temsili şema" if source.startswith("@") else
                           "Temsili görsel" if source.startswith(("w","v")) else
                           "Arşiv fotoğrafı" if source in {"ntsb.jpg","flight-recorders.jpg"} else
                           "NOAA Ocean Exploration" if source.startswith("noaa-") else "")
            layer = folder/f"{index+1:02d}.png"
            video = layer.with_suffix(".mp4")
            if not video.exists():
                overlay(size,on_screen,attribution,index+1,vertical).save(layer)
                temporary = video.with_suffix(".partial.mp4")
                exact_frames(source,layer,end-frame_start,temporary,vertical,index+1)
                temporary.replace(video)
            video_files.append(video)
            report.append({"scene": index+1,"start":frame_start/30,"end":end/30,
                           "asset":source,"title":title})
            frame_start = end
    for label,files in (("audio",audio_files),("video",video_files)):
        (folder/f"{label}.txt").write_text("".join(f"file '{path}'\n" for path in files))
    ffmpeg("-f","concat","-safe","0","-i",folder/"video.txt",
           "-f","concat","-safe","0","-i",folder/"audio.txt",
           "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k",
           "-af",f"atempo={factor:.8f},loudnorm=I=-16:TP=-1.5:LRA=8",
           "-ar",48000,"-shortest","-movflags","+faststart",OUT/f"{kind}.mp4")
    (OUT/f"{kind}-scenes.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    import sys
    for name in sys.argv[1:] or ("shorts", "documentary"):
        render(name)
