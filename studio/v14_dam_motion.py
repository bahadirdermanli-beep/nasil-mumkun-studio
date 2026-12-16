"""Topic-specific, continuously animated engineering diagrams, not camera jitter."""
import sys, subprocess, math, zipfile, io
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont

W,H=1280,720
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
BG="#071b30"; PANEL="#0c2941"; WATER="#126d9c"; CYAN="#55e5ef"; GOLD="#ffd166"; ROCK="#657788"
TITLES=["HİDROSTATİK BASINÇ","AĞIRLIK BARAJI","KEMER BARAJI","TEMEL VE DRENAJ","DOLUSAVAK"]
SUBS=["Derinlikle artan su basıncı","Ağırlık ve temel tepkisi","Yükün vadi yanlarına aktarılması","Sızıntı ve kaldırma basıncının kontrolü","Suyun kontrollü taşınması"]
@lru_cache(None)
def font(n,b=False):return ImageFont.truetype(FONT+("-Bold" if b else "")+".ttf",n)
def arrow(d,x,y,X,Y,color=CYAN,width=7):
    d.line((x,y,X,Y),fill=color,width=width)
    a=math.atan2(Y-y,X-x)
    d.polygon([(X,Y),(X-20*math.cos(a-.48),Y-20*math.sin(a-.48)),(X-20*math.cos(a+.48),Y-20*math.sin(a+.48))],fill=color)
def text(d,xy,s,n=25,color="#e2f2f8",bold=False,anchor=None):
    d.text(xy,s,font=font(n,bold),fill=color,anchor=anchor)
def route(d,points,p,color=CYAN,r=12,count=5):
    """Visible markers travel along an explanatory path at constant speed."""
    lengths=[math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    total=sum(lengths)
    for j in range(count):
        distance=((p+j/count)%1)*total
        for (a,b),length in zip(zip(points,points[1:]),lengths):
            if distance<=length:
                f=distance/length; x=a[0]+(b[0]-a[0])*f;y=a[1]+(b[1]-a[1])*f
                d.ellipse((x-r,y-r,x+r,y+r),fill=color)
                break
            distance-=length
def dam(d):
    d.rectangle((90,215,555,520),fill=WATER)
    d.polygon([(555,177),(645,177),(805,520),(555,520)],fill="#a9bdc9")
    d.rectangle((90,520,1170,559),fill=ROCK)
    d.line((90,215,555,215),fill="#7bdcf1",width=3)
    text(d,(108,178),"Su seviyesi",22)
def frame(k,p,branded_logo=None):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    for x in range(0,W,40):d.line((x,0,x,H),fill="#102b40")
    for y in range(0,H,40):d.line((0,y,W,y),fill="#102b40")
    text(d,(50,32),TITLES[k],40,"white",True)
    text(d,(50,85),SUBS[k],23,"#a4dce7")
    d.rounded_rectangle((45,125,1235,623),20,fill=PANEL,outline="#36b7ca",width=2)
    # p traverses the entire diagram continuously; no long hold or fake zoom.
    if k==0:
        dam(d)
        for j in range(5):
            y=250+j*57;length=54+j*46
            arrow(d,545-length,y,545,y,"#c4eff8",8)
        y=233+267*p
        d.rectangle((92,y-13,550,y+13),fill="#56b8d1")
        arrow(d,545-(50+210*p),y,545,y,GOLD,12)
        d.line((830,216,830,515),fill="#91bbce",width=3)
        d.line((830,515,1155,515),fill="#91bbce",width=3)
        d.polygon([(830,216),(830,515),(1145,515)],fill="#175574")
        d.line((830,216,1145,515),fill=CYAN,width=5)
        gy=216+299*p;gx=830+315*p
        d.line((830,gy,gx,gy),fill=GOLD,width=5)
        d.ellipse((gx-12,gy-12,gx+12,gy+12),fill=GOLD)
        text(d,(865,160),"p = ρgh",40,CYAN,True)
        text(d,(865,555),"Derinlik arttıkça basınç artar",22)
    elif k==1:
        dam(d)
        arrow(d,310,360,545,360,CYAN,11)
        arrow(d,660,230,660,482,GOLD,12)
        arrow(d,680,585,680,534,"#a0e8b7",10)
        route(d,[(315,360),(520,360)],p,CYAN,13,4)
        route(d,[(660,235),(660,469)],p,GOLD,15,4)
        route(d,[(680,590),(680,537)],p,"#a0e8b7",10,2)
        text(d,(845,260),"Su basıncı",28,CYAN,True)
        text(d,(845,330),"Kendi ağırlığı",28,GOLD,True)
        text(d,(845,400),"Temel tepkisi",28,"#a0e8b7",True)
        text(d,(845,475),"Geniş taban → denge",23)
    elif k==2:
        # Plan view: arch bulges toward the reservoir, anchored in rock at each end.
        curve=[(x,220+185*((x-640)/380)**2) for x in range(260,1021,5)]
        d.polygon([(260,165),(1020,165),*reversed(curve)],fill=WATER)
        d.polygon([(70,165),(260,165),(300,600),(70,600)],fill=ROCK)
        d.polygon([(1020,165),(1210,165),(1210,600),(980,600)],fill=ROCK)
        d.line(curve,fill="#b7c8d3",width=35,joint="curve")
        for x in (415,525,640,755,865):
            y=220+185*((x-640)/380)**2
            arrow(d,x,175,x,y-22,CYAN,8)
        left=[q for q in reversed(curve) if q[0]<=640];right=[q for q in curve if q[0]>=640]
        route(d,left,p,GOLD,14,6);route(d,right,p,GOLD,14,6)
        arrow(d,320,383,240,434,GOLD,9);arrow(d,960,383,1040,434,GOLD,9)
        text(d,(640,470),"Kemer etkisi",33,GOLD,True,"mm")
        text(d,(640,535),"Kuvvetler kaya mesnetlerine aktarılır",26,"white",False,"mm")
        text(d,(160,550),"Kaya",22,"white",True,"mm")
        text(d,(1120,550),"Kaya",22,"white",True,"mm")
    elif k==3:
        dam(d)
        d.rectangle((90,559,1170,605),fill="#3b5667")
        path=[(300,542),(450,576),(590,585),(690,560),(690,457),(850,457),(910,510)]
        d.line(path,fill="#51a3c8",width=14,joint="curve")
        route(d,path,p,CYAN,12,9)
        for x in (590,635,680):
            d.line((x,350,x,548),fill="#263c52",width=9)
            route(d,[(x,535),(x,360)],p,GOLD,8,3)
        text(d,(835,245),"Drenaj galerisi",26,GOLD,True)
        text(d,(835,300),"Sızıntı yolu",26,CYAN,True)
        text(d,(835,358),"Kaldırma basıncı azalır",23)
    else:
        d.polygon([(90,209),(530,209),(530,275),(655,275),(830,500),(1160,500),(1160,550),(90,550)],fill="#a9bdc9")
        d.rectangle((90,200,510,260),fill=WATER)
        spill=[(130,228),(480,228),(540,238),(620,263),(730,385),(830,475),(1120,475)]
        d.line(spill,fill="#1c89bd",width=42,joint="curve")
        route(d,spill,p,CYAN,15,11)
        arrow(d,920,438,1120,438,GOLD,9)
        text(d,(688,166),"Dolusavak eşiği",25,"white",True)
        text(d,(915,390),"Tahliye",26,GOLD,True)
        text(d,(600,579),"Suyun güvenli yönde aktarılması",25,"white",False,"mm")
    text(d,(50,657),"KEŞİF MEKANİĞİ  •  ŞEMATİK GÖSTERİM / ÖLÇEKSİZ",21,"#a4dce7",True)
    if branded_logo:
        im.paste(branded_logo,(W-branded_logo.width-24,24),branded_logo)
    return im
def original_logo():
    with zipfile.ZipFile("kesif-v7-assets.zip") as z:
        logos=[n for n in z.namelist() if Path(n).name=="logo.png"]
        if len(logos)!=1:raise RuntimeError("Original logo missing or ambiguous")
        logo=Image.open(io.BytesIO(z.read(logos[0]))).convert("RGBA")
    logo.thumbnail((107,105),Image.Resampling.LANCZOS)
    return logo
def render_clip(kind,out,seconds=8.,branded=False):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    count=round(seconds*30)
    if count<1:raise ValueError("Invalid duration")
    logo=original_logo() if branded else None
    proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r","30","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",str(out)],stdin=subprocess.PIPE)
    try:
        for f in range(count):proc.stdin.write(frame(kind,f/max(1,count-1),logo).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():raise RuntimeError("Motion render failed")
def main(root):
    for k in range(5):render_clip(k,Path(root)/f"motion-{k}.mp4")
if __name__=="__main__":main(sys.argv[1])
