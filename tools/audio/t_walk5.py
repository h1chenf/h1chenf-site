"""木地板连着走、连着跑起来像不像脚步：四段身子各一趟，廊桥底下的雨声垫着，再干听一回"""
import sys,glob,json; sys.path.insert(0,'/tmp/sfx/src')
from t_ar import *; F='/tmp/sfx/final/'
GAP=dict(walk=.4417,run=.3)
def go(i,how,w,g,step='丁_踏木'):
    b=('0裸影','1缝腕','2裹躯','3披衣')[i]; P={s:[sf.read(p)[0] for p in sorted(glob.glob(f'{F}2_脚步/{step}/{b}/{how}_{s}_*.wav'))] for s in 'lr'}; n=smp(3.9); z=np.zeros((n,2)); t=.1; k=0; last={}
    while t<3.4:
        s='lr'[k%2]; q=[j for j in range(len(P[s])) if j!=last.get(s)]; j=q[int(w.integers(len(q)))]; last[s]=j; x=P[s][j]*db(g+w.uniform(-.8,.8)); o=smp(t); m=min(len(x),n-o); z[o:o+m]+=x[:m]; t+=GAP[how]*w.uniform(.98,1.02); k+=1
    return z
if __name__=='__main__':
    from hear import say
    L=json.load(open(F+'levels.json')); E=sf.read('/tmp/sfx/game/rain/eaves.ogg')[0]; w=np.random.default_rng(4)
    for i in range(4):
        for how in ('walk','run'):
            g=L[f'丁_踏木/{("0裸影","1缝腕","2裹躯","3披衣")[i]}']; z=go(i,how,w,g); say(f'{i} {how} 干',z.mean(1)/np.abs(z).max(),6); say(f'{i} {how} 檐下雨里',(z+E[FS*3:FS*3+len(z)]*db(-7)).mean(1),5)
