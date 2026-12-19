"""Rebuild the confirmatory tests using only exported replays and a sampled date index."""
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1]
processed = root/'data/processed'
dates = pd.date_range('2016-03-01','2017-02-28',freq='D')
test = pd.read_csv(root/'tables/contrasts.csv')
est = pd.read_csv(root/'tables/estimates.csv')
draws = 20000

def sampled_dates(length):
    rng = np.random.default_rng(991)
    indices = []
    for _, season in pd.Series(np.arange(len(dates)),index=dates).groupby(pd.Grouper(freq='QS-MAR')):
        n = len(season)
        start = rng.integers(0,n,(draws,int(np.ceil(n/length))))
        ids = np.column_stack([(start[:,i]+offset) % n for i in range(start.shape[1])
                                for offset in range(length)])[:,:n]
        indices.append(season.to_numpy(dtype='int16')[ids])
    return np.hstack(indices)

def by_day(scenario):
    a = np.load(processed/'actions'/(scenario+'.npz'),allow_pickle=False)
    r = np.load(processed/('replay_'+scenario+'.npz'),allow_pickle=False)
    case = np.abs(r['forecast'].astype(float)-r['target'][:,None,:]).mean(axis=2)
    hours = pd.Timestamp('2013-03-01') + pd.to_timedelta(a['t'],unit='h')
    keys = est.loc[est.scenario.eq(scenario),'policy'].tolist()
    loss = {'all':case[:,-1], 'none':case[:,0],
            'random':case[:,1:-1].mean(axis=1), 'oracle':case[:,1:-1].min(axis=1)}
    for k in set(keys)-set(loss):
        loss[k] = case[np.arange(len(case)),1+a[k].astype(int)]
    frame = pd.DataFrame(loss,index=hours)[keys]
    assert np.isfinite(frame.to_numpy()).all()
    # Each calendar day carries every mask, including five copies of its denominator.
    frame['count'] = 1.
    days = frame.resample('D').sum().reindex(dates,fill_value=0.)
    assert days['count'].sum()==33520 and len(days)==365
    return days

def resample(days,idx):
    # Gather and sum the actual day rows in draw order. No day weight matrix.
    x = days.to_numpy()
    values = np.concatenate([x[batch].sum(axis=1) for batch in np.array_split(idx,100)])
    return pd.DataFrame(values[:,:-1]/values[:,-1:],columns=days.columns[:-1])

def verify():
    daily = {s:by_day(s) for s in ('primary','transfer')}
    same = lambda a,b: np.testing.assert_allclose(a,b,rtol=1e-10,atol=1e-10)
    for block in [7,3,14]:
        idx = sampled_dates(block)
        sims = {s:resample(days,idx) for s,days in daily.items()}
        if block == 7:
            for row in est.loc[est.scenario.isin(sims)].itertuples():
                same(sims[row.scenario][row.policy].quantile([.025,.975]),[row.lo95,row.hi95])
            print('PASS pointwise 95% intervals for every primary and transfer policy')
        rows = test.loc[test.block_days.eq(block)]
        assert len(rows)==9
        for row in rows.itertuples():
            v = sims[row.scenario]
            diff = v[row.baseline]-v.proposed
            gain = diff*100/v[row.baseline]
            same(diff.quantile([.025,.975]),[row.delta_lo,row.delta_hi])
            same(gain.quantile([.025,.975]),[row.lo95,row.hi95])
            same(gain.quantile([.025/9,1-.025/9]),[row.lo_fwer95,row.hi_fwer95])
            for m,raw,adjusted in [(row.margin_pct,row.p_margin,row.p_margin_adjusted),
                                   (0.,row.p_zero,row.p_zero_adjusted)]:
                p = min(1., 2*(1+min(sum(gain<=m),sum(gain>=m)))/(draws+1))
                same([p,min(1.,p*9)],[raw,adjusted])
        print('PASS',block,'day blocks, 9 paired contrasts, ordinary and simultaneous bounds, all p-values')
if __name__=='__main__':
    verify()
