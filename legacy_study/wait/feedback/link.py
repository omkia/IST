"""Reconstruct feedback endpoints from an archive. All text output stays in the private directory."""
from pathlib import Path
import sys, csv, hashlib, random, re, json, html
from collections import defaultdict, Counter
from datetime import datetime
import xml.etree.ElementTree as ET
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import extract as e
import windows as w
BASE=['softwareengineering','codereview','sqa','devops','dba']
EXTRA=[r['site'] for r in csv.DictReader(open(HERE/'sources.csv'))]
DAY=e.DAY
def words(line):
    s=re.sub(r'@\S+','[name]',line)
    s=re.sub(r'https?://\S+','[url]',s)
    s=re.sub(r'\s+',' ',html.unescape(s))
    return s.strip()
def reconstruct(root,site,private):
    data=HERE.parent/'data' if site in BASE else HERE/'data'
    meta=next(r for r in csv.DictReader(open(data.parent/'sources.csv')) if r['site']==site)
    archive=root/(site+'.stackexchange.com.7z')
    with open(archive,'rb') as f:assert hashlib.file_digest(f,'sha1').hexdigest()==meta['sha1']
    sitepath=root/site
    source=list(csv.DictReader(open(data/(site+'.csv'))))
    q={};ans={};post=defaultdict(list)
    for r in e.records(sitepath/'Posts.xml'):
        kind=r['PostTypeId'];u=int(r.get('OwnerUserId','0'));a=int(r['Id']);t=e.stamp(r['CreationDate'])
        if kind in ('1','2') and u>0:post[u].append(t)
        if kind=='1':q[a]=(u,int(r.get('AcceptedAnswerId','0')))
        if kind=='2' and u>0:ans[a]=(u,t,int(r['ParentId']))
    hist=defaultdict(list);comments=defaultdict(list);target={}
    for r in e.records(sitepath/'Comments.xml'):
        a=int(r['PostId']);u=int(r.get('UserId','0'));t=e.stamp(r['CreationDate'])
        if u>0:hist[u].append(t)
        if a not in ans:continue
        owner,birth,_=ans[a];cid=int(r['Id'])
        if t>=e.stamp('2021-12-01'):comments[a].append((t,cid,u,r['Text']))
        if not(e.START<=t<e.END and t-birth>=365*DAY and u>0 and u!=owner and '?' in r['Text']):continue
        event=(t,cid,u,r['Text'])
        if a not in target or event[:2]<target[a][:2]:target[a]=event
    codes=sorted({ans[k][0] for k in target});random.Random(61893).shuffle(codes)
    order={u:j+1 for j,u in enumerate(codes)}
    tests={k:x for k,x in target.items() if x[0]>=e.stamp('2022-01-01')}
    edits=defaultdict(list)
    for r in e.records(sitepath/'PostHistory.xml',True):
        a=int(r['PostId'])
        if a in tests and int(r.get('UserId',0))==ans[a][0]:
            edits[a].append((e.stamp(r['CreationDate']),int(r['Id'])))
    votes=defaultdict(list)
    with open(sitepath/'Votes.xml','rb') as f:
        for line in f:
            if b'VoteTypeId="1"' not in line:continue
            r=ET.fromstring(line).attrib;a=int(r['PostId'])
            if a in tests:votes[a].append(e.stamp(r['CreationDate'])//DAY)
    raw={};out=[];keys=defaultdict(list)
    def matches(r):
        return tuple(int(r[x]) for x in ('owner','year','posted','recency','focal','action1','action7','action30','comment7','edit7','minutes'))
    for i,r in enumerate(source,1):
        if int(r['year'])>=2022:keys[matches(r)].append(i)
    for a,(t,cid,person,txt) in sorted(tests.items()):
        owner,birth,parent=ans[a];asker,chosen=q.get(parent,(0,0))
        c=sorted(comments[a]);future=[x for x in c if t<x[0]<=t+37*DAY]
        changes=[(ts,idx,owner,'[body edit]') for ts,idx in edits[a] if t<ts<=t+37*DAY]
        owner_comments=[x for x in future if x[2]==owner]
        stream=sorted(future+changes)
        acts=sorted(changes+owner_comments)
        first=acts[0][0] if acts else t+999*DAY
        hit=int(first-t<=7*DAY)
        def recent(arr):return t-max((b for b in arr if b<t),default=-10000*DAY)
        delay=recent(hist[owner]);p=int(recent(post[owner])<=365*DAY)
        local=int(any(t-30*DAY<=x[0]<t and x[2]==owner for x in c))
        sig=(order[owner],2022+int(t>=e.stamp('2023-01-01')),p,2 if delay<=30*DAY else int(delay<=365*DAY),local,int(first-t<=DAY),hit,int(first-t<=30*DAY),int(any(x[0]<=t+7*DAY for x in owner_comments)),int(any(x[0]<=t+7*DAY for x in changes)),min(43200,(first-t+59999)//60000))
        assert keys[sig],(site,sig)
        row=keys[sig].pop(0)
        if not hit:continue
        conv=[x for x in stream if x[0]<=first+30*DAY]
        back=[x for x in conv if x[0]>first and x[2]==person]
        immediate=int(bool(back) and conv[0][0]==first and conv[0][2]==owner and conv[1][0]==back[0][0] and conv[1][2]==person and sum(x[0]==back[0][0] for x in conv)==1 and not any(x[0]==t and x[1]!=cid for x in c))
        link=int(asker==person and asker>0)
        accept=int(link and chosen==a and len(votes[a])==1)
        later=int(accept and 0<votes[a][0]-first//DAY<=30)
        same=int(accept and votes[a][0]==first//DAY)
        before=int(accept and votes[a][0]<first//DAY)
        phrase=' '.join(z[3] for z in back)
        lex_pos=int(bool(re.search(r"\b(?:works? (?:now|for me|perfectly|well|great)|worked|solved|resolved|did the trick|fixed (?:it|my)|makes sense|i (?:see|understand)|got it|helped|that explains|clear now|does the trick)\b",phrase,re.I)))
        lex_neg=int(bool(re.search(r"\b(?:still|doesn.t|didn.t|won.t|fails?|not work|not clear|confused|but|however|cannot|can.t)\b",phrase,re.I)))
        token=hashlib.sha256(f'followup210:{site}:{a}:{cid}'.encode()).hexdigest()[:14]
        out.append(dict(row=row,again=int(bool(back)),direct=immediate,asker=link,accepted=accept,later=later,same_day=same,before=before,positive=lex_pos,difficulty=lex_neg))
        if back:
            entries=['P '+words(txt)]
            for ts,ident,u,body in conv:
                tag='P' if u==person else 'A' if u==owner else 'X'
                entries.append(tag+' '+words(body))
            raw[token]=dict(row=row,content=entries)
    assert sum(map(len,keys.values()))==0 and len(out)==sum(int(x['action7']) for x in source if int(x['year'])>=2022)
    private.mkdir(parents=True,exist_ok=True)
    (private/(site+'.json')).write_text(json.dumps(raw,ensure_ascii=False),encoding='utf-8')
    e.save(private/(site+'.csv'),sorted(out,key=lambda r:r['row']))
    print(site,len(tests),len(out),len(raw),'checked',flush=True)
if __name__=='__main__':
    root=Path(sys.argv[1]);private=Path(sys.argv[2])
    for site in sys.argv[3:]:
        assert site in BASE+EXTRA
        if site in EXTRA:
            e.HERE=HERE;w.ROOT=HERE
            e.reduce_site(root,site,HERE/'data')
            w.replay(root,site)
        reconstruct(root,site,private)
