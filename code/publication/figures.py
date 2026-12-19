"""Generate all figures, or one by its identifier, in PNG and vector PDF."""
import os,sys
os.environ.setdefault('SOURCE_DATE_EPOCH','1797552000')
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Rectangle
from tables import a,b,v,s,read,root,names
import numpy as np
mpl.rcParams.update({'font.size':9,'axes.labelsize':9,'axes.titlesize':10,'axes.titleweight':'bold',
 'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
 'axes.edgecolor':'#a5b6bd','text.color':'#132d40','axes.labelcolor':'#182e41','xtick.color':'#20364a',
 'ytick.color':'#20364a','axes.axisbelow':True,'grid.linewidth':.55,'grid.color':'#d8e3e9',
 'ytick.major.size':0,'xtick.major.size':2,'pdf.fonttype':42,'figure.facecolor':'white'})
blue='#0072B2';rust='#BB4800';teal='#00795D';ink='#183650';gray='#596e80'
def emit(fig,n):
    out=root/'figures'
    out.mkdir(exist_ok=True)
    for ext in ['png','pdf']:
        fig.savefig(out/f'figure_{n}.{ext}',dpi=300,bbox_inches='tight',pad_inches=.07)
    plt.close(fig)
def fig1():
    f,ax=plt.subplots(figsize=(7.25,1.68))
    ax.set(xlim=(-1.8,15.2),ylim=(-.95,3.9))
    ax.axis('off')
    for i,(label,gap) in enumerate([('A',1),('B',3),('C',6)]):
        y=2-i
        ax.text(-.13,y+.34,label,ha='right',va='center',weight='bold')
        for k in range(6):
            ok=k<6-gap
            ax.add_patch(Rectangle((k*.79,y),.73,.69,fc=blue if ok else '#e8edf2'))
            if not ok:ax.text(k*.79+.365,y+.345,'×',ha='center',va='center',color=gray)
        ax.add_patch(Rectangle((6.4,y),.73,.69,fc=teal if i==1 else '#e8edf2'))
        ax.text(6.765,y+.345,'✓' if i==1 else '×',ha='center',va='center',color='white' if i==1 else gray)
    for i,t in enumerate(['−5','−4','−3','−2','−1','0']):
        ax.text(.365+i*.79,-.45,t,ha='center',fontsize=8)
    ax.text(2.33,3.16,'Hours before decision',weight='bold',ha='center')
    ax.text(6.76,3.16,'Retrieve',weight='bold',ha='center')
    ax.text(6.76,-.45,'Current B',ha='center',color=teal)
    for i,j in [(4.85,6.22),(7.27,8.55)]:
        ax.annotate('',(j,1.35),(i,1.35),arrowprops=dict(arrowstyle='->',color=gray))
    for y,t in [(2.7,'Predict all 12 stations'),(1.39,'Score the next hour'),(.08,'Compare the same masks')]:
        ax.text(8.63,y,t,va='center',weight='bold',color=ink)
    ax.text(8.63,2.08,'Recompute current peer summaries',fontsize=8,color=gray)
    ax.text(8.63,.77,'Average absolute errors over sites',fontsize=8,color=gray)
    emit(f,1)
def fig2():
    f,ax=plt.subplots(figsize=(7,2.18))
    for (h,lr),g in s[s.kind=='proposed'].groupby(['width1','lr']):
        g=g.sort_values('varying_weight')
        ax.plot(np.arange(3),g.mean_mae,'o-' if h==32 else 's--',c=blue if lr==.001 else rust,lw=1.5,ms=5,label=f'{h} / {h//2}     {lr:.4f}')
    ax.set(xticks=range(3),xticklabels=['0.1','1','10'],xlabel='Station loss weight',ylabel='Validation MAE (µg/m³)',xlim=(-.1,2.1))
    ax.grid(axis='y')
    ax.legend(title='Widths     Rate',frameon=False,loc='center left',bbox_to_anchor=(1.02,.5),fontsize=8.6)
    emit(f,2)
def fig3():
    f,ax=plt.subplots(figsize=(7.4,2.42))
    ax.axvline(0,color=ink,lw=.9)
    labs=['H1   Matched control','H2   Random','H2   Fixed priority','H2   Oldest first','H2   Uncertainty','H3   Matched, transfer']
    for i,r in b.iloc[:6].iterrows():
        y=5-i
        c,m={'supported':(teal,'o'),'inconclusive':(blue,'s'),'not supported':(rust,'D')}[r.decision]
        ax.errorbar(r.gain_pct-r.margin_pct,y,xerr=[[r.gain_pct-r.lo_fwer95],[r.hi_fwer95-r.gain_pct]],color=c,marker=m,capsize=3,lw=1.6,ms=4.6)
    ax.set(yticks=range(6),yticklabels=labs[::-1],xlabel='MAE reduction minus the required margin (percentage points)',ylim=(-.54,5.54),xlim=(-1.65,1.55))
    ax.grid(axis='x')
    emit(f,3)
def fig4():
    f,axs=plt.subplots(1,2,figsize=(7.28,2.08),sharey=True)
    order=['none','random','uncertainty','matched','proposed','oracle','all']
    for i,(ax,metric,title) in enumerate(zip(axs,['hidden_mae','reporting_mae'],['Originally hidden','Reporting at decision time'])):
        g=a.loc['primary'].loc[order][metric].to_numpy()
        ax.scatter(g,np.arange(7)[::-1],s=22,color=blue if i==0 else rust,marker='o' if i==0 else 's')
        for x0,y in zip(g,range(6,-1,-1)):ax.text(x0+.04*np.ptp(g),y,f'{x0:.4f}',va='center',fontsize=7.5)
        ax.set(yticks=range(7),yticklabels=[names[k] for k in order[::-1]],ylim=(-.55,6.55),xlim=(min(g)-np.ptp(g)*.09,max(g)+np.ptp(g)*.41))
        ax.set_title(title,loc='left',fontsize=9)
        ax.grid(axis='y')
    f.supxlabel('Mean absolute error (µg/m³)    •    Horizontal scales differ',fontsize=8.5,y=-.112)
    emit(f,4)
def fig5():
    g=read('stress').set_index('scenario')
    z=np.array([[g.loc[f'g{i}_{j}','improvement_vs_matched_pct'] for j in (1,6,12,24)] for i in (2,3,4,6)])
    f,ax=plt.subplots(figsize=(6.45,1.94))
    cmap=LinearSegmentedColormap.from_list('signed',[rust,'#fcf9f4',blue])
    ax.imshow(z,aspect='auto',cmap=cmap,norm=TwoSlopeNorm(0,vmin=-2,vmax=2))
    for j,i in np.ndindex(z.shape):
        ax.text(i,j,f'{z[j,i]:+.3f}%',va='center',ha='center',color=ink if abs(z[j,i])<1.3 else 'white')
    ax.set(xticks=range(4),yticks=range(4),xticklabels=['1 h','6 h','12 h','24 h'],yticklabels=['2 stations','3 stations','4 stations','6 stations'])
    ax.tick_params(axis='x',labeltop=True,labelbottom=False,length=0)
    ax.spines['bottom'].set_visible(False)
    for i in np.arange(.5,3.5):ax.axvline(i,color='white',lw=2);ax.axhline(i,color='white',lw=2)
    emit(f,5)
def fig6():
    f,axs=plt.subplots(1,3,figsize=(7.25,1.73))
    for col,(idx,t) in enumerate([(0,'H1   Matched'),(3,'H2   Oldest first'),(5,'H3   Transfer')]):
        ax=axs[col]
        ax.axvline(b.iloc[idx].margin_pct,color=ink,ls=':',lw=1.1)
        for y,days in enumerate((14,7,3)):
            r=v[v.block_days==days].iloc[idx]
            ax.errorbar(r.gain_pct,y,xerr=[[r.gain_pct-r.lo_fwer95],[r.hi_fwer95-r.gain_pct]],color=blue if days==7 else gray,marker='o' if days==7 else 's',capsize=2.7,lw=1.4,ms=4.1)
        ax.set(yticks=[0,1,2],yticklabels=['14 days','7 days','3 days'] if col==0 else ['']*3,ylim=(-.48,2.5))
        ax.set_title(t,fontsize=9)
    f.supxlabel('Relative MAE reduction (%)    •    Dotted line marks the margin',fontsize=8.5,y=-.17)
    emit(f,6)
if __name__=='__main__':
    for n in (sys.argv[1:] or range(1,7)):globals()['fig'+str(n)]()
