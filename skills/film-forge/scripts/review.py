#!/usr/bin/env python3
"""Decode the delivery, sample a contact sheet and report suspect frames. Requires Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat, ImageChops
import json,subprocess,argparse,math
from fractions import Fraction


def audit(path,folder,count,expect,audio,silent=False):
    path = path.resolve(strict=True)
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams','-show_format',str(path)]))
    stream=next(s for s in meta['streams'] if s['codec_type']=='video')
    aud=next((s for s in meta['streams'] if s['codec_type']=='audio'),None)
    fps=float(Fraction(stream['avg_frame_rate']))
    length=float(stream.get('duration') or meta['format']['duration'])
    w,h=stream['width'],stream['height']
    total=int(stream.get('nb_frames') or round(fps*length))
    if total<1 or count<1 or count>80:
        raise ValueError('Use 1–80 thumbnails for a nonempty video')
    folder.mkdir(parents=True,exist_ok=True)
    tw=240
    th=max(2,round(tw*h/w))
    selected=sorted(set(round(i*(total-1)/(count-1)) for i in range(count))) if count>1 else [0]
    cols=min(5,len(selected))
    sheet=Image.new('RGB',(tw*cols,(th+21)*math.ceil(len(selected)/cols)),(10,12,15))
    draw=ImageDraw.Draw(sheet)
    frames=0
    prev=None
    near_black=[];same=[];jumps=[];white=[]
    with subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0','-vf',f'scale={tw}:{th}:flags=area','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) as pipe:
        while True:
            buf=pipe.stdout.read(tw*th*3)
            if not buf:break
            im=Image.frombytes('RGB',(tw,th),buf)
            if frames in selected:
                j=selected.index(frames)
                x,y=tw*(j%cols),(th+21)*(j//cols)
                sheet.paste(im,(x,y))
                draw.text((x+8,y+th+3),f'{frames}    {frames/fps:.3f} s',fill='white')
            gray=im.convert('L')
            lum=ImageStat.Stat(gray).mean[0]
            if lum<5:near_black.append(frames)
            if lum>249:white.append(frames)
            if prev is not None:
                delta=ImageStat.Stat(ImageChops.difference(prev,gray)).mean[0]
                if delta<.12:same.append(frames)
                if delta>22:jumps.append(frames)
            prev=gray
            frames+=1
        if pipe.wait():raise ValueError('Decode failed')
    sheet.save(folder/'contact.jpg',quality=94)
    report={k:stream.get(k) for k in ('width','height','codec_name','avg_frame_rate','pix_fmt','color_space','color_transfer','color_primaries','color_range')}
    report.update(seconds=length,decoded_frames=frames,audio=bool(aud),near_black=near_black,near_white=white,low_change=same,large_change=jumps)
    errors=[]
    if frames!=total or (expect and frames!=expect):errors.append('frame count mismatch')
    if audio and not aud:errors.append('missing audio')
    if silent and aud:errors.append("unexpected audio track")
    if aud:
        al=float(aud.get('duration') or meta['format']['duration'])
        report['audio_seconds']=al
        if abs(al-length)>1/fps+.025:errors.append('audio length mismatch')
        ff=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-map','0:a:0','-af','loudnorm=print_format=json','-f','null','-'],check=True,capture_output=True,text=True)
        payload=json.loads(ff.stderr[ff.stderr.rindex('{'):ff.stderr.rindex('}')+1])
        report.update(lufs=payload['input_i'],true_peak_db=payload['input_tp'],sample_rate=aud['sample_rate'],channels=aud['channels'])
        if audio and not math.isfinite(float(payload['input_tp'])):errors.append('silent audio')
    report['errors']=errors
    data=json.dumps(report,ensure_ascii=False,indent=2)
    print(data)
    (folder/'report.json').write_text(data+'\n',encoding='utf-8')
    if errors:raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('output_folder',type=Path)
    p.add_argument('--count',default=15,type=int)
    p.add_argument('--expect',type=int)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--audio',action='store_true')
    mode.add_argument('--silent',action='store_true',help='require no audio stream')
    a=p.parse_args()
    audit(a.movie,a.output_folder,a.count,a.expect,a.audio,a.silent)
