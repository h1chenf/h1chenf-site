"""整场排出来量：顶不顶头、打铁声和砍中有没有被怪的声音盖住、怪的记号在主角动着的时候还露不露得出来"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
from zc.rain import *; from scene import *; from mask import *
OUT='/tmp/sfx/out/scene/'; os.makedirs(OUT,exist_ok=True)
def report(nm,s,end):
    n=min(smp(end),s.n); y=s.mix()[:n]; m=y*db(-3); pk=20*np.log10(np.abs(m).max()); over=int((np.abs(m).max(1)>db(-.5)).sum()); print(f'== {nm} {end:.1f} 秒，减 3 分贝后最高 {pk:.1f}，过 -0.5 的样点 {over}'); sf.write(OUT+nm+'.wav',np.clip(m,-1,1),FS,subtype='PCM_16')
    fl=floor(s.tr['rain'][:n]); cal=10**-3/floor(at_lufs(np.load('/tmp/sfx/out/rain48/乙.npy').astype(float)[:FS*8],-30)).sum()
    rows=[]
    for t,tr,k,g in sorted(s.log):
        if tr=='rain' or k in('脚步','bead'): continue
        a=smp(max(t,0)); b=min(a+smp(.7),n); 
        if b-a<smp(.1): continue
        x=s.tr[tr][a:b]; o=s.tr['foe' if tr=='me' else 'me'][a:b]; al=part(x,fl,cal).max()
        B=bands(o); E=bands(x); w=int(np.argmax(E.sum(0))); lo,hi=max(0,w-4),w+5; un=part(x,fl,cal,bed(B[:,lo:hi].mean(1)+fl,cal)).max(); rows.append(f"{t:5.2f} {'怪' if tr=='foe' else '他'} {k:8s} 单放 {al:5.0f} 连着别的 {un:5.0f}{'  <<' if un<al*.6 else ''}")
    print('\n'.join(rows),flush=True)
if __name__=='__main__':
    w=sys.argv[1:] or ('waver',)+MOVES
    for k in w: s,e=waver() if k=='waver' else crane_move(k); report(k,s,e)
