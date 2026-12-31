"""换个东西听还站不站得住：笔记本喇叭（250 赫兹以下出不来）、只有一只喇叭（左右合成一路）。
每样照游戏里的大小放进大雨，量露出来多少，打铁声当 100，跟耳机里比，掉得多的排前头。t_speaker.py [几个一起算]"""
import sys,os,glob,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import R,part,floor,sf,np,smp,FS
from scipy.signal import butter,sosfilt
from concurrent.futures import ProcessPoolExecutor
G='/tmp/sfx/game/'; T=json.load(open(G+'sfx_table.json')); LAP=butter(4,250,'hp',fs=FS,output='sos')
WAY={'耳机':lambda x:x,'笔记本':lambda x:sosfilt(LAP,x,axis=0),'一只喇叭':lambda x:np.repeat(x.mean(1,keepdims=True),2,1)}
REF={k:floor(f(R)) for k,f in WAY.items()}
def files(p): return sorted(glob.glob(G+p))
J={}
for k in ('parry','cut','heavy'): J[k]=(files(f'hit/{k}_*'),T['hit'][k])
for k in ('light','heavy'): J['挥刀 '+k]=(files(f'swing/{k}_*'),T['swing']['db'])
for i,s in enumerate(('裸影','缝腕','裹躯','披衣')):
    J['挨打 '+s]=(files(f'hurt/{i}/*'),T['hurt']['db']); J['碎掉 '+s]=(files(f'shatter/{i}/*'),T['shatter']['db'])
    for g,n in (('wet','踩水'),('dry','踩实'),('wood','踩木板')): J[f'跑 {n} {s}']=(files(f'step/{g}/{i}/run_*'),T['step'][g][i]); J[f'落地 {n} {s}']=(files(f'step/{g}/{i}/land_*'),T['step']['land'][g][i])
for k,d in T['snip'].items(): J['剪线 '+k]=(files(f'snip/{k}_r_*'),d['db'])
for k,d in T['foes']['db'].items(): J['怪 '+k]=(files(f'foes/{k}_[0-9]*'),d)
for k,d in T['acts']['db'].items(): J['身上 '+k]=(files(f'acts/{k}_[0-9]*'),d)
for k,v in T['limbs']['by'].items():
    for g,row in v.items():
        for i,(f,d) in enumerate(row): J[f'招里 {k} {g} {i if len(row)>1 else ""}'.strip()]=(files(f'limbs/{f}_[0-9]*'),d)
def one(k):
    P,d=J[k]; assert P,k; o={w:[] for w in WAY}
    for p in P[:4]:
        x=sf.read(p,always_2d=True)[0]; x=np.repeat(x,2,1) if x.shape[1]==1 else x; x=np.pad(x,((smp(.05),smp(.2)),(0,0)))*10**(d/20)
        for w,f in WAY.items(): o[w].append(part(f(x),REF[w],10**-3/REF[w].sum()).max())
    return k,{w:float(np.mean(v)) for w,v in o.items()}
if __name__=='__main__':
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv)>1 else 4) as ex: O=dict(ex.map(one,J,chunksize=4))
    P=O['parry']; N={k:{w:v[w]/P[w]*100 for w in WAY} for k,v in O.items()}; json.dump(N,open('/tmp/sfx/out/speaker.json','w'),ensure_ascii=False)
    print('打铁声自己',{w:round(P[w]/P['耳机']*100) for w in WAY},'（耳机里当 100）；',len(N),'样')
    for w in ('笔记本','一只喇叭'):
        S=sorted(((v[w]/max(v['耳机'],.5),k,v['耳机'],v[w]) for k,v in N.items() if v['耳机']>=3)); print(w,'掉得最多的'); [print(f'   {k:22s} 耳机 {a:5.1f}  {w} {b:5.1f}  剩 {r*100:.0f}%') for r,k,a,b in S[:18]]
        print('   没掉过三成的',sum(r>=.7 for r,*_ in S),'共',len(S))
