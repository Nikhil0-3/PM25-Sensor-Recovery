"""Journal graphical abstract using the same frozen comparisons as Table 4."""
from figures import plt, ink, blue, rust, teal, gray, b, Rectangle, root
f=plt.figure(figsize=(10.8,4.32))
ax=f.add_axes([0,0,1,1])
ax.set(xlim=(0,1080),ylim=(0,432))
ax.axis('off')
def txt(x,y,t,size=11,c=ink,bold=False,ha='left'):
    ax.text(x,y,t,fontsize=size,color=c,weight='bold' if bold else 'normal',ha=ha,va='center')
def rect(x,y,w,h,color):
    ax.add_patch(Rectangle((x,y),w,h,fc=color,lw=0))
rect(0,425,1080,7,teal)
txt(32,382,'Which missing PM₂.₅ reading should return first?',22,ink,True)
txt(32,343,'Beijing   /   12 monitoring stations   /   one successful request   /   next-hour forecast',12,gray)
rect(32,317,1016,1,'#c2d1d9')
txt(32,285,'Three interrupted histories',13,ink,True)
txt(32,254,'One current value returns',11,gray)
for j,(station,gap) in enumerate(zip('ABC',(1,3,6))):
    y=196-j*42
    txt(33,y+16,station,11,ink,True)
    for i in range(6):
        c=blue if i<6-gap else '#e5ecf0'
        if i==5 and j==1:c=teal
        rect(59+i*40,y,35,32,c)
        if i>=6-gap:txt(76+i*40,y+16,'✓' if c==teal else '×',13,'white' if c==teal else gray,True,'center')
for i,k in enumerate(['−5','−4','−3','−2','−1','0']):txt(76+i*40,92,k,10,gray,False,'center')
txt(31,53,'Hours relative to selection',10,gray)
rect(339,40,1,260,'#c2d1d9')
txt(372,285,'Reduction in mean absolute error',13,ink,True)
txt(1033,285,'Simultaneous 95% interval',10,gray,False,'right')
for j,(idx,l,c) in enumerate([(8,'Against no request',teal),(0,'Against matched training',blue),(5,'Matched, clustered outages',rust)]):
    r=b.iloc[idx]
    y=227-j*57
    txt(372,y,l,11,ink)
    txt(811,y,f'{r.gain_pct:+.3f}%',15,c,True,'right')
    txt(1034,y,f'[{r.lo_fwer95:+.3f}, {r.hi_fwer95:+.3f}]%',11,gray,False,'right')
    rect(372,y-28,670,1,'#dce7ea')
txt(372,53,'Station-level training raised error during clustered outages.',11,rust,True)
for ext in ['png','pdf']:f.savefig(root/'figures'/('graphical_abstract.'+ext),dpi=300)
plt.close(f)
