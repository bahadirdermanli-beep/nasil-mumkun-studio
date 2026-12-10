import sys
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

root = Path(__file__).resolve().parent
media = root / "media"
media.mkdir(exist_ok=True)
out = root / "output"
out.mkdir(exist_ok=True)
wide_sheet, tall_sheet, wide_cover, tall_cover = map(Path, sys.argv[1:])
for path, cols, rows, prefix in ((wide_sheet,4,3,"w"),(tall_sheet,3,2,"v")):
    im = Image.open(path).convert("RGB")
    for y in range(rows):
        for x in range(cols):
            box = (round(im.width*x/cols)+2,round(im.height*y/rows)+2,
                   round(im.width*(x+1)/cols)-2,round(im.height*(y+1)/rows)-2)
            im.crop(box).save(media/f"{prefix}{y*cols+x+1:02d}.jpg",quality=93)
with ZipFile(root.parents[1]/"kesif-v7-assets.zip") as archive:
    with archive.open("logo.png") as file:
        logo = Image.open(file).convert("RGBA")
logo.thumbnail((112,112))
for path,size,words,xy,output in (
    (wide_cover,(1280,720),("KARA KUTU","NASIL ÇALIŞIR?"),(57,225),"belgesel-kapak.jpg"),
    (tall_cover,(1080,1920),("KARA KUTU","NEDEN TURUNCU?"),(90,310),"shorts-kapak.jpg"),
):
    cover = ImageOps.fit(Image.open(path),size).convert("RGBA")
    cover.alpha_composite(logo,(xy[0],xy[1]-136))
    draw = ImageDraw.Draw(cover)
    x,y = xy
    for i,line in enumerate(words):
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",83 if i==0 else 64)
        draw.text((x,y+i*96),line,font=font,fill="#ff8b3d" if i==0 else "#ffffff",
                  stroke_width=2,stroke_fill="#091521")
    cover.convert("RGB").save(out/output,quality=94)
