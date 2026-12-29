"""Reproduce the three rules, fixed and per-title, from grouped data. No live access."""
from tie import read,save,D,F
from functools import lru_cache
import math,collections,statistics,random
def main():
    H=collections.defaultdict(dict)
    for v in read('../temporal/data/histogram'):
        if v['horizon']=='recent':
            H[0][int(v['score'])]=int(v['full']),int(v['posted'])
    for v in read('data/frequencies'):
        H[int(v['tag'])][int(v['score'])]=int(v['n']),int(v['m'])
    for v in read('../temporal/data/panel_scores'):
        H[-int(v['yr'])][int(v['prior_votes'])]=int(v['n']),int(v['m'])
    # For the target's tier, store strictly higher counts and equal-score counts in each pool.
    intervals={}
    def calc(tag,hit):
        base=H[0 if tag>=0 else tag];t=H[tag]
        A=B=0
        if tag>0 and not hit:
            A=sum(n for n,m in t.values());B=sum(m for n,m in t.values())
        for s,(n,m) in sorted(base.items(),reverse=True):
            if tag>0:
                u,v=t.get(s,(0,0))
                n,m=(u,v) if hit else (n-u,m-v)
            assert 0<=m<=n
            intervals[tag,hit,s]=A,B,n,m
            A+=n;B+=m
    for tag in H:
        calc(tag,0)
        if tag>0:
            calc(tag,1)
            assert sum(n for n,m in H[tag].values())>=1000
    @lru_cache(None)
    def prob(tag,hit,score,posted,k):
        a,b,n,m=intervals[tag,hit,score]
        assert n>0 and (m if posted else n-m)>0
        def weight(i,t):
            assert t>0
            return F(max(0,min(t,k-i)),t)
        full=weight(a,n)
        filtered=weight(b,m) if posted else F()
        soft=weight(a if posted else a+m,m if posted else n-m)
        if posted:assert filtered>=soft>=full
        else:assert full>=soft>=filtered
        return full,filtered,soft
    days=read('data/flow')
    man=read('data/manifest')
    x=[{k:int(v) for k,v in t.items()} for t in read('data/targets')]
    assert len(days)==40 and sum(int(q['eligible']) for q in days)==len(x)
    for i,r in enumerate(days,1):
        assert int(r['cluster'])==i and int(r['eligible'])==sum(t['cluster']==i for t in x)
        assert int(r['hits'])==sum(int(k['n']) for k in man if int(k['cluster'])==i)
        a=[int(r[k]) for k in 'hits literal explicit valid unique eligible'.split()]
        assert sorted(a,reverse=True)==a
    assert [t['probe_id'] for t in x]==[t['key_id'] for t in x[1:]+x[:1]]
    assert [t['order'] for t in x]==list(range(1,len(x)+1))
    by_answer={}
    for v in x:
        info=v['score'],v['posted']
        assert by_answer.setdefault(v['answer'],info)==info
    def subsets():
        yield 'all',x
        for key in ('bot','early_update','maintenance','prior_repo','prior_answer','bodyless'):
            val=0 if key in ['bot','prior_repo','prior_answer'] else 1
            yield ('no_' if val==0 else '')+key,[t for t in x if t[key]==val]
        yield 'bot_only',[t for t in x if t['bot']]
        yield 'nonbot_maintenance',[t for t in x if not t['bot'] and t['maintenance']]
        yield 'nonbot_early',[t for t in x if not t['bot'] and t['early_update']]
        yield 'has_tag',[t for t in x if t['key_id']]
        for label,base in [('distinct',x),('distinct_nonbot',[v for v in x if not v['bot']])]:
            ids=set()
            yield label,[t for t in base if t['answer'] not in ids and not ids.add(t['answer'])]
        largest=collections.Counter(t['answer'] for t in x).most_common(1)[0][0]
        yield 'exclude_largest',[t for t in x if t['answer']!=largest]
    def make(v,mode,k):
        tag,hit=(0,0) if mode=='fixed' else (v[mode+'_id'],v[mode+'_match'])
        return prob(tag,hit,v['score'],v['posted'],k)
    def stats(x,k,mode,subset):
        n=len(x);p=[make(t,mode,k) for t in x]
        u,b,tie=map(sum,zip(*p))
        lost=sum(a for t,(a,b,c) in zip(x,p) if not t['posted'])
        gained=sum(b-a for t,(a,b,c) in zip(x,p) if t['posted'])
        assert b-u==gained-lost
        row=dict(subset=subset,k=k,task=mode,n=n,projects=len({v['repository'] for v in x}),answers=len({v['answer'] for v in x}),
          tag_found=sum(bool(v['key_id']) for v in x),target_in_tag=sum(v['key_match'] for v in x),full=u,posted=b,tie=tie,
          lost=lost,gained=gained,both=u-lost,change_pp=100*(b-u)/n)
        return row
    def error(rows,y):
        # Equal selection probability 4/8 within month. Zero-count blocks are retained.
        r=sum(y)/len(rows);z=collections.defaultdict(float)
        for t,val in zip(rows,y):z[t['cluster']]+=float(val-r)
        bymonth=collections.defaultdict(list)
        for d in days:bymonth[d['month']].append(z[int(d['cluster'])])
        assert len(bymonth)==10 and all(len(v)==4 for v in bymonth.values())
        var=sum(8**2*(1-4/8)*statistics.variance(v)/4 for v in bymonth.values())
        return 100*r,100*math.sqrt(var)/(2*len(rows))
    results=[];unc=[];leave=[]
    for sub,ts in subsets():
        if not ts:continue
        for k in [10,100,1000,10000]:
            for mode in ('fixed','key','probe'):
                results.append(stats(ts,k,mode,sub))
            if sub not in ['all','no_bot','maintenance','nonbot_maintenance']:continue
            base=[make(v,'fixed',k) for v in ts]
            key=[make(v,'key',k) for v in ts]
            probe=[make(v,'probe',k) for v in ts]
            for label,y in [('fixed_posted_full',[b-a for a,b,c in base]),('key_posted_full',[b-a for a,b,c in key]),
                      ('key_full_fixed_full',[a[0]-b[0] for a,b in zip(key,base)]),
                      ('key_full_probe_full',[a[0]-b[0] for a,b in zip(key,probe)])]:
                pt,se=error(ts,y)
                unc.append(dict(subset=sub,k=k,contrast=label,pp=pt,se_pp=se))
                if k in [1000,10000]:
                    for unit in ['cluster','answer','repository','month']:
                        val=collections.Counter()
                        for t,j in zip(ts,y):val[(t[unit] if unit!='month' else days[t['cluster']-1]['month'])]+=j
                        tot=sum(y)
                        leave.append(dict(subset=sub,k=k,contrast=label,omit=unit,min_delta=tot-max(val.values()),max_delta=tot-min(val.values())))
    save('coverage',results);save('uncertainty',unc);save('omissions',leave)
    old=[]
    for sample in ['GitHub','GitLab','calendar']:
        if sample=='calendar':
            items=[(0,int(t['recent']),int(t['posted'])) for t in read('../temporal/data/requests')]
        else:
            items=[(-int(t['year']),int(t['prior_votes']),int(t['posted'])) for t in read('../temporal/data/panel_items') if int(t['merged']) and (int(t['pid'][1:])<=20)==(sample=='GitHub')]
        for k in [1000,10000]:
            u,b,c=map(sum,zip(*(prob(yr,0,sc,p,k) for yr,sc,p in items)))
            old.append(dict(sample=sample,k=k,n=len(items),full=u,posted=b,tie=c))
    save('earlier',old)
    # Additional diagnostic after inspecting the 2026 concentration. Rotate only within non-Bot records.
    remaining=[t for t in x if not t['bot']]
    pairs={(int(t['order']),int(t['tag'])) for t in read('data/matches')}
    rotation=[]
    for offset in range(len(remaining)):
        lookup=[]
        for i,v in enumerate(remaining):
            tag=remaining[(i+offset)%len(remaining)]['key_id']
            flag=int((v['order'],tag) in pairs)
            if not offset:assert flag==v['key_match']
            lookup.append((tag,flag,v['score'],v['posted']))
        for k in (1000,10000):
            a,b,c=map(sum,zip(*(prob(*vals,k) for vals in lookup)))
            rotation.append(dict(shift=offset,k=k,full=a,posted=b,tie=c))
    save('rotations',rotation)
    print('2026 requests',len(x),'earlier controls',len(old),'contrasts',len(unc))
if __name__=='__main__':main()
