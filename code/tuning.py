from models import *
from itertools import product
from concurrent.futures import ProcessPoolExecutor, as_completed
import joblib
def build(j):
    trainset=group(*[load(W/f'forward{i}_{seeds.TRAIN}.npz') for i in range(1,j)])
    assert len(trainset['t'])==sum(C['origins'][1:j])
    vs=load(W/f'forward{j}_{seeds.VALID}.npz') if j<5 else None
    adj=load(W/f'cor{j}.npz')['adj']
    return trainset,vs,adj
def cases():
    for width,lr in product(C['widths'][::-1],C['rates']):
        for family in ('proposed','aggregate','scout','dime'):
            for w in C['weights' if family=='proposed' else 'penalties']:
                for j in (4,3):
                    yield family,width,lr,w,j
def run(task):
    kind,h,lr,w,j=task
    path=W/('_'.join(map(str,task))+'.npz')
    if path.exists():return
    start=time.monotonic()
    v,r,A=build(j)
    s=scaler(v,kind)
    x=encode(v,s)
    y=target(v,kind)
    params=[train(x,y,v['c'],A,kind,h,lr,w,seed) for seed in seeds.MODEL]
    del x
    scores=scoreall(params,encode(r,s),r,A,kind)
    within=scores.mean(0).argmax(1)
    losses=r['loss'][np.arange(len(within)),within]
    save(path,scores=scores,loss=losses)
    stamp(kind,h,lr,w,'fold',j,'seconds',round(time.monotonic()-start,1),'validation MAE',round(losses.mean(),6))
def collect():
    rows=[]
    for task in cases():
        kind,h,lr,w,j=task
        if j!=4:continue
        vals=[]
        for k in (3,4):
            path=W/('_'.join(map(str,(*task[:-1],k)))+'.npz')
            vals.append(load(path)['loss'].mean())
        rows.append([kind,h,h//2,lr,w,*vals,np.mean(vals)])
    z=pd.DataFrame(rows,columns=['kind','width1','width2','lr','varying_weight','val1','val2','mean_mae'])
    z=z.sort_values(['kind','mean_mae','width1','lr','varying_weight']).reset_index(drop=True)
    z['selected']=~z.kind.duplicated()
    z.to_csv(T/'sweep.csv',index=False,float_format='%.12g')
    print(z[z.selected].to_string(index=False))
if __name__=='__main__':
    with ProcessPoolExecutor(jobs(7)) as pool:
        fs=[pool.submit(run,t) for t in cases()]
        for f in as_completed(fs):f.result()
    collect()
