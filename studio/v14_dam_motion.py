import sys, subprocess, math, json, hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
W,H=1280,720
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans"
def font(n,b=False): return ImageFont.truetype(FONT+("-Bold" if b else "")+".ttf",n)
def arrow(d,x,y,X,Y,color="#55e5ef"):
    d.line((x,y,X,Y),fill=color,width=5)
    a=math.atan2(Y-y,X-x)
    d.polygon([(X,Y),(X-17*math.cos(a-.5),Y-17*math.sin(a-.5)),(X-17*math.cos(a+.5),Y-17*math.sin(a+.5))],fill=color)
def frame(kind,p):
    im=Image.new("RGB",(W,H),"#071b30");d=ImageDraw.Draw(im)
    for x in range(0,W,40):d.line((x,0,x,H),fill="#102b40")
    for y in range(0,H,40):d.line((0,y,W,y),fill="#102b40")
    titles=["HİDROSTATİK BASINÇ","AĞIRLIK BARAJI","KEMER BARAJI","TEMEL VE DRENAJ","DOLUSAVAK"]
    d.text((50,45),titles[kind],font=font(40,True),fill="white")
    d.rounded_rectangle((45,120,1235,610),20,fill="#0c2941",outline="#36b7ca",width=2)
    q=min(1,p*2)
    if kind==2:
        d.arc((270,170,990,740),195,345,fill="#a9bdc9",width=45)
        for x in (400,520,640,760,880):arrow(d,x,220,x,220+95*q)
        arrow(d,390,370,210,420);arrow(d,890,370,1070,420)
        d.text((640,540),"Yük vadi yanlarına aktarılır",font=font(28),anchor="mm",fill="white")
    else:
        d.rectangle((95,210,560,530),fill="#126d9c")
        d.polygon([(560,170),(650,170),(810,530),(560,530)],fill="#a5b7c4")
        d.rectangle((95,530,1160,555),fill="#667b89")
        if kind==0:
            for i in range(5):
                y=245+i*60;arrow(d,550-(i+1)*45*q,y,550,y)
            d.text((870,280),"p = ρgh",font=font(46,True),fill="#55e5ef")
            d.text((870,350),"Derinlik ↑",font=font(27),fill="white")
            d.text((870,390),"Basınç ↑",font=font(27),fill="white")
        elif kind==1:
            arrow(d,360,390,550,390);arrow(d,665,270,665,270+200*q,"#ffd166")
            d.text((840,310),"Kendi ağırlığı",font=font(27),fill="#ffd166")
            d.text((840,360),"Geniş temel",font=font(27),fill="white")
        elif kind==3:
            for i in range(4):
                x=590+i*48;arrow(d,x,555,x,555+35*q)
            d.text((850,310),"Sızıntı kontrolü",font=font(27),fill="white")
            d.text((850,360),"Drenaj",font=font(27),fill="#55e5ef")
        else:
            for i in range(5):
                x=650+i*35;y=180+i*60
                arrow(d,x,y,x+35*q,y+60*q)
            d.text((850,310),"Kontrollü tahliye",font=font(27),fill="white")
    d.text((50,660),"KEŞİF MEKANİĞİ  •  ŞEMATİK GÖSTERİM / ÖLÇEKSİZ",font=font(21,True),fill="#a4dce7")
    return im
def main(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    for k in range(5):
        out=root/f"motion-{k}.mp4"
        proc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","30","-i","-","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(out)],stdin=subprocess.PIPE)
        for f in range(240):proc.stdin.write(frame(k,f/239).tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Motion render failed")
if __name__=="__main__":main(sys.argv[1])
