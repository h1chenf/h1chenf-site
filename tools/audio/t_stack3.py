"""几样叠在一起：打铁声、砍中还脆不脆；架崩加上挨打怎么放才不闷；要命的那一下挨打跟碎掉一起放有多响"""
import sys,os,glob,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *; from crisp import crisp
L=json.load(open(F+'levels.json')); B4=('0裸影','1缝腕','2裹躯','3披衣')
def S(d,k,pat='*',i=0): return rd(sorted(glob.glob(F+d+'/'+pat+'.wav'))[i])*10**(L[k]/20)
def mix(*it,T=1.4):
    y=np.zeros((smp(T),2))
    for x,t,g in it: i=smp(max(t,0)); x=x[smp(max(-t,0)):]; m=min(len(x),len(y)-i); y[i:i+m]+=x[:m]*10**(g/20)
    return y
def row(n,y): c=crisp(y); print(f"{n:34s} 尖{c['sharp']:5.2f} 亮{c['bright']*100:4.0f} 闷{c['mud']*100:4.0f} 雨里{part(y,fl,cal).max():6.1f} 峰{20*np.log10(np.abs(y).max()):6.1f}")
P=S('4_架刀/戊_铁砧','架刀/戊_铁砧','parry_*'); C=S('5_砍中/丁_利','砍中/丁_利','cut_*'); H=S('5_砍中/丁_利','砍中/丁_利','heavy_*'); W=S('6_挥刀/乙_沉','挥刀/乙_沉/light','light_*'); WH=S('6_挥刀/乙_沉','挥刀/乙_沉/heavy','heavy_*'); BU=S('3_剪线/乙_线断','剪线/乙_线断','snip_r_*')
row('打铁',mix((P,.2,0))); row('轻刀砍中',mix((C,.2,0))); row('轻刀砍中＋挥刀',mix((C,.2,0),(W,.2+.004-.090,0))); row('重刀砍中',mix((H,.2,0))); row('重刀砍中＋挥刀',mix((H,.2,0),(WH,.2+.004-.139,0)))
row('架崩：打铁＋线断',mix((P,.2,0),(BU,.2+.05-.02,0)))
for i in (0,1,2,3):
    U=S(f'7_挨打/甲_闷/{B4[i]}',f'挨打/甲_闷/{B4[i]}')
    for d,g in ((0,0),(.05,-3),(.067,-4),(.083,-4),(.1,-3)): row(f'  加挨打 {B4[i]} 晚{d*1000:.0f}毫秒 {g}分贝',mix((P,.2,0),(BU,.23,0),(U,.2+d,g)))
for k in ('甲_散','乙_裂','丙_崩线'):
    for i in (0,3): U=S(f'7_挨打/甲_闷/{B4[i]}',f'挨打/甲_闷/{B4[i]}'); X=S(f'8_碎掉/{k}/{B4[i]}',f'碎掉/{k}/{B4[i]}'); row(f'要命一下 {k} {B4[i]}',mix((U,.2,-3),(X,.2,0)))
