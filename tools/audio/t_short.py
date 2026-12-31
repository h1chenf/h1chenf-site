"""短的声音量轻重时要不要垫空白：整包每一样，垫了和没垫差多少（没垫的时候，比一个窗口还短的会量小）"""
import sys,json,glob,os,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *
G='/tmp/sfx/game/'; pad=np.zeros((int(FS*.35),2)); from collections import defaultdict; D=defaultdict(list)
for p in glob.glob(G+'**/*.ogg',recursive=True)+glob.glob(G+'**/*.wav',recursive=True):
    if '备选' in p or 'rain/' in p or 'around/' in p: continue
    n=sf.info(p).duration
    if n<.2: D[os.path.relpath(p,G).rsplit('_',1)[0]].append((n,p))
for k,v in sorted(D.items()):
    a=[];b=[]
    for n,p in v:
        x,_=sf.read(p); x=x if x.ndim==2 else np.stack([x,x],1); x=x*10**(-6/20)
        a.append(part(x,fl,cal).max()); b.append(part(np.r_[pad,x,pad],fl,cal).max())
    print(f'{k:28s}{len(v)} 个 {np.mean([n for n,_ in v])*1000:4.0f} 毫秒  没垫 {np.mean(a):6.1f}  垫了 {np.mean(b):6.1f}  差 {np.mean(b)/max(np.mean(a),1e-9):.2f} 倍')
