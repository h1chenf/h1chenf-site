"""把挥刀、挨打、碎掉、落地、灼退打进给游戏的那一包（先跑 pack_game.py，再跑这个；这个只添不删别的）。轻重先算进文件里，一样东西只用一个分贝数，换一种就是换文件。"""
import sys,os,glob,json,shutil,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.base import *
from concurrent.futures import ThreadPoolExecutor
F='/tmp/sfx/final/'; P='/tmp/sfx/game/'; L=json.load(open(F+'levels.json')); T=json.load(open(P+'sfx_table.json')); B4=('0裸影','1缝腕','2裹躯','3披衣'); J=[]
PICK=dict(swing='乙_沉',hurt='甲_闷',shatter='丙_崩线',burn='甲_嗤')          # 用户没挑之前先装推荐的
ALL=dict(swing=('挥刀','6_挥刀',('甲_薄','乙_沉','丙_撕')),hurt=('挨打','7_挨打',('甲_闷','乙_裂')),shatter=('碎掉','8_碎掉',('甲_散','乙_裂','丙_崩线')),burn=('灼退','10_灼退',('甲_嗤','乙_卷')))
DB=dict(swing=-11.,hurt=-3.,shatter=-2.,burn=-4.); PEAK=dict(light=.090,heavy=.140)
rd=lambda p:sf.read(p)[0]
def wav(x,out): assert np.abs(x).max()<1,(out,np.abs(x).max()); os.makedirs(os.path.dirname(out),exist_ok=True); sf.write(out,x+np.random.default_rng(5).triangular(-1,0,1,x.shape)/32768,FS,subtype='PCM_16')
def put_kind(k,nm,out):
    zh,d,_=ALL[k]; shutil.rmtree(out,ignore_errors=True)
    if k=='swing':          # 每种最响的那一刻都挪到同一处，换了种类提前几格不用改
        for h in ('light','heavy'):
            for a in sorted(glob.glob(f'{F}{d}/{nm}/{h}_*.wav')):
                x=rd(a); m=smp(.045); i=smp(PEAK[h])-int(np.argmax(np.convolve((x**2).sum(1),np.ones(m)/m,'same'))); x=np.r_[np.zeros((i,2)),x] if i>=0 else fade(x[-i:],.004,0); wav(x*db(L[f'{zh}/{nm}/{h}']-DB[k]),f'{out}/{os.path.basename(a)}')
    elif k=='burn':
        for a in sorted(glob.glob(f'{F}{d}/{nm}/*.wav')): wav(rd(a)*db(L[f'{zh}/{nm}']-DB[k]),f'{out}/{os.path.basename(a)}')
    else:
        for i,b in enumerate(B4):
            for a in sorted(glob.glob(f'{F}{d}/{nm}/{b}/*.wav')): wav(rd(a)*db(L[f'{zh}/{nm}/{b}']-DB[k]),f'{out}/{i}/{os.path.basename(a)}')
if __name__=='__main__':
    for k,(zh,d,nms) in ALL.items():
        put_kind(k,PICK[k],P+k)
        for nm in nms: put_kind(k,nm,f'{P}五样_备选/{zh}_{nm}/{k}')
    T['step']['land']={}
    for g,ld in (('wet','甲_踏水'),('dry','乙_踩实'),('shell','丙_壳响')):
        T['step']['land'][g]=[L[f'落地/{ld}/{b}'] for b in B4]
        for i,b in enumerate(B4):
            for j in range(1,5): out=f'{P}step/{g}/{i}/land_{j}.ogg'; J.append(['ffmpeg','-y','-loglevel','error','-i',f'{F}9_落地/{ld}/{b}/land_{j}.wav','-map_metadata','-1','-fflags','+bitexact','-c:a','libvorbis','-q:a','7',out])
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda c:subprocess.run(c,check=True),J))
    n=lambda p:len(glob.glob(P+p)); T['swing']=dict(db=DB['swing'],peak_at=PEAK,n=dict(light=n('swing/light_*'),heavy=n('swing/heavy_*')),pitch=.05); T['hurt']=dict(db=DB['hurt'],hit_at=.004,n=n('hurt/0/*'),pitch=.04,fatal_db=-3.,guard_break=dict(late=.067,db=-4.)); T['shatter']=dict(db=DB['shatter'],start_at=.004,n=n('shatter/0/*'),pitch=.03); T['burn']=dict(db=DB['burn'],start_at=.004,n=n('burn/*'),pitch=.04)
    json.dump(T,open(P+'sfx_table.json','w'),ensure_ascii=False,indent=1); N=sum(len(f) for _,_,f in os.walk(P)); print(N,'个文件',round(sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(P) for f in fs)/1048576,1),'MB'); print(json.dumps({k:T[k] for k in ('swing','hurt','shatter','burn')},ensure_ascii=False),json.dumps(T['step']['land']))
