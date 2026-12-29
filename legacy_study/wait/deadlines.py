"""Additional decision comparison and vector figure, rendered directly from the released observations."""
import os
os.environ['SOURCE_DATE_EPOCH']='1704067200'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from study import D,prepare,predict,fit,rules,save,bounds,np,pd
def main():
    a,tr,parts=prepare()
    maps,_=fit(tr)
    limits=[];summary=[];curves=[]
    frames=['temporal','transfer']
    for label in frames+list(a.site.unique()):
        z=parts[label] if label in parts else a[(a.site==label)&(a.year>=2022)]
        if len(z)==0:continue
        for i,j in [(0,1),(1,7),(7,30)]:
            n=z['action'+str(j)].sum()-(z['action'+str(i)].sum() if i else 0)
            days=z['days'+str(j)].sum()-(z['days'+str(i)].sum() if i else 0)
            limits.append(dict(frame=label,start=i,end=j,n=len(z),extra_actions=n,extra_days=days,max_cost_if_all=n/days,max_cost_at_half=.5*n/days))
        if label not in parts:continue
        cross=rules(predict(z,maps,7),z,.5,.02)['cross']
        ref=z.action1.to_numpy()*.5-z.days1.to_numpy()*.02
        for k,include,d in [('immediate',False,1),('one',True,1),('week',True,7),('selective',cross,7),('month',True,30)]:
            prob=z['action'+str(d)].to_numpy()*include
            w=z['days'+str(d)].to_numpy()*include
            delta=ref-(prob*.5-.02*w)
            low,high=bounds(z,delta,34182)
            summary.append(dict(frame=label,policy=k,events=int(prob.sum()),days=w.sum(),value=np.mean(.5*prob-.02*w),one_minus_policy=delta.mean(),low=low,high=high))
            for q in [0,.5,1.]:
                curves.append(dict(frame=label,policy=k,q=q,value_per_100=np.mean(q*prob-.02*w)*100))
    save('deadlines',limits);save('extras',summary);save('figure_values',curves)
    plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
    fig,(left,right)=plt.subplots(1,2,figsize=(8.25,3.55))
    fig.subplots_adjust(left=.085,right=.98,bottom=.22,top=.825,wspace=.31)
    navy,teal,rust,silver='#173855','#087765','#AA4F24','#536774'
    for ax in [left,right]:
        ax.set_axisbelow(True);ax.grid(axis='y',color='#d9e3e5',lw=.6)
        ax.tick_params(length=3,color=silver,pad=4)
        for side in ['bottom','left']:ax.spines[side].set_color(silver)
    left.set_title('A   Observed author activity',loc='left',pad=11,weight='bold',color=navy,fontsize=10)
    for frame,col,ls,name in [('temporal',navy,'-','Later years'),('transfer',teal,'--','Other sites')]:
        z=parts[frame]
        m=np.sort(z.minutes[z.action7==1].to_numpy()/1440)
        left.step([0,*m,7],np.r_[0,np.arange(1,len(m)+1),len(m)]/len(z),where='post',color=col,ls=ls,lw=2,label=name)
    left.set(xlim=(0,7),ylim=(0,None),xticks=[0,1,2,3,4,5,6,7],xlabel='Days since the index comment',ylabel='Cases with owner activity')
    left.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    left.legend(loc='lower right',frameon=False,fontsize=8)
    right.set_title('B   Simulated value in later years',loc='left',pad=11,weight='bold',color=navy,fontsize=10)
    for k,color,ls,lab in [('one',navy,'-','One day'),('week',rust,'--','Seven days'),('selective',teal,'-.','Selective week')]:
        p=[v['value_per_100'] for v in curves if v['frame']=='temporal' and v['policy']==k]
        right.plot([0,.5,1],p,lw=1.9,c=color,ls=ls,label=lab)
    right.axhline(0,color=silver,lw=.8);right.set(xlim=(0,1),ylim=(-13,26),xlabel='Assumed sufficiency of a timely action',ylabel='Review equivalents per 100 cases')
    right.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    right.legend(loc='upper left',frameon=False,fontsize=8)
    for ext in ('pdf','png'):fig.savefig(D/'results'/('waiting.'+ext),dpi=320,metadata={'Creator':'Matplotlib'} if ext=='pdf' else {'Software':'Matplotlib'})
    plt.close(fig)
if __name__=='__main__':main()
