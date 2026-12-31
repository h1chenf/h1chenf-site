"""把第五包打进给游戏的那一包（接在 pack4.py 后头跑）：acts/ 主角自己的动作、灯、翻窗、菜单；step/wood/ 木地板；around/ 风、水、灯火。表里添 acts、beds，step 多一种 wood，places 添三种地方、铺子换成踩木板。别的一个字节不动。后头写 table 就只改表，不重新压；写名字开头（比如 map_），就只压 acts/ 里这几样，别的不碰。"""
import sys,os,glob,json,shutil,re; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pack4 import one; from make5 import POOL,SHELLS,LIMBS; from zc.sew import START,LONG;          # START、LONG：血条上那三针在声音里第几秒勒住，自检拿去跟 blood.gd 对
from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; P='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); NAME=lambda k:k.replace('m_','menu_') if k.startswith('m_') else k
ACTS={NAME(k):v for k,v in POOL.items() if not k.startswith('wood') and k not in LIMBS}; LEAD=dict(draw=.20,quick=.016,sheathe=.012,raise_=.03,graze=.045)          # 要紧的那一刻在文件的第几秒：手搭上刀柄、刀面贴上皮子、刃口擦过去
BEDS=dict(wind=dict(db=-11.),stream=dict(db=-8.),flame=dict(db=-7.,near_m=1.,far_m=5.),valley=dict(db=-7.5),hall=dict(db=-7.),water=dict(db=-6.3)); CN=dict(wind='崖边的风',stream='桥下的水',flame='灯火',valley='谷里的风雨',hall='戏台那间大殿',water='水面上的雨')
AWAY=dict(rain_db=-3.5,lowpass_hz=6000)          # 镜头放开、整座塔露出来：跟前的雨和风退到这儿，谷里的涌上来（beds.valley，已经把这三分半补回来了）
PLACES=dict(indoor=dict(rain='indoor',rain_db=-10,step='wood',beds=dict(flame=-12)),street=dict(rain='street',step='wet'),open=dict(rain='open',step='wet',beds=dict(wind=-6)),ledge=dict(rain='open',step='wet',beds=dict(wind=0)),eaves=dict(rain='eaves',step='dry'),boards=dict(rain='open',step='wood',beds=dict(wind=-6,stream=-9)),deck=dict(rain='eaves',step='wood',beds=dict(stream=0,wind=-9)),stage=dict(step='dry',beds=dict(hall=0)),shore=dict(rain='open',rain_db=-3.5,step='wet',beds=dict(water=0,wind=-5.5)),shore_eaves=dict(rain='eaves',rain_db=-2,step='wet',beds=dict(water=-3.2)))          # shore：挨着一大片水，雨有一半落在水面上，合起来跟空地上一样响；shore_eaves：水边的亭子跟前，头顶是檐口，脚下还是那条湿石板路。stage：裁缝的戏台，大理石地，雨在墙外头，只有屋子自己的底
# 一页 20 毫秒：游戏里都是从半中间放起，一页要是一秒长，得先解开一秒才放得出来，卡 3 到 7 毫秒
def bed(k): import subprocess; subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{F}18_四周/{k}_{CN[k]}.wav','-map_metadata','-1','-fflags','+bitexact','-c:a','libvorbis','-q:a','5','-page_duration','20000',f'{P}around/{k}.ogg'],check=True)
ONLY=[a for a in sys.argv[1:] if a!='table' and a not in BEDS]; BED1=[a for a in sys.argv[1:] if a in BEDS]
if __name__=='__main__': list(map(bed,BED1))          # 后头写 hall、valley 这样的名字，只重压那一段，别的不碰
if __name__=='__main__' and 'table' not in sys.argv:
    if not ONLY:
        for d in ('acts','around','step/wood'): shutil.rmtree(P+d,ignore_errors=True); os.makedirs(P+d)
    J=[(p,f'{P}acts/{k}_{i+1}.ogg') for k,v in ACTS.items() if not ONLY or any(k.startswith(a) for a in ONLY) for i,p in enumerate(sorted(glob.glob(f"{F}{v['dir']}/{v['nm']}_*.wav")))]
    for i,b in enumerate(SHELLS if not ONLY else ()):
        os.makedirs(f'{P}step/wood/{i}'); J+=[(p,f'{P}step/wood/{i}/{os.path.basename(p)[:-4]}.ogg') for d in ('2_脚步','9_落地') for p in sorted(glob.glob(f'{F}{d}/丁_踏木/{b}/*.wav'))]
    with ThreadPoolExecutor(4) as ex: R=list(ex.map(one,J)); list(ex.map(bed,BEDS if not ONLY else ()))
    print(len(R),'个，长短差',{r[1] for r in R},'最高峰差 %.1f 到 %.1f 分贝'%(min(r[2] for r in R),max(r[2] for r in R)),'最响那一刻挪了最多 %.1f 毫秒'%max(abs(r[4]) for r in R)); print('误差最大的',sorted(((round(r[3],1),r[0]) for r in R),reverse=True)[:5]); print('头一下前面漏出来的（占最高峰）',sorted(((round(r[5],3),r[0]) for r in R),reverse=True)[:5])
if __name__=='__main__':
    T=json.load(open(P+'sfx_table.json')); keep=lambda T:json.dumps({k:v for k,v in T.items() if k not in ('acts','beds','places','step','away')},ensure_ascii=False); old=keep(T); lv=lambda v:L[v['dir'].split('_',1)[1]]
    T['acts']=dict(db={k:lv(v) for k,v in ACTS.items()},n={k:v['n'] for k,v in ACTS.items()},lead={k.rstrip('_'):x for k,x in LEAD.items()},pitch=.03,tight=[round(a+LONG,3) for a in START]); T['beds']=BEDS; T['away']=AWAY
    T['step']['wood']=[L['丁_踏木/'+b] for b in SHELLS]; T['step']['land']['wood']=[L['落地/丁_踏木/'+b] for b in SHELLS]; T['step']['n']={g:dict(walk=4 if g=='shell' else 6,run=3 if g=='shell' else 6,land=4) for g in ('wet','dry','shell','wood')}; T['places']={**PLACES,'crane_fight':T['places']['crane_fight']}
    assert old==keep(T); s=json.dumps(T,ensure_ascii=False,indent=1)
    s=re.sub(r'\[\s+(-?[\d.]+),\s+"(\w+)"(?:,\s+(-?[\d.]+))?\s+\]',lambda m:f'[{m[1]}, "{m[2]}"'+(f', {m[3]}]' if m[3] else ']'),s); s=re.sub(r'\[\s+(-?[\d.]+),\s+(-?[\d.]+)(?:,\s+"(\w+)")?\s+\]',lambda m:f'[{m[1]}, {m[2]}'+(f', "{m[3]}"]' if m[3] else ']'),s); s=re.sub(r'\[\s+"(\w+)",\s+(-?[\d.]+)\s+\]',r'["\1", \2]',s); assert json.loads(s)==T; open(P+'sfx_table.json','w').write(s)
    sz=lambda d:round(sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(P+d) for f in fs)/1048576,1); print(sum(len(f) for _,_,f in os.walk(P)),'个文件；acts',sz('acts'),'around',sz('around'),'step/wood',sz('step/wood'),'整包',sz(''),'MB')
