from refit import fitted
from scenarios import *
from models import encode,scoreall
import hashlib
ACTIONS=P/'actions'
ACTIONS.mkdir(exist_ok=True)
def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def scores(v,models,adj,prior,full):
    assert set(v)<=set(('t','c','s','corr','gaps','width','mask_seed'))
    ages=pick(v['s'][:,:,AGE],v['c'])
    raw={'fixed':prior[v['c']][None], 'oldest':ages[None], 'uncertainty':v['width'][None]}
    for kind,(s,params) in models.items():
        if not full and kind in ('uncentered','no_age','no_corr','no_forecast','dime_abs'):continue
        raw[kind]=scoreall(params,encode(v,s),v,adj,kind)
    return raw
def assert_blind(models,adj,prior):
    d=load(W/'data.npz')
    co=load(W/'cor5.npz')
    f=joblib.load(W/'fore5.joblib')
    qs=[joblib.load(W/f'q{q}.joblib') for q in C['quantiles']]
    for tag in ['primary','transfer','partial']:
        t,c,g=make(d,co,tag,seeds.TEST[0])
        for j in (0,len(t)//2,len(t)-1):
            sl=slice(j,j+1)
            a=take(dict(t=t,c=c,g=g),sl)
            alt=dict(d,y=d['y'].copy())
            alt['y'][t[j],c[j]]=99998
            alt['y'][t[j]+1:]=99999
            def step(data):
                x,v=base(f,data,a['t'],a['c'],a['g'],co['lag'])
                z=pick(v['s'][:,:,:32],v['c'])
                lo,hi=[predict(q,z) for q in qs]
                v['width']=np.maximum(0,hi-lo)
                return scores(v,models,adj,prior,True)
            before,after=step(d),step(alt)
            for key in before:np.testing.assert_array_equal(before[key],after[key])
    print('PASS all fitted pre-query scores invariant to changes in hidden current and future values across 9 audit cases',flush=True)
def decide(tag):
    file=ACTIONS/f'{tag}.npz'
    if file.exists():return
    v=load(W/f'masked_{tag}.npz')
    models=fitted()
    prior=load(W/'prior.npz')['priority']
    adj=load(W/'cor5.npz')['adj']
    outputs=[]
    for i in range(0,len(v['t']),2048):
        view=take(v,slice(i,i+2048))
        raw=scores(view,models,adj,prior,tag=='primary')
        out={key:val.mean(0).argmax(1).astype('uint8') for key,val in raw.items()}
        if tag=='primary':
            for key,val in raw.items():
                if len(val)==3:
                    for seed,row in zip(seeds.MODEL,val):
                        out[f'{key}_{seed}']=row.argmax(1).astype('uint8')
        outputs.append(out)
    save(file,t=v['t'],seed=v['mask_seed'],c=v['c'].astype('uint8'),gaps=v['gaps'].astype('uint8'),**group(*outputs))
    stamp('Actions recorded',tag)
def freeze():
    assert_blind(fitted(),load(W/'cor5.npz')['adj'],load(W/'prior.npz')['priority'])
    with ProcessPoolExecutor(jobs()) as pool:list(pool.map(decide,scenarios()))
    lines=[f'{digest(ACTIONS/(tag+".npz"))}  {tag}.npz' for tag in scenarios()]
    (ACTIONS/'SHA256SUMS').write_text('\n'.join(lines)+'\n')
    stamp('All decisions frozen. Alternative actions may now be scored.')
if __name__=='__main__':freeze()
