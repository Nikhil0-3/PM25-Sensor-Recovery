"""Small NumPy networks. Each batch groups all actions and destinations by origin."""
from common import *
from features import AGE
PAIR=('proposed','aggregate','uncentered','no_corr','no_forecast','no_age','matched')
def scaler(v,kind):
    x=v['s'].reshape(-1,33).astype(float)
    med=np.nanmedian(x,0)
    miss=np.where(np.isnan(x).any(0))[0]
    xx=np.c_[np.where(np.isnan(x),med,x),np.isnan(x[:,miss])]
    mu=xx.mean(0)
    sd=xx.std(0)
    cor=v['corr'].astype(float)
    return dict(med=med.astype(F),miss=miss,mu=mu.astype(F),
                inv=np.where(sd>1e-8,1/np.maximum(sd,1e-8),0).astype(F),
                cm=F(cor.mean()),cs=F(max(1e-6,cor.std())),kind=kind,m=v['c'].shape[1])
def encode(v,s):
    xx=v['s']
    miss=np.isnan(xx)
    z=np.concatenate((np.where(miss,s['med'],xx),miss[:,:,s['miss']]),2)
    z=(z-s['mu'])*s['inv']
    kind=s['kind']
    if kind=='no_forecast':z[:,:,32]=0
    if kind=='no_age':z[:,:,AGE]=0
    n,j,f=z.shape
    c=v['c']
    m=c.shape[1]
    if kind=='scout':return z
    a=pick(z,c)
    if kind in PAIR:
        x=np.empty((n,m,j,2*f+3),dtype=F)
        x[:,:,:,:f]=a[:,:,None,:]
        x[:,:,:,f:2*f]=z[:,None,:,:]
        x[:,:,:,-3]=(c[:,:,None]==np.arange(j))
        x[:,:,:,-2]=(m-s['m'])/12
        x[:,:,:,-1]=0 if kind=='no_corr' else (v['corr']-s['cm'])/s['cs']
        return x
    if kind in ('dime','dime_abs'):
        return np.concatenate([a,np.broadcast_to(z.reshape(n,1,-1),(n,m,j*f))],2)
    raise ValueError(kind)
def softmax(x):
    e=np.exp(x-x.max(1,keepdims=True))
    return e/e.sum(1,keepdims=True)
def target(v,kind):
    g=v['g']
    if kind in PAIR:
        return g if kind=='uncentered' else g-g.mean(1,keepdims=True)
    if kind=='dime_abs':return g.mean(2)
    if kind=='dime':
        return v['sq']/max(float(v['sq'].std()),1e-6)
    q=g.mean(2)
    return (q-q.mean(1,keepdims=True))/np.maximum(q.std(1,keepdims=True),1e-6)
def init(rng,f,h,graph):
    def weights(a,b):
        return (rng.standard_normal((a,b))*np.sqrt(2/a)).astype(F)
    def bias(a):
        return np.zeros(a,dtype=F)
    if graph:
        return [weights(f,h),bias(h),weights(h,h)/2,weights(h,h)/2,
                weights(h,h)/2,weights(h,h)/2,weights(h,h//2),bias(h//2),weights(h//2,1),bias(1)]
    return [weights(f,h),bias(h),weights(h,h//2),bias(h//2),weights(h//2,1),bias(1)]
def relu(a):
    return np.maximum(a,0,out=a)
def dense(p,x):
    l=relu(x@p[0]+p[1])
    r=relu(l@p[2]+p[3])
    return (r@p[4]+p[5]).ravel(),(x,l,r)
def denseback(p,cache,dr):
    x,l,r=cache
    dy=dr.reshape(-1,1)
    gr=r.T@dy
    d=dy@p[4].T
    d*=r>0
    gl=l.T@d
    e=d@p[2].T
    e*=l>0
    return [x.T@e,e.sum(0),gl,d.sum(0),gr,dy.sum(0)]
def conv(a,x):
    return (a@x.reshape(-1,12,x.shape[-1])).reshape(x.shape)
def graphnet(p,x,c,adj):
    z=x.reshape(-1,x.shape[-1])
    h=relu(z@p[0]+p[1])
    states=[]
    for k in (2,4):
        a=conv(adj,h)
        b=relu(h@p[k]+a@p[k+1])
        states.append((h,a,b))
        h=h+b
    idx=(np.arange(len(c))[:,None]*12+c).ravel()
    sub=h[idx]
    last=relu(sub@p[6]+p[7])
    y=(last@p[8]+p[9]).reshape(c.shape)
    return y,(z,states,idx,sub,last)
def graphback(p,cache,dy,adj):
    x,states,idx,sub,last=cache
    dy=dy.reshape(-1,1)
    g=[None]*10
    g[8],g[9]=last.T@dy,dy.sum(0)
    ds=(dy@p[8].T)*(last>0)
    g[6],g[7]=sub.T@ds,ds.sum(0)
    dh=np.zeros_like(states[0][0])
    dh[idx]=ds@p[6].T
    for k,(h,a,b) in zip((4,2),states[::-1]):
        db=dh*(b>0)
        g[k],g[k+1]=h.T@db,a.T@db
        dh+=db@p[k].T+conv(adj.T,db@p[k+1].T)
    dh*=states[0][0]>0
    g[0],g[1]=x.T@dh,dh.sum(0)
    return g
def derivative(y,t,lam,graph):
    if graph:
        return (2*(y-t)/t.shape[1]+softmax(y)-softmax(t))/len(t)
    e=y.reshape(t.shape)-t
    if e.ndim==3:
        return (2/e.size)*(e.mean(2,keepdims=True)+lam*e)
    return (2/e.size)*e
def train(x,t,c,adj,kind,h,lr,weight,seed):
    graph=kind=='scout'
    lam=weight if kind in PAIR and kind not in ('matched','aggregate') else 0.
    decay=weight if kind in ('aggregate','scout','dime','dime_abs') else 0.0001
    rng=np.random.default_rng(seed)
    p=init(rng,x.shape[-1],h,graph)
    a=[np.zeros_like(q) for q in p]
    b=[np.zeros_like(q) for q in p]
    step=0
    for _ in range(C['epochs']):
        ids=rng.permutation(len(t))
        for i in range(0,len(t),C['batch']):
            ix=ids[i:i+C['batch']]
            if graph:
                y,cache=graphnet(p,x[ix],c[ix],adj)
                g=graphback(p,cache,derivative(y,t[ix],lam,True),adj)
            else:
                y,cache=dense(p,x[ix].reshape(-1,x.shape[-1]))
                g=denseback(p,cache,derivative(y,t[ix],lam,False))
            step+=1
            rate=lr*np.sqrt(1-.999**step)/(1-.9**step)
            eps=1.e-8*np.sqrt(1-.999**step)
            for k,grad in enumerate(g):
                if p[k].ndim>1 and decay:grad+=decay*p[k]
                a[k]*=.9
                a[k]+=.1*grad
                b[k]*=.999
                b[k]+=.001*grad**2
                p[k]-=F(rate)*a[k]/(np.sqrt(b[k])+F(eps))
    assert all(np.isfinite(x).all() for x in p)
    return p
def score(p,x,c,age,adj,kind):
    if kind=='scout':
        return graphnet(p,x,c,adj)[0]+F(.05)*np.log1p(age)
    y,_=dense(p,x.reshape(-1,x.shape[-1]))
    return y.reshape(len(c),c.shape[1],-1).mean(2)
def scoreall(params,x,v,adj,kind):
    age=pick(v['s'][:,:,AGE],v['c'])
    def single(p):
        def portion(sl):
            return score(p,x[sl],v['c'][sl],age[sl],adj,kind)
        return np.concatenate([portion(slice(i,i+256)) for i in range(0,len(x),256)])
    y=np.stack([single(p) for p in params],0)
    assert np.isfinite(y).all()
    return y
