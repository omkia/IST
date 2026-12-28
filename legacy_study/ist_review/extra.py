"""Independent synthetic claims. No post text, files supplied by users or network used as code."""
from pathlib import Path
import tempfile,subprocess,re,json,sys
from collections import namedtuple
D=Path(__file__).resolve().parent
Row=namedtuple('Row','level')
item=Row(3)
try:item.level=7
except AttributeError:pass
else:raise AssertionError
second=item._replace(level=7)
assert item.level==3 and second.level==7
class Clock:
    @property
    def level(self):return 3
try:Clock().level=7
except AttributeError:pass
else:raise AssertionError
sdk=Path('C:/Program Files/dotnet/sdk/8.0.424')
compiler=sdk/'Roslyn/bincore/csc.dll'
mscorlib=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/mscorlib.dll')
assert mscorlib.exists() and compiler.exists()
results={'python':sys.version.split()[0],'tuple_write':'AttributeError','property_write':'AttributeError','tuple_values':[item.level,second.level],'sdk':sdk.name,'compiler':subprocess.check_output(['dotnet',str(compiler),'-version'],encoding='utf8').strip()}
with tempfile.TemporaryDirectory() as w:
    for label,statement in [('declaration','using var stream = new System.IO.MemoryStream();'),('block','using (var stream = new System.IO.MemoryStream()) {}')]:
        Path(w,'Test.cs').write_text('class Check { public void Probe(){'+statement+'} }',encoding='utf8')
        for version in ('7.3','8.0'):
            a=subprocess.run(['dotnet',str(compiler),'-nologo','-noconfig','-nostdlib','-r:'+str(mscorlib),'-target:library','-langversion:'+version,'Test.cs'],cwd=w,capture_output=True,encoding='utf8',errors='replace')
            codes=re.findall(r'CS\d+',a.stdout+a.stderr)
            assert bool(a.returncode)==(label=='declaration' and version=='7.3'),(label,version,a.stdout)
            results[label+'_'+version]=codes or 'success'
print(results)
(D/'results/extra.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
