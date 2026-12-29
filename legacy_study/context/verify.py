"""Independent check by sorting each tier into score groups and consuming its budget."""
import math,collections
from tie import read,save,D,F
def capacity_bounds(base, current):
    """Sufficient strict order for every tie order, using only frozen inputs."""
    earlier = [dict(bot=int(t['bot']), posted=int(t['posted']), score=int(t['recent']))
               for t in read('../temporal/data/requests')]
    spans = []
    for sample, records in [('2024-2025', earlier), ('2026', current)]:
        targets = [t for t in records if not t['bot']]
        intervals = []
        for j in (0, 1):
            ranks = []
            for t in targets:
                if j == 1 and not t['posted']:
                    continue
                score = t['score']
                ahead = sum(pair[j] for s, pair in base.items() if s > score)
                ranks.append((ahead + 1, ahead + base[score][j]))
            intervals.append(ranks)
        for k in range(1000, 10001):
            (fmin, fmax), (pmin, pmax) = [
                (sum(b <= k for a, b in ranks), sum(a <= k for a, b in ranks))
                for ranks in intervals]
            order = 'full' if fmin > pmax else 'posted' if pmin > fmax else 'unresolved'
            if not spans or spans[-1]['sample'] != sample or spans[-1]['order'] != order:
                spans.append(dict(sample=sample, requests=len(targets), order=order, first=k, last=k))
            spans[-1]['last'] = k
            if sample == '2026' and k == 10000:
                assert (fmin, fmax, pmin, pmax) == (8, 8, 5, 6)
    assert [s['first'] for s in spans if s['last'] == 10000 and s['order'] == 'full'] == [8432, 1187]
    assert sum(s['last'] - s['first'] + 1 for s in spans) == 18002
    save('capacity_bounds', spans)

def check():
    t=[{k:int(v) for k,v in row.items()} for row in read('data/targets')]
    ref=read('results/coverage')
    freq=collections.defaultdict(dict)
    for r in read('data/frequencies'):
        freq[int(r['tag'])][int(r['score'])]=(int(r['n']),int(r['m']))
    base={int(r['score']):(int(r['full']),int(r['posted'])) for r in read('../temporal/data/histogram') if r['horizon']=='recent'}
    capacity_bounds(base, t)
    groups={}
    for tag in [0,*freq.keys()]:
        values=[]
        for hit in ([1,0] if tag else [0]):
            for sc,(a,b) in sorted(base.items(),reverse=True):
                x,y=freq[tag].get(sc,(0,0))
                n,m=(x,y) if hit else (a-x,b-y)
                if n:values.append((hit,sc,n,m))
        assert sum(r[2] for r in values)==33948150 and sum(r[3] for r in values)==12828055
        groups[tag]=values
    out=[]
    for k in (10,100,1000,10000):
        for rule in ['full','posted','tie']:
            weights={}
            for g,vals in groups.items():
                left=k
                for hit,s,n,m in vals:
                    if left<=0:break
                    if rule=='full':
                        w=F(min(n,left),n)
                        weights[g,hit,s,1]=weights[g,hit,s,0]=w
                        left-=min(n,left)
                    else:
                        if m:
                            weights[g,hit,s,1]=F(min(m,left),m)
                            left-=min(m,left)
                        if rule=='tie' and n>m and left:
                            weights[g,hit,s,0]=F(min(n-m,left),n-m)
                            left-=min(n-m,left)
                assert left==0
            for label,rows in [('all',t),('no_bot',[a for a in t if not a['bot']]),('maintenance',[a for a in t if a['maintenance']]),('nonbot_maintenance',[a for a in t if a['maintenance'] and not a['bot']])]:
                if not rows:continue
                for mode in ('fixed','key','probe'):
                    def lookup(v):
                        id,hit=(v[mode+'_id'],v[mode+'_match']) if mode!='fixed' else (0,0)
                        return weights.get((id,hit,v['score'],v['posted']),0)
                    v=sum(lookup(x) for x in rows)
                    value=next(q for q in ref if q['task']==mode and q['k']==str(k) and q['subset']==label)
                    assert math.isclose(float(value[rule]),float(v),abs_tol=1e-8)
                    out.append(dict(k=k,subset=label,rule=rule,task=mode,recomputed=v))
    print('Independent group allocations',len(out))
    save('independent',out)
    p=read('results/earlier')
    for r in p:
        if r['sample']=='calendar':
            y=next(v for v in read('../temporal/results/temporal') if v['subset']=='all' and v['k']==r['k'] and v['horizon']=='recent')
        else:
            y=next(v for v in read('../panel/results/capacity') if v['subset']=='all' and v['budget']==r['k'] and v['platform']==r['sample'])
        for key in ('posted','full'):assert math.isclose(float(r[key]),float(y[key]),abs_tol=1e-8)
    for r in read('results/tie_year'):
        a=[v for v in read('../ist_review/results/scores') if v['site']==r['site'] and v['yr']==r['year']]
        q=sorted([(int(v['prior_votes']),u,int(float(v['m'])) if u else int(v['n'])-int(float(v['m'])),int(float(v['p_votes'])) if u else int(v['u_votes'])-int(float(v['p_votes']))) for v in a for u in [0,1]],reverse=True)
        left=1000;later=0;recent=0
        for sc,u,n,m in q:
            if n>0:
                later+=min(n,left)*F(m,n);recent+=u*min(n,left);left-=min(n,left)
        assert left==0 and recent==int(r['tie_recent']) and math.isclose(float(r['tie']),float(later),abs_tol=1e-6)
    count=collections.Counter(v['answer'] for v in t)
    common,n=count.most_common(1)[0]
    top=[x for x in t if x['answer']==common]
    jan=[x for x in top if x['cluster'] in (3,4)]
    raw=read('data/duplicate_check')
    dup=read('data/visible_check')
    assert len(dup)==len(raw)==11
    for v,w in zip(raw,dup):
        assert all(v[n]==w[n] for n in ('cluster','page','items','links','bots','source_sha256'))
    assert all(int(x['both'])<=int(x['present'])<=int(x['links']) for x in dup)
    def cnt(k):return sum(int(q[k]) for q in dup)
    assert len(jan)<=cnt('links')
    z=dict(eligible=len(t),bot=sum(q['bot'] for q in t),repeated=n,projects=len({q['repository'] for q in top}),bot_repeat=sum(q['bot'] for q in top),
        jan_repeated=len(jan),jan_candidates=cnt('links'),jan_bot=cnt('bots'),jan_present=cnt('present'),jan_exact=cnt('both'),jan_raw=sum(int(r['both']) for r in raw),
        min_exact_eligible=max(0,len(jan)-(cnt('links')-cnt('both'))),distinct_answers=len(count),distinct_repositories=len({r['repository'] for r in t}))
    save('cluster_summary',[z]);print(z)
if __name__=='__main__':check()
