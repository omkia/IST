"""Supplementary descriptive checks. See DIAGNOSTICS.md for design timing."""
from pathlib import Path
import os,duckdb,numpy as np,pandas as pd
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy')
o=Path('legacy_study/results')
db=duckdb.connect(config={'threads':4,'memory_limit':'5GB','preserve_insertion_order':False,'temp_directory':str(d/'spill')})
q=db.execute
def write(rows,n):
    t=pd.DataFrame(rows)
    t.to_csv(o/(n+'.csv'),index=False,float_format='%.11g',lineterminator='\n')
    return t
def separate(x,cols,label):
    t=x[x.y==2014].merge(x[x.y==2023],on=cols,suffixes=('0','1'),validate='one_to_one')
    t=t[(t.owners0>=20)&(t.owners1>=20)]
    w=t.owners0/t.owners0.sum();v=t.owners1/t.owners1.sum()
    b=100*t.recognized0/t.owners0;e=100*t.recognized1/t.owners1
    comp=((v-w)*(e+b)/2).sum()
    rates=((e-b)*(v+w)/2).sum()
    assert np.isclose(comp+rates,(v*e).sum()-(w*b).sum())
    return dict(design=label,cells=len(t),base_n=t.owners0.sum(),last_n=t.owners1.sum(),base_pct=(b*w).sum(),
          last_pct=(e*v).sum(),composition_pp=comp,within_pp=rates,final_at_base_weights=(w*e).sum())
def portfolios():
    tests=[separate(pd.read_csv(o/'portfolio.csv'),['bin'],'broad')]
    records=[]
    for y in (2014,2023):
        records.append(q(f"""with lastans as (select uid,{y}-max(vintage) elapsed from '{d}/answers.parquet'
                 where vintage<{y-1} and uid>0 group by uid)
            select {y} y,legacy,elapsed,count(*) owners,countif(upvotes>0) recognized
            from '{d}/owners{y}.parquet' join lastans using(uid)
            where silent and legacy<=100 and elapsed between 2 and 5 group by 1,2,3 order by 2,3""").df())
    tests.append(separate(pd.concat(records),['legacy','elapsed'],'exact_recent'))
    print(write(tests,'author_decomposition').to_string(index=False),flush=True)
def pick(t,n):
    t=t.sort_values('previous',ascending=False).reset_index(drop=True)
    t=t[(t.answers.cumsum()-t.answers)<n].copy()
    f=(n-t.answers.cumsum()+t.answers).clip(upper=t.answers)/t.answers
    assert np.isclose((t.answers*f).sum(),n)
    return dict(cutoff=t.previous.iloc[-1],tie_size=t.answers.iloc[-1],fraction=f.iloc[-1],
         prior=(t.previous*t.answers*f).sum(),votes=(t.votes*f).sum(),positive=(t.positive*f).sum(),
         gap_slots=(t.gap_slots*f).sum(),gap_votes=(t.gap_votes*f).sum())
def questions():
    screens=[];paired=[]
    q(f"""create table base as select a.*,p.parent_id qid from '{d}/answers.parquet' a
          join 'analysis/cache/posts.parquet' p on a.aid=p.post_id where uid>0 and vintage<=2021""")
    for y in range(2015,2024):
        print('diagnostic',y,flush=True)
        q(f"""create or replace temp table allans as select qid,vintage,(bits & {1<<(y-2009)})=0 gap,
            coalesce(l.pu,0) previous,coalesce(r.pu,0) pu
            from base left join '{d}/v{y-1}.parquet' l using(aid) left join '{d}/v{y}.parquet' r using(aid)
            where vintage<{y-1}""")
        table=q("""select previous,gap,count(*) answers,sum(pu) votes,countif(pu>0) positive,countif(gap) gap_slots,
            sum(if(gap,pu,0)) gap_votes from allans group by 1,2""").df()
        for policy,t in [('all',table),('posted',table[~table.gap])]:
            r=t.drop(columns='gap').groupby('previous',as_index=False).sum()
            for n in (1000,10000,100000):
                screens.append(dict(y=y,budget=n,policy=policy,eligible=t.answers.sum(),**pick(r,n)))
        cells=q("""with h as (select qid,vintage,previous,countif(gap) ng,countif(not gap) na,
            countif(gap and pu>0) rg,countif(not gap and pu>0) ra,
            sum(if(gap,pu,0)) vg,sum(if(gap,0,pu)) va
            from allans where qid>0 group by 1,2,3 having ng>0 and na>0)
            select if(grouping(previous>0)=1,'all',if(previous>0,'positive','zero')) stratum,
            count(*) cells,count(distinct qid) questions,sum(ng) answers_gap,sum(na) answers_active,
            100*avg(rg/ng) gap_pct,100*avg(ra/na) active_pct,100*avg(rg/ng-ra/na) diff_pp,
            avg(vg/ng) gap_rate,avg(va/na) active_rate
            from h group by grouping sets ((previous>0),()) order by 1""").df()
        paired.extend(dict(y=y,**row) for row in cells.to_dict('records'))
        q('drop table allans')
    print(write(paired,'matched').tail(3).to_string(index=False))
    z=write(screens,'lists')
    k=z[z.policy=='all'].merge(z[z.policy=='posted'],on=['y','budget'],suffixes=('_all','_posted'))
    k['votes_lost_pct']=100*(1-k.votes_posted/k.votes_all)
    k['positive_lost_pct']=100*(1-k.positive_posted/k.positive_all)
    print(write(k[['y','budget','votes_all','votes_posted','votes_lost_pct','positive_all','positive_posted','positive_lost_pct']],
       'coverage').query('budget==10000').round(2).to_string(index=False))
if __name__=='__main__':portfolios();questions()
