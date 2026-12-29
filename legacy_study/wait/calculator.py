"""Build a self-contained calculator using the development data only."""
import json
from study import D,prepare,fit
def build():
    _,tr,_=prepare()
    _,cells=fit(tr)
    rates={str(v['horizon'])+'-'+v['method']+'-'+str(v['cell']):[int(v['n']),float(v['pred']),float(v['days'])] for v in cells}
    template=(D/'template.html').read_text(encoding='utf-8')
    content=template.replace('DATA_HERE',json.dumps(rates,separators=(',',':'),sort_keys=True))
    (D/'results'/'calculator.html').write_text(content,encoding='utf-8',newline='\n')
if __name__=='__main__':build()
