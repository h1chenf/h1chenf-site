"""怪的时间表：哪一段动作走到第几格放哪一声（一秒 60 格）。给游戏的包、试听页、试排全从这里拿，只改这一处。
一条 = [第几格开始放, 哪一声, 另加几分贝]。每个声音头上留的那点空已经算进去了，走到那一格直接放。
落壁影按 waver.gd 的 state 认，濡墨鹤按 crane.gd 的 clip 认（只有化成墨 melt 是 state），裁缝按 act1.gd 的 clip 认（等着的时候叫 bao）。格数是照姿势数据量的（t_crane.py、tailor_curves.py），不是照 events 抄的。"""
WAVER=dict(
 drip=[[0,'drip']],                                  # 60 格，落到地上那一下在第 56 格
 slide=[[0,'slide']], back=[[0,'slide'],[75,'slide']], near=[[0,'slide',-6],[75,'slide',-6]],          # 到了就停，声音跟着收
 rise=[[0,'rise']],
 sweep=[[0,'gold'],[0,'wring'],[20,'sweep']],        # 第 30 格打到
 push=[[0,'gold'],[0,'wring'],[23,'push']],          # 第 30 格打到
 landed=[[0,'flop']], landed_dead=[[0,'flop',-6]],   # 被打飞，摔回地上那一格（不是 state）；已经砍散了的小一点
 dead=[[3,'die']],                                    # 晚 3 格：先听见刀，再听见它散
 sink=[[0,'sink']], climb=[[0,'drip',-6]])
CRANE=dict(
 walk=[[41,'step'],[86,'step']], turn=[[0,'turn']],
 dianmo=[[0,'coil'],[45,'gold'],[61,'stab']],        # 第 67 格刺到最快
 dianmo_stuck=[[9,'stuck'],[80,'pop']],
 tuobi=[[31,'dip'],[35,'red'],[60,'drag'],[106,'flick']],
 hebu=[[0,'red2',3],[6,'kick',-3],[23,'kick'],[44,'skid'],[78,'red',3],[95,'dive',-3],[108,'burst']],          # 往回吸的那一口跟它自己的风声叠着，不让一让就只剩一半
 xuanzhen_up=[[42,'leap'],[79,'grab']], hang_fwd=[[21,'claw'],[40,'claw']], hang_back=[[21,'claw'],[40,'claw']],
 strike=[[30,'claw'],[36,'red',3],[48,'drop',-3],[53,'dive',-3],[58,'claw',-3],[66,'strike'],[88,'pop',-8],[103,'claw']],
 stuck=[[30,'claw'],[36,'red',3],[48,'drop',-3],[53,'dive',-3],[58,'claw',-3],[66,'strike'],[75,'tug']],
 struggle=[[0,'struggle']], free=[[10,'pop'],[59,'land']],
 kneel=[[25,'kneel']], getup=[[0,'getup']], death=[[37,'neck']], melt=[[0,'melt']])
# 裁缝第一幕那一个来回。lai 是整段舞，头一刀碰上在第 112 格；拍子和格数差着一点，照 act1.gd 的 KEYS 换算过（zc/tailor.py 的 frame）。鞋跟哪一格踩下去照 tailor.json 的 steps
TAILOR=dict(
 lai=[[58,'whirl'],[79,'heel'],[93,'heel'],                       # 沉下去转起来，左刃在 111 格碰上
      [129,'heel',6],[130,'over'],                                 # 右刃从头顶劈，146
      [153,'spin'],[196,'stamp'],                                  # 转一圈左刃，182；甩起来的那条腿 196 落地
      [206,'heel'],[216,'heel'],[218,'pull2',2],[226,'skim',-3],        # 架不住：往回抽到 236 收住，腿扫出来，257 前后扫到他
      [270,'lift'],[276,'heel',3],                                 # 右刃从下往上撩，297
      [320,'mate'],[324,'heel',-3],[332,'heel',-3],[335,'gape'],   # 两片刃在头顶上扣成一把，一点一点张开
      [404,'shut'],[417,'ebb'],                                    # 合死在 412、413
      [468,'heel',-3],[487,'heel',-3],[505,'heel'],[509,'home'],[554,'heel',4],[564,'settle']],
 hui=[[14,'twirl'],[77,'heel',5],[98,'settle']], zhuan=[[14,'twirl',-2],[77,'heel',5],[98,'settle']],          # 没逮着他，拧回来
 ai1=[[0,'reel'],[8,'heel'],[19,'heel']], ai2=[[0,'reel'],[6,'heel'],[20,'heel']], ai3=[[0,'reel'],[16,'heel',3]],          # 归他砍的时候，挨一刀往后让
 # 下面不是动作，是 act1.gd 到那一刻自己叫的（sound.mark），头一个数是再等几格
 glint=[[0,'gold']], lit=[[0,'pull']],                             # 刃尖亮金芒；整条刃亮起来，架不住
 cut=[[2,'seam']], caught=[[4,'hook']],                            # 砍进去，断一针；他的刀被夹住，顺着刃滑脱
 beat=[[0,'pawl']], bar=[[0,'pawl',3]])                            # 八音盒走一齿，一拍一下，四拍头上重一点
# 没事滴一滴墨：隔几格到几格一滴。腿发抖的时候滴得密，是快要跪折的提示
# 第三样写的是别的声音：裁缝抱着空位置等的时候，绸子蹭绸子
BEAD=dict(idle=[70,130],walk=[70,130],hang=[70,130],kneel_hold=[45,90],idle_shaky=[20,42],bao=[70,170,'rustle'])
FADE=dict(ticks=3,always=['slide'],never=['bead','step','heel','stamp','shut','seam','hook','pawl','settle','rustle'],met=['whirl','over','spin','lift'])        # 动作没放完就换了，那一段里还在响的 3 格收掉，打铁声才不糊；拖着走的不管怎么换都收；滴下来的墨、踩出来的水花、鞋跟、合死的剪子由它响完；met 是刃碰上刀就收的，裁缝架住了动作不停，风声不收就盖着打铁声
FAR=dict(from_m=5.,db_per_m=-1.,most_db=-12.)
# 一段动作有几格（排试听、量整场用）。落壁影的 slide 看他站多远，这里按三分之二秒排
LEN_W=dict(drip=60,slide=40,rise=30,sweep=70,push=63,sink=26,climb=56,dead=84)
def lens():
    import json
    c=json.load(open('/tmp/sfx/out/crane.json'))['clips']; return {k:v['n'] for k,v in c.items()}
if __name__=='__main__':
    import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from zc.tailor import FOES
    use={c[1] for T in (WAVER,CRANE,TAILOR) for v in T.values() for c in v}|{'bead'}|{v[2] for v in BEAD.values() if len(v)>2}
    print('表里没用上的声音',sorted(set(FOES)-use),'表里有、没做的',sorted(use-set(FOES)))
    L=lens(); print('不认识的动作',[k for k in CRANE if k not in L and k!='melt'],'没排声音的动作',[k for k in L if k not in CRANE and k not in BEAD])
    for k,v in CRANE.items():
        for c in v:
            if k in L and c[0]>=L[k]-1: print('放不到',k,c,L[k])
    N=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'zc','tailor.json'))); N.pop('beat'); print('裁缝：不认识的动作',[k for k in TAILOR if k not in N and k not in ('glint','lit','cut','caught','beat','bar')],'放不到',[(k,c) for k,v in TAILOR.items() if k in N for c in v if c[0]>=N[k]['n']-1])
    st={k:{s[0] for s in N[k]['steps']} for k in N}; got={k:{c[0] for c in v if c[1] in('heel','stamp')} for k,v in TAILOR.items() if k in N}; print('踩下去没响的（413 是合剪子那一下，声音里带着）',{k:sorted(st[k]-got.get(k,set())) for k in st if st[k]-got.get(k,set())},'没踩却响的',{k:sorted(got[k]-st[k]) for k in got if got[k]-st[k]})
