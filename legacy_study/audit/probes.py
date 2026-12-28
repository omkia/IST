"""Synthetic fixtures only. Do not pass historical answer text into this program."""
from pathlib import Path
from collections import ChainMap
from datetime import datetime
import codecs,csv,os,sys,itertools,tempfile,re
from urllib.parse import unquote
import numpy as np
assert sys.version_info[:3]==(3,12,1) and np.__version__=='1.26.2'
os.chdir(Path(__file__).resolve().parents[2])
out=Path('legacy_study/audit/results')
rows=[]
def probe(case,claim,result):
    rows.append([case,claim,'consistent' if result else 'counterexample'])
def raises(exc,fun):
    try:fun()
    except exc:return True
    else:return False
probe('R001','Percent-decoded UTF-8 keeps the plus sign under unquote',
      unquote('x%20%E2%98%83+y')=='x ☃+y')
with tempfile.TemporaryDirectory() as td:
    dest=Path(td)/'scratch.fixture'
    dest.write_bytes(b'local')
    dest.unlink(missing_ok=True)
    again=dest.unlink(missing_ok=True)
    probe('R016','Unlink with a missing-file allowance handles presence and absence',again is None and not dest.exists())
    dest.write_bytes(b'abcdef')
    with dest.open('w',encoding='utf8'):pass
    empty=dest.stat().st_size==0
    dest.write_bytes(b'xyz')
    with dest.open('r+',encoding='utf8') as io:
        io.read(1);io.truncate(0)
    probe('R051','Opening for write or truncating to zero clears a disposable file',empty and dest.stat().st_size==0)
    modes=[]
    for mode in ('r','r+','w','w+','a','a+'):
        dest.write_text('abc',encoding='utf8')
        with dest.open(mode,encoding='utf8') as stream:
            modes.append((stream.readable(),stream.writable(),stream.tell(),dest.stat().st_size))
    probe('R177','Access flags, initial position and truncation in six text modes',
          modes==[(1,0,0,3),(1,1,0,3),(0,1,0,0),(1,1,0,0),(0,1,3,3),(1,1,3,3)])
# Only a randomly generated, synthetic environment key is inspected.
with tempfile.TemporaryDirectory() as td:
    key='LOCAL_PROBE_'+Path(td).name
    assert key not in os.environ
    try:
        absent=raises(KeyError,lambda:os.environ[key]) and os.environ.get(key,'fallback')=='fallback'
        os.environ[key]='fixture'
        probe('R026','Environment mapping distinguishes present, missing and fallback values',absent and os.environ[key]=='fixture')
    finally:os.environ.pop(key,None)
pairs=list(itertools.product(('c','d'),(12,13)))
probe('R042','Cartesian product enumerates all four pairs',pairs==[('c',12),('c',13),('d',12),('d',13)])
counts={'rose':2,'iris':7}
materialized=list(counts.values())
counts['tulip']=4
probe('R055','Materialized dictionary values are a list snapshot',materialized==[2,7] and isinstance(materialized,list))
probe('R070','Enumerating from one associates the requested indices',list(enumerate('ea',1))==[(1,'e'),(2,'a')])
left={'z':17};right={'z':88}
probe('R106','Dictionary union gives precedence to the right mapping',(left|right)['z']==88)
probe('R106','The right mapping wins for ChainMap too',ChainMap(left,right)['z']==88)
probe('R116','Disjointness detects a common hashable value',not {2,7}.isdisjoint([9,7]) and {2,7}.isdisjoint([8,3]))
parts=np.array_split(np.arange(13),5)
probe('R118','NumPy produces balanced sizes and retains order',[len(x) for x in parts]==[3,3,3,2,2] and
        list(np.concatenate(parts))==list(range(13)))
z=codecs.BOM_UTF8+b'field'
probe('R121','UTF-8 signature handling strips a leading byte order mark',z.decode('utf-8-sig')=='field' and z.decode('utf8')[0]=='\ufeff')
class Holder:
    __slots__=('location',)
h=Holder();h.location=7
probe('R133','Slots on a direct object subclass can prevent new instance keys',
      h.location==7 and not hasattr(h,'__dict__') and raises(AttributeError,lambda:setattr(h,'unused',4)))
colors=['red','blue','red']
probe('R136','Conditional construction changes each matching value',['tan' if v=='red' else v for v in colors]==['tan','blue','tan'])
pat=re.compile('id-([0-9]+)');payload='id-42 id-7'
probe('R141','A single capture yields strings while iterator entries retain full matches',
      pat.findall(payload)==['42','7'] and [m[0] for m in pat.finditer(payload)]==['id-42','id-7'])
def implicit(v):return v+0.125
probe('R147','Adding text directly to an integer raises a type error',raises(TypeError,lambda:'8'+1))
probe('R147','Every change of numeric type requires an explicit conversion',type(implicit(2)) is int)
class ReadOnly:
    @property
    def quantity(self):return 3
probe('R151','Assignment to a property without a setter raises an attribute error',
      raises(AttributeError,lambda:setattr(ReadOnly(),'quantity',2)))
stamp=datetime(2020,2,29,4,0)
probe('R175','Container display uses the representation of a datetime element',
      str(stamp)=='2020-02-29 04:00:00' and str([stamp])=='['+repr(stamp)+']')
assert len(rows)==20 and len(set(k for k,_,_ in rows))==18
with (out/'probes.csv').open('w',encoding='utf8',newline='') as h:
    w=csv.writer(h,lineterminator='\n');w.writerow(['case','operative_claim','result']);w.writerows(sorted(rows))
print(len(rows),'checks, exceptions',[(k,c) for k,c,v in rows if v=='counterexample'])
