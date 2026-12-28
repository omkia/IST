import re,urllib.parse
def links(s):
    out=set()
    for m in re.finditer(r'(?i)(?<![\w.@-])stackoverflow\.com/(?:a|questions)/[^\s|<>\]")}\x27]+',s):
        v=urllib.parse.urlsplit('https://'+m[0].rstrip('.,;:'))
        t=v.path.strip('/').split('/')
        if v.fragment.lower().startswith('comment'):continue
        if t[0].lower()=='a' and len(t)>=2 and t[1].isdigit():
            out.add((int(t[1]),0))
        elif t[0].lower()=='questions' and len(t)>1 and t[1].isdigit():
            a=v.fragment if v.fragment.isdigit() else t[-1] if len(t)>=4 and t[-1].isdigit() else ''
            if a and a!=t[1] and not v.fragment.lower().startswith('answer-'):out.add((int(a),int(t[1])))
    return out
test_domain='stackoverflow.com'
assert links('//'+test_domain+'/a/120/3')=={(120,0)}
assert links('https://'+test_domain+'/questions/7/x/62#62')=={(62,7)}
assert not links('//meta.'+test_domain+'/a/12 https://'+test_domain+'/questions/6/x#comment31_17')
