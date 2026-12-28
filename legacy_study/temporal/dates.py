import random,calendar,datetime as dt
rng=random.Random(20260407)
days=[]
for i in range(20):
    y,m=2024+(4+i)//12,(4+i)%12+1
    for j in sorted(rng.sample(range(1,calendar.monthrange(y,m)[1]+1),2)):
        days.append(dt.date(y,m,j).isoformat())
from pathlib import Path
assert days==Path(__file__).with_name("dates.csv").read_text().splitlines()[1:]
print(len(days),"fixed dates reproduced")
