"""Join the saved metadata to the paper's existing local snapshot. Run from the repository root."""
from pathlib import Path
import pandas as pd,duckdb,re,json,urllib.parse,sys
D=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
root=Path(sys.argv[2]).resolve().as_posix().replace("'","''")
out=D/'data'
out.mkdir(exist_ok=True)
from link_parser import links
events=[];id_rows=[];pages=[];flow=[]
for i in range(1,41):
    pid=f'P{i:02d}'
    d=json.loads((cache/(pid+'.json')).read_bytes())
    assert d['complete'] and pid==d['pid'],pid
    pages.extend(dict(pid=pid,**v) for v in d['pages'])
    base={k:d[k] for k in ['pid','platform','project','host']}
    flow.append(dict(**base,hits=len(d['items'])))
    for x in d['items']:
        stamp=x['created'];year=int(stamp[:4])
        if not (x['literal'] and 2015<=year<=2023):continue
        aidset=links(' '.join(x['refs']))
        for aid,q in sorted(aidset):
            if 0<aid<2**31 and 0<=q<2**31:id_rows.append((len(events),aid,q))
        gh=d['platform']=='GitHub'
        merged=(x['merged'] is not None if gh else x['state']=='merged')
        if x['merged']:
            lag=(pd.Timestamp(x['merged'])-pd.Timestamp(stamp)).total_seconds()/86400
            assert lag>=0
            within30=int(lag<=30)
            locked=int(bool(x['updated']) and pd.Timestamp(x['updated'])<=pd.Timestamp(x['merged'])+pd.Timedelta(days=1))
        else:
            lag=None;within30=None if merged else 0;locked=None
        sec=x['seconds']
        if sec is not None:assert sec>=0
        events.append(dict(source=pid,key=x['key'],stamp=stamp,place='request',year=year,
              merged=int(merged),days=lag,within30=within30,early_update=locked,closed=int(x['state']=='closed' and not merged),
              maintenance=int(x['title_match'] or x['label_match']),title=int(x['title_match']),
              time_field='absent' if sec is None else 'zero' if sec==0 else 'positive'))
e=pd.DataFrame(events)
raw=pd.DataFrame(id_rows,columns=['idx','aid','q']).join(e,on='idx')
conn=duckdb.connect(config={'threads':4,'memory_limit':'3GB'})
conn.register('cand',raw)
g=conn.sql(f"""select c.*,a.uid,a.born,h.parent_id,h.post_type_id,
      (a.bits & (1::bigint << (c.year-2009)))>0 posted, c.q=0 or c.q=h.parent_id okparent,
      a.born < make_date(c.year-1,1,1) older
      from cand c left join '{root}/posts.parquet' h on h.post_id=c.aid
      left join '{root}/legacy/answers.parquet' a using(aid)""").df()
assert len(g)==len(raw)
g=g.sort_values(['source','key','stamp','aid','q']).drop_duplicates(['source','key','aid','place','stamp','q'])
g['valid']=((g.post_type_id==2)&g.okparent).fillna(False)
g['eligible']=(g.valid & g.older & (g.uid>0)).fillna(False)
g['known_when']=(pd.to_datetime(g.stamp,utc=True,format='mixed').dt.tz_localize(None)>=g.born).fillna(False)
g['nvalid']=g.aid.where(g.valid).groupby([g.source,g.key]).transform('nunique')
# Unique linked items with exactly one valid answer, first mention in the record.
h=g[g.valid].drop_duplicates(['source','key','aid'])
z=h[(h.nvalid==1)&h.eligible].copy()
assert z.known_when.all()
# Prior votes from the previous full year. Recalculate ownership and scores from the independent direct tables.
conn.register('z',z)
scores=conn.sql(" union all ".join(f"select z.aid,z.year,coalesce(v.pu,0) prior_votes from z left join '{root}/legacy/v{y-1}.parquet' v using(aid) where z.year={y}" for y in range(2015,2024))).df().drop_duplicates()
z=z.merge(scores,on=['aid','year'],validate='m:1')
assert not z.duplicated(['source','key']).any()

z=z.sort_values(['stamp','source','key']).reset_index(drop=True)
z['row']=z.index+1
z['answer']=pd.factorize(z.aid)[0]+1
z['posted']=z.posted.astype(int)
z.to_csv(cache/'matched_private.csv',index=False)
cols='row source year answer prior_votes posted merged closed days within30 early_update maintenance title time_field'.split()
z[cols].round({'days':2}).rename(columns={'source':'pid'}).to_csv(out/'items.csv',index=False,lineterminator='\n')
for row in flow:
    pid=row['pid'];f=e[e.source==pid];s=g[g.source==pid];b=z[z.source==pid]
    v=s[s.valid]
    row.update(literal=len(f),explicit=s.key.nunique(),valid=v.key.nunique(),unique=v[v.nvalid==1].key.nunique(),
      eligible=len(b),answers=b.aid.nunique(),merged=b.merged.sum(),dated=b.days.count(),
      hit_absent=f.time_field.eq('absent').sum(),hit_zero=f.time_field.eq('zero').sum(),hit_positive=f.time_field.eq('positive').sum())
fl=pd.DataFrame(flow)
fl.to_csv(out/'flow.csv',index=False)
pd.DataFrame(pages).to_csv(out/'manifest.csv',index=False)
scorefile=Path(sys.argv[3])
t=pd.read_csv(scorefile)
t=t[t.site=='stackoverflow'][['yr','prior_votes','n','m']].astype(int)
t.to_csv(out/'scores.csv',index=False)
print(fl.groupby('platform').sum(numeric_only=True).T)
print(z.groupby(['source','time_field'])[['merged','days','maintenance','posted']].agg({'merged':['size','sum'],'days':'count','maintenance':'sum','posted':'sum'}))
print('Merged maintenance',z[(z.merged==1)&(z.maintenance==1)].groupby('source').size().to_dict())
