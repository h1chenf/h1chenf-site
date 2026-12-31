"""画好的五间走一趟录下来的（先跑 引擎里走五间.gd）：每一秒四周多响、脚步露出多少、火声多大，换房间那一下有没有忽然小下去。rec_five.py 目录"""
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import resample_poly
D=sys.argv[1]; FS=48000
def rd(k): x,fs=sf.read(f'{D}/五间_{k}.wav'); return x if fs==FS else resample_poly(x,FS//300,fs//300,axis=0)
A,R,M,F=[rd(k) for k in ('all','around','me','flame')]; n=min(map(len,(A,R,M,F))); A,R,M,F=[x[:n] for x in (A,R,M,F)]
ev=json.load(open(f'{D}/五间.json')); met=pl.Meter(FS,block_size=.4); db=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
def L(x):
    try: return met.integrated_loudness(x)
    except Exception: return np.nan
print(f'录了 {n/FS:.1f} 秒，总的峰 {20*np.log10(abs(A).max()):.1f} 分贝，总的 {pl.Meter(FS).integrated_loudness(A):.1f} LUFS，四周 {pl.Meter(FS).integrated_loudness(R):.1f}')
rooms=[(e[0]/60,e[1][2:]) for e in ev if e[1].startswith('# ')]; print('换房间',rooms)
air=[]
for e in ev:
    if not air or air[-1][1]!=e[3]: air.append((round(e[0]/60,1),e[3],e[2]))
print('地方',air)
h=FS//5; r=np.array([db(R[i:i+h]) for i in range(0,n-h,h)]); s=np.convolve(r,np.ones(5)/5,'same')
w=np.array([s[max(0,i-10):i+11].max()-s[i] for i in range(len(s))]); k=int(w[8:-8].argmax())+8; print(f'四周：一秒一秒看，最大 {s[3:-3].max():.1f}，最小 {s[3:-3].min():.1f}；两秒里头最深的一个坑 {w[k]:.1f} 分贝，在 {k/5:.1f} 秒')
st=[e for e in ev if e[1].split('/')[0] in ('wet','dry','wood','shell')]; print('脚步',len(st),'下，踩的',sorted({'/'.join(e[1].split('/')[:3]) for e in st}))
print('秒  地方        四周   脚步   火    总的')
for t in range(0,int(n/FS)):
    a=[q for q in air if q[0]<=t+.5][-1]; sl=slice(t*FS,(t+1)*FS); print(f'{t:2d}  {a[2]:5s} {a[1]:12s} {L(R[sl]):6.1f} {L(M[sl]):6.1f} {L(F[sl]):6.1f} {L(A[sl]):6.1f}')
