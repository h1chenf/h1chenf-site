"""出屋里听到的雨。python make_indoor.py wall|tok|drip 各出一层（四十八秒，首尾相接）；python make_indoor.py mix 配起来、量一遍、存成成品"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.room import *
O='/tmp/sfx/out/indoor/'; D='/tmp/sfx/out/rain48/'; T=48.; os.makedirs(O,exist_ok=True)
def lay(k): return np.load(D+k+'.npy').astype(float)
# 隔着木板墙和半扇窗：低处几乎不挡，1 千赫往上一路变闷，最高的那点清亮是从窗缝漏进来的。照"隔着窗听雨"的真录音量出来的斜度定的
WALL=[(40,-12),(100,-2),(250,0),(500,-2),(1000,-6),(2000,-9.5),(4000,-11),(8000,-13),(16000,-18)]
RECIPE=dict(wall=0.,tok=-7.,drip=-15.)
def layer(k):
    rng=np.random.default_rng(sum(map(ord,k))*13+5); n=smp(T)
    if k=='wall': y=sum(at_lufs(lay(a),-20+g) for a,g in (('dense',0),('big',-5),('far',-7))); y=through(y,WALL); return y+circ(y,room_ir(rng,g=-6,dark=2600))
    if k=='tok': K,m=tiles(rng,110,leak=2.,wood=.14,top=9000); y=roof(rng,T,K,m,lo=2.9,gustv=gust(rng,n,.16),most=34,w=6.,d=3.8); return y+circ(y,room_ir(rng,g=-8,dark=2600))          # 头顶瓦上一颗一颗，听得清
    if k=='drip': y=drips(rng,T,[(58,2.2,1.9,3.4),(72,2.6,3.1,2.6)],plop=1.1,click=.8); y=through(y,[(40,0),(500,0),(1500,-3),(3500,-10),(9000,-22)]); return y+circ(y,room_ir(rng,g=-3))          # 窗外檐水
def narrow(y,s=.62): m=y.mean(1,keepdims=True); d=(y[:,:1]-y[:,1:])/2*s; return np.c_[m+d,m-d]          # 屋里比外头窄，一落地两边才一下打开
def mixed(R=None): return narrow(sum(at_lufs(np.load(O+k+'.npy').astype(float),-23+g) for k,g in (R or RECIPE).items()))
def tell(nm,y):
    from hear import say; from meter import texture
    t=texture(y.mean(1)[:FS*20]); say(nm,y.mean(1)[:FS*14],8); print('   24 条带',np.round((t['level']-t['level'].max())[::2]).astype(int),'尖',np.round(t['kurt'][::3]).astype(int),'起伏',np.round(t['cv'][::3],2))
if __name__=='__main__':
    for k in sys.argv[1:]:
        t=time.time()
        if k!='mix': y=layer(k); y=hp(np.r_[y,y],45,2)[len(y):]; np.save(O+k+'.npy',y.astype(np.float32)); print(k,round(time.time()-t,1),'秒 响度',round(lufs(y),1),'峰比',round(20*np.log10(np.abs(y).max()/rms(y)),1)); tell(k,y); continue
        from rain_out import loop_points
        y=at_lufs(mixed(),-23); P='/tmp/sfx/final/1_雨打青石/rain_丁_屋里.wav'; save(P,y); loop_points(P,len(y)); y,_=sf.read(P); tell('屋里',y)
        seg=[lufs(y[i*FS*3:(i+1)*FS*3]) for i in range(16)]; D1=np.abs(np.diff(y,axis=0)).max(1); z=np.r_[y[-FS//2:],y[:FS//2]]; d=np.abs(np.diff(z,axis=0)).max(1); e=lambda x:10*np.log10((x**2).mean()); q=smp(.05)
        print(f'{len(y)/FS} 秒 {lufs(y):.1f} LUFS 峰 {20*np.log10(np.abs(y).max()):.1f} 左右相关 {np.corrcoef(y.T)[0,1]:.2f} 每 3 秒 {min(seg):.1f}~{max(seg):.1f} 接缝最大跳 {d[FS//2-4:FS//2+4].max():.4f}（平时 99.9% 是 {np.quantile(D1,.999):.4f}）接缝前后差 {e(z[FS//2-q:FS//2])-e(z[FS//2:FS//2+q]):.1f} dB')
