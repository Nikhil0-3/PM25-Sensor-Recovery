from pathlib import Path
import os, time, yaml
import numpy as np
import pandas as pd
import seeds
ROOT=Path(__file__).resolve().parent.parent
C=yaml.safe_load((ROOT/'code/config.yaml').read_text())
W=ROOT/'code/.work'
D=ROOT/'data'
P=D/'processed'
T=ROOT/'tables'
LOG=ROOT/'logs'
for d in (W,D/'raw',P,T,LOG,ROOT/'figures'):
    d.mkdir(exist_ok=True,parents=True)
F=np.float32
def load(path):
    with np.load(path,allow_pickle=False) as f:
        return dict(f)
def save(path,**kw):
    tmp=path.with_suffix(f'.{os.getpid()}.tmp.npz')
    np.savez(tmp,**kw)
    tmp.replace(path)
def stamp(*args):
    print(time.strftime('%H:%M:%S'),*args,flush=True)
def group(*xs):
    return {k:np.concatenate([x[k] for x in xs]) for k in xs[0]}
def take(x,idx):
    return {k:v[idx] for k,v in x.items()}
def pick(arr,idx):
    return arr[np.arange(len(idx))[:,None],idx]
def jobs(default=5):
    return int(os.environ.get('JOBS',default))
