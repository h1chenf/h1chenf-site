"""让假人乱按、乱打一通以后，查每一声对不对得上。
rec_keys.py 走 文件…   引擎里乱按.gd 记下来的：半空里有没有脚步、落地是不是都有声、有没有紧挨着响两步、一路走着没声
rec_keys.py 打 文件…   引擎里乱打.gd 记下来的：砍中、架住、挨打、碎了、擦着躲开，是不是每一下都有声；没砍中没架住却响了的；碎了以后怪还出声的
后头再跟几个数字，就把那几格前后摊开看"""
import collections,json,re,sys
how=sys.argv[1]; files=[a for a in sys.argv[2:] if not a.isdigit()]; look=[int(a) for a in sys.argv[2:] if a.isdigit()]
K=dict(走='sd n did way by clip kind floor x y ground vx run dodge mv air toeL toeR heard',打='sd n mv mt by floor far clip t fall hp foe ev heard')[how].split()
R=[dict(zip(K,json.loads(l)),f=p) for p in files for l in open(p,encoding='utf-8')]; nm=lambda e: re.sub(r'_?\d+$','',e); bad=collections.defaultdict(list)
same=lambda a,b: a['sd']==b['sd'] and a['f']==b['f']
def near(i,a,b,pat): return [e for q in R[max(0,i-a):i+b+1] if same(q,R[i]) for e in q['heard'] if re.search(pat,e)]
print(len(R)//3600,'分钟，出声',sum(len(r['heard']) for r in R)); print(dict(collections.Counter(nm(e) for r in R for e in r['heard']).most_common(80)))
if how=='走':
    step=re.compile(r'(wet|dry|wood|shell)/\d/(walk|run)'); last=-99; quiet=0; land=0
    for i,r in enumerate(R):
        p=R[i-1] if i and same(R[i-1],r) else None; off=r['y']-r['ground']; st=[e for e in r['heard'] if step.match(e)]; la=[e for e in r['heard'] if '/land' in e]; land+=len(la)
        if p is None: last=-99; quiet=0
        if st and not r['floor'] and off>.12: bad['半空里有脚步'].append(i)
        if len(st)+len(la)>1: bad['同一格两声'].append(i)
        if la and i-last<4: bad['刚踩一步又落地'].append(i)
        if st and i-last<7: bad['两步隔不到七格'].append(i)
        if st or la: last=i; quiet=0
        elif r['by']=='loco' and r['floor'] and abs(r['vx'])>1 and r['dodge']<0: quiet+=1
        else: quiet=0
        if quiet==50: bad['走了五十格没脚步'].append(i)
        if p and not p['floor'] and r['floor'] and p['air']>2 and not near(i,1,1,'/land'): bad['落地没声'].append(i)
    print('落地',land,'次')
else:
    WANT={'中':(1,1,'^(cut|heavy|parry)','砍中没声'),'架':(1,1,'^parry','架住没铁声'),'挨':(1,6,'hurt|shatter','挨打没声'),'碎':(1,1,'shatter','碎了没声'),'擦':(1,1,'graze','擦着没声')}
    for i,r in enumerate(R):
        for e in r['ev']:
            if e[0] in WANT and not near(i,*WANT[e[0]][:3]): bad[WANT[e[0]][3]].append(i)
        ev=[e[0] for q in R[max(0,i-2):i+2] if same(q,r) for e in q['ev']]
        for x in r['heard']:
            if re.match('cut|heavy',x) and '中' not in ev: bad['没砍中却有砍中声'].append(i)
            if x.startswith('parry') and not set('架中')&set(ev) and not near(i,0,5,'burst'): bad['没架住却有铁声'].append(i)          # 砍在她架着的刃上也是铁声；架崩的先铁声、后线断
            if x.startswith('foe') and r['fall']>12: bad['碎了以后怪还出声'].append(i)
        d=[k for k,v in collections.Counter(nm(x) for x in r['heard']).items() if v>1]
        if d: bad['同一格同一样两声'].append(i)
    print(dict(collections.Counter(e.split(' ')[0] for r in R for e in r['ev'])))
print('都对得上' if not bad else '')
for k,v in bad.items(): print(k,len(v),v[:10])
for i in look:
    print('——',i)
    for r in R[max(0,i-8):i+6]: print(*[r[k] for k in K])
