"""把留用的那些打成能直接放进 taper/ 的一包：名字全用英文，雨和脚步压成 ogg，剪线存 16 位 wav；轻重、对时、哪儿用哪样写在 sfx_table.json。"""
import sys,os,glob,json,shutil,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.base import *
from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; P='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); shutil.rmtree(P,ignore_errors=True); J=[]
def ogg(a,b,q=7): J.append(['ffmpeg','-y','-loglevel','error','-i',a,'-map_metadata','-1','-fflags','+bitexact','-c:a','libvorbis','-q:a',str(q),*(['-page_duration','20000'] if b.startswith('rain') else []),P+b]); os.makedirs(os.path.dirname(P+b),exist_ok=True)
for k,nm in (('street','甲_细密贴耳'),('open','乙_大雨压顶'),('eaves','丙_站在檐下'),('indoor','丁_屋里')): ogg(f'{F}1_雨打青石/rain_{nm}.wav',f'rain/{k}.ogg',8)
ST=(('wet','甲_踏水'),('dry','乙_踩实'),('shell','丙_壳响')); BODY=('0裸影','1缝腕','2裹躯','4完人壳'); T=dict(step={},snip={},rain={})
for k,ld in ST:
    T['step'][k]=[]
    for i,b in enumerate(BODY):
        T['step'][k].append(L[f'{ld}/{b}'])
        for g,n in (('walk',4),('run',3)) if k=='shell' else (('walk',6),('run',6)):          # 后添的几个见 more_steps.py
            for s in 'lr':
                for j in range(1,n+1): ogg(f'{F}2_脚步/{ld}/{b}/{g}_{s}_{j}.wav',f'step/{k}/{i}/{g}_{s}_{j}.ogg')
for k,nm,at in (('first','丙_绷着的线',.34),('wake','甲_剪子合上',.20),('burst','乙_线断',.02)):
    T['snip'][k]=dict(db=L['剪线/'+nm] if '剪线/'+nm in L else L['3_剪线/'+nm] if '3_剪线/'+nm in L else L[nm],cut_at=at); os.makedirs(P+'snip',exist_ok=True)
    for s in 'lr':
        for j in range(1,5): x,_=sf.read(f'{F}3_剪线/{nm}/snip_{s}_{j}.wav'); sf.write(f'{P}snip/{k}_{s}_{j}.wav',x+np.random.default_rng(j).triangular(-1,0,1,x.shape)/32768,FS,subtype='PCM_16')
with ThreadPoolExecutor(2) as ex: list(ex.map(lambda c:subprocess.run(c,check=True),J))
T['rain']=dict(db=-7.,loop=True,near={'indoor':'indoor','street':'street','open':'open','eaves':'eaves'}); T['step']['contact_at']=.012; T['step']['jitter']=dict(db=.8,pitch=.03); T['step']['walk_gap']=.4417; T['step']['run_gap']=.30
T['places']=dict(indoor=dict(rain='indoor',rain_db=-10,step='shell'),street=dict(rain='street',step='wet'),open=dict(rain='open',step='wet'),eaves=dict(rain='eaves',step='dry'),crane_fight=dict(rain=['street','open'],by='鹤剩多少血，越少越往 open 靠',step='dry'))
# 打铁、砍中：同一套名字，轻重先算进文件里，表里都是 +2，换一种就是换文件
PICK=dict(parry='丁戊己庚'.index('戊'),cut='丁戊己庚辛'.index('丁')); PA=('丁_脆','戊_铁砧','己_火星','庚_当啷'); CU=('丁_利','戊_碎壳','己_断竹','庚_喷墨','辛_铮')
def hits(src,lv,out,kinds):
    os.makedirs(P+out,exist_ok=True)
    for kd in kinds:
        for a in sorted(glob.glob(f'{F}{src}/{kd}_*.wav')): x,_=sf.read(a); x=x*db(lv-2); assert np.abs(x).max()<1,a; sf.write(P+out+'/'+os.path.basename(a),x+np.random.default_rng(5).triangular(-1,0,1,x.shape)/32768,FS,subtype='PCM_16')
hits('4_架刀/'+PA[PICK['parry']],L['架刀/'+PA[PICK['parry']]],'hit',('parry',)); hits('5_砍中/'+CU[PICK['cut']],L['砍中/'+CU[PICK['cut']]],'hit',('cut','heavy'))
for i,n in enumerate(PA): hits('4_架刀/'+n,L['架刀/'+n],'hit_备选/打铁声_'+n,('parry',))
for i,n in enumerate(CU): hits('5_砍中/'+n,L['砍中/'+n],'hit_备选/砍中_'+n,('cut','heavy'))
T['hit']=dict(parry=2.,cut=2.,heavy=2.,pitch=.05); T['master']=dict(db=-3.,limiter_ceiling_db=-.5)
json.dump(T,open(P+'sfx_table.json','w'),ensure_ascii=False,indent=1); n=sum(len(f) for _,_,f in os.walk(P)); print(n,'个文件',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(P) for f in fs)/1048576,1),'MB'); print(json.dumps(T,ensure_ascii=False))
