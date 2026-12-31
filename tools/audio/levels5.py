"""第五包的轻重：跟别的排在一把尺子上（从大雨里露出来多少，make5 里写着）。木地板四段：走路跑步同一档音量，按跑步定，跟踩水一样重。改 音量表.csv、levels.json"""
import sys,os,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from levels3 import *; from make5 import POOL,SHELLS,RUN
import levels3; levels3.rd=lambda p:np.pad(sf.read(p)[0],((smp(.05),smp(.35)),(0,0)))          # 前后垫一截空白再量：比一个窗口还短的（菜单那两下），头一下落在窗口边上，会量小两三倍
if __name__=='__main__':
    A=sys.argv[1:]; J=[(p['dir'],p['nm']+'_*',p['want'],k,p['at']) for k,p in POOL.items() if not k.startswith('wood') or k.endswith('land')]+[(f'2_脚步/丁_踏木/{b}','run_*',RUN[i],f'wood_{i}',.012) for i,b in enumerate(SHELLS)]; J=[j for j in J if not A or any(j[3].startswith(a) for a in A)]
    with ProcessPoolExecutor(4) as ex: O=list(ex.map(solve,[j[:3] for j in J]))
    rows=[r for r in csv.reader(open(F+'音量表.csv',encoding='utf-8-sig')) if r and not any(r[0]==o[0] for o in O)]; L=json.load(open(F+'levels.json'))
    for (d,pat,g,w,m,so,a,b,c,pk),j in zip(O,J): L[d.split('/',1)[1] if d.startswith('2_') else d.split('_',1)[1]]=g; rows.append((d,g,f'最要紧的一刻在第 {j[4]*1000:.0f} 毫秒')); print(f'{j[3]:12s}{d:24s} 音量{g:6.1f} 想要{w:5.1f} 雨里{m:6.1f} 宋{so:5.1f} 露头 低{a:4.0f} 中{b:4.0f} 高{c:4.0f} 峰{pk:6.1f}',flush=True)
    json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
    with open(F+'音量表.csv','w',newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(rows)
