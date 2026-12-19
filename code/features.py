from common import *
# Local input columns 0:12 site, 12:16 clock, 16 current, 17:22 lags,
# 22 most recent, 23 age, 24:28 summaries, 28 available, 29:32 peer summaries.
AGE=23
def actions(d,t,seed,size=3,duration=0,corr=None):
    rng=np.random.default_rng(seed)
    obs=np.isfinite(d['y'][t])
    assert (obs.sum(1)>=size).all()
    if corr is None:
        raw=np.argsort(rng.random(obs.shape)+2*(~obs),axis=1)[:,:size]
    else:
        assert size==6 and obs.all()
        raw=np.argsort(-(corr+2*np.eye(12)),kind='stable')[rng.integers(12,size=len(t)),:size]
    gap=np.zeros(obs.shape,dtype=np.int16)
    gap[np.arange(len(t))[:,None],raw]=duration if duration else np.array(C['ages'])
    return np.sort(raw,axis=1),gap
def history(d,t,gap):
    lags=np.arange(25)
    x=d['y'][t[:,None]-lags].transpose(0,2,1)
    return np.where(lags<gap[:,:,None],np.nan,x)
def reveal(x,d,t,a):
    v=x.copy()
    if a.ndim==1:a=a[:,None]
    v[np.arange(len(t))[:,None],a,0]=pick(d['y'][t],a)
    return v
def local(x,cal):
    n=len(x)
    out=np.empty((n,12,32),dtype=F)
    out[:,:,:12]=np.eye(12,dtype=F)
    out[:,:,12:16]=cal[:,None,:]
    out[:,:,16:22]=x[:,:,[0,1,3,6,12,24]]
    valid=np.isfinite(x)
    age=valid.argmax(2)
    out[:,:,22]=np.take_along_axis(x,age[:,:,None],2)[:,:,0]
    out[:,:,AGE]=np.where(valid.any(2),age,25)
    for k,h in [(24,6),(26,24)]:
        cnt=valid[:,:,:h].sum(2)
        out[:,:,k]=np.nansum(x[:,:,:h],axis=2,dtype=float)/np.where(cnt,cnt,np.nan)
        out[:,:,k+1]=cnt
    a=np.nan_to_num(x[:,:,0].astype(float))
    ok=valid[:,:,0]
    cnt=ok.sum(1,keepdims=True)-ok
    den=np.where(cnt,cnt,np.nan)
    mean=(a.sum(1,keepdims=True)-a)/den
    sq=((a*a).sum(1,keepdims=True)-a*a)/den
    out[:,:,28]=ok
    out[:,:,29]=mean
    out[:,:,30]=np.sqrt(np.maximum(0,sq-mean**2))
    out[:,:,31]=cnt
    return out
def correlations(d,j):
    v=d['y'][:d['cuts'][j]]
    sync=pd.DataFrame(v).corr().fillna(0).to_numpy(dtype=F)
    lag=pd.DataFrame(np.c_[v[:-1],v[1:]]).corr().fillna(0).to_numpy(dtype=F)[:12,12:]
    near=np.argsort(-(sync-2*np.eye(12)),kind='stable')[:,:3]
    A=np.eye(12,dtype=F)
    A[np.arange(12)[:,None],near]=1
    A=np.maximum(A,A.T)
    s=A.sum(1)**-.5
    return sync,lag,A*s[None,:]*s[:,None]
