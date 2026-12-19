"""Build journal tables from the approved results. Do not overwrite the source CSVs."""
from pathlib import Path
import csv, json, hashlib
import pandas as pd
root = Path(__file__).resolve().parents[2]
source = root/'tables'
out = source/'publication'
out.mkdir(exist_ok=True)
def check():
    manifest=(root/'audit/locked.sha256').read_bytes()
    assert hashlib.sha256(manifest).hexdigest()=='bfa059a4f2e89fff601963f578f9f546d0329ccb1e034503e0ac794ebb957dfa'
    for line in manifest.decode().splitlines():
        h,p=line.split()
        if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h:
            raise ValueError('Reproduction differs from approved snapshot in '+p)
check()
def read(name):
    return pd.read_csv(source/(name+'.csv'))
a=read('estimates').set_index(['scenario','policy'])
v=read('contrasts')
s=read('sweep')
x=read('single_seeds')
b=v[v.block_days==7].reset_index(drop=True)
names={'proposed':'Station loss','matched':'Matched control','aggregate':'Tuned aggregate','fixed':'Fixed priority','oldest':'Oldest first','uncertainty':'Uncertainty','random':'Uniform random','dime':'Adapted DIME','scout':'Adapted Scout','none':'No request','all':'All current','oracle':'Hindsight','uncentered':'No centering','no_corr':'No lag correlation','no_age':'No age input','no_forecast':'No forecasts','dime_abs':'DIME, absolute loss'}
keys=list(names)[:12]
caps={}
def protect(z):
    if z.startswith('$'):return z
    return z.replace('%','\\%').replace('µg/m³',r'$\mu$g/m$^3$').replace('–','--').replace('—','---').replace('−','$-$')
def save(n,title,headers,frame,rows,cols=''):
    id='table_'+str(n)
    frame.to_csv(out/(id+'.csv'),index=False,float_format='%.12g')
    assert len(frame)==len(rows) and all(len(row)==len(headers) for row in rows)
    caps[str(n)]=dict(title=title,headers=headers,rows=rows)
    align=cols or 'l'+'r'*(len(headers)-1)
    lines=[r'\begin{table}[!htbp]',r'\centering\small',r'\caption{'+protect(title)+'}',r'\label{tab:'+str(n)+'}',
        r'\setlength{\tabcolsep}{3.6pt}',r'\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}'+align+r'@{}}',r'\toprule']
    row=lambda z:' & '.join(protect(str(t)) for t in z)+r' \\'
    lines += [row(headers),r'\midrule']+[row(z) for z in rows]+[r'\bottomrule',r'\end{tabular*}',r'\end{table}']
    (out/(id+'.tex')).write_text('\n'.join(lines)+'\n')
def ci(l,u,d=4):
    return f'[{l:.{d}f}, {u:.{d}f}]'
def performance(tag,n,title):
    tab=a.loc[tag].loc[keys]
    body=[[names[k],f'{r.mae:.4f}',ci(r.lo95,r.hi95),f'{r.rmse:.4f}',f'{r.regret:.4f}' if pd.notna(r.regret) else '—',f'{r.worse_pct:.2f}'] for k,r in tab.iterrows()]
    save(n,title,['Policy','MAE','95% interval','RMSE','Regret','Worse (%)'],tab.reset_index(),body)
def build():
    f=read('eligibility')
    f['role']=['Initial fit','Label block 1','Label block 2','Validation 1','Validation 2','Final test']
    save(1,'Calendar splits for forecasting and policy learning. End dates are exclusive. Days count dates with eligible hours.',['Start','End','Role','Possible','Eligible','Days'],f,[[r['from'],r.until_exclusive,r.role,str(r.possible),str(r.eligible),str(r.days)] for _,r in f.iterrows()],'lllrrr')
    f=s[s.selected]
    save(2,'Validation minima in µg/m³. Weight denotes the auxiliary coefficient for the station model and the matrix penalty for the other models.',['Family','Widths','Rate','Weight','Fold 1','Fold 2','Mean'],f,[[names[r.kind],f'{r.width1}/{r.width2}',f'{r.lr:.4f}',f'{r.varying_weight:.4f}',f'{r.val1:.6f}',f'{r.val2:.6f}',f'{r.mean_mae:.6f}'] for r in f.itertuples()])
    performance('primary',3,'Three-station outages. Errors and regret use µg/m³. Intervals apply to MAE. Worse denotes a strict loss increase over no request. Dashes mark different budgets.')
    save(4,'Relative MAE reductions and simultaneous 95% intervals in percent. Both two-sided probabilities test the listed margin. Adjustment covers nine comparisons.',['Test','Comparator','Gain','Interval','Margin','Raw p','Adjusted p'],b,[[r.hyp if r.hyp!='secondary' else 'Other',names[r.baseline],f'{r.gain_pct:+.3f}',ci(r.lo_fwer95,r.hi_fwer95,3),f'{r.margin_pct:.0f}',f'{r.p_margin:.6f}',f'{r.p_margin_adjusted:.6f}'] for r in b.itertuples()],'llrrrrr')
    f=a.loc['primary'].loc[['matched','uncentered','no_corr','no_forecast','no_age','dime_abs']]
    save(5,'Component removals and a separate loss-alignment diagnostic. Differences subtract the complete model MAE in µg/m³. Paired intervals are exploratory.',['Comparison','MAE','Difference','95% interval'],f.reset_index(),[[names[k],f'{r.mae:.4f}',f'{r.delta_vs_proposed:+.5f}',ci(r.delta_lo,r.delta_hi,5)] for k,r in f.iterrows()])
    f=x.pivot(index='policy',columns='seed',values='mae').loc[['proposed','matched','aggregate','dime','scout']]
    f['ensemble']=a.loc['primary'].mae
    save(6,'Single-initialization MAE and score-ensemble MAE in µg/m³ on the same primary masks.',['Policy','Seed 17','Seed 43','Seed 101','Ensemble'],f.reset_index(),[[names[k]]+[f'{z:.4f}' for z in r] for k,r in f.iterrows()])
    performance('transfer',7,'Correlated six-station outages lasting 24 hours. Units and reference budgets follow Table 3. Each policy faced the same masks.')
    labels={'partial':'Additional hours','expanded':'Expanded sample','primary_skipday':'Primary after day one','transfer_skipday':'Transfer after day one'}
    f=a.xs('matched',level=1).loc[list(labels)].copy()
    f['proposed']=a.xs('proposed',level=1).mae
    save(8,'Eligibility and boundary checks. The interval covers matched minus station MAE in µg/m³, without multiplicity correction.',['Sample','Hours','Station loss','Matched','Difference','95% interval'],f.reset_index(),[[labels[k],str(int(r.origins)),f'{r.proposed:.4f}',f'{r.mae:.4f}',f'{r.delta_vs_proposed:+.4f}',ci(r.delta_lo,r.delta_hi)] for k,r in f.iterrows()])
    rows=[
    [r'$t,i,j$','Decision hour, source station and destination station'],
    [r'$J,C_t,m_t$','Number of destinations, candidate set and its size'],
    [r'$y_{j,t+1}$','Observed next-hour concentration in µg/m³'],
    [r'$X_t,X_t^{(i)}$','Masked record before and after retrieving source i'],
    [r'$F_j,e_{tj}(i)$','Forecast function and signed error at destination j'],
    [r'$L_t(i),L_t(0)$','Mean absolute error after action i and with no request'],
    [r'$P,B,E_P,E_B$','Policy, comparator and their respective mean losses'],
    [r'$R_B$','Percentage reduction in mean loss relative to B'],
    [r'$g_{tij},z_{tij}$','Raw and centered gains in absolute error at j'],
    [r'$k,u$','Candidate summation index and historical hour'],
    [r'$r_{tij},\bar r_{ti},\bar z_{ti}$','Predicted gain and destination means of predictions and targets'],
    [r'$\lambda,\mathcal L_t$','Auxiliary weight and training loss per decision'],
    [r'$d_{tij},\bar d_{ti}$','Prediction residual for a centered gain and its destination mean'],
    [r'$A,D$','Adjacency with self-links and diagonal degree matrix'],
    [r'$b,M,q$','Bootstrap count, test margin and smaller tail count']]
    save('A1','Notation for a single masked replay. The mask index is suppressed.',['Symbol','Definition'],pd.DataFrame(rows,columns=['symbol','definition']),rows,'ll')
    (out/'layout.json').write_text(json.dumps(caps,ensure_ascii=False,indent=1)+'\n')
if __name__=='__main__':build()
