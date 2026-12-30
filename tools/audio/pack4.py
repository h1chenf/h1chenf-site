"""把怪的声音打进给游戏的那一包（接在 pack_game.py、pack3.py 后头跑，只添 foes/ 和表里的 foes，别的一个字节不动）。
全存成 ogg，仓库里才不占地方；头几毫秒走没走样，存完当场对一遍。"""
import sys,os,glob,json,shutil,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.base import *; from zc.tailor import FOES; import foe_cues as C
from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; P='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); key=lambda k:FOES[k][1].split('_',1)[1]
def one(a):
    p,o=a; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-map_metadata','-1','-fflags','+bitexact','-c:a','libvorbis','-q:a','8',o],check=True)
    x=sf.read(p)[0]; y=sf.read(o)[0]; n=min(len(x),len(y)); m=np.abs(x).max(); e=lambda z:np.sqrt(np.convolve((z**2).mean(1),np.ones(96)/96,'same')); t=np.abs(x).max(1); on=int(np.argmax(t>m*.1)); pre=np.abs(y[:max(on-smp(.001),1)]).max()/m
    return os.path.basename(o),len(y)-len(x),20*np.log10(np.abs(y).max()/m),20*np.log10(rms((x[:n]-y[:n]))/rms(x)),(int(np.argmax(e(y)))-int(np.argmax(e(x))))/48,pre
if __name__=='__main__':
    shutil.rmtree(P+'foes',ignore_errors=True); os.makedirs(P+'foes'); J=[(p,f'{P}foes/{os.path.basename(p)[:-4]}.ogg') for k,v in FOES.items() for p in sorted(glob.glob(F+v[1]+f'/{k}_*.wav'))]
    with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,J))
    print(len(R),'个，长短差',{r[1] for r in R},'最高峰差 %.1f 到 %.1f 分贝'%(min(r[2] for r in R),max(r[2] for r in R)),'最响那一刻挪了最多 %.1f 毫秒'%max(abs(r[4]) for r in R)); print('误差最大的',sorted(((round(r[3],1),r[0]) for r in R),reverse=True)[:5]); print('头一下前面漏出来的（占最高峰）',sorted(((round(r[5],3),r[0]) for r in R),reverse=True)[:5])
    T=json.load(open(P+'sfx_table.json')); old=json.dumps({k:v for k,v in T.items() if k!='foes'},ensure_ascii=False)
    T['foes']=dict(db={k:L[key(k)] for k in FOES},n={k:v[2] for k,v in FOES.items()},pitch=.03,fade_ticks=C.FADE['ticks'],fade_always=C.FADE['always'],fade_never=C.FADE['never'],far=C.FAR,waver=C.WAVER,crane=C.CRANE,tailor=C.TAILOR,bead=C.BEAD)
    assert old==json.dumps({k:v for k,v in T.items() if k!='foes'},ensure_ascii=False)
    s=json.dumps(T,ensure_ascii=False,indent=1)
    import re; s=re.sub(r'\[\s+(-?[\d.]+),\s+"(\w+)"(?:,\s+(-?[\d.]+))?\s+\]',lambda m:f'[{m[1]}, "{m[2]}"'+(f', {m[3]}]' if m[3] else ']'),s); s=re.sub(r'\[\s+(-?[\d.]+),\s+(-?[\d.]+)(?:,\s+"(\w+)")?\s+\]',lambda m:f'[{m[1]}, {m[2]}'+(f', "{m[3]}"]' if m[3] else ']'),s)          # 时间表一条一行，好认
    assert json.loads(s)==T; open(P+'sfx_table.json','w').write(s)
    print(sum(len(f) for _,_,f in os.walk(P)),'个文件，foes 一共',round(sum(os.path.getsize(p) for p in glob.glob(P+'foes/*'))/1048576,1),'MB，整包',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(P) for f in fs)/1048576,1),'MB')
