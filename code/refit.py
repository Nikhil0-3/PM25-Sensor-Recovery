from tuning import *
def parameters():
    rows=pd.read_csv(T/'sweep.csv')
    opt={r.kind:(int(r.width1),r.lr,r.varying_weight) for r in rows[rows.selected].itertuples()}
    for k in ('matched','uncentered','no_corr','no_forecast','no_age'):
        opt[k]=opt['proposed']
    opt['dime_abs']=opt['dime']
    return opt
def fit(task):
    kind,h,lr,w,seed=task
    path=W/f'fit_{kind}_{seed}.joblib'
    if path.exists():return
    v,_,A=build(5)
    s=scaler(v,kind)
    x=encode(v,s)
    params=train(x,target(v,kind),v['c'],A,kind,h,lr,w,seed)
    joblib.dump((s,params),path)
    stamp('Refitted',kind,seed)
def priority():
    v,_,_=build(5)
    scores=v['g'].mean(2)
    return np.array([scores[v['c']==j].mean() for j in range(12)])
def fitted():
    out={}
    for kind in parameters():
        parts=[joblib.load(W/f'fit_{kind}_{seed}.joblib') for seed in seeds.MODEL]
        out[kind]=(parts[0][0],[p[1] for p in parts])
    return out
if __name__=='__main__':
    best=parameters()
    print('Configurations',best)
    tasks=[(kind,*best[kind],seed) for kind in ['proposed','matched','uncentered','no_forecast','no_corr','no_age','aggregate','scout','dime','dime_abs'] for seed in seeds.MODEL]
    with ProcessPoolExecutor(jobs(7)) as pool:list(pool.map(fit,tasks))
    save(W/'prior.npz',priority=priority())
