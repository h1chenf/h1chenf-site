"""两只怪的时间表：哪一段动作走到第几格放哪一声（一秒 60 格）。给游戏的包、试听页、试排全从这里拿，只改这一处。
一条 = [第几格开始放, 哪一声, 另加几分贝]。每个声音头上留的那点空已经算进去了，走到那一格直接放。
落壁影按 waver.gd 的 state 认，濡墨鹤按 crane.gd 的 clip 认（只有化成墨 melt 是 state）。格数是照姿势数据量的（t_crane.py），不是照 events 抄的。"""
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
 hebu=[[0,'red2'],[6,'kick'],[23,'kick'],[44,'skid'],[78,'red'],[95,'dive'],[108,'burst']],
 xuanzhen_up=[[42,'leap'],[79,'grab']], hang_fwd=[[21,'claw'],[40,'claw']], hang_back=[[21,'claw'],[40,'claw']],
 strike=[[30,'claw'],[36,'red'],[48,'drop'],[53,'dive'],[58,'claw'],[66,'strike'],[88,'pop',-8],[103,'claw']],
 stuck=[[30,'claw'],[36,'red'],[48,'drop'],[53,'dive'],[58,'claw'],[66,'strike'],[75,'tug']],
 struggle=[[0,'struggle']], free=[[10,'pop'],[59,'land']],
 kneel=[[25,'kneel']], getup=[[0,'getup']], death=[[37,'neck']], melt=[[0,'melt']])
# 没事滴一滴墨：隔几格到几格一滴。腿发抖的时候滴得密，是快要跪折的提示
BEAD=dict(idle=[70,130],walk=[70,130],hang=[70,130],kneel_hold=[45,90],idle_shaky=[20,42])
FADE=dict(ticks=3,always=['slide'],never=['bead','step'])        # 动作没放完就换了，那一段里还在响的 3 格收掉，打铁声才不糊；拖着走的不管怎么换都收；滴下来的墨、踩出来的水花由它响完
FAR=dict(from_m=5.,db_per_m=-1.,most_db=-12.)
# 一段动作有几格（排试听、量整场用）。落壁影的 slide 看他站多远，这里按三分之二秒排
LEN_W=dict(drip=60,slide=40,rise=30,sweep=70,push=63,sink=26,climb=56,dead=84)
def lens():
    import json
    c=json.load(open('/tmp/sfx/out/crane.json'))['clips']; return {k:v['n'] for k,v in c.items()}
if __name__=='__main__':
    import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from zc.foes import FOES
    use={c[1] for T in (WAVER,CRANE) for v in T.values() for c in v}|{'bead'}
    print('表里没用上的声音',sorted(set(FOES)-use),'表里有、没做的',sorted(use-set(FOES)))
    L=lens(); print('不认识的动作',[k for k in CRANE if k not in L and k!='melt'],'没排声音的动作',[k for k in L if k not in CRANE and k not in BEAD])
    for k,v in CRANE.items():
        for c in v:
            if k in L and c[0]>=L[k]-1: print('放不到',k,c,L[k])
