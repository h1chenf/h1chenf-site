"""整场连起来（怪的声音垫着雨，不放主角的），让听声模型一秒一秒说像什么；顺便看怪的声音单独拿出来像什么"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
from scene import *; from hear import score,names
import numpy as np
from collections import Counter
BADW=('Fart','Bird','Pigeon','Pig','Oink','Speech','Music','Cat','Dog','Animal','Burping','Frog','Duck','Crow','Baby','Snoring','Whistle','Bell','Beep','Siren','Gunshot','Explosion','Fireworks','Fire','Vehicle')
def run(nm,s,end,which):
    y=sum(s.tr[k] for k in which)[:smp(end)].mean(1); H=Counter(); w=smp(.975)
    out=[]
    for i in range(0,len(y)-w,w//2):
        v=np.asarray(score(y[i:i+w])); v=v.reshape(-1,len(names)).max(0); o=np.argsort(-v)[:4]; out.append((i/FS,[(names[j],round(float(v[j]),2)) for j in o]))
        for j,n in enumerate(names):
            if any(n==b or n.startswith(b+',') or n.startswith(b+' ') for b in BADW) and v[j]>.15: H[n]=max(H[n],round(float(v[j]),2))
    print(f'{nm:9s}','＋'.join(which),'不该像的',dict(H.most_common(8)))
    if '-v' in sys.argv: [print('   %5.1f'%t,' '.join(f'{a}{b}' for a,b in q)) for t,q in out]
for k in ('waver',)+MOVES:
    s,e=waver() if k=='waver' else crane_move(k); run(k,s,e,('rain','foe')); run(k,s,e,('foe',))
