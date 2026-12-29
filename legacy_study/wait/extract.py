"""Optional offline construction. Only public, archived data. No network calls.
python extract.py SOURCE_DIRECTORY SITE [SITE ...]
Expect SITE.stackexchange.com.7z and SITE/{Posts,Comments,PostHistory}.xml for each.
"""
from pathlib import Path
from collections import defaultdict, Counter
from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta
import csv, sys, re, hashlib, random
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
DAY=86400000
def stamp(s):
    v=datetime.fromisoformat(s)-datetime(1970,1,1)
    return v.days*DAY+v.seconds*1000+v.microseconds//1000
START,END,LOCK=map(stamp,('2017-01-01','2024-01-01','2021-01-01'))
def records(path,only_edits=False):
    with open(path,'rb') as f:
        for line in f:
            if b'<row ' not in line: continue
            if only_edits and b'PostHistoryTypeId="5"' not in line: continue
            yield ET.fromstring(line).attrib
def save(p,rows):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def before(arr,t):
    j=bisect_left(arr,t)
    return arr[j-1] if j else -1000000*DAY
def after(arr,t):
    j=bisect_right(arr,t)
    return arr[j]-t if j<len(arr) else 1000000*DAY
def reduce_site(root,site,out):
    d=root/site
    archive=root/(site+'.stackexchange.com.7z')
    meta=next(r for r in csv.DictReader(open(HERE/'sources.csv',encoding='utf-8-sig')) if r['site']==site)
    assert archive.stat().st_size==int(meta['bytes'])
    with open(archive,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==meta['sha1']
    ans={}; posts=defaultdict(list); comm=defaultdict(list)
    own=defaultdict(list);edit=defaultdict(list);target={};allc=defaultdict(list)
    flow=Counter()
    for x in records(d/'Posts.xml'):
        kind=int(x['PostTypeId']);uid=int(x.get('OwnerUserId','0'));ts=stamp(x['CreationDate'])
        if kind in (1,2) and uid>0: posts[uid].append(ts)
        if kind==2:
            flow['answers']+=1
            if uid>0:ans[int(x['Id'])]=(uid,ts)
    flow['owned']=len(ans)
    for x in records(d/'Comments.xml'):
        a=int(x['PostId']);u=int(x.get('UserId','0'));t=stamp(x['CreationDate'])
        if u>0:comm[u].append(t)
        if a not in ans:continue
        owner,birth=ans[a]
        if u==owner:own[a].append(t)
        if START<=t<END+31*DAY:allc[a].append((t,u))
        if not START<=t<END:continue
        flow['comments']+=1
        if t-birth<365*DAY:continue
        flow['mature']+=1
        if u<=0 or u==owner:continue
        flow['other']+=1
        if '?' not in x['Text']:continue
        flow['punctuation']+=1
        entry=(t,int(x['Id']),x['Text'])
        if a not in target or entry[:2]<target[a][:2]:target[a]=entry
    for x in records(d/'PostHistory.xml',True):
        a=int(x['PostId'])
        if a in target and int(x.get('UserId','0'))==ans[a][0]:
            edit[a].append(stamp(x['CreationDate']))
    for idx in [posts,comm,own,edit,allc]:
        for arr in idx.values():arr.sort()
    outrows=[];flow['cases']=len(target)
    ids=sorted({ans[k][0] for k in target});random.Random(61893).shuffle(ids)
    uid_code={u:i+1 for i,u in enumerate(ids)}
    flag=re.compile(r'\b(?:clarify|clarification|explain|update|updated|obsolete|deprecated|outdated|version|still|instead|why|how|what|work|works|working|mean|example|error|fix)\b',re.I)
    for a,(t,_,text) in target.items():
        uid,birth=ans[a]; yr=(datetime(1970,1,1)+timedelta(milliseconds=t)).year
        delta=t-before(comm[uid],t)
        dc=after(own[a],t);de=after(edit[a],t)
        arr=allc[a];i=bisect_right(arr,(t,10**18))
        first=int(i<len(arr) and arr[i][0]-t<=7*DAY and arr[i][1]==uid and (i+1==len(arr) or arr[i+1][0]!=arr[i][0]))
        act=min(dc,de)
        # Keep relative delay only, rounded up to whole minutes after exact deadline checks.
        assert act>0
        delay=min(30*1440,(act+59999)//60000)
        outrows.append(dict(owner=uid_code[uid],year=yr,embargo=int(LOCK-30*DAY<=t<LOCK),
          posted=int(t-before(posts[uid],t)<=365*DAY),recency=2 if delta<=30*DAY else 1 if delta<=365*DAY else 0,
          focal=int(t-before(own[a],t)<=30*DAY),old3=int(t-birth>=1095*DAY),
          wording=int(bool(flag.search(text))),clean=int('?' in re.sub(r'https?://\S+','',text,flags=re.I)),
          next7=first,edit7=int(de<=7*DAY),comment7=int(dc<=7*DAY),action1=int(act<=DAY),
          action7=int(act<=7*DAY),action30=int(act<=30*DAY),minutes=delay))
    assert len(outrows)==len(target)
    save(out/(site+'.csv'),sorted(outrows,key=lambda v:tuple(v.values())))
    save(out/(site+'_flow.csv'),[dict(site=site,**flow)])
    print(site,dict(flow),flush=True)
if __name__=='__main__':
    for s in sys.argv[2:]:reduce_site(Path(sys.argv[1]),s,HERE/'data')
