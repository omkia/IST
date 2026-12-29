"""Reproduce the wait-study results using only the supplied reduced inputs."""
import argparse,hashlib,sys,tempfile,shutil,subprocess,csv,math
from pathlib import Path
D=Path(__file__).resolve().parent
def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--strict',action='store_true',help='Require byte-identical results including the two figure files and calculator.')
    args=ap.parse_args()
    manifest=set()
    for line in (D/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        h,f=line.split('  ',1);p=(D/f).resolve()
        if not p.is_relative_to(D) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
            raise RuntimeError('Missing or changed input '+f)
        manifest.add(f)
    print('Verified',len(manifest),'digests.',flush=True)
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        for f in manifest:
            if f.startswith('results/'):continue
            (root/f).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(D/f,root/f)
        for stem in ('study','checks','deadlines','calculator','feedback/additional','feedback/verify'):
            subprocess.run([sys.executable,'-B',str(root/(stem+'.py'))],check=True,cwd=root)
        wanted={f for f in manifest if f.startswith('results/')}
        assert wanted=={'results/'+p.name for p in (root/'results').iterdir()}
        exact=0
        for f in sorted(wanted):
            if (D/f).read_bytes()==(root/f).read_bytes():exact+=1;continue
            if args.strict:raise RuntimeError('Different bytes for '+f)
            if not f.endswith('.csv'):
                print('Inspect platform rendering for',f)
                continue
            def table(path):
                with path.open('r',encoding='utf-8',newline='') as stream:return list(csv.reader(stream))
            a,b=table(D/f),table(root/f)
            assert len(a)==len(b) and a[0]==b[0],f
            for x,y in zip(a,b):
                assert len(x)==len(y)
                for i,j in zip(x,y):
                    if i!=j:assert math.isclose(float(i),float(j),abs_tol=1e-10,rel_tol=1e-8),(f,i,j)
        print('Rebuilt',len(wanted),'files. Byte-identical:',exact)
if __name__=='__main__':run()
