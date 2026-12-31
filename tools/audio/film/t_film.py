"""剪好的片子查一遍：每一声写在第几秒，声音是不是真从那儿起来；四段壳各有多响、顶不顶头；画面和声音一样长。"""
import json,subprocess,sys,glob,os,numpy as np
from concurrent.futures import ThreadPoolExecutor
P='/tmp/sfx/page/'; M=json.load(open(P+'m_film.json'))['film']; tiers=sorted({f[-5] for f in glob.glob(P+'clips/*_[0-3].mp4')})
def wav(f): return np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',f,'-f','f32le','-ac','2','-ar','48000','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2)
def dur(f): 
    o=json.loads(subprocess.run(['ffprobe','-loglevel','error','-show_entries','stream=codec_type,duration','-of','json',f],capture_output=True,check=True).stdout)['streams']; return {s['codec_type']:float(s['duration']) for s in o}
def one(a):
    k,t=a; f=f'{P}clips/{k}_{t}.mp4'; x=wav(f); e=(x**2).mean(1); h=240; r=np.sqrt(e[:len(e)//h*h].reshape(-1,h).mean(1)); d=dur(f); bad=[]; off=[]
    for s,w in M[k]['at']:          # 引擎录下来，声音比记的那一格早一格（一格 17 毫秒），所以往前留 25 毫秒
        i=int(s*200); a_=np.sqrt((r[max(i-16,0):max(i-5,1)]**2).mean()); b=r[max(i-5,0):i+24].max(); g=20*np.log10(max(b,1e-7)/max(a_,1e-7))
        if g<3: bad.append((w,s,'只冒出 %.1f 分贝，前头正响着 %.0f'%(g,20*np.log10(max(a_,1e-7)))))
        if w in ('砍中','重刀','架住'): j=max(i-10,0); off.append((j+int(np.argmax(np.diff(np.log(r[j:i+10]+1e-5))))+1)/200-s)
    return k,t,round(20*np.log10(np.abs(x).max()+1e-9),1),round(10*np.log10(e.mean()+1e-12),1),abs(d['video']-d['audio']),round(d['video'],2),M[k]['len'],bad,off
with ThreadPoolExecutor(3) as ex: R=list(ex.map(one,[(k,t) for k in M for t in tiers if os.path.exists(f'{P}clips/{k}_{t}.mp4')]))
for t in tiers: r=[q for q in R if q[1]==t]; print('壳',t,'最高峰',{q[0]:float(q[2]) for q in r}); print('    平均',{q[0]:float(q[3]) for q in r})
o=np.array([x for q in R for x in q[8]])*1000; print('打到的那一下比写的早晚（毫秒）：中间',round(float(np.median(o))),'最早',round(float(o.min())),'最晚',round(float(o.max())),'，',len(o),'下'); print('画面声音差得最多',max(q[4] for q in R),'秒；跟写的长短差得最多',max(abs(q[5]-q[6]) for q in R))
for q in R:
    if q[7]: print('没冒出来的',q[0],'壳',q[1],q[7])
