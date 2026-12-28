"""Capacity and same-score comparisons on the fixed 40-project citation panel."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator,FuncFormatter,NullLocator
D=Path(__file__).resolve().parent
R=D/'results'
R.mkdir(exist_ok=True)
def source(name):return pd.read_csv(D/'data'/(name+'.csv'))
def write(a,name):
    pd.DataFrame(a).to_csv(R/(name+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
f=source('flow')
w=source('items').merge(f[['pid','platform']],on='pid',validate='m:1')
s=source('scores').sort_values(['yr','prior_votes'],ascending=[True,False])
s['N']=s.groupby('yr').n.transform('sum')
s['u']=s.groupby('yr').n.cumsum()-s.n
s['v']=s.groupby('yr').m.cumsum()-s.m
z=w[w.merged==1].merge(s,left_on=['year','prior_votes'],right_on=['yr','prior_votes'],how='left',validate='m:1')
assert len(z)==43 and z.u.notna().all()
def probs(x,k):
    allocated=np.minimum(x.m,np.maximum(k-x.v,0))
    return {'Full':np.minimum(x.n,np.maximum(k-x.u,0))/x.n,
            'Posted':allocated/x.m.clip(lower=1)*x.posted,
            'Matched':allocated/x.n}
def calc(x,key,k,subset):
    pp=probs(x,k)
    a,b,c=(pp[t].sum() for t in ('Full','Posted','Matched'))
    return dict(platform=x.platform.iloc[0],subset=subset,budget=key,n=len(x),full=a,posted=b,matched=c,
                mix=c-a,within=b-c,delta=b-a,full_gap=pp['Full'][x.posted==0].sum(),
                gains=(pp['Posted']-pp['Full']).clip(lower=0).sum(),losses=(pp['Full']-pp['Posted']).clip(lower=0).sum())
rows=[];ranges=[];curves=[]
K=np.arange(1000,100001)
fig,axes=plt.subplots(1,2,figsize=(7.1,3.15))
plt.rcParams.update({'pdf.fonttype':42,'ps.fonttype':42})
for panel,(label,x) in enumerate(z.groupby('platform')):
    for sub,t in [('all',x),('maintenance',x[x.maintenance==1]),('early_update',x[x.early_update==1])]:
        for k in (1000,10000,100000):
            rows.append(calc(t,str(k),k,sub))
        rows.append(calc(t,'0.1%',(t.N/1000).round().astype(int),sub))
    full=np.zeros(len(K));posted=full.copy()
    for a in x.itertuples():
        full+=np.clip((K-a.u)/a.n,0,1)
        if a.posted:posted+=np.clip((K-a.v)/a.m,0,1)
    signs=np.sign(np.round(posted-full,10)).astype(int)
    starts=np.r_[0,np.flatnonzero(np.diff(signs)!=0)+1,len(K)]
    for l,h in zip(starts[:-1],starts[1:]):
        ranges.append(dict(platform=label,first=K[l],last=K[h-1],larger={0:'equal',1:'Posted',-1:'Full'}[signs[l]]))
    take=set(np.geomspace(1000,100000,500).round().astype(int))|{1000,10000,100000}
    for a in x.itertuples():
        for m in (a.u,a.u+a.n,a.v,a.v+a.m):take.update((m-1,m,m+1))
    idx=np.array(sorted(j-1000 for j in take if 1000<=j<=100000),dtype=int)
    curves.extend(dict(platform=label,k=K[j],full=full[j],posted=posted[j]) for j in idx)
    ax=axes[panel]
    ax.set_title(('A   ' if panel==0 else 'B   ')+label+'  ('+str(len(x))+' merges)',loc='left',fontweight='bold',fontsize=10,color='#162b3c',pad=10)
    for y,c,ls,m,rule in [(full,'#006c70','-','o','Full'),(posted,'#9b410b',(0,(4,2)),'s','Posted')]:
        ax.plot(K[idx],y[idx],label=rule,color=c,linestyle=ls,lw=1.65,zorder=3)
        ax.plot([1000,10000,100000],y[[0,9000,99000]],marker=m,ls='none',mfc='white',mec=c,mew=1.15,ms=4.2,clip_on=False,zorder=4)
    ax.set_xscale('log')
    ax.set_xlim(900,113000)
    ax.xaxis.set_major_locator(FixedLocator([1000,3000,10000,30000,100000]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v,i:f'{int(v/1000)}k'))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim((-0.65,21.5) if not panel else (-.11,3.33))
    ax.set_yticks([0,5,10,15,20] if not panel else [0,1,2,3])
    ax.tick_params(labelsize=8.5,colors='#233b4b',length=0,pad=4)
    ax.grid(axis='y',color='#d9e1e4',lw=.6)
    ax.axvline(10000,lw=.75,color='#bac9ce',zorder=1)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.legend(loc='upper left',fontsize=8.3,frameon=False,borderaxespad=.12)
fig.subplots_adjust(left=.085,right=.977,top=.845,bottom=.22,wspace=.22)
fig.text(.53,.04,'Annual review capacity (log scale, k = 1,000 answers)',ha='center',fontsize=9)
fig.text(.012,.54,'Expected citations covered',va='center',rotation=90,fontsize=9)
fig.savefig(R/'capacity.pdf',metadata={'CreationDate':None,'ModDate':None,'Creator':'Matplotlib'})
fig.savefig(R/'capacity.png',dpi=600)
plt.close(fig)
write(rows,'capacity')
write(ranges,'direction')
write(curves,'curve_points')
a=pd.DataFrame(rows)
assert np.allclose(a['within']+a.mix,a.delta)
assert np.allclose(a.gains-a.losses,a.delta)
baseline=pd.read_csv(R/'paired.csv')
for v in baseline[(baseline.subset=='all')].itertuples():
    b=a[(a.platform==v.platform)&(a.budget==str(v.k))&(a.subset=='all')].iloc[0]
    assert np.allclose([b.full,b.posted],[v.full,v.posted])
print(a[a.subset=='all'].round(4).to_string(index=False))
print(pd.DataFrame(ranges).to_string(index=False))
