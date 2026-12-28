"""Revision and rank checks from aggregate records. No network or raw content needed."""
from pathlib import Path
from collections import defaultdict
from fractions import Fraction as F
import math,csv,statistics
root=Path(__file__).resolve().parent
dst=root/'results'
dst.mkdir(exist_ok=True)
def read(name):
    with (root/'data'/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def emit(name,rows):
    with (dst/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(float(v),'.12g') if type(v) in (float,F) else v for k,v in row.items()})
def check(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1e-8,abs_tol=1e-7),(a,b)

def external():
    orig={(r['site'],int(r['year']),int(r['budget']),r['rule']):r for r in read('site_lists')}
    groups=defaultdict(lambda:defaultdict(dict))
    columns='n later anyedit byother body selfbody otherbody both unknown_only known community_only missing_without_known residual link_only markup_only both_ops selfedit otheredit'.split()
    for r in read('body_counts'):
        v={k:int(r[k]) for k in columns}
        assert v['body']==v['selfbody']+v['otherbody']-v['both']+v['unknown_only']
        assert v['body']==v['known']+v['community_only']+v['missing_without_known']
        assert v['body']==v['residual']+v['link_only']+v['markup_only']+v['both_ops']
        assert v['known']<=v['residual']
        assert v['selfedit']<=v['selfbody']<=v['body']<=v['anyedit']<=v['n']
        assert v['otheredit']<=v['otherbody']<=v['byother']
        groups[r['site'],int(r['yr'])][int(r['score'])][int(r['posted'])]=v
    yearrows=[]; pooled=defaultdict(list)
    for (site,yr),g in groups.items():
        for k in [100,1000]:
            remaining=[k,k]
            val={a:[F(0)]*3 for a in columns}
            for score in sorted(g,reverse=True):
                allrows=g[score]
                u={a:sum(v[a] for v in allrows.values()) for a in columns}
                p=allrows.get(1,{a:0 for a in columns})
                counts=[min(remaining[0],u['n']),min(remaining[1],p['n'])]
                for j in range(2):remaining[j]-=counts[j]
                for a in columns:
                    val[a][0]+=F(counts[0]*u[a],u['n'])
                    if p['n']:val[a][1]+=F(counts[1]*p[a],p['n'])
                    val[a][2]+=F(counts[1]*u[a],u['n'])
            assert not any(remaining) and val['n']==[k,k,k]
            for j,rule in enumerate(['all','posted']):
                for a,b in [('later','upvotes'),('anyedit','edited'),('byother','other_editor')]:
                    check(val[a][j],orig[site,yr,k,rule][b])
            for a,(u,p,s) in val.items():
                yearrows.append(dict(site=site,year=yr,budget=k,outcome=a,full=u,posted=p,samescore=s,posted_minus_full=p-u,posted_minus_samescore=p-s))
                pooled[site,k,a].append((u,p,s))
    emit('edit_years',yearrows)
    out=[]
    for (site,k,a),vals in pooled.items():
        assert len(vals)==7
        u,p,s=map(sum,zip(*vals))
        dv=[v[1]-v[0] for v in vals]
        within=[v[1]-v[2] for v in vals]
        out.append(dict(site=site,budget=k,outcome=a,full=u,posted=p,samescore=s,posted_minus_full=p-u,
                   per_1000=(p-u)*1000/(7*k),posted_minus_samescore=p-s,
                   posted_wins=sum(d>0 for d in dv),ties=sum(d==0 for d in dv),
                   omit_min=sum(dv)-max(dv),omit_max=sum(dv)-min(dv),
                   within_omit_min=sum(within)-max(within),within_omit_max=sum(within)-min(within)))
    emit('edit_pooled',out)
    print('Reproduced 168 prior list outcomes, two sites, seven years, two budgets, two rules and three outcomes.')

def ranks():
    g=defaultdict(dict)
    for v in read('scores'):
        if v['site']=='stackoverflow':
            g[int(v['yr'])][int(v['prior_votes'])]=[int(v['n']),int(float(v['m']))]
    entries=[]
    for r in read('field_counts'):
        if r['source']!='mr' or r['done']!='True':continue
        assert r['confirmed']=='True'
        y=int(r['year']);score=int(r['prior_votes'])
        for j,arm in enumerate(['all','posted']):
            eligible=not j or r['posted']=='True'
            better=sum(n[j] for s,n in g[y].items() if s>score)
            equal=g[y][score][j]
            if eligible:assert equal>0
            entries.append(dict(year=y,prior_votes=score,posted=r['posted'],items=int(r['items']),rule=arm,
                eligible=eligible,best=better+1 if eligible else '',worst=better+equal if eligible else ''))
    emit('merge_rank_groups',entries)
    rows=[]
    for rec in read('trace_coverage'):
        if rec['source']!='mr':continue
        k=int(rec['budget'])
        total=F(0)
        fail=low=partial=guaranteed=0
        remaining=[v for v in entries if v['rule']==rec['rule']]
        lo=min(v['best'] for v in remaining if v['eligible'])
        for v in remaining:
            n=v['items']
            if not v['eligible']:fail+=n
            elif v['best']>k:low+=n
            elif v['worst']<=k:guaranteed+=n;total+=n
            else:
                partial+=n
                total+=F(n*(k-v['best']+1),v['worst']-v['best']+1)
        assert fail+low+partial+guaranteed==17
        check(total,rec['completed'])
        rows.append(dict(rule=rec['rule'],places=k,filtered=fail,below_cutoff=low,boundary_tie=partial,
                         guaranteed=guaranteed,expected=total,first_possible=lo))
    assert len(rows)==6
    emit('merge_diagnostics',rows)

if __name__=='__main__':
    if not __debug__:raise SystemExit('Run with assertions enabled.')
    external()
    ranks()
