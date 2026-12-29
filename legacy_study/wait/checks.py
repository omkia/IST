"""Post hoc horizon choice, adverse assumptions and numerical verification."""
from study import D, SITES, prepare, fit, predict, rules, bounds, save, METHODS
import numpy as np
import pandas as pd
import csv
from itertools import product
def main():
    a,tr,parts=prepare()
    maps,_=fit(tr)
    rows=[];detail=[];uncertain=[];mirror=[];simple=[]
    expected=pd.read_csv(D/'results/forecast.csv')
    for s in SITES:
        totals=pd.read_csv(D/'data'/(s+'_windows.csv'))
        v=totals[totals.year>=2022].sum()
        assert v.n==sum((a.site==s)&(a.year>=2022))
        assert v.after==a[(a.site==s)&(a.year>=2022)].action7.sum()
        mirror.append(dict(site=s,**{k:int(v[k]) for k in ['n','before','after','both','after_only']}))
    for label in ('temporal','transfer',*SITES):
        z=parts[label] if label in parts else a[(a.site==label)&(a.year>=2022)]
        if len(z)==0:continue
        obs=z.action7.to_numpy()
        grids={d:predict(z,maps,d) for d in [1,7,30]}
        for k in METHODS:
            # Construct cell scores a second way, with raw numerator rather than grouped means.
            rate=[]
            for g in z[k]:
                sample=tr.loc[tr[k]==g,'action7']
                rate.append((sum(sample)+20*tr.action7.mean())/(len(sample)+20))
            actual=expected[(expected.frame==label)&(expected.method==k)].iloc[0]
            assert abs(np.mean((np.array(rate)-obs)**2)-actual.brier)<1e-8
        for shrink in [0,5,20,100]:
            scores=predict(z,fit(tr,shrink)[0],7)
            for k in ('posted','recent','cross'):
                simple.append(dict(frame=label,weight=shrink,model=k,brier=np.mean((scores[k][0]-obs)**2)))
        if label not in parts:continue
        for q,c in product([0.,.25,.5,.75,1.],[.005,.02,.05,.1,.2]):
            payouts=np.stack([np.zeros(len(z))]+[q*z['action'+str(d)].to_numpy()-c*z['days'+str(d)].to_numpy() for d in [1,7,30]])
            fixed=np.argmax(payouts.mean(axis=1))
            for method in METHODS:
                exp=np.stack([np.zeros(len(z))]+[q*grids[d][method][0]-c*grids[d][method][1] for d in [1,7,30]])
                j=exp.argmax(axis=0)
                reward=payouts[j,np.arange(len(z))]
                diff=reward-payouts[fixed]
                lo,hi=(bounds(z,diff,8731) if c==.02 and q==.5 else (np.nan,np.nan))
                rows.append(dict(frame=label,q=q,c=c,method=method,now=sum(j==0),one=sum(j==1),seven=sum(j==2),thirty=sum(j==3),
                      mean=reward.mean(),best_fixed=[0,1,7,30][fixed],difference=diff.mean(),conditional_lo=lo,conditional_hi=hi))
        # Keep the reference decision fixed even when the real sufficiency differs.
        ch=rules(grids[7],z,.5,.02)
        for k in ('cross','recent','posted'):
            for alt in ('now','always','if_posted','recent','posted'):
                l=ch[k]&~ch[alt];r=ch[alt]&~ch[k]
                left=int(obs[l].sum());right=int(obs[r].sum())
                delay=float(z.days7.to_numpy()[l].sum()-z.days7.to_numpy()[r].sum())
                gap=.02*delay
                detail.append(dict(frame=label,method=k,versus=alt,wait_only=l.sum(),other_only=r.sum(),actions_only=left,other_actions=right,
                      days_diff=delay,break_even_q=gap/(left-right) if left!=right else np.nan,
                      lower=(-right-gap)/len(z),upper=(left-gap)/len(z),at_half=(.5*(left-right)-gap)/len(z)))
        for k in ('cross','recent','posted'):
            p,m=grids[7][k]
            for ass_q,actual_q in product([.25,.5,.75],[0.,.25,.5,.75,1.]):
                select=ass_q*p>.02*m
                value=select*(actual_q*obs-.02*z.days7.to_numpy())
                uncertain.append(dict(frame=label,method=k,assumed=ass_q,actual=actual_q,wait=sum(select),mean=value.mean()))
    for name,r in zip(['horizons','frontier','misspecification','windows','shrinkage'],[rows,detail,uncertain,mirror,simple]):save(name,r)
    print('Independent grouped Brier scores and reconstruction checks passed.')
if __name__=='__main__':main()
