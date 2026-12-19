from evaluate import POL,ABL,MEAS,scenarios
from common import *
family=[('H1','primary','matched',0),('H2','primary','random',1),
        ('H2','primary','fixed',1),('H2','primary','oldest',1),('H2','primary','uncertainty',1),
        ('H3','transfer','matched',0),('secondary','primary','dime',0),
        ('secondary','primary','scout',0),('secondary','primary','none',0)]
def repeats(length):
    rng=np.random.default_rng(seeds.BOOT)
    # Counts of days retained, including days that have no eligible origins.
    B=C['bootstrap']
    arr=np.zeros((B,365),np.int16)
    base=0
    for season in (92,92,91,90):
        q=(season+length-1)//length
        starts=rng.integers(season,size=(B,q))
        x=((starts[:,:,None]+np.arange(length))%season).reshape(B,-1)[:,:season]
        np.add.at(arr,(np.arange(B)[:,None],base+x),1)
        base+=season
    assert (arr.sum(1)==365).all()
    return arr.astype(float)
def get(tag):
    return load(W/f'eval_{tag}.npz')
def allsets():
    out={k:get(k) for k in scenarios()}
    a,b=out['primary'],out['partial']
    out['expanded']=group(*[{i:v[i] for i in ['t']+POL} for v in (a,b)])
    cut=load(W/'data.npz')['cuts'][5]
    for tag in ['primary','transfer']:
        v=out[tag]
        out[tag+'_skipday']=take(v,v['t']>=cut+24)
    return out
def write(rows,name):
    frame=pd.DataFrame(rows)
    frame.to_csv(T/(name+'.csv'),index=False,float_format='%.12g')
    return frame
def bounds(a,alpha=.05):
    return np.quantile(a,[alpha/2,1-alpha/2])
def ptest(z,base):
    # Two-sided inversion of percentile bootstrap, plus-one Monte Carlo correction.
    return min(1.,2*(1+min(np.count_nonzero(z<=base),np.count_nonzero(z>=base)))/(len(z)+1))
def boot(v,pol,weights,cut):
    day=(v['t']-cut)//24
    assert day.min()>=0 and day.max()<365
    N=np.bincount(day,minlength=365)
    count=weights@N
    if count.min()<=0:raise ValueError('Empty bootstrap sample')
    x=np.stack([v[k][:,0] for k in pol],1)
    assert np.isfinite(x).all()
    z=np.zeros((365,len(pol)))
    np.add.at(z,day,x)
    y=weights@z/count[:,None]
    return {k:y[:,i] for i,k in enumerate(pol)}
def compare(v,sims,a,b,m,hyp,scenario,block):
    r=v[a][:,0].mean()
    base=v[b][:,0].mean()
    assert base>0 and np.all(sims[b]>0)
    delta=sims[b]-sims[a]
    diff=100*delta/sims[b]
    l,u=bounds(diff)
    la,ua=bounds(diff,.05/len(family))
    dl,du=bounds(delta)
    p=ptest(diff,m)
    p0=ptest(diff,0)
    flag='supported' if la>m else 'not supported' if ua<=m else 'inconclusive'
    return dict(hyp=hyp,scenario=scenario,block_days=block,baseline=b,baseline_mae=base,
                proposed_mae=r,delta=base-r,delta_lo=dl,delta_hi=du,gain_pct=100*(base-r)/base,
                lo95=l,hi95=u,lo_fwer95=la,hi_fwer95=ua,margin_pct=m,p_margin=p,
                p_margin_adjusted=min(1,len(family)*p),p_zero=p0,
                p_zero_adjusted=min(1,len(family)*p0),decision=flag)
def report():
    cut=load(W/'data.npz')['cuts'][5]
    maps=allsets()
    comparisons=[]; details=[]; single=[]
    for block in C['blocks']:
        mat=repeats(block)
        sims={}
        for tag,v in maps.items():
            if block!=7 and tag not in ['primary','transfer']:continue
            keys=POL+(ABL if tag in ('primary','primary_skipday') else [])
            sims[tag]=boot(v,keys,mat,cut)
            if block!=7:continue
            for k in keys:
                mae,mse,reg,harm,hidden,reporting=np.nanmean(v[k],0)
                lo,hi=bounds(sims[tag][k])
                dl,du=bounds(sims[tag][k]-sims[tag]['proposed'])
                details.append(dict(scenario=tag,policy=k,origins=len(v['t']),mae=mae,lo95=lo,hi95=hi,
                       rmse=np.sqrt(mse),regret=reg if k not in ('none','all') else np.nan,
                       worse_pct=harm,hidden_mae=hidden,reporting_mae=reporting,
                       delta_vs_proposed=mae-v['proposed'][:,0].mean(),delta_lo=dl,delta_hi=du))
                if tag=='primary':
                    for seed in seeds.MODEL:
                        s=k+'_'+str(seed)
                        if s in v:
                            single.append(dict(policy=k,seed=seed,mae=v[s][:,0].mean(),
                                               rmse=np.sqrt(v[s][:,1].mean())))
        for hyp,tag,k,m in family:
            comparisons.append(compare(maps[tag],sims[tag],'proposed',k,m,hyp,tag,block))
    stats=write(comparisons,'contrasts')
    main=write(details,'estimates')
    write(single,'single_seeds')
    sub=stats[stats.block_days==7]
    status=[]
    for h in ('H1','H2','H3'):
        d=sub.loc[sub.hyp==h,'decision']
        status.append(dict(hypothesis=h,decision='not supported' if (d=='not supported').any() else
                           'supported' if (d=='supported').all() else 'inconclusive'))
    write(status,'hypotheses')
    grid=main[main.scenario.str.startswith('g')].pivot(index='scenario',columns='policy',values='mae')
    grid['improvement_vs_matched_pct']=100*(1-grid.proposed/grid.matched)
    grid.to_csv(T/'stress.csv',float_format='%.12g')
    print('TEST | Beijing | next-hour PM2.5 | units: ug/m3 | single retrieval')
    print('Primary origins: %d | mask replicates: %d | ensemble seeds: %s' %
          (len(maps['primary']['t']),len(seeds.TEST),','.join(map(str,seeds.MODEL))))
    print('95% paired bootstrap: 20000 replicates, 7-day calendar blocks within seasons')
    fmt=lambda x:'%.4f'%x
    print(main[(main.scenario=='primary')&main.policy.isin(POL)][['policy','mae','lo95','hi95','rmse','regret']].to_string(index=False,float_format=fmt,na_rep='--'))
    print('Transfer | six correlated stations, 24-hour gaps')
    print(main[(main.scenario=='transfer')&main.policy.isin(['proposed','matched'])][['policy','mae','lo95','hi95','rmse','regret']].to_string(index=False,float_format=fmt))
    print('Relative MAE improvement (%) | familywise 95% intervals | two-sided bootstrap vs margin')
    print(sub[['hyp','baseline','gain_pct','lo_fwer95','hi_fwer95','margin_pct','p_margin','p_margin_adjusted','decision']].to_string(index=False,float_format=lambda x:'%.6f'%x))
    print(' | '.join(row['hypothesis']+' '+row['decision'] for row in status))
if __name__=='__main__':report()
