"""Third ordering on the original grouped data. Preserve every selected prior score."""
import csv,collections
from pathlib import Path
from fractions import Fraction as F
D=Path(__file__).resolve().parent
R=D/'results'; R.mkdir(exist_ok=True)
def read(s):return list(csv.DictReader((D/(s+'.csv')).open(encoding='utf8')))
def save(name,data):
    with (R/(name+'.csv')).open('w',newline='',encoding='utf8') as fp:
        w=csv.DictWriter(fp,fieldnames=data[0],lineterminator='\n');w.writeheader()
        for row in data:w.writerow({k:format(float(v),'.12g') if isinstance(v,F) else v for k,v in row.items()})
def num(r,k):return int(float(r[k]))
def empirical(u,n):
    if n==0:assert u==0;return F()
    return F(u,n)
def run():
    parts=collections.defaultdict(list)
    for r in read('../ist_review/results/scores'):parts[r['site'],r['yr']].append(r)
    old={(r['site'],r['year']):r for r in read('../ist_review/results/comparisons') if r['budget']=='fixed' and r['outcome']=='votes'}
    assert len(parts)==len(old)==23
    out=[]
    for (site,year),t in sorted(parts.items()):
        nfull=npost=0;z=collections.Counter()
        for v in sorted(t,key=lambda r:-int(r['prior_votes'])):
            s=int(v['prior_votes'])
            n,m,u,p=[num(v,k) for k in ['n','m','u_votes','p_votes']]
            a=min(1000-nfull,n);b=min(1000-npost,m)
            c=min(a,m)
            assert 0<=c<=b and 0<=a-c<=n-m
            z['full']+=a*empirical(u,n)
            z['posted']+=b*empirical(p,m)
            z['tie']+=c*empirical(p,m)+(a-c)*empirical(u-p,n-m)
            z['full_recent']+=F(a*m,n)
            z['tie_recent']+=c
            z['full_score']+=a*s
            z['tie_score']+=(c+a-c)*s
            z['posted_score']+=b*s
            nfull+=a;npost+=b
            if npost==1000:break
        assert nfull==npost==1000 and z['full_score']==z['tie_score']>=z['posted_score']
        assert z['full_recent']<=z['tie_recent']<=1000
        assert abs(z['full']-float(old[site,year]['U']))<1e-5 and abs(z['posted']-float(old[site,year]['P']))<1e-5
        out.append(dict(site=site,year=year,**z))
    save('tie_year',out)
    pooled=[]
    for site in sorted(set(r['site'] for r in out)):
        t=[r for r in out if r['site']==site]
        tot=lambda k:sum(r[k] for r in t)
        pooled.append(dict(site=site,years=len(t),full=tot('full'),tie=tot('tie'),posted=tot('posted'),
            full_recent_per_list=tot('full_recent')/len(t),tie_recent_per_list=F(tot('tie_recent'),len(t)),
            additional=F(tot('tie_recent')-tot('full_recent'),len(t)),
            tie_vote_pct=100*(tot('tie')/tot('full')-1),
            tie_above_posted=sum(r['tie']>r['posted'] for r in t),
            tie_above_full=sum(r['tie']>r['full'] for r in t),
            tie_below_full=sum(r['tie']<r['full'] for r in t)))
    save('tie_summary',pooled)
if __name__=='__main__':run()
