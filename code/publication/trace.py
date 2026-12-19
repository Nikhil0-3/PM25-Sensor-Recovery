"""Trace literal numbers in the anonymous abstract and main text to locked cells or methods."""
import re,sys,math
import numpy as np
import pandas as pd
from pathlib import Path
from counts import root
sys.path.insert(0,str(root/'code'))
from common import C,seeds
from tables import read
e=read('estimates')
f=read('eligibility')
z=read('contrasts')
s=read('sweep')
panel=pd.read_csv(root/'data/processed/hourly_pm25.csv.gz',index_col=0)
protocol={
 'stations':panel.shape[1],'rows':panel.size,'observed':int(panel.count().sum()),
 'missing':int(panel.isna().sum().sum()),'start':int(panel.index[0][:4]),'end':int(panel.index[-1][:4]),
 'test_start':int(f.iloc[-1]['from'][:4]),'training_1':f.eligible[1:3].sum(),
 'training_2':f.eligible[1:4].sum(),'training_3':f.eligible[1:5].sum(),
 'forecaster_train':f.eligible[:5].sum(),'decisions':len(seeds.TEST)*f.eligible.iloc[-1],
 'test_count':f.eligible.iloc[-1],'test_days':f.days.iloc[-1],'possible':f.possible.iloc[-1],
 'partial_hours':e.loc[e.scenario.eq('partial'),'origins'].iloc[0],
 'expanded_hours':e.loc[e.scenario.eq('expanded'),'origins'].iloc[0],
 'skip_hours':e.loc[e.scenario.eq('primary_skipday'),'origins'].iloc[0],
 'coverage_percent':95,'H2_margin':z[z.hyp=='H2'].margin_pct.unique().item(),
 'duration':max(C['stress_hours']),'bootstrap':C['bootstrap'],'bootseed':seeds.BOOT,
 'masks_per_hour':len(seeds.TEST),'init_count':len(seeds.MODEL),
 'settings':len(s),'settings_per_family':len(s[s.kind=='proposed']),
 'test_seeds':' '.join(map(str,seeds.TEST)),'training_seed':seeds.TRAIN,
 'validation_seed':seeds.VALID,'uniform_return_seed':seeds.TRAIN+1,
 'initialization_seeds':' '.join(map(str,seeds.MODEL))}
pd.DataFrame(list(protocol.items()),columns=['field','value']).to_csv(root/'audit/protocol.csv',index=False)
rows=[]
src=(root/'manuscript/manuscript.md').read_text().split('## Declarations')[0]
def add(line,num,script,table,field,raw=''):
    rows.append(dict(line=line,literal=num,generator=script,source=table,field=field,raw_value=str(raw)))
def emp(line,lit,src,key,field,flip=False):
    tab={'estimates':e,'contrasts':z,'sweep':s,'stress':read('stress')}[src]
    mask=np.ones(len(tab),bool)
    for col,want in key.items():mask &= tab[col].eq(want).values
    assert mask.sum()==1,(line,key)
    r=tab.loc[mask].iloc[0]
    val=float(r[field])
    val1=-val if flip else val
    num=lit.strip('%').replace('−','-').replace(',','')
    d=len(num.split('.')[-1]) if '.' in num else 0
    assert float(f'{val1:.{d}f}')==float(num),(line,lit,field,val)
    add(line,lit,'tuning.py' if src=='sweep' else 'evaluate.py + inference.py','tables/'+src+'.csv',
        'row '+str(int(r.name)+2)+' '+field+(' (reverse sign)' if flip else ''),val)
def est(s,pol,field='mae'):return ('estimates',dict(scenario=s,policy=pol),field)
def p(pol,field='mae'):return est('primary',pol,field)
def tr(pol):return est('transfer',pol)
def co(pol,field='gain_pct',day=7,tag='primary'):return ('contrasts',dict(block_days=day,scenario=tag,baseline=pol),field)
def trio(pol):return [co(pol,x) for x in ['gain_pct','lo_fwer95','hi_fwer95']]
def tune(k,x='mean_mae'):return ('sweep',dict(kind=k,selected=True),x)
def prot(key):return (key,)
def aux(k):return [p(k,x) for x in ['delta_vs_proposed','delta_lo','delta_hi']]
def trans(rev=False):return [co('matched',x,7,'transfer')+(rev,) for x in (['gain_pct','hi_fwer95','lo_fwer95'] if rev else ['gain_pct','lo_fwer95','hi_fwer95'])]
def specs():
 return {
 9:[prot('stations'),prot('test_count'),prot('coverage_percent')],
 11:[p('proposed'),p('matched'),*trio('matched'),co('none'),prot('H2_margin'),p('proposed','worse_pct'),prot('duration'),*trans(True)],
 206:[prot(x) for x in ['rows','start','end','stations','observed','missing']],
 208:[prot(x) for x in ['duration','test_count','possible','test_days']],
 212:[prot(x) for x in ['training_1','training_2','training_3','forecaster_train','test_start','end']],
 218:[None]*11+[prot('decisions')],
 242:[tune('aggregate'),tune('proposed'),tune('aggregate','width1'),tune('aggregate','width2'),tune('aggregate','varying_weight'),tune('proposed','width1'),tune('proposed','width2'),tune('proposed','varying_weight'),tune('proposed','lr')],
 246:[tune('proposed'),('sweep',dict(kind='proposed',width1=32,lr=.0005,varying_weight=1.),'mean_mae')],
 252:[tune(k,t) for k in ('proposed','aggregate') for t in ('val1','val2')],
 256:[p('proposed'),prot('coverage_percent'),p('proposed','lo95'),p('proposed','hi95'),p('matched'),p('matched','lo95'),p('matched','hi95'),p('aggregate')],
 260:aux('matched')+trio('matched'),
 262:[p('oracle'),p('proposed','regret'),p('all')],
 272:trio('random')+[co('fixed'),co('fixed','lo_fwer95'),prot('H2_margin')],
 274:[co('oldest'),co('uncertainty'),co('oldest','hi_fwer95'),co('uncertainty','hi_fwer95'),prot('H2_margin'),co('oldest','p_margin_adjusted'),co('uncertainty','p_margin_adjusted')],
 276:trio('dime')+trio('scout')+[co('scout','p_margin'),co('scout','p_margin_adjusted')],
 278:[co(k,t) for k,t in [('random','delta'),('uncertainty','delta'),('random','delta_lo'),('random','delta_hi'),('uncertainty','delta_lo'),('uncertainty','delta_hi')]],
 282:[p('none')]+trio('none')+[p('proposed','worse_pct'),p('oracle','worse_pct')],
 284:[p(k,t) for t in ('hidden_mae','reporting_mae') for k in ('none','proposed')]+[p('matched','hidden_mae'),p('matched','reporting_mae')],
 288:[p(k,'worse_pct') for k in ['random','matched','scout']],
 292:aux('no_corr')+[p('no_age','delta_vs_proposed')+(True,)],
 296:[p('dime_abs'),p('dime')],
 304:[('stress',dict(scenario='g6_6'),'improvement_vs_matched_pct')],
 308:[prot('duration'),tr('proposed'),tr('matched'),*trans(),co('matched','p_margin_adjusted',7,'transfer'),tr('none')],
 312:[tr(k) for k in ('uncertainty','fixed','random','oracle')],
 316:[prot('partial_hours'),prot('expanded_hours'),est('expanded','proposed'),est('expanded','matched'),prot('skip_hours')],
 320:[co('oldest','hi_fwer95',n) for n in (3,7,14)]+[prot('H2_margin')]}
references=specs()
assert set(C['ages'])=={1,3,6} and C['bootstrap']==20000
for line,t in enumerate(src.splitlines(),1):
    if t.startswith(('#','<!--','**Keywords')):continue
    t=re.sub(r'\[\d+\]|(?:Table|Figure) \d+','',t).replace('20{,}000','20,000')
    nums=re.findall(r'(?<![\w.])[−-]?\d+(?:,\d{3})*(?:\.\d+)?%?',t)
    if not nums:continue
    args=references.get(line,[None]*len(nums))
    assert len(args)==len(nums),(line,nums,len(args))
    for lit,what in zip(nums,args):
        if what is not None and len(what)>1:emp(line,lit,*what)
        elif what:
            val=protocol[what[0]]
            assert float(lit.strip('%').replace(',',''))==float(val),(lit,val)
            add(line,lit,'ingest.py + publication/trace.py','audit/protocol.csv',what[0],val)
        else:
            if line==23:g,source='ingest.py','data/README_data.md'
            elif line in (136,138,140):g,source='forecast.py + features.py','code/config.yaml'
            elif line in (194,200):g,source='models.py','code/config.yaml + code/models.py'
            elif line in (216,220):g,source='tuning.py + forecast.py','tables/sweep.csv + code/config.yaml'
            elif line in (218,298):g,source='seeds.py + forecast.py','audit/protocol.csv'
            elif line in (228,230,114):g,source='inference.py + check_inference.py','tables/contrasts.csv + code/seeds.py'
            elif line in (85,236):g,source='features.py + scenarios.py','tables/stress.csv + code/config.yaml'
            else:
                assert line<202,line
                g,source='models.py + evaluate.py + inference.py','manuscript equations and definitions'
            add(line,lit,g,source,'definition, protocol setting or algebraic constant')
out=pd.DataFrame(rows)
out.to_csv(root/'audit/number_map.csv',index=False)
print('PASS',len(out),'literal numeric occurrences including settings and formula constants,',out.raw_value.ne('').sum(),'verified against computed values')

