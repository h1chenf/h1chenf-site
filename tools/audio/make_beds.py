"""一直响着的几段：崖边的风、桥下的水、灯火、谷里的风雨、裁缝那间大殿。首尾相接。make_beds.py wind|stream|flame|valley|hall ... 出一段、量一遍、存成成品（18_四周/）"""
import sys,os,time,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.room import *; from zc.around import flicker,spit
O='/tmp/sfx/out/beds/'; P='/tmp/sfx/final/18_四周/'; os.makedirs(O,exist_ok=True); os.makedirs(P,exist_ok=True)
SECS=dict(wind=40.,stream=30.,flame=16.,valley=46.,hall=52.); LOUD=dict(wind=-23.,stream=-23.,flame=-30.,valley=-23.,hall=-27.)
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
HOWL=.40; WAIL=1.5; RAINY=-13.; DEEP=-8.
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
def far_ir(rng,tail=2.6,dark=1100):
    """隔着一整条山谷：没有早反射，慢慢涌上来再散，把所有的棱角都抹平"""
    n=smp(tail*1.25); t=np.arange(n)/FS; e=np.minimum(t/.22,1)**1.5*10**(-3*t/tail); y=np.stack([lp(hp(rng.standard_normal(n)*e,60,1),dark,1) for _ in (0,1)],1); return y/np.sqrt((y**2).sum(0).mean())
def valley(rng):
    """镜头放开、整座塔露出来的时候，远处的那一层：风从对岸的山头那边整片地推过来，低处厚、高处没有，石头棱子上带出很远的一点空心的"呜"；满谷的雨压成一片，不起不落；最底下一层是塔那么大的空腔里的风，听不出音高，只觉得大。
    起落只许落在低处：高处也跟着一涨一落，一听就是海浪。一阵风也别涨得太高：镜头放开那会儿正赶上，听着就不是退远，是扑过来"""
    n=smp(SECS['valley']); two=lambda x,az,el,d=3.6:(lambda X,h:np.stack([np.fft.irfft(X*np.fft.rfft(h[c],n),n) for c in (0,1)],1))(np.fft.rfft(x),ears(az,el,d))
    G=wander(rng,n,.17,1.,True)*.8+wander(rng,n,.41,1.,True)*.6; y=np.zeros((n,2)); w_=np.zeros((n,2))
    for j,(az,late) in enumerate(((-75,0.),(-40,.5),(-12,.9),(16,1.4),(45,1.9),(78,2.5))):          # 一阵风从左边的山头走到右边，要两三秒
        g=np.roll(G,int(late*FS)); m=wander(rng,n,.7,1.,True); x=np.zeros(n)
        for a,b,q,d in ((55,120,-1.,.22),(120,240,0.,.23),(240,480,-4.5,.19),(480,950,-12.,.12)): x+=lb(rng.standard_normal(n),a,b,2)/np.sqrt(b-a)*10**(q/20)*np.exp(d*g+.14*m)
        y+=two(x,az,6); f=np.clip((215,262,318,375,430,505)[j]*np.exp(.22*g+.10*m+wander(rng,n,1.1,.035,True)),120,800); w=lslide(rng.standard_normal(n),f,10.); w_+=two(w/rms(w)*np.exp(.55*g+.30*m+.32*wander(rng,n,.23,1.,True))/np.exp(.3),az,8)
    y=y/rms(y)+w_/rms(w_)*10**(WAIL/20); y=y/rms(y); y=.35*y+circ(y,far_ir(rng))*.94
    r=np.zeros((n,2))
    for az in range(-80,81,20): r+=two((lb(rng.standard_normal(n),420,1300,1)+lb(rng.standard_normal(n),1300,3000,1)*.35)*np.exp(wander(rng,n,.5,.10,True)),az,2)          # 满谷的雨，一片
    y=y/rms(y)+r/rms(r)*10**(RAINY/20)
    t=np.stack([lb(rng.standard_normal(n),42,88,2)*np.exp(.22*np.roll(G,int(1.6*FS))+.12*wander(rng,n,.2,1.,True)) for _ in (0,1)],1); m=t.mean(1,keepdims=True); y=y/rms(y)+(t*.5+m*.5)/rms(t*.5+m*.5)*10**(DEEP/20); return loop_hp(y,38)
def hall(rng):
    """裁缝的戏台：一间高得看不见顶的石头大殿，外头的雨隔着厚墙只剩一片闷闷的底；塔身子里的风从高处的缺口灌进来，绕一圈又出去；两边垂到地的旧幕隔好一阵才动一下。
    很轻。要紧的是空：她的鞋跟、绸子一响，听得出屋子有多大。里头不放一声一声的响动，绕两圈就听出是在转圈了"""
    n=smp(SECS['hall']); two=lambda x,az,el,d=3.6:(lambda X,h:np.stack([np.fft.irfft(X*np.fft.rfft(h[c],n),n) for c in (0,1)],1))(np.fft.rfft(x),ears(az,el,d)); ir=far_ir(rng,3.4,1500); nz=lambda a,b,o=1:lb(rng.standard_normal(n),a,b,o)
    r=np.zeros((n,2))          # 隔着墙和顶的雨，不起不落
    for az in range(-150,181,30): r+=two((nz(180,520)+.55*nz(520,1300)+.10*nz(1300,3200))*np.exp(wander(rng,n,.4,.07,True)),az,35)
    r=.3*r+circ(r,ir)*.95; y=r/rms(r)
    G=wander(rng,n,.10,1.,True)*.9+wander(rng,n,.27,1.,True)*.5; w=np.zeros((n,2))          # 塔里的风：低的一层，带着很远的一点"呜"
    for j,(az,late) in enumerate(((-110,0.),(-35,.8),(40,1.7),(115,2.6))):
        g=np.roll(G,int(late*FS)); m=wander(rng,n,.6,1.,True); x=nz(60,150,2)/9.5*np.exp(.20*g+.10*m)+nz(150,330,2)/13.4*.6*np.exp(.24*g+.10*m); f=np.clip((168,214,251,302)[j]*np.exp(.16*g+.06*m+wander(rng,n,.9,.03,True)),110,480); h=lslide(rng.standard_normal(n),f,9.); w+=two(x/rms(x)+h/rms(h)*np.exp(.55*g+.25*m)/np.exp(.2)*.62,az,50)
    w=.2*w+circ(w,ir)*.98; y=y+w/rms(w)*10**(1.5/20)
    c=np.zeros((n,2))          # 幕：几道慢慢鼓起来又落回去的闷响，左右错开
    for az,k in ((-70,3),(72,3)):
        e=np.zeros(n)
        for q in (np.arange(k)+rng.uniform(.15,.85,k))/k*SECS['hall']: u=((np.arange(n)/FS-q+SECS['hall']/2)%SECS['hall']-SECS['hall']/2)/rng.uniform(.8,1.3); e+=rng.uniform(.6,1.)*np.exp(-.5*(u/np.where(u<0,.8,1.25))**2)
        c+=two((nz(110,420)+.5*nz(420,1500)*np.exp(wander(rng,n,24,.35,True)))*e,az,5)
    c=.6*c+circ(c,ir)*.6; y=y+c/np.abs(c).max()*np.abs(y).max()*10**(-15/20)
    t=np.stack([nz(38,85,2)*np.exp(.25*np.roll(G,int(1.2*FS))) for _ in (0,1)],1); m=t.mean(1,keepdims=True); y=y/rms(y)+(t*.5+m*.5)/rms(t*.5+m*.5)*10**(-7/20); return loop_hp(curve(y,[-3,-1,0,-1,-3.5,-7,-11,-15.5,-21,-28,-36,-42]),36)          # 高处一亮就成了水、成了海，要暗
def tell(nm,y):
    from hear import say,score,names; from yard import C,R
    m=y.mean(1); X=np.abs(np.fft.rfft(m))**2; f=np.fft.rfftfreq(len(m),1/FS); v=np.array([10*np.log10(X[(f>=c/R)&(f<c*R)].sum()+1e-14) for c in C]); print('   ',' '.join(f'{int(c):4d}' for c in C)); print('   ',' '.join(f'{x:4.0f}' for x in v-v.max())); say(nm,m[:FS*14],8)
    seg=[lufs(y[i*FS*2:(i+1)*FS*2]) for i in range(len(y)//(2*FS))]; D1=np.abs(np.diff(y,axis=0)).max(1); z=np.r_[y[-FS//2:],y[:FS//2]]; d=np.abs(np.diff(z,axis=0)).max(1); e=lambda x:10*np.log10((x**2).mean()); q=smp(.05)
    print(f'    {len(y)/FS} 秒 {lufs(y):.1f} LUFS 峰 {20*np.log10(np.abs(y).max()):.1f} 左右相关 {np.corrcoef(y.T)[0,1]:.2f} 每 2 秒 {min(seg):.1f}~{max(seg):.1f} 接缝最大跳 {d[FS//2-4:FS//2+4].max():.4f}（平时 99.9% 是 {np.quantile(D1,.999):.4f}）接缝前后差 {e(z[FS//2-q:FS//2])-e(z[FS//2:FS//2+q]):.1f} dB')
FN=dict(wind=wind,stream=stream,flame=flame,valley=valley,hall=hall); CN=dict(wind='崖边的风',stream='桥下的水',flame='灯火',valley='谷里的风雨',hall='戏台那间大殿')
if __name__=='__main__':
    from rain_out import loop_points
    for k in sys.argv[1:]:
        t=time.time(); y=at_lufs(FN[k](np.random.default_rng(sum(map(ord,k))*17+3)),LOUD[k]); m=np.abs(y).max(); y=y*min(1.,.84/m); p=f'{P}{k}_{CN[k]}.wav'; save(p,y); loop_points(p,len(y)); np.save(O+k+'.npy',y.astype(np.float32)); print(k,round(time.time()-t,1),'秒'); tell(k,sf.read(p)[0])
