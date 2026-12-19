from decisions import ACTIONS,digest
from scenarios import *
POL=['proposed','matched','aggregate','fixed','oldest','uncertainty','random','dime','scout','none','all','oracle']
ABL=['uncentered','no_corr','no_forecast','no_age','dime_abs']
MEAS=['mae','mse','regret','worse_pct','hidden','reporting']
def measured(err,gaps):
    # Axis 1 is the action: no query, each candidate, all current readings.
    ok=np.isfinite(err)
    ae=np.abs(err)
    mae=np.nanmean(ae,axis=2)
    mse=np.nanmean(err**2,axis=2)
    def subgroup(hidden):
        group=ok & hidden[:,None,:]
        n=group.sum(2)
        return np.where(group,ae,0.).sum(2)/np.where(n,n,np.nan)
    return np.stack([mae,mse,mae-np.min(mae[:,1:-1],axis=1,keepdims=True),
                 100*(mae>mae[:,0:1]),subgroup(gaps>0),subgroup(gaps==0)],axis=2)
def collect_act(ret,dec):
    n=len(ret)
    out={}
    for key,ii in dec.items():
        if key in ('c','gaps','t','seed'):continue
        assert ii.max()<ret.shape[1]-2
        out[key]=ret[np.arange(n),ii+1]
    out['none']=ret[:,0]
    out['all']=ret[:,-1]
    chunk=ret[:,1:-1]
    out['random']=np.nanmean(chunk,axis=1) if np.isfinite(chunk).all() else chunk.mean(1)
    out['oracle']=chunk[np.arange(n),chunk[:,:,0].argmin(1)]
    return out
def evaluate(tag):
    path=W/f'eval_{tag}.npz'
    if path.exists():return
    file=ACTIONS/f'{tag}.npz'
    assert f'{digest(file)}  {tag}.npz' in (ACTIONS/'SHA256SUMS').read_text().splitlines()
    dec=load(file)
    v=load(W/f'masked_{tag}.npz')
    for k in ['t','c','gaps']:np.testing.assert_equal(dec[k],v[k])
    d=load(W/'data.npz')
    model=joblib.load(W/'fore5.joblib')
    parts=[]
    for i in range(0,len(v['t']),4096):
        u=take(v,slice(i,i+4096))
        x=history(d,u['t'],u['gaps'])
        parts.append(replay(model,d,u,x,True))
    pred=np.concatenate(parts)
    assert np.isfinite(pred).all()
    y=d['y'][v['t']+1]
    err=pred.astype(float)-y[:,None,:]
    ret=measured(err,v['gaps'])
    if tag in ('primary','partial','transfer'):
        np.savez_compressed(P/f'replay_{tag}.npz',forecast=pred,target=y,station=d['site'])
    out=collect_act(ret,dec)
    n=len(seeds.TEST)
    times=v['t'].reshape(n,-1)
    assert (times==times[0]).all()
    for k,val in out.items():
        a=val.reshape(n,-1,len(MEAS))
        den=np.isfinite(a).sum(0)
        out[k]=np.nansum(a,0)/np.where(den,den,np.nan)
    assert np.allclose(out['oracle'][:,2],0) and (out['proposed'][:,2]>=-1.e-9).all()
    save(path,t=times[0],**out)
    stamp('Replayed',tag,len(times[0]),'origins')
if __name__=='__main__':
    assert len((ACTIONS/'SHA256SUMS').read_text().splitlines())==len(scenarios())
    with ProcessPoolExecutor(jobs(7)) as pool:list(pool.map(evaluate,scenarios()))
