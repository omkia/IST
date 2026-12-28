"""Verify the transcribed browser measurements, not a second browser experiment."""
from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parent
x=pd.read_csv(p/'results/browser.csv').set_index(['run','condition'])
assert x.index.is_unique and len(x)==21
assert x.loc['initial'].equals(x.loc['rerun'])
for run in ('initial','rerun','control'):
    q=x.loc[run]
    for name,value in [('tall',-22),('equal',0),('short',10)]:
        z=q.loc[name]
        assert z.top_gap==z.bottom_gap==value==(z.parent_height-z.child_height)/2
    for name in ['narrow_long','narrow_short','padded_long','padded_short']:
        z=q.loc[name]
        long=name.endswith('long')
        assert (z.scroll_width>z.client_width)==(long and run!='control')
        assert (z.child_scroll_width>z.child_offset_width)==(long and run=='control')
print('Repeated browser observations agree. Both long inline cases missed and both block controls detected.')
