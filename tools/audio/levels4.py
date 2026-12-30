"""两只怪的轻重：跟主角的打铁声、砍中排在一把尺子上（从大雨里露出来多少，FOES 里写着）。改 音量表.csv、levels.json"""
import sys,os,csv,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from levels3 import *; from zc.tailor import FOES
if __name__=='__main__':
    J=[(v[1],k+'_*',v[3]) for k,v in FOES.items() if len(sys.argv)<2 or k in sys.argv[1:]]; at={v[1]:v[4] for v in FOES.values()}; nm={v[1]:k for k,v in FOES.items()}
    with ProcessPoolExecutor(4) as ex: O=list(ex.map(solve,J))
    rows=[r for r in csv.reader(open(F+'音量表.csv',encoding='utf-8-sig')) if r and not any(r[0]==o[0] for o in O)]; L=json.load(open(F+'levels.json'))
    for d,pat,g,w,m,so,a,b,c,pk in O: L[d.split('_',1)[1]]=g; rows.append((d,g,f'最要紧的一刻在第 {at[d]*1000:.0f} 毫秒')); print(f'{nm[d]:9s}{d:22s} 音量{g:6.1f} 想要{w:5.1f} 雨里{m:6.1f} 宋{so:5.1f} 露头 低{a:4.0f} 中{b:4.0f} 高{c:4.0f} 峰{pk:6.1f}',flush=True)
    json.dump(L,open(F+'levels.json','w'),ensure_ascii=False,indent=1)
    with open(F+'音量表.csv','w',newline='',encoding='utf-8-sig') as f: csv.writer(f).writerows(rows)
