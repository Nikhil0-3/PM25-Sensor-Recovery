from common import *
import zipfile,io,hashlib,urllib.request
def sha(b):
    return hashlib.sha256(b).hexdigest()
def read():
    path=D/'raw'/C['inner']
    if not path.exists():
        with urllib.request.urlopen(C['url'],timeout=120) as f: b=f.read()
        if sha(b)!=C['outer_sha']: raise ValueError('UCI outer checksum changed')
        with zipfile.ZipFile(io.BytesIO(b)) as z: b=z.read(C['inner'])
        if sha(b)!=C['inner_sha']: raise ValueError('UCI station archive changed')
        path.write_bytes(b)
    if sha(path.read_bytes())!=C['inner_sha']: raise ValueError('Incorrect raw archive')
    grid=pd.date_range('2013-03-01','2017-03-01',freq='h',inclusive='left')
    series={}
    columns='No year month day hour PM2.5 PM10 SO2 NO2 CO O3 TEMP PRES DEWP RAIN wd WSPM station'.split()
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for name in sorted(z.namelist()):
            if '/PRSA_Data_' not in name or not name.endswith('.csv') or '__MACOSX' in name:continue
            with z.open(name) as f:df=pd.read_csv(f)
            assert list(df)==columns and df.station.nunique()==1
            site=df.station.iloc[0]
            assert site not in series and site in name and df.station.eq(site).all()
            ts=pd.to_datetime(df[['year','month','day','hour']])
            assert not ts.duplicated().any() and np.array_equal(ts,grid)
            series[site]=df['PM2.5'].to_numpy()
    df=pd.DataFrame(series,index=grid).sort_index(axis=1)
    y=df.to_numpy(dtype=F)
    assert y.shape==(35064,12) and np.isnan(y).sum()==8739
    df.to_csv(P/'hourly_pm25.csv.gz',index_label='hour',compression={'method':'gzip','mtime':0})
    obs=np.isfinite(y).sum(1)
    cuts=np.searchsorted(grid.values,np.array(C['cuts'],dtype='datetime64[ns]'))
    block=np.full(len(grid),-1,int)
    audit=[]
    for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
        idx=np.arange(max(24,l),r-1)
        ok=idx[(obs[idx]==12)&(obs[idx+1]==12)]
        block[ok]=j
        assert len(ok)==C['origins'][j]
        audit.append([C['cuts'][j],C['cuts'][j+1],len(idx),len(ok),len(np.unique(ok//24))])
    extra=idx[(obs[idx]>=3)&(obs[idx+1]>0)&(block[idx]<0)]
    assert len(extra)==1996
    q=np.column_stack([grid.hour.to_numpy()/24,(grid.month.to_numpy()-1)/12])*2*np.pi
    cal=np.column_stack([np.cos(q),np.sin(q)]).astype(F)
    save(W/'data.npz',y=y,site=np.array(df.columns.tolist()),block=block,extra=extra,cuts=cuts,cal=cal)
    pd.DataFrame(audit,columns=['from','until_exclusive','possible','eligible','days']).to_csv(T/'eligibility.csv',index=False)
    print('Raw SHA-256',sha(path.read_bytes()))
    print('Station-hours',y.size,'observed',np.isfinite(y).sum(),'missing',np.isnan(y).sum())
    print((T/'eligibility.csv').read_text(),end='')
    print('Additional partial test origins',len(extra))
if __name__=='__main__':read()
