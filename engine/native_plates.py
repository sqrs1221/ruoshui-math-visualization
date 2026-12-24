"""Streaming consumer of job-bound full native transparent PNG checkpoints."""
import hashlib
import io
import json
from pathlib import Path
import time
from PIL import Image
from engine.frame_checkpoint import digest


class NativePlates:
    """Read atomic job-bound receipts; never mistake a visible PNG for a checkpoint."""
    def __init__(self, folder, wait, *, validate_job, shot, bounds, glb):
        if wait<0: raise ValueError('negative checkpoint wait')
        self.folder=Path(folder); self.wait=wait; self.shot=shot; self.bounds=bounds; self.glb=glb
        self._await_path(self.folder/'job.json')
        self.job=json.loads((self.folder/'job.json').read_bytes())
        validate_job(self.job)
        self.w,self.h,self.fps,self.n=[self.job[k] for k in ('width','height','fps','stop')]
        self.identity=digest(self.folder/'job.json')
        self.rows=[]; self.loaded={}

    def _await_path(self,path):
        deadline=time.monotonic()+self.wait*60
        while not path.exists() and time.monotonic()<deadline: time.sleep(.25)
        if not path.exists(): raise ValueError(f'not committed: {path.name}')

    def refresh(self):
        self._await_path(self.folder/'checkpoint.json')
        cp=json.loads((self.folder/'checkpoint.json').read_bytes())
        rows=cp['records']
        if len(rows)>self.n: raise ValueError('checkpoint beyond final frame')
        if cp['job_sha256']!=self.identity or rows[:len(self.rows)]!=self.rows:
            raise ValueError('checkpoint identities changed')
        for f,r in enumerate(rows[len(self.rows):],len(self.rows)):
            if (r['frame'],r['shot'],r['model_time'],r['sample'],r['path'])!=(
                    f,self.shot(f),f/self.fps,f,f'geometry_{f:04}.png'):
                raise ValueError('wrong frame state or path')
        self.rows=rows

    def load(self,f):
        if not 0<=f<self.n: raise ValueError('frame outside source job')
        deadline=time.monotonic()+60*self.wait
        while len(self.rows)<=f:
            self.refresh()
            if len(self.rows)>f: break
            if time.monotonic()>=deadline: raise ValueError(f'frame {f} not committed')
            time.sleep(2)
        row=self.rows[f]; raw=(self.folder/row['path']).read_bytes()
        h=hashlib.sha256(raw).hexdigest()
        if h!=row['sha256']: raise ValueError(f'plate {f} hash mismatch')
        with Image.open(io.BytesIO(raw)) as im:
            if im.format!='PNG' or im.size!=(self.w,self.h) or im.mode!='RGBA' or raw[24:26]!=b'\x08\x06':
                raise ValueError('not native RGBA8 geometry')
            im.load(); im=im.copy()
        box=im.getchannel('A').getbbox()
        left,top,right,bottom=self.bounds
        if not box or not (left<=box[0]<box[2]<=right and top<=box[1]<box[3]<=bottom):
            raise ValueError(f'geometry outside safe region: frame={f}, box={box}')
        self.loaded[f]=h
        return im,box

    def seal(self):
        path=self.folder/'report.json'; self._await_path(path)
        r=json.loads(path.read_bytes()); self.refresh()
        if (r['job_sha256']!=self.identity or digest(self.folder/'job.json')!=self.identity or
            not r['native'] or r['sculta_sha256']!=self.glb or r['frames']!=self.rows or
            self.loaded!={i:row['sha256'] for i,row in enumerate(self.rows)} or len(self.loaded)!=self.n):
            raise ValueError('incomplete or changed geometry release')
        return digest(path)
