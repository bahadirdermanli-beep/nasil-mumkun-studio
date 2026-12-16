"""Render an educational hydrostatic pressure diagram, not a structural simulation."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

def hydrostatic(output, depth=60, seconds=8):
    if not 1<=depth<=300 or not 2<=seconds<=30:
        raise ValueError("Invalid depth or duration")
    output=Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    fps=30
    with tempfile.TemporaryDirectory() as tmp:
        fig,ax=plt.subplots(figsize=(12.8,7.2),dpi=100)
        fig.patch.set_facecolor("#101d2b")
        for frame in range(seconds*fps):
            ax.clear()
            ax.set_facecolor("#101d2b")
            ax.set_xlim(-.4,1.7)
            ax.set_ylim(-.12,1.15)
            ax.axis("off")
            ax.add_patch(Rectangle((-.4,0),.95,1,facecolor="#1879b6",alpha=.8))
            ax.add_patch(Polygon([[.55,0],[1.05,0],[.65,1],[.55,1]],closed=True,facecolor="#aab5bf"))
            progress=min(1,frame/(fps*2))
            for fraction in (.2,.4,.6,.8,1):
                y=1-fraction
                pressure=1000*9.81*depth*fraction/1000
                length=.43*fraction*progress
                if length>0:
                    ax.annotate("",xy=(.54,y),xytext=(.54-length,y),arrowprops={"arrowstyle":"-|>","color":"#ffd166","lw":3})
                ax.text(-.32,y+.025,f"{pressure:.0f} kPa",color="white",fontsize=13)
            ax.text(-.32,1.08,"DERİNLİK ARTTIKÇA BASINÇ ARTAR",color="white",fontsize=20,weight="bold")
            ax.text(.84,.72,"p = ρ g h",color="#ffd166",fontsize=22)
            ax.text(.84,.58,f"Su derinliği: {depth:g} m",color="white",fontsize=14)
            ax.text(.84,.46,"Gösterge basıncı",color="white",fontsize=13)
            ax.text(.84,.34,"Şematik anlatım",color="white",fontsize=13)
            fig.savefig(Path(tmp)/f"{frame:05d}.png",facecolor=fig.get_facecolor())
        plt.close(fig)
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-framerate",str(fps),"-i",str(Path(tmp)/"%05d.png"),"-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(output)],check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output")
    p.add_argument("--depth",type=float,default=60)
    p.add_argument("--seconds",type=int,default=8)
    a=p.parse_args()
    hydrostatic(a.output,a.depth,a.seconds)
