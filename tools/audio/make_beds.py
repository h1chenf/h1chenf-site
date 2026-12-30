"""一直响着的几段：崖边的风、桥下的水、灯火。首尾相接。make_beds.py wind|stream|flame ... 出一段、量一遍、存成成品（18_四周/）"""
import sys,os,time,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.room import *; from zc.around import flicker,spit
O='/tmp/sfx/out/beds/'; P='/tmp/sfx/final/18_四周/'; os.makedirs(O,exist_ok=True); os.makedirs(P,exist_ok=True)
SECS=dict(wind=40.,stream=30.,flame=16.); LOUD=dict(wind=-23.,stream=-23.,flame=-30.)
def loop_hp(y,f): return hp(np.r_[y,y],f,2)[len(y):]
def lb(y,a,b,o=1): return bp(np.r_[y,y],a,b,o)[len(y):]          # 首尾相接的带通
def lslide(x,f,q):
    from zc.blade import _slide
    return _slide(np.r_[x,x],np.r_[f,f],q,FS)[len(x):]
def round_(rng,n,make,naz=10,el=0.):
    """同一种东西从四面各来一份，彼此不相干"""
    F=np.zeros((2,n//2+1),complex)
    for k in range(naz):
        X=np.fft.rfft(make(k),n); h=ears((k+.5)*360/naz,el,3.6)
        for c in (0,1): F[c]+=X*np.fft.rfft(h[c],n)
    return np.fft.irfft(F,n,axis=1).T/np.sqrt(naz)
HOWL=.40
def curve(y,pts):
    """把整段的高低拧成想要的那条线（十二条带，绕一圈算，首尾照样接得上）"""
    from yard import C,R
    F=np.fft.rfft(y,axis=0); f=np.fft.rfftfreq(len(y),1/FS); P=(np.abs(F)**2).sum(1); v=np.array([10*np.log10(P[(f>=c/R)&(f<c*R)].sum()) for c in C]); d=np.array(pts,float)-(v-v.max()); g=10**(np.interp(np.log(np.maximum(f,20)),np.log(C),d)/20); return np.fft.irfft(F*g[:,None],len(y),axis=0)
def wind(rng):
    """崖边的风：一阵一阵的，低处厚、高处薄。风大的时候整个往上亮一点，石头棱子上带出一点空心的"呜"，听不出音高。大小起伏、高低都照一段真的风声量的，阵头比它勤一点"""
    n=smp(SECS['wind']); B=[(75,170,0.),(170,360,-1.),(360,760,-5.),(760,1600,-13.),(1600,3600,-22.),(3600,9000,-30.)]
    G=wander(rng,n,.10,1.,True); M=wander(rng,n,.75,1.,True); own=[wander(rng,n,.5+.25*i,1.,True) for i in range(len(B))]; env=[np.exp((.28+.02*i)*G+.20*M+.10*own[i]) for i in range(len(B))]
    def make(k):
        y=np.zeros(n); x=rng.standard_normal(n); late=int(k*.13*FS)          # 一阵风先吹到一边，再到另一边
        for i,(a,b,g) in enumerate(B): y+=lb(rng.standard_normal(n),a,b,2)/np.sqrt(b-a)*10**(g/20)*np.roll(env[i],late)*np.exp(wander(rng,n,4.,.12,True))
        v=np.roll(np.exp(.22*G+.12*M),late)*np.exp(wander(rng,n,.9,.05,True)); w=lslide(x,np.clip(290*v*(1+.38*(k%3)),120,1500),4.5)*np.exp(wander(rng,n,6.,.20,True)); return y*8+w/rms(w)*rms(y*8)*HOWL*np.roll(np.exp(.6*G+.3*M),late)/np.exp(.22)
    return loop_hp(curve(round_(rng,n,make),[-7,-6,-1,0,-2.5,-6.5,-11.5,-16,-22,-28,-31,-34]),45)
def stream(rng):
    """桥下的水：涨了水的山溪从石头缝里挤过去，在脚底下，离得不近。厚的那层在三四百到两千赫，带着"咕噜"，跟头顶的雨分得开"""
    n=smp(SECS['stream']); spec=[(40,-40),(110,-20),(240,-11),(425,-5),(680,-1),(1030,0),(1500,-2.5),(2200,-6),(3100,-9.5),(4400,-13),(6200,-16),(8700,-20),(12200,-25),(16000,-30)]; y=np.zeros((n,2))
    for j in range(5):          # 五道水从五处挤过来，各翻各的
        b=wash(rng,SECS['stream'],spec,6,-38.,.18); e=np.exp(wander(rng,n,3.2,.34,True)+wander(rng,n,.6,.26,True)+wander(rng,n,11.,.16,True)); h=ears(-70+35*j,-42,2.4); m=np.fft.rfft(b.mean(1)*e)
        y+=b*e[:,None]*.45+np.stack([np.fft.irfft(m*np.fft.rfft(h[c],n),n) for c in (0,1)],1)*1.1
    y=at_lufs(y,-23.); g=sum(at_lufs(trickle(rng,SECS['stream'],az,2.4,rate,rm),-23.+q) for az,rate,rm,q in ((-48,85,3.0,-9),(36,70,3.8,-9),(4,50,5.0,-11))); y=y+g; y=y+.5*circ(y,lane_ir(rng,.5,2600,-10.)); return loop_hp(y,90)
def flame(rng):
    """灯跟前的火苗：热气一兜一兜地往上顶，"扑、扑扑"，隔一阵灯芯轻轻爆一下。凑到跟前才听得见"""
    n=smp(SECS['flame']); y=np.zeros((n,2)); s=np.exp(wander(rng,n,.35,.35,True))
    def fl(rate,lo,hi,deep,p): a=np.clip(wander(rng,n,rate,1.,True)*deep+wander(rng,n,rate*2.1,1.,True)*deep*.45,-.2,None)+.2; return lb(rng.standard_normal(n),lo,hi,2)/np.sqrt(hi-lo)*a**p*s
    for az,g in ((-14,1.),(12,.9)): h=ears(az,-6,1.3); X=np.fft.rfft(fl(8.,110,260,.7,1.2)+fl(10.,260,620,.7,1.5)*.8+fl(12.,620,1500,.7,1.8)*.30+fl(15.,1500,5200,.6,1.8)*.13); y+=g*np.stack([np.fft.irfft(X*np.fft.rfft(h[c],n),n) for c in (0,1)],1)
    m=34; t=np.sort(rng.uniform(.2,SECS['flame']-.2,m)); k=spit(rng,SECS['flame'],t,rng.uniform(.12,1.,m)**1.8,1700,5600)[:n]; h=ears(4,-8,1.3); X=np.fft.rfft(np.pad(k,(0,n-len(k)))); c_=np.stack([np.fft.irfft(X*np.fft.rfft(h[c],n),n) for c in (0,1)],1); y+=c_/np.abs(c_).max()*np.abs(y).max()*1.9; return loop_hp(y,70)
def tell(nm,y):
    from hear import say,score,names; from yard import C,R
    m=y.mean(1); X=np.abs(np.fft.rfft(m))**2; f=np.fft.rfftfreq(len(m),1/FS); v=np.array([10*np.log10(X[(f>=c/R)&(f<c*R)].sum()+1e-14) for c in C]); print('   ',' '.join(f'{int(c):4d}' for c in C)); print('   ',' '.join(f'{x:4.0f}' for x in v-v.max())); say(nm,m[:FS*14],8)
    seg=[lufs(y[i*FS*2:(i+1)*FS*2]) for i in range(len(y)//(2*FS))]; D1=np.abs(np.diff(y,axis=0)).max(1); z=np.r_[y[-FS//2:],y[:FS//2]]; d=np.abs(np.diff(z,axis=0)).max(1); e=lambda x:10*np.log10((x**2).mean()); q=smp(.05)
    print(f'    {len(y)/FS} 秒 {lufs(y):.1f} LUFS 峰 {20*np.log10(np.abs(y).max()):.1f} 左右相关 {np.corrcoef(y.T)[0,1]:.2f} 每 2 秒 {min(seg):.1f}~{max(seg):.1f} 接缝最大跳 {d[FS//2-4:FS//2+4].max():.4f}（平时 99.9% 是 {np.quantile(D1,.999):.4f}）接缝前后差 {e(z[FS//2-q:FS//2])-e(z[FS//2:FS//2+q]):.1f} dB')
FN=dict(wind=wind,stream=stream,flame=flame); CN=dict(wind='崖边的风',stream='桥下的水',flame='灯火')
if __name__=='__main__':
    from rain_out import loop_points
    for k in sys.argv[1:]:
        t=time.time(); y=at_lufs(FN[k](np.random.default_rng(sum(map(ord,k))*17+3)),LOUD[k]); m=np.abs(y).max(); y=y*min(1.,.84/m); p=f'{P}{k}_{CN[k]}.wav'; save(p,y); loop_points(p,len(y)); np.save(O+k+'.npy',y.astype(np.float32)); print(k,round(time.time()-t,1),'秒'); tell(k,sf.read(p)[0])
