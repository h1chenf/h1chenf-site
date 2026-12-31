"""主角碎开那一段（先跑 引擎里碎二十回.gd）：刀磕地、拍平在当时的雨里各露出多少，碎掉那声露出多少，剪线给刀盖掉几成。rec_fall.py 目录…"""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import warnings; warnings.filterwarnings('ignore')
from t_lv3 import *; from mask import bands,floor,bed; from zc.base import hp
PRE=json.load(open('/tmp/sfx/game/sfx_table.json'))['master']['db']; H=48000; g=10**(PRE/20)
def at(x,t,L): i=int(t*H); return x[max(0,i):i+int(L*H)]
def show(s,b):
    """s 在 b 里露出多少（最响那一刻）"""
    return float(part(s,floor(b),1e-3/fl.sum()).max()) if len(s)>4800 and len(b)>4800 else float('nan')
HOP=240
def fwd(B):
    """一条条频带：响过以后还挡得住后头一会儿，越往后挡得越少"""
    k=np.arange(60); d=10**(-2.5*np.log10(1+k*HOP/H/.010)); o=np.zeros_like(B)
    for j in k[:min(60,B.shape[1])]: o[:,j:]=np.maximum(o[:,j:],B[:,:B.shape[1]-j]*d[j])
    return o
for D in sys.argv[1:]:
    D=D.rstrip('/')+'/'; ev=json.load(open(D+'碎.json')); S={k:sf.read(D+f'碎_{k}.wav')[0]*(g if k!='all' else 1) for k in ('all','me','under','rain','sword','snip')}; n=min(map(len,S.values())); S={k:v[:n] for k,v in S.items()}; S['me']=S['me']+S['under']; q=None; rows=[]; lost=[]
    for e in ev:
        if e[1].startswith('# '): q=dict(t=e[0]/60,room=e[2],air=e[3],how=e[1][2:],sh=e[4],k=[],snip=None); rows.append(q)
        elif q is None: continue
        elif e[1]=='磕': q['k'].append((e[0]/60,e[4],e[7]))
        elif e[1] in ('first','wake'): q['snip']=(e[0]/60,e[1])
        elif e[1].startswith('limb/knock'): q['k'][-1]+=('磕',)
        elif e[1].startswith('limb/flat'): q['k'][-1]+=('拍',)
    print('==',D)
    for q in rows:
        t=q['t']; quiet=np.zeros((H,2))+1e-6; b0=at(S['rain'],t-.5,.5); b0=b0 if len(b0)>4800 else quiet; o=f"{q['room']:8s}{q['air']:7s}{q['how']:5s}壳{q['sh']} 碎掉露出 {show(at(S['me'],t-.02,.25),b0):5.1f} |"
        for i,x in enumerate(q['k']):
            tk,hard,dark=x[:3]; kind=x[3] if len(x)>3 else '没响'; end=q['k'][i+1][0]-tk if i+1<len(q['k']) else .3; L=min(end,.35)+.01
            s=at(S['sword'],tk-.01,L); b=at(S['rain'],tk-.02,max(L,.12)); mm=at(S['me'],tk-.01,L); w=min(len(b),len(mm)); s=np.pad(s,((0,max(0,4900-len(s))),(0,0)))
            o+=f" {kind} {hard:4.1f}米 黑{dark:3.1f} 雨里 {show(s,b+1e-6):5.1f} 连碎掉的尾巴一起 {show(s,(b[:w]+mm[:w]) if w>4800 else b+1e-6):5.1f} |"
        if q['snip']:
            ts=q['snip'][0]; c=.34 if q['snip'][1]=='first' else .20; z=at(S['snip'],ts+c-.12,.30); e=np.convolve((hp(z,1500)**2).sum(1),np.ones(240),'same'); tc=ts+c-.12+float(np.argmax(e))/H          # 剪断的那一下在哪儿：剪线自己那一路里最响的地方，录音的钟差几十毫秒
            a0=tc-.35; W=.35+.15; i0=int(.32*H/HOP); cut=lambda k:at(S[k],a0,W); b=at(S['rain'],tc-.02,.20)
            def lv(over):
                X=bands(cut('snip')); O=fwd(bands(over)) if over is not None else np.zeros_like(X); m=min(X.shape[1],O.shape[1]); c_=1e-3/fl.sum(); f=bed(floor(b+1e-7),c_)[:,None]+O[:,:m]; qv=(((X[:,:m]+f)**.3-f**.3)*c_**.3).sum(0); k=np.hanning(11); k/=k.sum(); return float(np.convolve(qv,k,'same')[i0:].max()*30.)
            r=[lv(None),lv(cut('me')),lv(cut('me')+cut('sword'))]; lost.append((r[0]-r[1],r[1]-r[2])); o+=f" 剪线({q['snip'][1]}) 只有雨 {r[0]:4.1f} 还没响完的都在 {r[1]:4.1f} 再加刀 {r[2]:4.1f}"
        print(o)
    if lost: l=np.array(lost); print('剪线少掉的：还没响完的压掉 平均 %.1f 最多 %.1f；刀压掉 平均 %.1f 最多 %.1f'%(l[:,0].mean(),l[:,0].max(),l[:,1].mean(),l[:,1].max()))
