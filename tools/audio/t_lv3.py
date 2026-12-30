"""留用的那些在雨里各有多响（宋；还有从雨里露出来多少），新的照着排队"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.rain import *; from mask import *; from mosqito.sq_metrics import loudness_zwtv
from concurrent.futures import ProcessPoolExecutor
F='/tmp/sfx/final/'; rd=lambda p:sf.read(p)[0]; L=json.load(open(F+'levels.json'))
def son(x,g=0.,T=.35): x=x[:smp(T)].mean(1)*10**(g/20); return float(loudness_zwtv(np.r_[np.zeros(1200),x]*2e-5*10**(88/20),FS,'free')[0].max())
R=at_lufs(np.load('/tmp/sfx/out/rain48/乙.npy').astype(float)[:FS*8],-30); fl=floor(R); cal=10**-3/fl.sum()
def row(a):
    d,pat,k=a; g=L[k]; S=[rd(p) for p in sorted(glob.glob(F+d+'/'+pat))][:4]; b=np.mean([10*np.log10(bands(s*10**(g/20))/fl[:,None]).max(1) for s in S],0)
    return f"{d+'/'+pat:26s} 音量{g:6.1f} 宋{np.mean([son(s,g) for s in S]):6.1f} 雨里{np.mean([part(s*10**(g/20),fl,cal).max() for s in S]):6.1f} 露头 低{b[:7].max():4.0f} 中{b[7:15].max():4.0f} 高{b[15:].max():4.0f} 峰{max(20*np.log10(np.abs(s).max()) for s in S)+g:6.1f}"
A=[('4_架刀/戊_铁砧','parry_*','架刀/戊_铁砧'),('4_架刀/丁_脆','parry_*','架刀/丁_脆'),('5_砍中/丁_利','cut_*','砍中/丁_利'),('5_砍中/丁_利','heavy_*','砍中/丁_利'),('5_砍中/甲_撕','cut_*','砍中/甲_撕'),('3_剪线/甲_剪子合上','snip_r*','剪线/甲_剪子合上'),('3_剪线/丙_绷着的线','snip_r*','剪线/丙_绷着的线'),('3_剪线/乙_线断','snip_r*','剪线/乙_线断')]+[(f'2_脚步/{l}/{b}','run_*',f'{l}/{b}') for l in ('甲_踏水','乙_踩实') for b in ('0裸影','1缝腕','2裹躯','4完人壳')]+[(f'2_脚步/{l}/{b}','walk_*',f'{l}/{b}') for l in ('甲_踏水',) for b in ('0裸影','1缝腕','2裹躯','4完人壳')]
if __name__=='__main__':
    print('雨自己',round(son(R[:FS],0.,.9),1),'宋')
    with ProcessPoolExecutor(4) as ex: [print(r,flush=True) for r in ex.map(row,A)]
