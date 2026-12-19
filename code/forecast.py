from common import *
from features import *
from sklearn.ensemble import HistGradientBoostingRegressor
from concurrent.futures import ProcessPoolExecutor
import joblib,gc
def predict(f,x):
    return f.predict(x.reshape(-1,x.shape[-1])).reshape(x.shape[:-1]).astype(F)
def train_input(d,t):
    cand,g=actions(d,t,seeds.TRAIN)
    cc=d['cal'][t]
    x=history(d,t,g)
    a=cand[np.arange(len(t)),np.random.default_rng(seeds.TRAIN+1).integers(3,size=len(t))]
    x1=local(history(d,t,np.zeros_like(g)),cc)
    x2=local(x,cc)
    x3=local(reveal(x,d,t,a),cc)
    return np.concatenate([x1,x2,x3]).reshape(-1,32),np.tile(d['y'][t+1].ravel(),3)
def base(f,d,t,cand,g,lag):
    x=history(d,t,g)
    loc=local(x,d['cal'][t])
    b=predict(f,loc)
    return x,dict(t=t,c=cand,s=np.concatenate((loc,b[:,:,None]),2),
                  corr=lag[cand],gaps=g)
def replay(f,d,v,x,all_readings=False):
    t,c=v['t'],v['c']
    cc=d['cal'][t]
    b=v['s'][:,:,-1]
    p=[b]
    for a in c.T:
        p.append(predict(f,local(reveal(x,d,t,a),cc)))
    if all_readings:p.append(predict(f,local(reveal(x,d,t,c),cc)))
    return np.stack(p,1)
def fit_fold(j):
    d=load(W/'data.npz')
    t=np.where((d['block']>=0)&(d['block']<j))[0]
    assert (t+1<d['cuts'][j]).all()
    stamp('Training fold',j,'n',len(t))
    X,y=train_input(d,t)
    f=HistGradientBoostingRegressor(loss='absolute_error',random_state=17,**C['trees']).fit(X,y)
    del X,y
    gc.collect()
    sync,lag,adj=correlations(d,j)
    save(W/f'cor{j}.npz',sync=sync,lag=lag,adj=adj)
    joblib.dump(f,W/f'fore{j}.joblib')
    stamp('Forecaster fitted',j)
    if j==5:return
    t=np.where(d['block']==j)[0]
    for seed in ([seeds.TRAIN,seeds.VALID] if j>=3 else [seeds.TRAIN]):
        cand,g=actions(d,t,seed)
        x,v=base(f,d,t,cand,g,lag)
        p=replay(f,d,v,x)
        e=(p-d['y'][t+1,None,:]).astype(float)
        gains=np.abs(e[:,:1])-np.abs(e[:,1:])
        sq=(e[:,:1]**2-e[:,1:]**2).mean(2)
        save(W/f'forward{j}_{seed}.npz',**v,g=gains.astype(F),sq=sq.astype(F),loss=np.abs(e[:,1:]).mean(2))
    stamp('Historical actions evaluated',j)
def quantile(q):
    d=load(W/'data.npz')
    t=np.where((d['block']>=0)&(d['block']<5))[0]
    c,g=actions(d,t,seeds.TRAIN)
    X=pick(local(history(d,t,g),d['cal'][t]),c).reshape(-1,32)
    y=pick(d['y'][t],c).ravel()
    model=HistGradientBoostingRegressor(loss='quantile',quantile=q,random_state=17,**C['trees']).fit(X,y)
    joblib.dump(model,W/f'q{q}.joblib')
    stamp('Quantile model fitted',q)
if __name__=='__main__':
    with ProcessPoolExecutor(jobs()) as ex:
        fs=[ex.submit(fit_fold,j) for j in [5,4,3,2,1]]+[ex.submit(quantile,q) for q in C['quantiles']]
        for f in fs:f.result()
