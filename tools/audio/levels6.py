"""第六包：同一样东西，四段壳各放多大。滑步轻的两段、沉的两段各有一套声音；断岳那一刀、肩膀那一撞四段壳共用一套，只是越沉越响。照“从大雨里露出多少”来定，写进 levels.json 的 招里 那一段。"""
import sys,glob,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_ar import *; from zc.limbs import LIMBS
F='/tmp/sfx/final/'
WANT=dict(skid=(1.6,5.5,14,34),slip=(1.2,4.2,11,26),slam=(56,62,69,78),ram=(46,52,59,68))          # 裸影、缝腕、裹躯、披衣。跑一步是 1、7、21、61，打铁是 100
def files(k): v=LIMBS[k]; return [np.pad(sf.read(p,always_2d=True)[0],((smp(.05),smp(.35)),(0,0))) for p in sorted(glob.glob(f'{F}{v[1]}/{k}_[0-9]*.wav'))]
def one6(a): k,w=a; S=files(k); assert len(S)==LIMBS[k][2],(k,len(S)); return round(gain(S,w),1)
if __name__=='__main__':
    J=[]
    for g in ('wet','dry','wood'):
        for k in ('skid','slip'): J+=[((k,g),i,f'{k}_{g}'+('_big' if i>1 else ''),WANT[k][i]) for i in range(4)]
        J+=[(('slam',g),i,f'slam_{g}',WANT['slam'][i]) for i in range(4)]
    J+=[(('ram',''),i,'ram',WANT['ram'][i]) for i in range(4)]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one6,[(j[2],j[3]) for j in J]))
    O={}
    for (kg,i,f,w),db_ in zip(J,R): O.setdefault('_'.join(q for q in kg if q),[]).append([f,db_])
    L=json.load(open(F+'levels.json')); L['招里']=O; json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
    for k,v in O.items(): print(k,v)
