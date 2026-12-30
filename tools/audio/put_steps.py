"""把后添的脚步压好，放进给游戏的那一包：wet、dry 跟 pack_game.py 一样压 7 档，wood 跟 pack5.py 一样压 8 档。原来的文件一个不碰。跑完再跑 pack5.py table 改表"""
import sys,os,glob,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,soundfile as sf; from more_steps import LD,F; from concurrent.futures import ThreadPoolExecutor
P='/tmp/sfx/game/step/'; G=dict(踏水='wet',踩实='dry',踏木='wood')
def one(a):
    p,o,q=a; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',p,'-map_metadata','-1','-fflags','+bitexact','-c:a','libvorbis','-q:a',str(q),o],check=True); x=sf.read(p)[0]; y=sf.read(o)[0]; n=min(len(x),len(y)); return len(y)-len(x),20*np.log10(np.abs(y).max()/np.abs(x).max()),20*np.log10(np.sqrt(((x[:n]-y[:n])**2).mean()/(x**2).mean())),os.path.getsize(o)
if __name__=='__main__':
    J=[]
    for ld,(d,_,B) in LD.items():
        for i,b in enumerate(B):
            for p in sorted(glob.glob(f'{F}{d}/{b}/*.wav')):
                g,s,j=os.path.basename(p)[:-4].rsplit('_',2)
                if int(j)>(4 if g=='walk' else 3): J.append((p,f'{P}{G[ld]}/{i}/{g}_{s}_{j}.ogg',8 if ld=='踏木' else 7))
    with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,J))
    print(len(R),'个，',round(sum(r[3] for r in R)/1024),'KB；长短差',{r[0] for r in R},'；最高峰差 %.1f 到 %.1f 分贝；压出来的毛病最大 %.1f 分贝'%(min(r[1] for r in R),max(r[1] for r in R),max(r[2] for r in R)))
