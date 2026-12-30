"""定轻重：雨垫在 -30 LUFS，脚步一档一档从雨里露出来，打击压在雨上头。写出 音量表.csv 和 levels.json"""
import sys,os,glob,json,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.rain import *; from mask import *
F='/tmp/sfx/final/'; R=at_lufs(np.load('/tmp/sfx/out/rain48/乙.npy').astype(float)[:FS*8],-30); fl=floor(R)
rd=lambda p:sf.read(p)[0]; loud=lambda s:10*np.log10(np.convolve((s**2).mean(1),np.ones(2400)/2400,'same').max()+1e-12)
def snr(S,g=0.):
    b=[10*np.log10(bands(s*10**(g/20))/fl[:,None]).max(1) for s in S]; b=np.mean(b,0); return b[:7].max(),b[7:15].max(),b[15:].max()
T=['0裸影','1缝腕','2裹躯','3披衣','4完人壳']; WANT=[.9,5,12,25,45]; cal=10**-3/fl.sum(); L={}; rows=[]
for ld in ('甲_踏水','乙_踩实','丙_壳响'):
    for t,nm in enumerate(T):
        W=[rd(p) for p in sorted(glob.glob(f'{F}2_脚步/{ld}/{nm}/walk_*.wav'))]; pk=max(np.abs(s).max() for s in W); top=lambda g:np.mean([part(s*10**(g/20),fl,cal).max() for s in W[:6]]); lo,hi=-40.,-4-20*np.log10(pk)
        for _ in range(9): g=(lo+hi)/2; lo,hi=(g,hi) if top(g)<WANT[t] else (lo,g)
        a,b,c=snr(W,g); U=[rd(p) for p in sorted(glob.glob(f'{F}2_脚步/{ld}/{nm}/run_*.wav'))]; ra,rb,rc=snr(U,g); L[f'{ld}/{nm}']=round(float(g),1); w=np.zeros((smp(.4417*16+1),2)); [put(w,W[i%8]*10**(g/20),i*.4417) for i in range(16)]
        print(f'{ld} {nm} 音量 {g:6.1f} 走：低{a:5.1f} 中{b:5.1f} 高{c:5.1f} 雨里{top(g):5.1f} 响度{lufs(w):6.1f} 峰{20*np.log10(pk)+g:6.1f}  跑：低{ra:5.1f} 中{rb:5.1f} 高{rc:5.1f}',flush=True); rows.append((f'2_脚步/{ld}/{nm}',L[f'{ld}/{nm}'],'脚跟沾地在第 12 毫秒'))
for d,want,note in (('4_架刀/甲_压得住',-13,'撞上在第 4 毫秒'),('4_架刀/乙_金鸣留一口气',-13,'撞上在第 4 毫秒'),('4_架刀/丙_闷铁',-13,'撞上在第 4 毫秒'),('5_砍中/甲_撕',-15,'砍进去在第 4 毫秒'),('5_砍中/乙_泼',-15,'砍进去在第 4 毫秒'),('5_砍中/丙_闷',-15,'砍进去在第 4 毫秒'),('3_剪线/甲_剪子合上',-35,'剪断在第 200 毫秒'),('3_剪线/乙_线断',-35,'剪断在第 20 毫秒'),('3_剪线/丙_绷着的线',-35,'剪断在第 340 毫秒')):
    P=sorted(glob.glob(F+d+'/*.wav')); S=[rd(p) for p in P if 'heavy' not in p and 'snip_l' not in p]; g=want-np.mean([loud(s) for s in S]); a,b,c=snr(S,g); L[d.split('/')[1] if 0 else d[2:]]=round(float(g),1); rows.append((d,round(float(g),1),note)); print(f'{d} 音量 {g:6.1f} 低{a:5.1f} 中{b:5.1f} 高{c:5.1f} 峰{max(20*np.log10(np.abs(rd(p)).max()) for p in P)+g:6.1f}',flush=True)
for r in ('甲_细密贴耳','乙_大雨压顶','丙_站在檐下'): L['雨/'+r]=-7.; rows.insert(0,('1_雨打青石/'+r,-7.,'一直循环'))
json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
with open(F+'音量表.csv','w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f); w.writerow(('文件夹','放进游戏的音量（分贝）','备注')); w.writerows(rows)
