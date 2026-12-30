"""灯火在屋里的雨、崖边的雨和风里各露出多少：试几档音量"""
import sys,json,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
from t_lv3 import *
T=json.load(open('/tmp/sfx/game/sfx_table.json')); G='/tmp/sfx/game/'
og=lambda p:sf.read(G+p)[0]; db=lambda g:10**(g/20)
r=T['rain']['db']; ind=og('rain/indoor.ogg')[:FS*12]*db(r-10); opn=og('rain/open.ogg')[:FS*12]*db(r)+og('around/wind.ogg')[FS*4:FS*16]*db(T['beds']['wind']['db'])
f=og('around/flame.ogg')
print('屋里雨',round(lufs(ind),1),'崖边雨加风',round(lufs(opn),1)) if 'lufs' in globals() else None
for name,bg in (('屋里',ind),('崖边',opn)):
    F=floor(bg); c=10**-3/F.sum()
    for g in (-4,-7,-10,-16,-19):
        x=f*db(g); p=part(x,F,c); print(name,g,'露出 中间',round(float(np.median(p)),1),'九成',round(float(np.percentile(p,90)),1),'最高',round(float(p.max()),1))
