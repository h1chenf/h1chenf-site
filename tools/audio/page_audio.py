"""给听音页打包：每组一条长 mp3，头上有一个对时用的尖点；雨首尾各多带一截，循环才接得上。"""
import sys,os,glob,json,subprocess; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from zc.base import *
F='/tmp/sfx/final/'; P='/tmp/sfx/page/'; os.makedirs(P+'audio',exist_ok=True); L=json.load(open(F+'levels.json')); rd=lambda p:sf.read(p)[0]; M=dict(rain={},step={},hit={})
def mp3(x,nm,br):
    w=f'/tmp/sfx/page/{nm}.wav'; sf.write(w,np.clip(x,-1,1),FS,subtype='PCM_24'); subprocess.run(['ffmpeg','-y','-loglevel','error','-i',w,'-map_metadata','-1','-id3v2_version','0','-write_xing','0','-c:a','libmp3lame','-b:a',br,P+f'audio/{nm}.mp3'],check=True); os.remove(w); print(nm,round(len(x)/FS,1),'秒',os.path.getsize(P+f'audio/{nm}.mp3')//1024,'KB',flush=True)
def sprite(items,nm,br='320k'):
    y=np.zeros((smp(.4),2)); y[smp(.1)]=.9; out=[y]; t=.4; pos=[]
    for p in items: s=rd(p); pos.append([round(t,5),round(len(s)/FS,4)]); s=np.r_[s,np.zeros((smp(.06),2))]; out.append(s); t+=len(s)/FS
    mp3(np.concatenate(out),nm,br); return pos
job=sys.argv[1]
if job=='rain':
    for k,c in zip('甲乙丙丁','abcd'): y=np.load(f'/tmp/sfx/out/rain48/{k}.npy').astype(float) if k!='丁' else rd(F+'1_雨打青石/rain_丁_屋里.wav'); q=smp(.25); mp3(np.r_[y[-q:],y,y[:q]],'rain_'+c,'256k'); M['rain'][c]=dict(len=48,db=-7)
elif job=='hit':          # 第二轮：a b c 是上一轮的甲乙丙（各两遍，拿来对比），d 往后是新的丁戊己庚辛
    I=[]; T=[]; N=dict(parry=(('a','甲_压得住'),('b','乙_金鸣留一口气'),('c','丙_闷铁'),('d','丁_脆'),('e','戊_铁砧'),('f','己_火星'),('g','庚_当啷')),cut=(('a','甲_撕'),('b','乙_泼'),('c','丙_闷'),('d','丁_利'),('e','戊_碎壳'),('f','己_断竹'),('g','庚_喷墨'),('h','辛_铮')),snip=(('a','甲_剪子合上'),('b','乙_线断'),('c','丙_绷着的线')))
    for g,ds in N.items():
        for c,nm in ds:
            d={'parry':'4_架刀/','cut':'5_砍中/','snip':'3_剪线/'}[g]+nm
            for k in (('cut','heavy') if g=='cut' else (g,)):
                ps=sorted(glob.glob(F+d+('/snip_r_*.wav' if k=='snip' else f'/{k}_*.wav')))
                if g!='snip' and c in 'abc': ps=ps[:2]
                T.append((k,c,len(ps),L[d[2:]])); I+=ps
    pos=sprite(I,'hits'); i=0
    for g,c,n,db in T: M['hit'].setdefault(g,{})[c]=dict(db=db,at=pos[i:i+n]); i+=n
elif job=='body':          # 不靠挑就先做的五样：挥刀、挨打、碎掉、落地、灼退，挤在一条里
    I=[]; T=[]; B4=('0裸影','1缝腕','2裹躯','3披衣'); W=lambda d,k,n:sorted(glob.glob(f'{F}{d}/{k}_*.wav'))[:n]; M['body']=dict(swing={},hurt={},shatter={},land={},burn={})
    def top(ps): k=smp(.045); return round(float(np.mean([np.argmax(np.convolve((rd(p)**2).sum(1),np.ones(k)/k,'same')) for p in ps]))/FS,4)
    for c,nm in zip('abc',('甲_薄','乙_沉','丙_撕')):
        for h,n in (('light',4),('heavy',3)): ps=W('6_挥刀/'+nm,h,n); T.append((('swing',c,h),L[f'挥刀/{nm}/{h}'],len(ps),top(ps))); I+=ps
    for kind,fn,nms,n in (('hurt','7_挨打',('甲_闷','乙_裂'),2),('shatter','8_碎掉',('甲_散','乙_裂','丙_崩线'),2),('land','9_落地',('甲_踏水','乙_踩实','丙_壳响'),2)):
        for c,nm in zip('abc',nms):
            for i,b in enumerate(B4): ps=W(f'{fn}/{nm}/{b}',kind,n); T.append(((kind,c,i),L[f'{fn[2:]}/{nm}/{b}'],len(ps),None)); I+=ps
    for c,nm in zip('ab',('甲_嗤','乙_卷')): ps=W('10_灼退/'+nm,'burn',3); T.append((('burn',c,0),L['灼退/'+nm],len(ps),None)); I+=ps
    pos=sprite(I,'body'); i=0
    for (k,c,h),g,n,pk in T:
        d=dict(db=g,at=pos[i:i+n]); i+=n
        if pk: d['pk']=pk
        if k=='burn': M['body'][k][c]=d
        elif k=='swing': M['body'][k].setdefault(c,{})[h]=d
        else: M['body'][k].setdefault(c,[]).append(d)
elif job=='foes':          # 两只怪，外加跟游戏共用的那张时间表
    from zc.foes import FOES; import foe_cues as C
    I=[]; T=[]; many=dict(gold=3,bead=4,step=4,claw=4,kick=4,red=3)
    for k,v in FOES.items():
        if v[1].startswith('24_') or '绸' in v[1]: continue          # 裁缝那一套不在这页一声一声点，整段的片子里有
        ps=sorted(glob.glob(f'{F}{v[1]}/{k}_*.wav'))[:many.get(k,2)]; T.append((k,L[v[1].split('_',1)[1]],len(ps),v[4])); I+=ps
    pos=sprite(I,'foes'); i=0; M['foe']={}
    for k,g,n,key in T: M['foe'][k]=dict(db=g,k=key,at=pos[i:i+n]); i+=n
    M['cue']=dict(w=C.WAVER,c=C.CRANE,bead=C.BEAD,always=C.FADE['always'],fade=C.FADE['ticks'],lw=C.LEN_W,lc=C.lens())
elif job=='acts':          # 第五批：拔刀收刀、闪、跳、灯、翻窗、菜单，外加落在木板上的。轻重、提前多少跟给游戏的同一张表
    from pack5 import ACTS,LEAD; I=[]; T=[]; many=dict(menu_move=4,quick=3,menu_press=3); M['act']={}
    for k,v in ACTS.items(): ps=sorted(glob.glob(f"{F}{v['dir']}/{v['nm']}_*.wav"))[:many.get(k,2)]; T.append((k,L[v['dir'].split('_',1)[1]],len(ps),{a.rstrip('_'):b for a,b in LEAD.items()}.get(k,0.))); I+=ps
    for i,b in enumerate(('0裸影','1缝腕','2裹躯','3披衣')): ps=sorted(glob.glob(f'{F}9_落地/丁_踏木/{b}/land_*.wav'))[:2]; T.append((f'land_{i}',L['落地/丁_踏木/'+b],len(ps),.012)); I+=ps
    pos=sprite(I,'acts'); i=0
    for k,g,n,at in T: M['act'][k]=dict(db=g,at=pos[i:i+n],**({'lead':at} if at else {})); i+=n
elif job=='beds':          # 风、桥底下的水、灯火，跟雨一样首尾各多带一截
    from pack5 import BEDS,CN; M['bed']={}
    for k,v in BEDS.items():
        if k in ('valley','hall'): continue          # 这两段页上只在片子里，不单放
        y=rd(f'{F}18_四周/{k}_{CN[k]}.wav'); q=smp(.25); mp3(np.r_[y[-q:],y,y[:q]],'bed_'+k,'192k'); M['bed'][k]=dict(len=round(len(y)/FS,5),db=v['db'])
else:
    ld=dict(a='甲_踏水',b='乙_踩实',c='丙_壳响',d='丁_踏木')[job]; I=[]; T=[]
    for t,nm in enumerate(('0裸影','1缝腕','2裹躯','3披衣' if job=='d' else '4完人壳')):          # 主角四段：披衣用完人壳那套；踩木板的单做了四段
        for gait in ('walk','run'):
            for s in 'lr': ps=[f'{F}2_脚步/{ld}/{nm}/{gait}_{s}_{i}.wav' for i in (1,2)]; T.append((t,gait,s,L[f'{ld}/{nm}'])); I+=ps
    pos=sprite(I,'steps_'+job); D=[dict(db=0,walk=dict(l=[],r=[]),run=dict(l=[],r=[])) for _ in range(4)]
    for i,(t,gait,s,db) in enumerate(T): D[t]['db']=db; D[t][gait][s]=pos[2*i:2*i+2]
    M['step'][job]=D
json.dump(M,open(P+f'm_{job}.json','w'))
