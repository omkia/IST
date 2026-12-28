"""Offline grouped calculations. Only standard Python is needed for this extension."""
import csv,math
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).resolve().parent
R=D/'results'
R.mkdir(exist_ok=True)
def read(n):
    return list(csv.DictReader((D/(n+'.csv')).read_text(encoding='utf-8-sig').splitlines()))
def save(k,rows):
    with (R/(k+'.csv')).open('w',newline='',encoding='utf8') as file:
        w=csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({c:(format(float(x),'.12g') if isinstance(x,(F,float)) else x) for c,x in row.items()})
def sums(rows,n):return sum(int(z[n]) for z in rows)
inv=read('data/inventory')
com=read('data/community')
groups=['shared','unrestricted_only','restricted_only']
frame={t['stratum']:int(t['frame']) for t in read('../results/audit_frame')}
ratings=read('../audit/results/labels')
for v in inv:
    assert int(v['dated'])==sum(int(v[k]) for k in ['chosen','dated_self','dated_unknown'])
    g=v['stratum']
    if v['set']=='inventory':
        assert int(v['count'])==frame[g]
    else:
        for period in set(t['period'] for t in com):
            r=[t for t in com if t['period']==period and t['stratum']==g]
            for k in list(v)[2:]:assert sums(r,k)==int(v[k])
            target=next(t for t in ratings if t['pass']=='synthesis' and t['stratum']==g)
            for k in ('incorrect','indeterminate'):
                assert sums([t for t in r if t['flag']==k],'count')==int(target[k])
out=[]
for k in ['chosen','earlier','any_up','any_down','both']:
    fn=lambda kind,g,n: sums([t for t in inv if t['set']==kind and t['stratum']==g],n)
    for kind in ['inventory','sample']:
        e=[F(fn(kind,g,k)*frame[g],fn(kind,g,'count')) for g in groups]
        a,b=e[0]+e[1],e[0]+e[2]
        out.append(dict(set=kind,endpoint=k,full=a,posted=b,posted_minus_full_pp=(b-a)/100))
save('choices',out)
obs=[]
for period in sorted(set(t['period'] for t in com)):
    for flag in ['all','incorrect','indeterminate','other']:
        xs=[t for t in com if t['period']==period and flag in ['all',t['flag']]]
        q={k:sums(xs,k) for k in 'count chosen any_up any_down outsider benefit problem contradictory reports either'.split()}
        assert q['reports']==q['benefit']+q['problem']-q['contradictory']
        obs.append(dict(period=period,group=flag,**q))
save('experience',obs)
lab=read('data/labor')
out=[]
for v in lab:
    assert int(v['sec'])>=int(v['after'])>=int(v['edit_after'])>=int(v['corrected'])
    assert int(v['both_done'])<=min(int(v['positive']),int(v['done']))
    a={k:int(v[k]) for k in ['tickets','logs','has_later','after_logs','then_clean','both_done']}
    for k in ['sec','after','corrected','edit_after','same_person']:
        a[k+'_hours']=F(int(v[k]),3600) if v[k] else ''
    a['percent_after']=F(int(v['after'])*100,int(v['sec']))
    a['joint_per_100_logged_hours']=100*a['both_done']/a['sec_hours']
    out.append(dict(sample=v['sample'],**a))
save('work',out)
scores=[(r['yr'],r['prior_votes'],r['n'],r['m']) for r in read('../temporal/data/panel_scores')]
scores += [('2024',r['score'],r['full'],r['posted']) for r in read('../temporal/data/histogram') if r['horizon']=='recent']
lookup={}
for yr in set(int(r[0]) for r in scores):
    aa=[0,0]
    for year,score,n,m in sorted([tuple(map(int,t)) for t in scores if int(t[0])==yr],reverse=True):
        for j,t in enumerate((n,m)):
            lookup[yr,score,j]=aa[j],t
            aa[j]+=t
def prob(row,j,k):
    val,nt=[int(row[x+('_posted' if j else '')]) for x in ('best','ties')]
    if val<0:
        assert j and nt==0
        return F()
    start,n=lookup[int(row['year']),val,j]
    assert 0<nt<=n
    take=max(0,min(n,k-start))
    # No member of the best tie enters. Evaluate via combinations over the small tie subset.
    return 1-F(math.comb(n-take,nt),math.comb(n,nt))
rank=read('data/ranks')
out=[]
for mode in ['direct','thread']:
    for bugs in [0,1]:
        rs=[x for x in rank if x['mode']==mode and int(x['bug'])>=bugs]
        total=sums(rs,'n')
        assert total==int(next(v for v in lab if v['sample']==mode)['bug' if bugs else 'tickets'])
        for k in [1000,10000,100000]:
            a,b=[sum(int(r['n'])*prob(r,j,k) for r in rs) for j in (0,1)]
            out.append(dict(mode=mode,bugs_only=bugs,k=k,tickets=total,full=a,posted=b))
save('reach',out)
p=read('data/patch')
assert [r['component'] for r in p]==['6.0.0','6.1.0']
assert [int(r['changes']) for r in p]==[0,4]
for k in ['version_annotation','stale_test','mismatched_header_test']:
    assert [int(r[k]) for r in p]==[0,1]
print('Inventory, sample, worklog and source comparisons agree.')
