from pathlib import Path
import random,calendar,csv
def draw():
    g=random.Random(138241)
    for m in range(1,11):
        days=calendar.monthrange(2026,m)[1]
        for j in sorted(g.sample(range(8),4)):
            yield f'2026-{m:02}',j+1,f'2026-{m:02}-{1+j*days//8:02}',f'2026-{m:02}-{(j+1)*days//8:02}'
def lines():return ['month,block,start,end']+[','.join(map(str,row)) for row in draw()]
if __name__=='__main__':
    f=Path(__file__).with_name('blocks.csv')
    if not f.exists():f.write_text('\n'.join(lines())+'\n',newline='\n')
    assert lines()==f.read_text().splitlines()
