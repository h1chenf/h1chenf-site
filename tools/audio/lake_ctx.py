"""水面那条底子放进水边那种地方：跟原来的大雨一样响不一样响、水边那一下露出多少、别的声音（脚步、打铁、怪的招前那一声）有没有给盖住。先跑 make_beds.py water 和 lake_parts.py save"""
import sys,glob,json,subprocess,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import numpy as np; from zc.base import *; from zc.rain import lufs; from mask import floor,part
G='/tmp/sfx/game/'; D='/tmp/sfx/out/beds/lake/'; T=json.load(open(G+'sfx_table.json'))
def rd(p): r=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar','48000','-'],capture_output=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).astype(float)
one=lambda pat:rd(sorted(glob.glob(G+pat,recursive=True))[0])
O=one('**/open.ogg'); E=one('**/eaves.ogg'); V=one('around/wind.ogg'); W=sf.read('/tmp/sfx/final/18_四周/water_水面上的雨.wav')[0]; n=min(map(len,(O,W,E,V))); O,W,E,V=O[:n],W[:n],E[:n],V[:n]; Lo=lufs(O); d=lambda x:10**(x/20)
Rd=T['rain']['db']; Wd=T['beds']['wind']['db']; A,B,C_=(float(x) for x in (sys.argv[1:4] or (-2.5,-3.6,-9.)))
old=O*d(Rd)+V*d(Wd-6); new=O*d(Rd+A)+W*d(Rd+Lo-lufs(W)+B)+V*d(Wd+C_); print(f'空地 {lufs(old):.2f}，水边 {lufs(new):.2f}；水面那条自己 {Lo+B+Rd:.1f}（文件 {lufs(W):.1f}，表里 db 合 {Rd+Lo-lufs(W)+B-A:.2f}，跟着整条雨小 {A}）')
np.save('/tmp/sfx/out/beds/shore.npy',new.astype(np.float32)); fo,fn=floor(old),floor(new); c0=1e-3/fo.sum()
P={k[:-4]:np.load(D+k).astype(float)[:n] for k in ('near.npy','far.npy','big.npy','wash.npy','lap.npy','body.npy')}; s=sum(P.values()); g=d(-23-lufs(s))*d(Rd+Lo-lufs(W)+B)
L=part(P['lap']*g,fn,c0); q=np.sort([L[i:i+400].max() for i in range(0,len(L)-400,400)])[::-1]; print('水边那一下在雨里露出：最响几回',np.round(q[:6],1),'中间',round(float(np.median(q)),1))
print('各样声音，空地上 → 水边：')
for nm,pat,db_ in (('缝腕跑','step/wet/1/run_*',None),('裹躯跑','step/wet/2/run_*',None),('打铁','hit/**/parry*',None),('轻刀砍中','hit/**/cut*',None),('怪往回吸','foes/red_*',None),('怪灯芯爆','foes/gold_*',None)):
    F=sorted(glob.glob(G+pat,recursive=True))[:4]
    if not F: print('  没找到',nm); continue
    print(f'  {nm}',*(round(float(np.mean([part(np.pad(rd(p),((4800,4800),(0,0)))*.5,f,c0).max() for p in F])),1) for f in (fo,fn)))
