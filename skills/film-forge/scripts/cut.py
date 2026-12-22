#!/usr/bin/env python3
"""Assemble frame-accurate cuts from CFR SDR video plates and optional stereo music."""
import argparse, json, subprocess, sys
from pathlib import Path
from fractions import Fraction


def check(path):
    cmd = ['ffprobe','-v','error','-threads','4','-show_streams','-show_format','-count_frames','-of','json',str(path)]
    return json.loads(subprocess.check_output(cmd))


def positive(num):
    if type(num) is not int or num < 1:
        raise ValueError(f'Expected a positive integer, got {num!r}')
    return num


def assemble(plan, destination, check_only=False, crf=15):
    data = json.loads(plan.read_text(encoding='utf-8'))
    fps = positive(data['fps'])
    base = plan.parent
    graph, clips, labels = [], [], []
    size = None
    total = 0
    inputs = []
    if not data['shots']:
        raise ValueError('Empty edit')
    for i, item in enumerate(data['shots']):
        src = (base / item['file']).resolve(strict=True)
        inputs.append(src)
        clips += ['-i',str(src)]
        stream = next(s for s in check(src)['streams'] if s['codec_type']=='video')
        dim = (stream['width'],stream['height'])
        if size is None:
            size = dim
        if dim != size or any(u%2 for u in dim):
            raise ValueError(f'{src}: use the same even dimensions for all shots, expected {size}')
        if any(Fraction(stream[k])!=fps for k in ('avg_frame_rate','r_frame_rate')):
            raise ValueError(f'{src}: expected constant {fps} fps; conform before assembly')
        if stream.get('sample_aspect_ratio','1:1') not in ('1:1','N/A') or stream.get('color_range')=='pc' or any(s.get('rotation',0) for s in stream.get('side_data_list',[])):
            raise ValueError(f'{src}: conform to upright limited-range square-pixel video')
        if stream.get('color_transfer') in ('smpte2084','arib-std-b67') or stream.get('color_space','unknown') not in ('unknown','bt709'):
            raise ValueError(f'{src}: convert to SDR BT.709 before assembly')
        start, n = item.get('in',0),positive(item['frames'])
        if type(start) is not int or start<0 or int(stream['nb_read_frames'])<start+n:
            raise ValueError(f'{src}: invalid trim [{start}, {start+n})')
        graph.append(f'[{i}:v:0]trim=start_frame={start}:end_frame={start+n},settb=1/{fps},setpts=N,setsar=1,format=yuv420p[v{i}]')
        labels.append(f'[v{i}]')
        print(f'{total:6} ... {total+n-1:6}   {total/fps:8.3f} s   {item.get("name",src.name)}')
        total += n
    graph.append(''.join(labels)+f'concat=n={len(labels)}:v=1:a=0,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[out]')
    length = total/fps
    audio = []
    if data.get('music'):
        path = (base/data['music']).resolve(strict=True)
        inputs.append(path)
        info = check(path)
        stream = next(s for s in info['streams'] if s['codec_type']=='audio')
        if abs(float(stream.get('duration') or info['format']['duration'])-length)>1/fps+.0001:
            raise ValueError(f'Align music to {length:.6f}s before assembly (one frame tolerance)')
        clips+=['-i',str(path)]
        audio=['-map',f'{len(labels)}:a:0','-af',f'apad,atrim=duration={length:.9f},asetpts=N/SR/TB','-c:a','aac','-ar','48000','-b:a','256k']
    print(f'{size[0]}x{size[1]}, {fps} fps, {total} frames, {length:g} s')
    if check_only:
        return
    if not destination or destination.suffix.lower()!='.mp4':
        raise ValueError('Choose a new .mp4 file')
    if destination.resolve() in inputs or destination.exists():
        raise FileExistsError(destination)
    cmd = ['ffmpeg','-v','error','-n',*clips,'-filter_complex',';'.join(graph),'-map','[out]',*audio,
           '-c:v','libx264','-preset','fast','-crf',str(crf),'-pix_fmt','yuv420p','-fps_mode','cfr','-r',str(fps),
           '-movflags','+faststart',str(destination)]
    subprocess.run(cmd,check=True)
    streams = check(destination)['streams']
    if int(next(s for s in streams if s['codec_type']=='video')['nb_read_frames'])!=total:
        raise ValueError('Wrong output frame count')
    if bool(audio)!=any(s['codec_type']=='audio' for s in streams):
        raise ValueError('Unexpected audio track state')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path)
    p.add_argument('output',type=Path,nargs='?')
    p.add_argument('--check',action='store_true')
    p.add_argument('--crf',type=int,default=15,choices=range(0,52))
    args=p.parse_args()
    try:
        assemble(args.plan,args.output,args.check,args.crf)
    except (OSError,ValueError,KeyError,StopIteration,subprocess.CalledProcessError) as e:
        sys.exit(f'Cannot assemble: {e or "missing input stream"}')
