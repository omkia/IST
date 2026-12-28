"""Verify the frozen two-CSV snapshot before use and build missing Parquet inputs. No original data are written."""
from pathlib import Path
import os,hashlib,duckdb,sys
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache')
d.mkdir(exist_ok=True,parents=True)
q=duckdb.connect(config={'threads':4,'memory_limit':'4GB','temp_directory':str(d/'spill')}).execute
for k,size,h in [('posts',4082046525,'9a515c298a84ea8eec4b238e3ca26dbe47ca5104b82a1d68d928cde1b44fd844'),
                   ('votes',10834594960,'fb5ce3fe1668e42961f77771c7d9eef3eb5c159d359d74797e541d1b91146491')]:
    src=Path('results/nnn')/(k+'.csv')
    assert src.stat().st_size==size
    with src.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    print(k,'hash verified',flush=True)
    dst=d/(k+'.parquet')
    if not dst.exists() or '--rebuild' in sys.argv:
        q(f"""copy (select * from read_csv('{src.as_posix()}',header=true,sample_size=50000,strict_mode=true,auto_detect=true))
             to '{dst}.partial' (format parquet,compression snappy)""")
        os.replace(str(dst)+'.partial',dst)
