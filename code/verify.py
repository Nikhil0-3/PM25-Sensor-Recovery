"""Independent checks from archived actions, held-out predictions and study tables."""
from common import *
import hashlib
def verify():
    act=P/'actions'
    checks=(act/'SHA256SUMS').read_text().splitlines()
    assert len(checks)==19
    for line in checks:
        sha,name=line.split()
        assert hashlib.sha256((act/name).read_bytes()).hexdigest()==sha
    print('PASS 19 recorded decision archives match pre-evaluation hashes')
    table=pd.read_csv(T/'estimates.csv')
    vals=pd.read_csv(T/'sweep.csv')
    assert len(vals)==48 and vals.selected.sum()==4
    np.testing.assert_allclose(vals[['val1','val2']].mean(1),vals.mean_mae,atol=1e-9)
    for k,sub in vals.groupby('kind'):
        assert len(sub)==12 and sub[sub.selected].mean_mae.iloc[0]==sub.mean_mae.min()
    print('PASS all 48 sweep rows, fold means and 4 validation-only minimum choices')
    df=pd.read_csv(P/'hourly_pm25.csv.gz',index_col=0)
    assert df.shape==(35064,12) and df.isna().sum().sum()==8739
    for scenario in ('primary','transfer','partial'):
        d=load(act/(scenario+'.npz'))
        r=load(P/('replay_'+scenario+'.npz'))
        assert list(df.columns)==list(r['station'])
        np.testing.assert_allclose(df.to_numpy()[d['t']+1],r['target'],rtol=1e-6)
        assert (np.diff(d['c'].astype(int),axis=1)>0).all()
        assert np.isfinite(df.to_numpy()[d['t'][:,None],d['c']]).all()
        np.testing.assert_equal(np.take_along_axis(d['gaps'],d['c'],1)>0,True)
        assert np.unique(d['seed']).size==len(seeds.TEST)
        assert (np.unique(d['t'],return_counts=True)[1]==len(seeds.TEST)).all()
        e=r['forecast'].astype(float)-r['target'][:,None]
        ab=np.nanmean(abs(e),axis=2)
        sq=np.nanmean(e**2,axis=2)
        n=len(ab)
        sub=table[table.scenario==scenario]
        for row in sub.itertuples():
            k=row.policy
            if k=='random':
                m=ab[:,1:-1].mean()
                mse=sq[:,1:-1].mean()
            else:
                if k=='none':i=0
                elif k=='all':i=-1
                elif k=='oracle':i=1+ab[:,1:-1].argmin(1)
                else:i=1+d[k].astype(int)
                m=ab[np.arange(n),i].mean()
                mse=sq[np.arange(n),i].mean()
            np.testing.assert_allclose([m,np.sqrt(mse)],[row.mae,row.rmse],rtol=1e-10)
        print('PASS independent prediction replay',scenario,n,'decisions',len(sub),'policies')
    ct=pd.read_csv(T/'contrasts.csv')
    assert len(ct)==27 and (ct.groupby('block_days').size()==9).all()
    np.testing.assert_allclose(ct.p_margin_adjusted,np.minimum(1.,9*ct.p_margin),atol=1e-9)
    np.testing.assert_allclose(100*(1-ct.proposed_mae/ct.baseline_mae),ct.gain_pct,atol=1e-8)
    assert ((ct.lo_fwer95<=ct.lo95)&(ct.hi_fwer95>=ct.hi95)).all()
    for c in ct.itertuples():
        flag='supported' if c.lo_fwer95>c.margin_pct else 'not supported' if c.hi_fwer95<=c.margin_pct else 'inconclusive'
        assert c.decision==flag
    assert len(pd.read_csv(T/'stress.csv'))==16
    print('PASS 27 paired contrasts, 9-comparison correction, interval decisions, 16 stress cells')
if __name__=='__main__':verify()
