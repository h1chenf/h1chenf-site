"""脚步多做几遍：跑着的时候一只脚一分钟踩一百下，一样只有三四个，听得出来回就是那几下。
照原来那份配方接着做，走、跑一只脚各添到 6 个；原来的一个不动。新的跟原来的一样重、一样亮，互相又不一样才留。
more_steps.py [踏水|踩实|踏木 [档…]]，不写就全来。给游戏里用的那几种地；壳响没有地方用，不添"""
import sys,os,glob,json,time,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from zc.hits import *; from zc.around import plank; from make_all import GOOD,BAD,loud; from concurrent.futures import ProcessPoolExecutor
F='/tmp/sfx/final/2_脚步/'; TO=6; TRY=36
LD=dict(踏水=('甲_踏水','water',('0裸影','1缝腕','2裹躯','4完人壳')),踩实=('乙_踩实','stone',('0裸影','1缝腕','2裹躯','4完人壳')),踏木=('丁_踏木','wood',('0裸影','1缝腕','2裹躯','3披衣')))
ED=np.geomspace(70,14000,17)
def look(s):
    """这一步长什么样：前半秒切成十六格宽的窗，十六段高低，各有多响（分贝，只看比最响低四十以内的）"""
    x=s.mean(1); w=smp(.03); n=int(.51*FS/w); x=np.pad(x,(0,max(0,(n+1)*w-len(x)))); P=np.abs(np.fft.rfft(np.stack([x[i*w:(i+1)*w]*np.hanning(w) for i in range(n)]),axis=1))**2; f=np.fft.rfftfreq(w,1/FS); Q=np.stack([P[:,(f>=a)&(f<b)].sum(1) for a,b in zip(ED,ED[1:])],1)+1e-12; D=10*np.log10(Q); return np.maximum(D,D.max()-40)
def body(s): D=10**(look(s)/10); c=D.sum(0); return np.r_[10*np.log10(c/c.sum()+1e-6),10*np.log10(D.sum(1)/D.sum()+1e-6)[:10]]          # 高低怎么分、前三百毫秒怎么落
def make(a):
    ld,t,g,sd,i=a; r=np.random.default_rng((40+t*4+(g=='run')*2+(sd>0))*1000+100+i); nm,lean,_=LD[ld]; s=plank(r,min(t,3),sd,g,False) if lean=='wood' else step(r,t,lean,sd,g); s=fade(hp(s,24,2),0,.008)
    from hear import score; q=score(np.pad(s.mean(1),(480,max(0,48000-len(s))))).max(0); return a,s,float(q[GOOD['step']].sum()-1.3*q[BAD].sum())
def knock(a):
    """木地板的另外听一遍：单放、垫着大雨，按游戏里的轻重。越像敲门、放屁、吱吱叫越不要（跟 make5.py 挑原来那几个用的是同一把尺子）"""
    from make5 import COM,FART,SHUN5,CLS,names; from t_ar import tell
    s,g,k=a; A=[tell(s,g,k*3+j*101) for j in range(3)]; q=np.mean([x[0] for x in A],0); w=np.mean([x[1] for x in A],0); c=CLS['plank']
    return float(q[c].sum()-1.2*q[[i for i in COM if i not in c]].sum()-3.*max(0.,q[FART]-.04)-2.*sum(max(0.,q[j]-l)+max(0.,w[j]-l) for j,l in SHUN5)-1.5*sum(max(0.,q[names.index(n)]-.15) for n in ('Knock','Door')))
def far(a,b): return float(np.sqrt(((look(a)-look(b))**2).mean()))
if __name__=='__main__':
    A=sys.argv[1:]; t0=time.time(); J=[]; LV=json.load(open('/tmp/sfx/final/levels.json'))
    for ld in LD:
        if A and A[0] not in LD: sys.exit('没有这种地')
        if A and ld!=A[0]: continue
        for k,b in enumerate(LD[ld][2]):
            t=int(b[0]) if ld!='踏木' else k
            if len(A)>1 and str(k) not in A[1:]: continue
            J+=[(ld,t,g,sd,i) for g in ('walk','run') for sd in (-1,1) for i in range(TRY)]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(make,J,chunksize=6))
    G={}
    for a,s,q in R: G.setdefault(a[:4],[]).append((s,q,a[4]))
    print('做完了',round(time.time()-t0),'秒',flush=True); n=0
    for (ld,t,g,sd),C in G.items():
        d=F+LD[ld][0]+'/'+next(b for b in LD[ld][2] if int(b[0])==t); side='l' if sd<0 else 'r'; first=4 if g=='walk' else 3; O=[sf.read(f'{d}/{g}_{side}_{j}.wav')[0] for j in range(1,first+1)]          # 头几个是挑过、听过的，不动
        for p in glob.glob(f'{d}/{g}_{side}_*.wav'):
            if int(p[:-4].rsplit('_',1)[1])>first: os.remove(p)
        want=np.mean([loud(s) for s in O]); med=np.median([loud(s) for s,_,_ in C]); C=[(s*10**((want-loud(s)+.4*np.clip(loud(s)-med,-3,3))/20),q,i) for s,q,i in C]
        if ld=='踏木':
            with ProcessPoolExecutor(4) as ex: q=list(ex.map(knock,[(s,LV[LD[ld][0]+'/'+os.path.basename(d)],i) for s,_,i in C],chunksize=6)); C=[(s,v,i) for (s,_,i),v in zip(C,q)]
        B=np.array([body(s) for s in O]); mid=B.mean(0); room=max(np.sqrt(((b-mid)**2).mean()) for b in B)          # 原来那几个自己离中间多远
        C=[(s,q,i,np.sqrt(((body(s)-mid)**2).mean())) for s,q,i in C]; top=max(np.abs(s).max() for s in O); C=sorted((c for c in C if np.abs(c[0]).max()<max(.80,min(.94,top*1.25))),key=lambda c:c[3]); ok=C[:max(14,sum(c[3]<=room*1.35 for c in C))]          # 离原来那几个的中间太远的不要，至少留十四个来挑
        K=[]; 
        while len(K)<TO-first and ok:
            near=[min(far(c[0],s) for s in O+[k[0] for k in K]) for c in ok]; j=int(np.argmax([c[1]*1.2+.25*min(m,9.)-.35*c[3]/room for c,m in zip(ok,near)])); K.append(ok.pop(j))
        for j,(s,q,i,_) in enumerate(K): save(f'{d}/{g}_{side}_{first+1+j}.wav',s); n+=1
        own=[far(a,b) for x,a in enumerate(O) for b in O[x+1:]]; new=[min(far(k[0],s) for s in O+[z[0] for z in K if z is not k]) for k in K]
        print(f'{ld}{t}{g}_{side} 够格 {len(ok)+len(K):2d} 留 {[k[2] for k in K]} 像 {np.round([k[1] for k in K],2)} 原来互相差 {np.mean(own):4.1f}（最近 {min(own):4.1f}） 新的离最近的 {np.round(new,1)} 重 {np.round([loud(k[0])-want for k in K],1)} 顶 {max(np.abs(k[0]).max() for k in K):.2f}',flush=True)
    print('添了',n,'个，用了',round(time.time()-t0),'秒')
