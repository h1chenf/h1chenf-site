"""把看样台的清单写成一件一行的摆法：share.py 源.json 目标.json"""
import json,sys
s=json.load(open(sys.argv[1])); f=lambda v: json.dumps(v,ensure_ascii=False)
o=['{']; keys=[k for k in s if k not in('items','shots')]
for k in keys: o.append(f' {f(k)}: {f(s[k])},')
o.append(' "items": ['); o+=['  '+f(i)+(',' if n<len(s['items'])-1 else '') for n,i in enumerate(s['items'])]; o.append(' ],')
o.append(' "shots": ['); o+=['  '+f(i)+(',' if n<len(s['shots'])-1 else '') for n,i in enumerate(s['shots'])]; o.append(' ]'); o.append('}')
t='\n'.join(o)+'\n'; assert json.loads(t)==s; open(sys.argv[2],'w').write(t); print(sys.argv[2],len(t))
