"""把 录招.gd 录下来的长片子切成一招一段，四段壳各一套，给试听页用；顺手记下每一段第几秒响什么。
film_cut.py [哪几段壳，不写就是录好了的都切]   出 /tmp/sfx/page/clips/招_壳.mp4、cover.jpg、m_film.json
FILM=别的文件夹/ film_cut.py   只重录了几招的时候：片子从那个文件夹拿，m_film.json 里只换这几招"""
import json,os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
F=os.environ.get('FILM','/tmp/sfx/film/'); P='/tmp/sfx/page/'; os.makedirs(P+'clips',exist_ok=True)
NAME={'run':'脚步','walk':'脚步','land':'落地','skid':'滑出去','slip':'脚底一滑','slam':'刀进地','ram':'肩膀撞','fling':'脱手','whirl':'抡一圈','yank':'拽回来','catch':'接住','taut':'线绷紧','tug':'一拽','rise':'撑起来','raise':'举刀','cut':'砍中','heavy':'重刀','parry':'架住','swing':'挥刀','jump':'蹬地'}
CROP='scale=960:540:flags=area,crop=640:400:160:70'          # 工程里写死了窗口大小以后，录出来是 1280 宽的
def what(k):
    if k.startswith(('limb/','act/')): return k.split('/')[1].split('_')[0]
    if k.startswith('swing/'): return 'swing'
    return k.split('/')[2].split('_')[0] if '/' in k else k
def clips(t):
    L=json.load(open(f'{F}壳{t}.json')); D={}; cur=None
    for n,k in L:
        if k.startswith('# '): 
            if cur: D[cur]['b']=n
            cur=k[2:]; D[cur]=dict(a=n,ev=[])
        elif k.startswith('> '): D[cur]['go']=n
        else: D[cur]['ev'].append((n,k))
    del D['完']; return D
tiers=[int(x) for x in sys.argv[1:]] or [t for t in range(4) if os.path.exists(f'{F}壳{t}.json')]; M={}; size=0; jobs=[]
for t in tiers:
    for id,c in clips(t).items():
        a=c['go']+1 if id=='wake' else c['a']+2; n=c['b']-a; o=f'{P}clips/{id}_{t}.mp4'         # 头两格还是上一段的画面；醒来从跪着开始
        ev=[]
        for k,s in c['ev']:
            w=NAME[what(s)]; x=round((k-a)/60,2)
            if ev and ev[-1][0]==x and w=='挥刀': continue
            ev.append([x,w])
        row=dict(len=round(n/60,2),at=ev)
        if id in M and M[id]!=row: print('跟头一段壳响的不一样',t,id,[e for e in zip(M[id]['at'],ev) if e[0]!=e[1]][:3],M[id]['len'],row['len'])
        M.setdefault(id,row)
        jobs.append(['ffmpeg','-y','-loglevel','error','-ss',f'{a/60:.5f}','-t',f'{n/60:.5f}','-i',f'{F}壳{t}.avi','-vf',CROP,'-af',f'afade=t=in:d=0.01,afade=t=out:st={n/60-.12:.3f}:d=0.12','-map_metadata','-1',
            '-c:v','libx264','-preset','slow','-crf','24','-profile:v','high','-pix_fmt','yuv420p','-g','120','-threads','1','-c:a','aac','-b:a','256k','-movflags','+faststart',o])
with ThreadPoolExecutor(4) as ex:
    for j in ex.map(lambda j:(subprocess.run(j,check=True),j)[1],jobs): size+=os.path.getsize(j[-1])
if 'FILM' in os.environ: M={**json.load(open(P+'m_film.json'))['film'],**M}
elif 0 in tiers:
    c=clips(0)['chuanzhen']; subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f"{(c['a']+103)/60:.4f}",'-i',f'{F}壳0.avi','-vf',CROP,'-frames:v','1','-q:v','3',P+'clips/cover.jpg'],check=True)
json.dump(dict(film=M),open(P+'m_film.json','w'),ensure_ascii=False); print(len(M),'招',len(tiers),'段壳',size//1024,'KB'); [print(k,v) for k,v in M.items()]
