"""Build and render six alpine plates. Names and durations come from edit.json."""
import json,sys,subprocess as sp
from pathlib import Path
from lake_preview import assemble
def compile_engine():
    assemble()
    sp.run('clang++ -std=c++17 -O3 -fobjc-arc -framework Foundation -framework Metal engine.mm -o engine'.split(), check=True)
def plates(choices):
    compile_engine()
    start=0
    spec=json.loads(Path('edit.json').read_text())
    alt=json.loads(Path('landscape.json').read_text())['shots'][1]
    alt['mode']=2
    inserts={'file':'inserts.mp4','frames':150,'mode':3}
    for shot in spec['shots']+[alt,inserts]:
        if shot['file']=='inserts.mp4' and 'in' in shot:
            start+=shot['frames']
            continue
        f,n=shot['file'],shot['frames']
        if shot.get('mode')==2: start=150
        if shot.get('mode')==3: start=0
        if '/' not in f and (not choices or Path(f).stem in choices):
            print('Rendering',f,flush=True)
            with sp.Popen(['./engine','film.metal','1080','1350',str(start),str(n),'60',str(shot.get('mode',0)),'3'],stdout=sp.PIPE) as source:
                sp.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','1080x1350','-framerate','60','-i','-','-an','-c:v','libx264','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-crf','12','-threads','4','-preset','veryfast','-movflags','+faststart',f],stdin=source.stdout,check=True)
                if source.wait(): raise RuntimeError('Metal failed')
        start+=n
if __name__=='__main__': plates(sys.argv[1:])
