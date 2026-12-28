"""Produce grouped frequencies for the public analytical code only after masked adjudication."""
from freeze import *
import pandas as pd
def merge():
    finalize()
    picks=pd.read_csv(d/'synthesis.tsv',sep='\t',keep_default_na=False,quoting=csv.QUOTE_NONE)
    a,b=[pd.DataFrame(read(i)[0]).add_suffix('_'+k).rename(columns={'case_'+k:'case'}) for i,k in [(1,'a'),(2,'b')]]
    x=a.merge(b,on='case',validate='one_to_one')
    same=x.status_a==x.status_b
    assert set(picks['case'])==set(x.loc[~same,'case']) and picks.status.isin(labels).all()
    assert picks.rationale.str.len().gt(15).all()
    x=x.merge(picks[['case','status','rationale']],on='case',how='left',validate='one_to_one')
    x['synthesis']=x.status.fillna(x.status_a)
    x['reason']=x.rationale.fillna('Same independent label. No separate adjudication.')
    assert (x.synthesis[same]==x.status_a[same]).all()
    x['strict']=x.status_a.where(same,'indeterminate')
    x=x.merge(pd.read_csv(d/'edits.csv'),on='case',validate='one_to_one')
    # Read the design key only after the synthesis file is complete.
    x=x.merge(pd.read_csv(d/'coordinator_only.csv'),on='case',validate='one_to_one')
    assert len(x)==180 and x.groupby('stratum').size().eq(60).all()
    x=x.sort_values('case')
    x.to_csv(d/'private_decisions.csv',index=False,encoding='utf-8-sig')
    f=x.groupby(['stratum','status_a','status_b','synthesis','strict','edited','question_edited'],as_index=False).size()
    f.to_csv(o/'joint_counts.csv',index=False,lineterminator='\n')
    t=x.groupby(['evidence_a','evidence_b','status_a','status_b'],as_index=False).size()
    t.to_csv(o/'evidence.csv',index=False,lineterminator='\n')
    h=hashlib.sha256((d/'synthesis.tsv').read_bytes()).hexdigest()
    (o/'synthesis.sha256').write_text(h+'\n',encoding='utf8')
    print(pd.crosstab(x.status_a,x.status_b))
    print(pd.crosstab(x.evidence_a,x.evidence_b))
if __name__=='__main__':merge()
