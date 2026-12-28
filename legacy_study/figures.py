"""Data figures, vector and high resolution, no generated images."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter,MultipleLocator
import pandas as pd,numpy as np
from pathlib import Path
p=Path(__file__).parent
d=p/'figures';d.mkdir(exist_ok=True)
o=p/'results'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'text.color':'#142b3c','axes.labelcolor':'#142b3c',
   'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'axes.edgecolor':'#758590',
   'xtick.color':'#344959','ytick.color':'#344959','xtick.major.size':0,'ytick.major.size':0,
   'pdf.fonttype':42,'axes.titleweight':'bold','axes.titlesize':10,'axes.titlepad':11})
teal='#007366';rust='#af491d';ink='#254e72'
def publish(fig,name):
    for typ in ('pdf','png'):
        fig.savefig(d/(name+'.'+typ),dpi=600,bbox_inches='tight',pad_inches=.05,facecolor='white',
             metadata={'CreationDate':None,'ModDate':None} if typ=='pdf' else {})
    plt.close(fig)
def base(ax,limit):
    ax.set_axisbelow(True);ax.grid(axis='y',color='#dbe3e7',lw=.65)
    ax.set_xlim(2013.75,2023.35);ax.set_xticks([2014,2017,2020,2023]);ax.set_ylim(0,limit)
    ax.tick_params(pad=5)
a=pd.read_csv(o/'annual.csv');l=pd.read_csv(o/'ledger.csv')
fig,axes=plt.subplots(1,2,figsize=(7.1,3.0))
fig.subplots_adjust(wspace=.35)
for ax in axes:base(ax,43 if ax==axes[0] else 3.2)
ax=axes[0];ax.set_title('A   Two measures of recognition',loc='left')
ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
for series,color,mark,ls,label in [(a.gap,teal,'o','-','Share of all answer upvotes'),(a.rec_pct,rust,'s','--','Authors receiving an upvote')]:
    ax.plot(a.y,series,color=color,marker=mark,markersize=4,lw=1.8,ls=ls,label=label)
ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(-.04,-.14),fontsize=8,handlelength=2.2)
ax=axes[1];ax.set_title('B   Upvotes in millions',loc='left')
for series,color,mark,ls,label in [(l.silent_up,teal,'o','-','All authors with a posting gap'),(l.continued_up,ink,'D',':','No return in the vote year')]:
    ax.plot(l.y,series/1e6,color=color,marker=mark,markersize=4,lw=1.8,ls=ls,label=label)
ax.legend(frameon=False,loc='upper left',bbox_to_anchor=(-.04,-.14),fontsize=8,handlelength=2.2)
publish(fig,'recognition')
v=pd.read_csv(o/'age_rates.csv')
fig,axes=plt.subplots(1,2,figsize=(7.1,3.0))
fig.subplots_adjust(wspace=.33)
for j,ax in enumerate(axes):
    ax.set_axisbelow(True);ax.grid(axis='x',color='#dbe3e7',lw=.65)
    ax.spines['bottom'].set_visible(False)
    ax.set_yticks(range(2,6),[f'{k} years' for k in range(2,6)])
    ax.set_ylim(5.5,1.5)
    ax.tick_params(pad=4)
    ax.set_title(['A   Share of identified answers','B   Upvotes per answer'][j],loc='left')
    ax.set_xlim(0,.60 if not j else .78)
    ax.xaxis.set_major_locator(MultipleLocator(.15 if not j else .2))
    if not j:ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    left,right=[v[v.y==yr].sort_values('age') for yr in (2014,2023)]
    k=['alpha','gs'][j]
    ax.hlines(left.age,left[k],right[k],color='#80939f',lw=1.5)
    ax.scatter(left[k],left.age,color=ink,s=40,marker='o',label='2014',zorder=3)
    ax.scatter(right[k],right.age,color=rust,s=38,marker='D',label='2023',zorder=3)
fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.51,-.14),frameon=False,ncol=2)
publish(fig,'vintages')
