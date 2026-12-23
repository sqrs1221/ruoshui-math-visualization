"""Decode an EP021 preview and verify the formula entry and its readable hold."""
import argparse
import json
import subprocess

import numpy as np


def audit(path, width, fps, first_frame, cue_frame, fade_frames, hold_frames, roi=None):
    if width not in (540,720,1080,2160) or fps not in (30,60):
        raise ValueError('invalid video specification')
    offset=cue_frame-first_frame
    if offset < 0 or fade_frames < 4 or hold_frames < 2*fps:
        raise ValueError('need a nonnegative cue offset, a fade and at least 2 seconds of hold')
    k=width/540
    x,y,w,h=roi if roi is not None else [round(i*k) for i in (43,200,389,84)]
    if not (0<=x<x+w<=width and 0<=y<y+h<=width*16//9):
        raise ValueError('formula ROI outside the frame')
    # Decode only the specified evidence window, and bound memory to one
    # cropped frame even when checking a native 4K master.
    lead=int(offset>0)
    left=offset-lead
    count=lead+fade_frames+hold_frames
    filters=f'trim=start_frame={left}:end_frame={left+count},format=rgb24,crop={w}:{h}:{x}:{y}:exact=1'
    cmd=['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-an',
         '-filter_threads','1','-vf',filters,'-fps_mode','passthrough',
         '-c:v','rawvideo','-threads','1','-pix_fmt','rgb24','-f','rawvideo','-']
    measurements=[]
    hold_start=lead+fade_frames
    stable_ink=None
    min_hold_iou=1.0
    size=w*h*3
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while pixels:=proc.stdout.read(size):
            if len(pixels)!=size:
                raise ValueError('incomplete decoded formula ROI')
            luma=np.frombuffer(pixels,dtype=np.uint8).reshape(-1,3).max(axis=1)
            if len(measurements)>=hold_start:
                ink=luma>145
                if stable_ink is None:
                    stable_ink=ink
                union=np.count_nonzero(stable_ink | ink)
                agreement=np.count_nonzero(stable_ink & ink)/max(union,1)
                min_hold_iou=min(min_hold_iou,agreement)
            measurements.append(int(np.maximum(luma.astype(np.int16)-70,0).sum()))
        if proc.wait()!=0 or len(measurements)!=count:
            raise ValueError('formula window decode failed or ends before the specified hold')
    energy=np.array(measurements)
    previous=measurements[0] if lead else None
    initial,middle=measurements[lead],measurements[lead+fade_frames//2]
    start=lead+fade_frames
    end=count
    solid=int(np.median(energy[start:end]))
    if solid<=0 or not ((previous is None or previous>0) and initial<.03*solid and .12*solid<middle<.85*solid):
        raise ValueError(f'formula fade not visible on decoded frames: {previous,initial,middle,solid}')
    if energy[start:end].min()<.92*solid or min_hold_iou<.95:
        raise ValueError('formula fades or changes shape during decoded hold')
    return {'status':'PASS_DECODED_FORMULA_FADE_AND_HOLD','source_first_frame':first_frame,
            'cue_frame':cue_frame,'pre_cut_frame_available':bool(lead),'fade_frames':fade_frames,'hold_frames':hold_frames,
            'hold_seconds':hold_frames/fps,'hold_shape_min_iou':min_hold_iou,'roi_xywh':[x,y,w,h],
            'relative_decoded_ink_energy':dict(initial=initial/solid,middle=middle/solid,
                                               hold_min=float(energy[start:end].min()/solid))}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video')
    for field in ('width','fps','first-frame','cue-frame','fade-frames','hold-frames'):
        p.add_argument('--'+field,type=int,required=True)
    a=vars(p.parse_args())
    print(json.dumps(audit(a.pop('video'),**a),indent=2))
