"""把第六包打进给游戏的那一包（接在 pack5.py 后头跑）：limbs/ 主角招里的动静，滑步、断岳那一刀、肩膀那一撞、引线、醒来站起身。表里添一段 limbs：哪一样、脚底下是什么地、身上哪段壳，放哪个文件、放多大。第几格响不在这儿，在 taper/hero/data/cues.json，那是照动作算的（tools/taper/cues.py）。别的一个字节不动。"""
import sys,os,glob,json,shutil,re; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pack4 import one; from zc.limbs import LIMBS; from zc.drop import DROP; from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; P='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); LIMBS={**LIMBS,**DROP}; lv=lambda k:L[LIMBS[k][1].split('_',1)[1]]
FELL=dict(at_mps=8.,db_per_10x=24.,most_db=3.)          # 碎开时掉的刀：音量按碰地那一头每秒八米定的，慢十倍小 24 分贝，再快最多大 3
FADE=['skid','slip','fling','whirl','taut','rise']          # 长的，招停了要跟着收；短的一下由它响完
def by():
    w=L['招里']; O={k:{g:w[f'{k}_{g}'] for g in ('wet','dry','wood')} for k in ('skid','slip','slam')}; O['ram']={'any':w['ram']}
    O.update({k:{'any':[[k,lv(k)]]} for k in ('fling','whirl','yank','tug','catch','taut')}); O['rise']={'any':[[f'rise_{i}',lv(f'rise_{i}')] for i in range(4)]}
    O.update({k:{g:[[f'{k}_{g}',lv(f'{k}_{g}')]] for g in ('wet','dry','wood')} for k in ('knock','flat')}); return O          # 碎开时掉的那把刀，跟身上哪段壳没关系
def dump(T):
    s=json.dumps(T,ensure_ascii=False,indent=1); s=re.sub(r'\[\s+(-?[\d.]+),\s+"(\w+)"(?:,\s+(-?[\d.]+))?\s+\]',lambda m:f'[{m[1]}, "{m[2]}"'+(f', {m[3]}]' if m[3] else ']'),s); s=re.sub(r'\[\s+(-?[\d.]+),\s+(-?[\d.]+)(?:,\s+"(\w+)")?\s+\]',lambda m:f'[{m[1]}, {m[2]}'+(f', "{m[3]}"]' if m[3] else ']'),s); s=re.sub(r'\[\s+"(\w+)",\s+(-?[\d.]+)\s+\]',r'["\1", \2]',s); assert json.loads(s)==T; open(P+'sfx_table.json','w').write(s)
ONLY=[a for a in sys.argv[1:] if a!='table']          # 后头写 knock、flat 这样的名字，只重压那几样，别的不碰
if __name__=='__main__':
    if 'table' not in sys.argv:
        if not ONLY: shutil.rmtree(P+'limbs',ignore_errors=True); os.makedirs(P+'limbs')
        K=[k for k in LIMBS if not ONLY or any(k.startswith(a) for a in ONLY)]; J=[(p,f'{P}limbs/{k}_{i+1}.ogg') for k in K for i,p in enumerate(sorted(glob.glob(f'{F}{LIMBS[k][1]}/{k}_[0-9]*.wav')))]; assert len(J)==sum(LIMBS[k][2] for k in K),len(J)
        with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,J))
        print(len(R),'个，长短差',{r[1] for r in R},'最高峰差 %.1f 到 %.1f 分贝'%(min(r[2] for r in R),max(r[2] for r in R)),'最响那一刻挪了最多 %.1f 毫秒'%max(abs(r[4]) for r in R)); print('误差最大的',sorted(((round(r[3],1),r[0]) for r in R),reverse=True)[:5]); print('头一下前面漏出来的（占最高峰）',sorted(((round(r[5],3),r[0]) for r in R),reverse=True)[:5])
    T=json.load(open(P+'sfx_table.json')); old=json.dumps({k:v for k,v in T.items() if k!='limbs'},ensure_ascii=False); B=by(); use={e[0] for v in B.values() for r in v.values() for e in r}; assert use==set(LIMBS),use^set(LIMBS)
    T['limbs']=dict(by=B,n={k:v[2] for k,v in LIMBS.items()},pitch=.03,fade=FADE,fell=FELL); assert old==json.dumps({k:v for k,v in T.items() if k!='limbs'},ensure_ascii=False); dump(T)
    print(sum(len(f) for _,_,f in os.walk(P)),'个文件；limbs',round(sum(os.path.getsize(p) for p in glob.glob(P+'limbs/*'))/1024),'KB')
