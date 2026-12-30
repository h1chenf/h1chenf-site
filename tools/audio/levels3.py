"""挥刀、挨打、碎掉、落地、灼退的轻重：跟留用的打铁声、砍中、脚步排在一把尺子上（从大雨里露出来多少）。改 音量表.csv、levels.json"""
import sys,os,glob,json,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from t_lv3 import *
BODY=('0裸影','1缝腕','2裹躯','3披衣')
# 尺子上现成的几个数：打铁 100，轻刀砍中 71，重刀 86，剪线 9 到 12，跑步踩水 1 / 7 / 21 / 61
HURT=(32,45,62,78); SHAT=(45,55,68,84); LAND=(1.5,1.55,1.5,1.15)          # 落地比跑步那一下重一点；披衣本来就重，只加一成半，不然比砍中还响
def mean(S,g): return np.mean([part(s*10**(g/20),fl,cal).max() for s in S])
def solve(a):
    d,pat,w=a; S=[rd(p) for p in sorted(glob.glob(F+d+'/'+pat))]; lo,hi=-45.,6.
    for _ in range(11): g=(lo+hi)/2; lo,hi=(g,hi) if mean(S,g)<w else (lo,g)
    g=round(float(g),1); b=np.mean([10*np.log10(bands(s*10**(g/20))/fl[:,None]).max(1) for s in S],0); return d,pat,g,w,mean(S,g),np.mean([son(s,g) for s in S]),b[:7].max(),b[7:15].max(),b[15:].max(),max(20*np.log10(np.abs(s).max()) for s in S)+g
def run_of(l,i): b=BODY[i] if i<3 else '4完人壳'; S=[rd(p) for p in sorted(glob.glob(f'{F}2_脚步/{l}/{b}/run_*.wav'))]; return mean(S,L[f'{l}/{b}'])
if __name__=='__main__':
    J=[]
    for d in sorted(glob.glob(F+'6_挥刀/*')): d=d[len(F):]; J+=[(d,'light_*',22),(d,'heavy_*',32)]
    for d in sorted(glob.glob(F+'7_挨打/*/*')): d=d[len(F):]; J.append((d,'*',HURT[int(d.split('/')[-1][0])]))
    for d in sorted(glob.glob(F+'8_碎掉/*/*')): d=d[len(F):]; J.append((d,'*',SHAT[int(d.split('/')[-1][0])]))
    for d in sorted(glob.glob(F+'9_落地/*/*')): d=d[len(F):]; J.append((d,'*',run_of(d.split('/')[1],int(d.split('/')[-1][0]))*LAND[int(d.split('/')[-1][0])]))
    for d in sorted(glob.glob(F+'10_灼退/*')): J.append((d[len(F):],'*',40))
    if len(sys.argv)>1: J=[j for j in J if any(a in j[0] for a in sys.argv[1:])]
    with ProcessPoolExecutor(4) as ex: O=list(ex.map(solve,J))
    rows=[r for r in csv.reader(open(F+'音量表.csv',encoding='utf-8-sig')) if r and not any(r[0]==o[0] or r[0].startswith(o[0]+'（') for o in O)]
    NOTE={'6':'最响的一刻见 装进游戏 的表，要提前放','7':'打到在第 4 毫秒','8':'开始碎在第 4 毫秒','9':'先到的那只脚沾地在第 12 毫秒','1':'踩进光里在第 4 毫秒'}
    for d,pat,g,w,m,so,a,b,c,pk in O:
        k=d.split('_',1)[1]+('' if pat=='*' else '/'+pat[:-2]); L[k]=g; rows.append((d+('' if pat=='*' else '（'+pat[:-2]+'）'),g,NOTE[d[0]])); print(f'{k:24s} 音量{g:6.1f} 想要{w:5.1f} 雨里{m:6.1f} 宋{so:5.1f} 露头 低{a:4.0f} 中{b:4.0f} 高{c:4.0f} 峰{pk:6.1f}',flush=True)
    json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
    with open(F+'音量表.csv','w',newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(rows)
