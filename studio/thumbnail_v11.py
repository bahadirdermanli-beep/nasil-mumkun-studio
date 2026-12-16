"""Generate three thumbnail candidates from the actual documentary."""
import pathlib
import subprocess
import tempfile
import shutil
import os

def generate(video, root, headline):
    root = pathlib.Path(root)
    target = root / "thumbnail.jpg"
    if target.exists():
        return target
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg and ffprobe required for automatic cover")
    font = pathlib.Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if not font.exists():
        raise RuntimeError("Install fonts-dejavu-core")
    duration = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(video)], text=True))
    if duration <= 0:
        raise RuntimeError("Invalid video duration")
    headline = " ".join(headline.split())
    if not headline or len(headline.split()) > 5 or len(headline) > 48:
        raise ValueError("THUMBNAIL_TEXT must contain 1–5 words and at most 48 characters")
    words = headline.split()
    lines = [""]
    for word in words:
        if lines[-1] and len(lines[-1]+" "+word)>17:
            lines.append(word)
        else:
            lines[-1] = (lines[-1]+" "+word).strip()
    if len(lines)>3:
        raise ValueError("Headline too wide")
    candidates = root / "thumbnail-candidates"
    candidates.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        (tmp/"headline.txt").write_text("\n".join(lines),encoding="utf-8")
        (tmp/"brand.txt").write_text("KEŞİF MEKANİĞİ",encoding="utf-8")
        for i, fraction in enumerate((.18,.38,.62),1):
            vf = ("scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
                  "eq=contrast=1.12:saturation=1.1,"
                  "drawbox=x=0:y=0:w=iw*0.60:h=ih:color=black@0.72:t=fill,"
                  f"drawtext=fontfile={font}:textfile=brand.txt:expansion=none:fontsize=28:fontcolor=white:x=48:y=42,"
                  f"drawtext=fontfile={font}:textfile=headline.txt:expansion=none:fontsize=64:fontcolor=yellow:line_spacing=12:x=48:y=(h-th)/2")
            output = (candidates/f"cover-{i}.jpg").resolve()
            subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-ss",str(duration*fraction),"-i",str(pathlib.Path(video).resolve()),"-frames:v","1","-vf",vf,"-q:v","3",str(output)],cwd=tmp,check=True)
            if not 0 < output.stat().st_size < 2*1024*1024:
                raise RuntimeError("Invalid thumbnail size")
    # Explicit selection is supported; default is the middle candidate.
    selected = int(os.environ.get("THUMBNAIL_CANDIDATE","2"))
    if selected not in (1,2,3):
        raise ValueError("Invalid thumbnail candidate")
    shutil.copyfile(candidates/f"cover-{selected}.jpg",target)
    return target
