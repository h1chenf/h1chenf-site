"""把各层雨按响度配成三种，量一遍，跟真雨比"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.rain import *
D='/tmp/sfx/out/rain48/'
def lay(nm): return np.load(D+nm+'.npy').astype(float)
def tame(x,th=9.):
    """特别冒尖的那几滴压一压：超过平均 th 分贝的部分按 2:1 收，照瞬时大小算，不会一起一伏"""
    e=np.abs(x).max(1); r=rms(x)*10**(th/20)*2.2; g=np.where(e>r,(r+(e-r)*.45)/np.maximum(e,1e-9),1.); k=smp(.0006); w=np.hanning(2*k+1); from scipy.ndimage import minimum_filter1d; g=minimum_filter1d(g,2*k+1,mode='wrap'); g=np.real(np.fft.ifft(np.fft.fft(g)*np.fft.fft(np.r_[w[k:],np.zeros(len(g)-2*k-1),w[:k]]/w.sum()))); return x*g[:,None]
RECIPE={
 '甲_细密贴耳':dict(dense=0,big=-6,far=-10,pool=-15,wet=-24),
 '乙_大雨压顶':dict(far=0,dense=0,big=-4,pool=-13,wet=-20),
 '丙_站在檐下':dict(under=-3,far=-5,eave=-2.5,dense=-10,big=-12,wet=-13)}
TONE={'甲_细密贴耳':lambda x:shelf(shelf(x,200,-5,False),5200,1.5),'乙_大雨压顶':lambda x:shelf(shelf(x,260,3.5,False),3600,2.),'丙_站在檐下':lambda x:shelf(shelf(x,200,-2,False),3400,2.5)}
LTONE={('丙_站在檐下','under'):lambda x:shelf(x,6000,-1),('丙_站在檐下','far'):lambda x:shelf(x,2500,-2)}
def tile(x,n,o=0): i=(np.arange(n)+o)%len(x); return x[i]
def wrapf(f,x): k=min(len(x),FS*2); return f(np.r_[x[-k:],x])[k:]
def mixed(nm,secs=40.,parts=False):
    n=smp(secs); out={}
    for l,g in RECIPE[nm].items():
        x=tame(lay(l)); f=LTONE.get((nm,l)); x=wrapf(f,x) if f else x; x=at_lufs(x,-20+g); out[l]=wrapf(TONE[nm],x)
    y=sum(tile(v,n) for v in out.values()); return (y,out) if parts else y
if __name__=='__main__':
    from hear import say
    from meter import texture
    for nm in (sys.argv[1:] or RECIPE):
        nm=[k for k in RECIPE if k[0]==nm[0]][0]; y=mixed(nm,48.); y=at_lufs(y,-23); np.save(f'/tmp/sfx/out/rain48/{nm[0]}.npy',y.astype(np.float32)); t=texture(y.mean(1)[:FS*20]); say(nm,y.mean(1),7); print('  24 条带每隔两条的高低',np.round((t['level']-t['level'].max())[::2],1)); print('  尖不尖',np.round(t['kurt'][::3],0))
        c=np.corrcoef(y.T)[0,1]; m=lufs(np.repeat(y.mean(1)[:,None],2,1))-lufs(y); z=np.r_[y[-FS//2:],y[:FS//2]]; d=np.abs(np.diff(z,axis=0)).max(1); D=np.abs(np.diff(y,axis=0)).max(1); k=smp(.05); e=lambda x:10*np.log10((x**2).mean())
        seg=[lufs(y[i*FS*3:(i+1)*FS*3]) for i in range(16)]
        print(f'  左右相关 {c:.2f} 并单声道 {m:.1f} 峰 {20*np.log10(np.abs(y).max()):.1f} 接缝处最大跳 {d[FS//2-4:FS//2+4].max():.4f}（全段 99.9% 是 {np.quantile(D,.999):.4f}）接缝前后 50 毫秒差 {e(z[FS//2-k:FS//2])-e(z[FS//2:FS//2+k]):.1f} dB  每 3 秒响度 {min(seg):.1f}~{max(seg):.1f}',flush=True)
