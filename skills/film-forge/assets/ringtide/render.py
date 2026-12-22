"""Render individual plates in the current directory. Requires macOS with Metal."""
import argparse,subprocess,sys,os
from pathlib import Path
from peek import shader
root=Path(__file__).resolve().parent
os.chdir(root)
plates={'sea':(0,120,0),'orbit':(300,180,1),'peaks':(480,180,2),'dawn':(660,180,3),'coda':(840,120,4)}
def build():
    subprocess.run(['clang++','-fobjc-arc','-O3','-std=c++17','-framework','Metal','-framework','Foundation','engine.mm','-o','engine'],check=True)
    shader()
def run(label,w=1080,q=2):
    i,num,scene=plates[label]
    if w%18:raise ValueError('width must be a multiple of 18')
    h=w*16//9
    with subprocess.Popen(['./engine','full.metal',str(w),str(h),str(i),str(num),'30',str(scene),str(q)],stdout=subprocess.PIPE) as run:
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',f'{w}x{h}','-framerate','30','-i','-','-an','-c:v','libx264','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-crf','11','-threads','4','-preset','veryfast','-movflags','+faststart',label+'.mp4']
        subprocess.run(cmd,stdin=run.stdout,check=True)
        if run.wait()!=0:raise RuntimeError(label)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('shots',nargs='*');p.add_argument('--width',type=int,default=1080);p.add_argument('--quality',type=int,default=2)
    a=p.parse_args()
    build()
    for key in a.shots or plates:run(key,a.width,a.quality)
