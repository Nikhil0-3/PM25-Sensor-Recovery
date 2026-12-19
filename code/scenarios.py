from forecast import *
from itertools import product
def scenarios():
    return ['primary','transfer','partial']+[f'g{m}_{h}' for m,h in product(C['stress_sizes'],C['stress_hours'])]
def make(d,co,tag,seed):
    t=d['extra'] if tag=='partial' else np.where(d['block']==5)[0]
    if tag=='transfer':c,g=actions(d,t,seed,6,24,co['sync'])
    elif tag.startswith('g'):
        m,hr=map(int,tag[1:].split('_'))
        c,g=actions(d,t,seed,m,hr)
    else:c,g=actions(d,t,seed)
    return t,c,g
def mask_only(tag):
    path=W/f'masked_{tag}.npz'
    if path.exists():return
    d=load(W/'data.npz')
    f=joblib.load(W/'fore5.joblib')
    co=load(W/'cor5.npz')
    quantiles=[joblib.load(W/f'q{q}.joblib') for q in C['quantiles']]
    li=[]
    for seed in seeds.TEST:
        t,c,g=make(d,co,tag,seed)
        x,v=base(f,d,t,c,g,co['lag'])
        assert np.isnan(pick(x[:,:,0],c)).all()
        z=pick(v['s'][:,:,:32],c)
        l,u=[predict(q,z) for q in quantiles]
        v.update(width=np.maximum(0,u-l),mask_seed=np.full(len(t),seed))
        li.append(v)
    save(path,**group(*li))
    stamp('Masked cases only',tag,sum(len(v['t']) for v in li))
if __name__=='__main__':
    with ProcessPoolExecutor(jobs(2)) as pool:
        list(pool.map(mask_only,scenarios()))
