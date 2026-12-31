"""给拍好的片子垫上水面的雨，画面一格不动。垫水面.py 进.mp4 出.mp4 秒:地方 秒:地方 ...
地方是 none（没有水）、shore（水边）、eaves（水边的亭子底下），后头再加 :几秒，就用那么久慢慢换过去（人一步步走近水边的时候用）；也可以给拍片子时每秒打印的那份记录：垫水面.py 进.mp4 出.mp4 记录.txt [记录比片子早几秒]
片子里的雨是照空地上配的，水面垫小一点，整段不会忽然响起来。"""
import sys,os,re,subprocess,json; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, soundfile as sf, pyloudnorm as pl
FS=48000; HERE=os.path.dirname(os.path.abspath(__file__)); WATER=next(p for p in ('/tmp/sfx/final/18_四周/water_水面上的雨.wav',HERE+'/../../成品/18_四周/water_水面上的雨.wav','/mnt/project-files/sfx/第一章_12-30/成品/18_四周/water_水面上的雨.wav') if os.path.exists(p))
LV=dict(none=-90.,shore=-4.,eaves=-7.); OVER=.6          # 比片子里的雨小几分贝；换过去叠几秒
def pcm(p): r=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(FS),'-'],capture_output=True,check=True).stdout; return np.frombuffer(r,np.float32).reshape(-1,2).astype(float)
def marks(a):
    if len(a) and os.path.exists(a[0]):          # 记录：片子 12 秒，foot，x 3.20，……
        off=float(a[1]) if len(a)>1 else 0.; out=[]; 
        for t,room,x in re.findall(r'片子 (\d+) 秒，(\w+)，x (-?[\d.]+)',open(a[0],encoding='utf-8',errors='replace').read()):
            x=float(x); k='none' if room=='edge' else 'eaves' if room=='film' and -4.6<=x<4.9 else 'shore'
            if not out or out[-1][1]!=k: out.append((float(t)-.5-off,k,OVER))
        return out
    return [(float(q[0]),q[1],float(q[2]) if len(q)>2 else OVER) for q in (s.split(':') for s in a)]
if __name__=='__main__':
    i,o=sys.argv[1:3]; M=marks(sys.argv[3:]); y=pcm(i); n=len(y); t=np.arange(n)/FS
    m=y.mean(1); k=FS//10; e=np.sqrt((m[:n//k*k].reshape(-1,k)**2).mean(1)); quiet=np.quantile(e[e>1e-5],.25); seg=np.repeat(e<quiet*1.3,k); seg=np.r_[seg,np.zeros(n-len(seg),bool)]; base=pl.Meter(FS).integrated_loudness(y[seg])          # 没有脚步的那些地方，雨自己有多响
    w=sf.read(WATER)[0]; w=np.tile(w,(n//len(w)+1,1))[:n]; w=w*10**((base-pl.Meter(FS).integrated_loudness(w))/20)
    g=np.zeros(n)
    for a,k,over in [(0.,M[0][1] if M and M[0][0]<=0 else 'none',OVER)]+M: u=np.clip((t-a)/over,0,1); g=g*(1-u)+10**(LV[k]/20)*u
    end=np.minimum(1,np.convolve(np.abs(m),np.ones(FS//20)/(FS//20),'same')/(quiet*.5)); end[:-FS*2]=np.maximum(end[:-FS*2],np.clip(t[:-FS*2]/.5,0,1)); z=y+w*(g*end)[:,None]          # 头尾跟着片子自己的淡入淡出走
    p=np.abs(z).max(); z*=min(1.,.89/p); sf.write(o+'.wav',z,FS,subtype='PCM_24'); subprocess.run(['ffmpeg','-y','-v','error','-i',i,'-i',o+'.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',o],check=True); os.remove(o+'.wav')
    print('雨本来',round(base,1),'LUFS，整段',round(pl.Meter(FS).integrated_loudness(y),1),'→',round(pl.Meter(FS).integrated_loudness(z),1),'；水在哪几段',M)
