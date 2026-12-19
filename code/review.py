"""Phase 2 decision record, rendered directly from the CSVs."""
import hashlib
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib
from common import *
fonts=Path(matplotlib.get_data_path())/'fonts/ttf'
for label,fn in [('reg','DejaVuSans'),('bold','DejaVuSans-Bold'),('title','DejaVuSerif'),('mono','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(label,str(fonts/(fn+'.ttf'))))
w,h=620,842
c=Canvas(str(ROOT/'Phase_2_Results.pdf'),pagesize=(w,h),invariant=1)
c.setTitle('PM2.5 sensor recovery | Results for approval')
c.setAuthor('Research results record')
dark='#132E42';mid='#465F70';blue='#175F88';teal='#006965';orange='#9C451E';rule='#D2DFE3';light='#F0F5F7';tint='#E1F1EB';warning='#F9EBDD'
def box(x,t,x2,b,col):
    c.setFillColor(HexColor(col));c.rect(x,h-b,x2-x,b-t,fill=1,stroke=0)
def line(x,t,x2,b,col=rule,width=.6):
    c.setStrokeColor(HexColor(col));c.setLineWidth(width);c.line(x,h-t,x2,h-b)
def label(x,y,txt,size=10,font='reg',col=dark,align='left',limit=None):
    txt=str(txt)
    if limit and pdfmetrics.stringWidth(txt,font,size)>limit:
        size=min(size,(limit-.5)/pdfmetrics.stringWidth(txt,font,1))
        assert size>=7.2, (txt,size)
    c.setFillColor(HexColor(col));c.setFont(font,size)
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,h-y,txt)
def para(y,txt,width=540,x=40,size=10,lead=15,col=mid):
    words=txt.split();row=''
    for word in words:
        if row and pdfmetrics.stringWidth(row+' '+word,'reg',size)>width:
            label(x,y,row,size,col=col);y+=lead;row=''
        row=(row+' '+word).strip()
    if row:label(x,y,row,size,col=col)
    return y
def page(n,name,title,sub):
    box(0,0,620,7,teal)
    label(40,33,'BEIJING    /    PM₂.₅    /    PHASE 2',9,'bold',teal)
    label(580,33,name.upper(),8.5,'bold',mid,'right')
    line(40,45,580,45)
    label(40,84,title,24,'title',dark,limit=540)
    assert para(109,sub,size=10.4,lead=15.5)<=142
    line(40,798,580,798)
    label(40,817,'SENSOR RECOVERY     /     '+snapshot[:12],8.5,'mono',mid)
    label(580,817,f'RESULTS FOR REVIEW     /     {n} OF 5',8,'bold',mid,'right')
def section(y,txt):
    label(40,y,txt,12,'bold')
def table(y,heads,rows,widths,dh=22,highlight=(),left=(0,),fs=9):
    assert sum(widths)==540
    for r,row in enumerate([heads]+list(rows)):
        t=y+r*dh; high=(r-1) in highlight
        if r==0:box(40,t,580,t+dh,dark)
        elif high:box(40,t,580,t+dh,tint)
        elif r%2==0:box(40,t,580,t+dh,light)
        x=40
        for i,(cell,dx) in enumerate(zip(row,widths)):
            ll=i in left
            font='bold' if high or r==0 else ('reg' if ll else 'mono')
            label(x+7 if ll else x+dx-7,t+dh/2+3,cell,8.1 if r==0 else fs,font,
                  '#FFFFFF' if r==0 else (teal if high else dark),'left' if ll else 'right',dx-13)
            x+=dx
    end=y+(len(rows)+1)*dh
    line(40,end,580,end)
    return end
def interval(a,b,d=4):
    return f'[{a:.{d}f}, {b:.{d}f}]'
def note(top,bottom,heading,body,warn=False):
    box(40,top,580,bottom,warning if warn else tint)
    label(53,top+19,heading,10,'bold',orange if warn else teal)
    end=para(top+37,body,511,53,9.5,14,dark)
    assert end<bottom-5,(heading,end,bottom)
def csv(k):return pd.read_csv(T/(k+'.csv'))
def record():
    inputs=sorted(T.glob('*.csv'))+[LOG/'metrics.txt',P/'actions/SHA256SUMS']
    data=''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(ROOT).as_posix()+'\n' for f in inputs)
    (ROOT/'RESULTS.sha256').write_text(data)
    return hashlib.sha256(data.encode()).hexdigest()
snapshot=record()
a=csv('estimates').set_index(['scenario','policy'])
u=csv('contrasts')
v=u[u.block_days==7].reset_index(drop=True)
s=csv('sweep')
pr=a.loc['primary']
tr=a.loc['transfer']
def row(tag,k):return a.loc[(tag,k)]
names={'proposed':'Station-level model','matched':'Matched control','aggregate':'Tuned aggregate','random':'Uniform random','fixed':'Fixed priority','oldest':'Oldest first','uncertainty':'Highest uncertainty','none':'No retrieval','all':'All current readings','oracle':'Hindsight oracle','dime':'DIME adaptation','scout':'Scout adaptation','uncentered':'No centering','no_age':'No age feature','no_corr':'No lag correlation','no_forecast':'No forecast inputs','dime_abs':'DIME, absolute loss'}
def metrics(df,keys):
    data=[]
    for k in keys:
        r=df.loc[k]
        data.append([names[k],f'{r.mae:.4f}',interval(r.lo95,r.hi95),f'{r.rmse:.4f}',
                     f'{r.regret:.4f}' if pd.notna(r.regret) else 'n/a'])
    return data
page(1,'01    Main result','Which reading should be recovered?',
     'Three stations stopped reporting in each replay. One current reading could be requested before forecasting the next hour at all 12 stations. The comparison used the same forecaster for every decision rule.')
note(155,237,'The added station-level training signal showed no clear advantage.',
     f"The proposed model reduced error by {v.iloc[8].gain_pct:.2f}% relative to no request. Against the same network trained only on aggregate gains, the estimated improvement was {v.iloc[0].gain_pct:.3f}%. The adjusted interval included zero.")
section(269,'Primary test  /  March 2016 through February 2017')
keys=['proposed','matched','aggregate','fixed','oldest','uncertainty','random','dime','scout','none','all','oracle']
mh=['Policy','MAE','95% interval for MAE','RMSE','Regret']
mw=[165,71,150,81,73]
table(284,mh,metrics(pr,keys),mw,22,highlight=(0,))
para(591,'Mean absolute error (MAE), root mean squared error (RMSE) and regret use µg/m³. Regret measures extra error relative to the best single action known in hindsight. The no-request and full-retrieval references use different budgets.',size=9.2,lead=13)
section(658,'What the comparison controls')
para(679,f"The matched control differs only in whether it learns individual station gains. The tuned aggregate model had a separate validation search. Each policy faced {int(pr.loc['proposed'].origins):,} eligible hours and five masks per hour. The reported intervals use 20,000 paired, seasonal seven-day block bootstrap draws.",size=9.7)
para(741,'The outage patterns were simulated by hiding genuine observations. The archive cannot establish actual transmission failures, retrieval costs or the probability that a request would succeed.',size=9.7)
c.showPage()
page(2,'02    Hypothesis decisions','Which claims survived the tests?',
     'Positive gains indicate lower mean absolute error for the proposed policy. The first and third hypotheses require a gain above zero. The second requires more than 1% against each of four policies.')
bh=[]
for r in v.itertuples():
    name=(r.hyp+'  ' if r.hyp!='secondary' else '')+names[r.baseline]
    bh.append([name,f'{r.gain_pct:+.3f}',interval(r.lo_fwer95,r.hi_fwer95,3),f'{r.margin_pct}%',f'{r.p_margin:.6f}',f'{r.p_margin_adjusted:.6f}'])
table(153,['Comparison','Gain %','Joint 95% CI (%)','Null','Raw p','Adj. p'],bh,[148,61,131,46,77,77],23)
para(402,'Each confidence interval (CI) uses a Bonferroni adjustment for nine contrasts. The two-sided bootstrap p-values test the stated margin. For H2, a small p-value with an interval below 1% contradicts the required advantage.',size=9.3,lead=13.5)
section(463,'Estimated gain relative to each hypothesis threshold')
xx=lambda z:235+((z+1.8)/3.6)*320
for tic in (-1.5,-1,-.5,0,.5,1,1.5):
    line(xx(tic),483,xx(tic),635,mid if tic==0 else rule,1 if tic==0 else .55)
    label(xx(tic),648,f'{tic:+.1f}' if tic else '0',8.5,'mono',mid,'center')
for j,r in enumerate(v.iloc[:6].itertuples()):
    y=495+25*j
    label(43,y+3,r.hyp+'   '+names[r.baseline],9.1)
    co={'inconclusive':blue,'supported':teal,'not supported':orange}[r.decision]
    ll,rr=[xx(p-r.margin_pct) for p in [r.lo_fwer95,r.hi_fwer95]]
    line(ll,y,rr,y,co,2)
    for x in [ll,rr]:line(x,y-4,x,y+4,co,1.2)
    c.setFillColor(HexColor(co));c.circle(xx(r.gain_pct-r.margin_pct),h-y,3.5,fill=1,stroke=0)
label(395,664,'Percentage points above or below the threshold',8.3,'reg',mid,'center')
note(686,779,'H1 inconclusive    /    H2 not supported    /    H3 not supported',
     'Only the random comparator cleared the full H2 threshold. The fixed-priority result was inconclusive. The gains over oldest-first and uncertainty-based selection fell below 1%. During clustered outages, the proposed model had higher error than its matched control.',True)
c.showPage()
page(3,'03    Model selection','How sensitive was model selection?',
     'The search used only two forward validation periods. Their mean errors received equal weight. Lower values indicate better forecasts. Widths show the number of units in the two hidden layers.')
s0=s[s.kind=='proposed'].sort_values(['width1','lr','varying_weight'])
qrows=[]
for r in s0.itertuples():
    qrows.append([f'{r.width1} / {r.width2}',f'{r.lr:.4f}',f'{r.varying_weight:.1f}',f'{r.val1:.6f}',f'{r.val2:.6f}',f'{r.mean_mae:.6f}'])
table(152,['Widths','Learn rate','Weight','Mar-Aug 2015','Sep 15-Feb 16','Mean MAE'],qrows,
    [78,77,68,105,108,104],22,highlight=np.flatnonzero(s0.selected.to_numpy()))
best=s0[s0.selected].iloc[0]
para(460,f"The highlighted setting gave the lowest validation error. The station-level loss weight controls the contribution of each destination’s error alongside the aggregate loss. Mean validation MAE ranged from {s0.mean_mae.min():.6f} to {s0.mean_mae.max():.6f} µg/m³.",size=9.6)
section(527,'Selected configuration in each model family')
qrows=[]
for r in s[s.selected].itertuples():
    qrows.append([names[r.kind],f'{r.width1} / {r.width2}',f'{r.lr:.4f}',f'{r.varying_weight:.4f}',f'{r.mean_mae:.6f}'])
table(543,['Family','Widths','Learn rate','Weight','Mean MAE'],qrows,[155,80,89,93,123],22)
para(675,'Only the proposed model varies the station-level loss weight. Other families vary the squared-weight penalty. The matched control uses the proposed model’s selected settings with the station loss disabled.',size=9.6)
para(734,'The proposed model and three other families each received 12 configurations. Each configuration used three random initializations per fold. The final year played no role in selecting settings.',size=9.6)
c.showPage()
page(4,'04    Robustness','What happened during wider outages?',
     'The transfer test withheld 24 hours at an anchor station and its five most correlated peers. These correlations came from the earlier training period. The model still received one current reading.')
table(154,mh,metrics(tr,['proposed','matched','aggregate','uncertainty','random','none']),mw,21,highlight=(0,))
note(320,392,'Transfer contradicted H3.',
     f"Relative to the matched control, mean absolute error increased by {-v.iloc[5].gain_pct:.3f}%. The simultaneous 95% interval for that increase was {interval(-v.iloc[5].hi_fwer95,-v.iloc[5].lo_fwer95,3)}%. The adjusted p-value was {v.iloc[5].p_margin_adjusted:.6f}.",True)
section(422,'Stress grid  /  improvement over the matched control')
para(441,'Each cell gives the percentage reduction in error for randomly grouped outages. Negative values indicate higher error. Unlike the transfer test, the grid does not select correlated groups.',size=9.2,lead=13.5)
grid=csv('stress').set_index('scenario')
for col,hours in enumerate(C['stress_hours']):
    label(194+107*col,488,f'{hours} h',9.6,'bold',dark,'center')
for j,m in enumerate(C['stress_sizes']):
    y=499+32*j
    label(42,y+19,f'{m} stations',9.6,'bold',dark)
    for ci,hours in enumerate(C['stress_hours']):
        val=grid.loc[f'g{m}_{hours}','improvement_vs_matched_pct']
        color=teal if val>0 else orange
        x=142+ci*107
        box(x,y,x+104,y+29,tint if val>0 else warning)
        label(x+52,y+18,f'{val:+.3f}%',10,'mono',color,'center')
section(663,'Partial reporting and the first test day')
def compact(k):
    v=row(k,'proposed');b=row(k,'matched')
    return [f'{int(v.origins):,}',f'{v.mae:.4f}',f'{b.mae:.4f}',interval(b.delta_lo,b.delta_hi)]
keys=[('partial','Partial hours only'),('expanded','All eligible hours'),('primary_skipday','Primary after day 1'),('transfer_skipday','Transfer after day 1')]
table(677,['Sample','Hours','Proposed','Matched','95% CI, difference'],[[lab]+compact(k) for k,lab in keys],[143,58,86,84,169],17.5,fs=8.7)
label(40,782,'Difference = matched MAE minus proposed MAE in µg/m³. These exploratory intervals are unadjusted.',8.6,'reg',mid)
c.showPage()
page(5,'05    Diagnostics','What drove the observed differences?',
     'Each ablation removed one input or one training component from the selected model. Positive differences indicate lower error for the complete model. These exploratory comparisons have ordinary paired intervals.')
rows=[]
for k in ['matched','uncentered','no_corr','no_forecast','no_age']:
    r=pr.loc[k]
    rows.append([names[k],f'{r.mae:.4f}',f'{r.delta_vs_proposed:+.5f}',interval(r.delta_lo,r.delta_hi,5)])
table(151,['Ablation','MAE','MAE difference','95% CI, difference'],rows,[166,84,111,179],23)
para(310,'The matched control removes the individual station losses. Dropping lagged correlation produced the largest error increase among the component removals. The age-free model had a slightly lower point estimate than the complete model.',size=9.5)
section(378,'Bootstrap block length and adjusted intervals')
rows=[]
for idx in [0,1,2,3,4,5]:
    rr=[u[u.block_days==k].iloc[idx] for k in (3,7,14)]
    rows.append([rr[0].hyp+'  '+names[rr[0].baseline]]+[interval(q.lo_fwer95,q.hi_fwer95,3) for q in rr])
table(392,['Gain in %','3 days','7 days','14 days'],rows,[150,130,130,130],21,fs=8.5)
para(559,'The decisions were unchanged at all three block lengths. For H2, compare each interval with the required 1% gain. The other hypotheses use zero as their threshold.',size=9.4,lead=13.3)
section(615,'How to interpret the results')
r=pr.loc['proposed']
para(637,f"The proposed policy increased error in {r.worse_pct:.2f}% of primary cases compared with no request. Its mean error at the originally hidden stations was {r.hidden_mae:.4f} µg/m³, versus {r.reporting_mae:.4f} µg/m³ at stations that continued reporting.",size=9.7)
para(697,'All intervals condition on the fitted models and one Beijing test year. The five masks per origin stay together in the bootstrap. Inference concerns simulated data availability within this network. It cannot establish performance in a different city.',size=9.7)
label(40,757,'Data source     Song Chen, Beijing Multi-Site Air Quality, UCI Machine Learning Repository, CC BY 4.0.',8.6,'reg',mid)
label(40,773,'https://doi.org/10.24432/C5RK5G',9,'bold',teal)
c.linkURL('https://doi.org/10.24432/C5RK5G',(40,h-778,245,h-762),relative=0)
c.showPage()
c.save()
print('Numerical snapshot SHA-256',snapshot)
