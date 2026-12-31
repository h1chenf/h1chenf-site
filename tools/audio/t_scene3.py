"""哪一刻像猪叫、像放屁：半秒一挪，把那一段里有哪几声列出来"""
import sys; sys.path.insert(0,'/tmp/sfx/src')
from scene import *; from hear import score,names
import numpy as np
W=[names.index(k) for k in ('Pig','Oink','Animal','Fart')]
for k,seed in [(a,b) for a in sys.argv[1].split(',') for b in range(int(sys.argv[2]))]:
    s,e=crane_move(k,seed) if k!='waver' else waver(2,seed); w=smp(.975)
    for which in (('rain','foe'),('foe',)):
        y=sum(s.tr[j] for j in which)[:smp(e)].mean(1)
        for i in range(0,len(y)-w,w//4):
            v=np.asarray(score(y[i:i+w])).reshape(-1,len(names)).max(0)
            if max(v[j] for j in W)>.15: t=i/FS; print(k,seed,'＋'.join(which),f'{t:5.2f}-{t+.975:5.2f}',{names[j]:round(float(v[j]),2) for j in W if v[j]>.1},'这一段里',[n for a,tr,n,g in s.log if tr=='foe' and t-.6<a<t+.9])
