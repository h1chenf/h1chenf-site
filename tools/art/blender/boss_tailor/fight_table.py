"""裁缝打架用的表：哪一招、第几个 tick 到第几个 tick 有伤害、能不能架，还有出招的远近、轮换和数值。

数字都是起步值，跑完自检、用户试玩后再调。时间单位是 tick（1/60 秒），距离是米（从她的胯量起，正 = 她面朝的那边）。

HITS 每一条：
  win   从哪个 tick 到哪个 tick 刃是活的。人碰到刃的那一个 tick 就掉血，不等动作停住
  src   哪片刃：R / L / RL，body = 整个人连剪子都是（纺锤），hands = 投技伸出来的手
  kind  gold = 金芒，架得住；red = 红光，架不住要闪；grab = 投技，架不住要闪
  dmg   掉几滴血（主角 0 死 3 滴）
  lim   只算身前这一段（米），背后收回来的刃不伤人
  abs   框相对这段动作的起点（飞出去的刃），不写就相对她的胯
  rect  不照刃算，直接给一个框 (x0, z0, x1, z1)：投技伸手的地方比主角头顶还高，照手算会抓不着人
  glint 哪个 tick 在哪里亮预警：R / L 刃尖附近，O 合剪的铆钉，H 伸出来的手，C0–C2 第几道粉线中间
  side  主角该朝哪边架：self = 她现在站的地方（不写就是它），start = 她出招时站的地方（会从主角身上穿过去的招），
        blade = 刃飞来的那一边
        （连打里几刀写同一个 id：算一组，架住头一刀后面几刀只磕火星，闪开头一刀后面几刀也不追；一组只亮一次预警）
  parry 架住以后：go = 晃一下，拍子照走；open = 被弹开，这一招就断了；drop = 飞着的刃被打落；spin = 打着转摔出去
"""

import copy

HITS = {}


def _cuts(*q, glint, lim=(-0.2, 2.9), kind="gold", dmg=1, **more):
    """连打里的一组刀：q 是一串 (从第几格, 到第几格, 哪片刃)。"""
    return [
        dict(id="1", win=(a, b), src=src, kind=kind, dmg=dmg, lim=lim, glint=glint if k == 0 else None, **more)
        for k, (a, b, src) in enumerate(q)
    ]


HITS.update(
    kuai1=_cuts((25, 33, "R"), (38, 45, "L"), (51, 59, "R"), glint=(9, "R")),
    chong1=_cuts((29, 37, "R"), glint=(12, "R")),
    ci1=_cuts((27, 37, "R"), glint=(9, "R"), lim=(-0.2, 3.2)),
    xuan1=_cuts((18, 26, "L"), (29, 37, "R"), glint=(1, "L")),
    ti1=_cuts((15, 24, "footL"), glint=(1, "F")),
    yue1=_cuts((33, 41, "RL"), glint=(14, "R")),
    hui1=_cuts((22, 31, "R"), glint=(5, "R"), lim=(-2.9, 0.2)),
    hui2=_cuts((21, 30, "L"), glint=(4, "L"), lim=(-2.9, 0.2)),
    fan1=_cuts((23, 31, "R"), glint=(5, "R")),
    jie1=_cuts((37, 46, "L"), glint=(17, "L")),
    jie2=_cuts((33, 43, "L"), glint=(14, "L"), lim=(-0.2, 3.2)),
    ti2=_cuts((14, 23, "footL"), glint=(1, "F"), lim=(-2.9, 0.2)),
    sao1=_cuts((23, 31, "R"), glint=(6, "R")),
    kong1=_cuts((16, 26, "RL"), glint=(3, "L")),
    jian1=_cuts((39, 47, "RL"), glint=(14, "O"), lim=(0.0, 2.7), kind="red", dmg=2),
    hua1=_cuts((24, 42, "R"), glint=(8, "R"), side="start"),
    fei1=[
        dict(id="1", win=(25, 41), src="R", kind="gold", dmg=1, abs=True, glint=(8, "R"), parry="drop", side="blade"),
        dict(id="2", win=(71, 87), src="R", kind="gold", dmg=1, abs=True, glint=(56, "R"), parry="drop", side="blade"),
    ],
    yao1=[dict(id="1", win=(50, 66), src="hands", kind="grab", dmg=1, rect=(0.0, 0.2, 1.0, 1.9), glint=(24, "H"))],
)
HITS.update(
    liao2=_cuts((17, 27, "RL"), glint=(3, "R"), lim=(-0.2, 3.3)),
    heng2=_cuts((28, 36, "RL"), glint=(9, "R"), lim=(-0.2, 3.4)),
    lun2=_cuts((25, 33, "RL"), (50, 58, "RL"), glint=(7, "R"), lim=(-0.2, 3.4)),
    ka2=_cuts((25, 30, "RL"), (38, 43, "RL"), (52, 57, "RL"), glint=(8, "O"), lim=(0.0, 3.4)),
    chong2=_cuts((32, 40, "RL"), glint=(12, "R"), lim=(-0.2, 3.3)),
    jian2=_cuts((44, 51, "RL"), glint=(18, "O"), lim=(0.0, 3.4), kind="red", dmg=2),
    xie2=_cuts((21, 29, "RL"), glint=(5, "R"), lim=(-0.2, 3.3)),
    pi2=_cuts((29, 37, "RL"), glint=(9, "R"), lim=(-0.2, 3.3)),
    hui3=_cuts((15, 24, "RL"), glint=(2, "R"), lim=(-3.3, 0.2)),
    hui4=_cuts((18, 26, "RL"), glint=(4, "R"), lim=(-3.3, 0.2)),
    tuo2=_cuts((35, 43, "RL"), glint=(20, "R"), lim=(-3.4, 0.2)),
    jie3=_cuts((38, 47, "RL"), glint=(17, "R"), lim=(-0.2, 3.3)),
    jie4=_cuts((24, 31, "RL"), glint=(9, "O"), lim=(0.0, 3.4)),
    chuan2=[dict(id="1", win=(28, 48), src="body", kind="gold", dmg=1, glint=(9, "R"), parry="spin", side="start")],
    zhui2=[dict(id="1", win=(46, 55), src="RL", kind="red", dmg=2, glint=(18, "C0"), fat=0.12)],
)
HITS.update(  # 整场演出里新加的几段（moves_show.py）
    wu1=[
        dict(id="1", win=(121, 130), src="R", kind="gold", dmg=1, lim=(-0.3, 3.0), glint=(94, "R")),
        dict(id="2", win=(181, 189), src="R", kind="gold", dmg=1, lim=(-0.3, 3.0), glint=(156, "R")),
    ],
    ying1=_cuts((57, 64, "RL"), glint=(24, "O"), lim=(0.2, 4.0), parry="go"),
    die1=_cuts((28, 37, "R"), glint=(9, "R"), lim=(-0.6, 3.0)),
    duan1=_cuts((42, 50, "RL"), glint=(24, "R")),
    qun2=[dict(id="1", win=(69, 80), src="RL", kind="gold", dmg=1, glint=(44, "R"), parry="open", fat=0.12)],
)

# 每段动作进游戏时的说明。
#   scale  根位移可以按离主角多远缩放到几倍（踩线滑、腾空的才行，踩实了脚的不行）
#   ref    线、粉线、飞着的刃相对什么：origin = 这段动作的起点，root = 她的胯
#   flip   走完以后人是背对原来方向的：接下一段之前把朝向翻过来
#   stuck  这几个 tick 里她收不了招，是还手的时候
#   track  [从哪个 tick, 到哪个 tick, 每个 tick 最多挪几米]：人在天上、还没扎下来的这一段，跟着主角挪落点；过了就锁死
#   flow   连打用的那几招（moves_flow1.py）：
#            a / b   从哪个架子起、落到哪个架子（N 左脚在前，A 右脚在前）
#            c       哪几格刃到人跟前；arm 那时候人在她胯前多远最合适（负 = 背后）。脚下走多远照这个放大缩小，lo–hi 倍
#            glide   只有这几格能放大缩小（腾空、踩线滑的时候），不写就是整段
#            link    从这一格起可以接下一招；free 没有下一招时，从这一格起又挡得住刀了
#            pass    会从主角身上穿过去；fixed 脚下不照主角放大缩小（刃飞在外头、或者用 scale 的那几招）
#   hold   (最少, 最多)：起手有时候多憋这么多格再放
#   skip   从第几格放起；out 放到第几格就算完（旧招头尾是从站直的架子起、收的，连打里用不上）
CLIPS = {
    "zhan1": {},
    "zou1": {},
    "tui1": {},
    "zhuan1": dict(flip=True, flow=dict(a="N", b="N", c=[], link=16, free=0)),
    "hou1": dict(flow=dict(a="N", b="N", c=[], link=26, free=22)),
    "kuai1": dict(flow=dict(a="N", b="A", c=[28, 41, 54], arm=1.40, lo=0.0, hi=1.5, link=62, free=74)),
    "chong1": dict(flow=dict(a="N", b="A", c=[32], arm=1.40, glide=(11, 29), lo=0.12, hi=2.0, link=42, free=54)),
    "ci1": dict(flow=dict(a="N", b="A", c=[30], arm=1.85, lo=0.1, hi=1.5, link=43, free=56), hold=(8, 18)),
    "xuan1": dict(flow=dict(a="A", b="N", c=[21, 32], arm=1.45, lo=0.0, hi=1.6, link=43, free=52)),
    "ti1": dict(flow=dict(a="A", b="N", c=[18], arm=1.15, lo=0.0, hi=2.0, link=35, free=40)),
    "yue1": dict(
        flow=dict(a="A", b="N", c=[37], arm=1.40, glide=(13, 35), lo=0.10, hi=1.5, link=96, free=94), stuck=(42, 94)
    ),
    "hui1": dict(flip=True, flow=dict(a="N", b="N", c=[26], arm=-1.45, lo=0.0, hi=1.6, link=42, free=52)),
    "hui2": dict(flip=True, flow=dict(a="A", b="A", c=[25], arm=-1.45, lo=0.0, hi=1.6, link=40, free=52)),
    "bo1": dict(flow=dict(a="N", b="N", c=[], link=14, free=0)),
    "bo2": dict(flow=dict(a="A", b="A", c=[], link=14, free=0)),
    "bo3": dict(flow=dict(a="N", b="N", c=[], link=14, free=0)),
    "fan1": dict(flow=dict(a="N", b="A", c=[26], arm=1.40, lo=0.0, hi=1.7, link=38, free=50)),
    "jie1": dict(flow=dict(a="A", b="N", c=[41], arm=1.40, lo=0.0, hi=1.9, link=54, free=60)),
    "jie2": dict(flow=dict(a="A", b="N", c=[37], arm=1.80, lo=0.0, hi=1.7, link=54, free=58)),
    "ti2": dict(flip=True, flow=dict(a="A", b="A", c=[17], arm=-1.35, lo=0.0, hi=1.8, link=38, free=46)),
    "tuo1": dict(flip=True, flow=dict(a="N", b="N", c=[], link=31, free=26)),
    "sao1": dict(flow=dict(a="N", b="A", c=[26], arm=1.40, lo=0.0, hi=1.9, link=42, free=56)),
    "kong1": dict(flow=dict(a="N", b="N", c=[19], arm=0.90, lo=0.0, hi=3.0, link=44, free=48)),
    "jian1": dict(
        flow=dict(a="N", b="N", c=[44], arm=1.45, glide=(37, 50), lo=0.15, hi=1.5, link=96, free=92), stuck=(50, 90)
    ),
    "hua1": dict(
        flip=True,
        flow=dict(a="N", b="N", c=[33], arm=0.30, glide=(14, 50), lo=0.30, hi=1.6, link=66, free=70, **{"pass": True}),
    ),
    "fei1": dict(flow=dict(a="N", b="N", c=[], link=102, free=100, fixed=True)),
    "yao1": dict(
        scale=(0.35, 1.3), ref="root", stuck=(70, 104), flow=dict(a="N", b="N", c=[], link=114, free=112, fixed=True)
    ),
    "yaowu_zhong": {},
    "jia": {},
    "tan": {},
    "jinjin": {},
    "zhan2": {},
    "zou2": {},
    "tui2": {},
    "zhuan2": dict(flip=True, flow=dict(a="N", b="N", c=[], link=33, free=0)),
    "hou2": dict(flow=dict(a="N", b="N", c=[], link=31, free=26)),
    "liao2": dict(flow=dict(a="N", b="A", c=[20], arm=1.70, lo=0.0, hi=1.6, link=40, free=80)),
    "heng2": dict(flow=dict(a="N", b="A", c=[31], arm=1.80, lo=0.0, hi=1.5, link=50, free=88), hold=(8, 18)),
    "lun2": dict(flow=dict(a="N", b="A", c=[28, 53], arm=1.70, lo=0.0, hi=1.6, link=72, free=110)),
    "ka2": dict(flow=dict(a="N", b="A", c=[27, 40, 54], arm=1.65, lo=0.0, hi=1.6, link=76, free=104)),
    "chong2": dict(flow=dict(a="N", b="A", c=[35], arm=1.70, glide=(11, 33), lo=0.12, hi=1.5, link=54, free=92)),
    "jian2": dict(
        flow=dict(a="N", b="N", c=[47], arm=1.80, glide=(41, 53), lo=0.15, hi=1.3, link=104, free=102), stuck=(54, 94)
    ),
    "xie2": dict(flow=dict(a="A", b="N", c=[24], arm=1.70, lo=0.0, hi=1.6, link=42, free=44)),
    "pi2": dict(flow=dict(a="A", b="N", c=[33], arm=1.70, lo=0.0, hi=1.5, link=65, free=66), hold=(8, 18)),
    "hui3": dict(flip=True, flow=dict(a="N", b="N", c=[18], arm=-1.70, lo=0.0, hi=3.0, link=42, free=44)),
    "hui4": dict(flip=True, flow=dict(a="A", b="N", c=[21], arm=-1.70, lo=0.0, hi=2.0, link=44, free=46)),
    "tuo2": dict(
        flip=True, flow=dict(a="N", b="N", c=[38], arm=-1.80, glide=(5, 20), lo=0.15, hi=1.1, link=68, free=66)
    ),
    "bo4": dict(flow=dict(a="N", b="N", c=[], link=14, free=0)),
    "bo5": dict(flow=dict(a="N", b="N", c=[], link=14, free=0)),
    "jie3": dict(flow=dict(a="A", b="A", c=[41], arm=1.70, lo=0.0, hi=1.6, link=56, free=90)),
    "jie4": dict(flow=dict(a="A", b="A", c=[27], arm=1.70, lo=0.0, hi=1.6, link=50, free=81)),
    "hou3": dict(flow=dict(a="A", b="N", c=[], link=32, free=27)),
    "hou4": dict(flow=dict(a="N", b="N", c=[], link=32, free=27)),
    "chuan2": dict(
        flip=True,
        flow=dict(a="N", b="N", c=[34], arm=1.60, glide=(26, 52), lo=0.5, hi=1.25, link=68, free=66, **{"pass": True}),
    ),
    "zhui2": dict(
        scale=(0.3, 1.9),
        ref="root",
        stuck=(56, 104),
        track=(22, 38, 0.05),
        flow=dict(a="N", b="N", c=[], link=118, free=112, fixed=True),
    ),
    "jia2": {},
    "tan2": {},
    "bai": {},
    # 整场演出（moves_show.py）。own = 身上的线这一段自己画着，游戏别再补
    "kai1": dict(own=True),
    "li1": {},
    "xian1": dict(own=True),
    "wu1": dict(own=True, flow=dict(a="N", b="A", c=[124, 184], arm=1.55, glide=(64, 184), lo=0.0, hi=1.6, link=228, free=236)),
    "wu3": dict(own=True, stuck=(40, 124), flow=dict(a="N", b="N", c=[], link=178, free=176, fixed=True)),
    "mu1": dict(own=True),
    "pao1": dict(own=True),
    "ying1": dict(own=True),
    "li3": dict(own=True),
    "jinjin3": dict(own=True),
    "zhi1": dict(own=True),
    "qun1": dict(own=True),
    "qun2": dict(
        own=True,
        scale=(0.35, 1.7),
        ref="root",
        stuck=(80, 118),
        track=(40, 60, 0.05),
        flow=dict(a="N", b="N", c=[], link=138, free=134, fixed=True),
    ),
    "die1": dict(own=True, flow=dict(a="A", b="A", c=[31], arm=1.30, lo=0.0, hi=1.7, link=54, free=62)),
    "duan1": dict(own=True, flow=dict(a="N", b="A", c=[45], arm=1.35, lo=0.0, hi=2.4, link=62, free=74), hold=(6, 14)),
    "luo1": dict(own=True),
    # 第三版动作（moves_dance.py）：姿势册，只用来看
    "ce": dict(own=True),
    "yang": {},
}

# 每段动作的哪一格响什么：(最响的是哪一格, 声音, 多少 dB)。声音是 make_sfx.py 滤出来的，临时的，默认不放；架住、砍中、瘫下去那几声是全游戏共用的，不在这儿。
SOUNDS = {
    "yaowu_zhong": [(44, "snip", -3), (46, "snap", -5)],
    "jia": [(9, "cloth", -15)],
    "tan": [(20, "stab", -12), (31, "knee", -8), (150, "grip", -16)],
    "jinjin": [
        (27, "knee", -10),
        (74, "snap", -2),
        (105, "grip", -14),
        (118, "grip", -6),
        (127, "snip", -9),
        (166, "sweep", -13),
    ],
    "jia2": [(9, "cloth", -15)],
    "tan2": [(20, "stab", -9), (31, "knee", -8), (150, "grip", -16)],
    "bai": [(3, "grip", -8), (10, "knee", -8), (16, "grip", -13)],
}
SOUND_LEAD = dict(sweep=10, cloth=12, snip=5, thread=9)  # 声音自己要这么多格才到最响，提前放

# 她怎么想（所有 BOSS 共用的脑子 game/mind/mind.gd 照这张表挑招；怎么填见 game/mind/说明.md）。一个阶段一张。
#   stand / walk / back / hop / turn  站、逼近、后撤（循环）、往后跃开、只转身不出手
#   guard   两种挡刀的动作；ward = [挡几刀以后反斩：最少, 最多]；riposte 反斩那一招
#   foil    刀被架开以后借着那股劲接哪一招（从 N、A 两个架子各能用哪几招）；give = 一串里被架开几次就露空子
#   press   两秒里挨了三刀，或者刚从瘫倒、露空子里缓过来：抢回主动用哪几招
#   flee    主角贴在背后时往前掠开的那一招；behind 主角闪到背后：从 N、A 两个架子各能用哪几招
#   string  一串接几招（最少, 最多）；calm = 两串之间踱几格（占上风时, 被压着时）；band = 踱步想离主角多近到多远（米）
#   start   起手的招；leap 往后跃开以后扑回来的招；A、N 到了那个架子能接的招；air 他在跟前跳起来时用的
#     每一条：m 招名，d 主角在多远（米）才出，w 份量，cd 隔多少格才再出，room / back 身前、身后要有多少空地，end 收尾的大招
#   下面几样是 12-25 加的（制作人定的：要记性、要假动作、先教后变、能换题），在 _acts() 里按幕填进去：
#   dial    这一幕的旋钮（见 DIALS）；不写 dial 的幕照 12-22 的老打法，一个数不变
#   phrases 先教后变：dial 的 vary = 0 时只照这几句打，一句 = 从起手接下去的几招
#   beats   写在某一条招上：这一招专治他哪种习惯（见 BEATS）
#   feint   假动作：抬起来像是要出 m，走到第 at 格（最早, 最晚；要比这一招亮预警的那一格早）收回去，
#           从 to 那个架子能接的招里换一招真的
_BACK = (-2.7, 0.0)
_PRESS = [
    dict(m="jie1", d=(-0.3, 3.2), w=4),
    dict(m="jie2", d=(0.0, 3.6), w=4),
    dict(m="hou1", d=(-0.3, 2.6), w=2, back=2.2),
]
MIND = [
    dict(
        stand="zhan1",
        walk="zou1",
        back="tui1",
        hop="hou1",
        flee="tuo1",
        turn="zhuan1",
        guard=dict(N=["bo1", "bo3"], A=["bo2"]),
        ward=(2, 3),
        riposte="fan1",
        foil=dict(
            A=[
                dict(m="jie1", d=(-0.3, 3.2), w=4),
                dict(m="jie2", d=(0.0, 3.6), w=4),
                dict(m="hou1", d=(-0.3, 2.6), w=2, back=2.2),
            ],
            N=[dict(m="hou1", d=(-0.3, 2.6), w=3, back=2.2), dict(m="kuai1", d=(0.0, 2.4), w=2)],
        ),
        press=dict(A=_PRESS, N=_PRESS),
        give=3,
        behind=dict(
            N=[dict(m="hui1", d=_BACK, w=4), dict(m="tuo1", d=_BACK, w=2, room=2.6)],
            A=[dict(m="hui2", d=_BACK, w=3), dict(m="ti2", d=_BACK, w=3)],
        ),
        air=dict(m="kong1", d=(-0.2, 2.4), cd=300),
        string=(2, 4),
        calm=(18, 52),
        band=(1.7, 3.3),
        start=[
            dict(m="kuai1", d=(0.0, 2.8), w=5),
            dict(m="ci1", d=(1.2, 3.7), w=3),
            dict(m="chong1", d=(2.5, 6.8), w=4),
            dict(m="sao1", d=(0.3, 3.0), w=2),
            dict(m="hou1", d=(0.0, 1.8), w=1.5, cd=300, back=3.2),
            dict(m="hua1", d=(1.8, 5.8), w=1.5, cd=300, room=5.0),
            dict(m="jian1", d=(0.8, 4.2), w=1.5, cd=420, room=2.0),
            dict(m="yao1", d=(1.4, 4.4), w=1.2, cd=1200, room=3.2),
            dict(m="fei1", d=(3.2, 6.6), w=2, cd=420, room=2.0),
        ],
        leap=[
            dict(m="ci1", d=(1.2, 3.9), w=4),
            dict(m="chong1", d=(2.5, 6.8), w=5),
            dict(m="hua1", d=(1.8, 5.8), w=2, cd=300, room=5.0),
            dict(m="fei1", d=(3.2, 6.6), w=2, cd=420, room=2.0),
        ],
        A=[
            dict(m="xuan1", d=(0.0, 2.7), w=5),
            dict(m="ti1", d=(0.0, 2.0), w=3),
            dict(m="yue1", d=(1.7, 5.4), w=3, end=True),
        ],
        N=[
            dict(m="kuai1", d=(0.0, 2.8), w=4),
            dict(m="ci1", d=(1.2, 3.8), w=3),
            dict(m="chong1", d=(2.6, 6.6), w=4),
            dict(m="sao1", d=(0.3, 3.0), w=2.5),
            dict(m="hua1", d=(1.8, 5.8), w=1.5, cd=300, room=5.0),
            dict(m="jian1", d=(0.8, 4.2), w=2, cd=420, room=2.0, end=True),
        ],
    ),
    dict(
        stand="zhan2",
        walk="zou2",
        back="tui2",
        hop="hou2",
        flee="hou2",
        turn="zhuan2",
        guard=dict(N=["bo4", "bo5"], A=["bo4", "bo5"]),
        ward=(2, 3),
        riposte="liao2",
        foil=dict(
            A=[
                dict(m="jie3", d=(-0.3, 3.6), w=4),
                dict(m="jie4", d=(-0.2, 3.4), w=4),
                dict(m="hou3", d=(-0.3, 3.2), w=3, back=2.8),
            ],
            N=[dict(m="hou4", d=(-0.3, 3.2), w=3, back=2.8)],
        ),
        press=dict(
            A=[dict(m="xie2", d=(-0.2, 3.4), w=3), dict(m="pi2", d=(0.0, 4.0), w=2)],
            N=[
                dict(m="hou2", d=(-0.2, 2.8), w=4, back=2.8),
                dict(m="liao2", d=(-0.2, 3.3), w=3),
                dict(m="heng2", d=(0.3, 4.0), w=2),
            ],
        ),
        give=3,
        behind=dict(
            N=[
                dict(m="hui3", d=(-3.0, 0.0), w=4),
                dict(m="tuo2", d=(-3.4, 0.0), w=5, room=3.2),
                dict(m="zhuan2", d=(-9.0, 0.0), w=1.5),
            ],
            A=[dict(m="hui4", d=(-3.0, 0.0), w=4)],
        ),
        air=dict(m="liao2", d=(-0.2, 2.9), cd=300),
        string=(3, 5),
        calm=(14, 44),
        band=(2.2, 3.9),
        start=[
            dict(m="liao2", d=(0.0, 3.3), w=3),
            dict(m="heng2", d=(0.6, 4.2), w=3),
            dict(m="lun2", d=(0.0, 3.6), w=3),
            dict(m="ka2", d=(0.2, 3.4), w=3),
            dict(m="chong2", d=(2.8, 8.2), w=5),
            dict(m="hou2", d=(0.0, 2.0), w=1.5, cd=300, back=3.4),
            dict(m="chuan2", d=(2.2, 5.6), w=2, cd=420, room=6.0),
            dict(m="jian2", d=(0.8, 4.8), w=1.5, cd=420, room=2.6),
            dict(m="zhui2", d=(1.0, 6.2), w=1.5, cd=700, room=1.5),
        ],
        leap=[
            dict(m="chong2", d=(2.8, 8.2), w=5),
            dict(m="heng2", d=(1.2, 4.2), w=3),
            dict(m="chuan2", d=(2.2, 5.6), w=2, cd=420, room=6.0),
            dict(m="zhui2", d=(1.0, 6.2), w=2, cd=700, room=1.5),
        ],
        A=[dict(m="xie2", d=(0.0, 3.4), w=5), dict(m="pi2", d=(0.3, 4.1), w=4)],
        N=[
            dict(m="liao2", d=(0.0, 3.3), w=3),
            dict(m="heng2", d=(0.6, 4.2), w=3),
            dict(m="lun2", d=(0.0, 3.6), w=3),
            dict(m="ka2", d=(0.2, 3.4), w=3),
            dict(m="chong2", d=(2.8, 8.2), w=4),
            dict(m="chuan2", d=(2.2, 5.6), w=1.5, cd=420, room=6.0),
            dict(m="jian2", d=(0.8, 4.8), w=2, cd=420, room=2.6, end=True),
            dict(m="zhui2", d=(1.0, 6.2), w=2, cd=700, room=1.5, end=True),
        ],
    ),
]

# 每一幕的旋钮。全部的旋钮和起步值在 game/mind/mind.gd 的 DIAL，这里只写要改的。
#   第一幕只教：照固定的几句打，不记人、不针对、不憋、不用假动作，让人看懂她。
#   往后每剪一根线她就把他忘了（forget），老办法又管用一阵；记住以后越来越爱针对（read 份量倍数、read_gap 隔她几招抢先动一次）。
#   see = 冲着他习惯去的那一刀，从抬手到碰到人至少 22 格（0.37 秒）。
#   假动作第三幕才有，一串里最多一次。
DIALS = [
    dict(vary=0.0, memory=0, read=0.0),
    dict(forget=True, read=3.0, read_gap=4, see=22, hold=0.3),
    dict(forget=True, read=5.0, read_gap=2, see=22, hold=0.4, feint=0.25, feint_gap=2),
    dict(forget=True, read=6.0, read_gap=1, see=22, hold=0.4, feint=0.35, feint_gap=1),
]

# 第一幕的几句（每一句的头一招要在 start 里，后面的要在它到的那个架子的表里）。她挑这会儿使得出来、最久没说过的那一句。
PHRASES = [
    ["kuai1", "xuan1"],
    ["ci1", "yue1"],
    ["sao1", "ti1", "kuai1"],
    ["chong1", "xuan1", "ci1"],
    ["hua1", "kuai1"],
    ["fei1"],
    ["hou1"],
]

# 哪几招专治他哪种习惯。红光、投技不用写：脑子自己知道它们专治“老是架”。
#   through 他老往背后穿：回身的快招，她等着他，看见他往背后穿就动
#   away    他老往后闪：追得上的招
BEATS = dict(
    through=("hui1", "hui2", "ti2", "hui3", "hui4"),
    away=("chong1", "chong2", "yue1", "chuan2"),
)

# 假动作（哪一幕: 表）。at 都比那一招亮预警的那一格早：预警一亮就是真的，看清再按的人不会被骗。
FEINTS = {
    3: [
        dict(m="jian2", d=(0.8, 4.8), w=2, at=(8, 14), to="N"),
        dict(m="zhui2", d=(1.0, 6.2), w=1, at=(8, 14), to="N"),
    ],
    4: [
        dict(m="duan1", d=(0.6, 4.6), w=2, at=(10, 20), to="N"),
        dict(m="jian1", d=(0.8, 4.2), w=2, at=(6, 11), to="N"),
    ],
}


def _every(t):
    """这一幕的表里所有的“一条招”。"""
    for k in ("start", "leap", "A", "N"):
        yield from t.get(k, [])
    for k in ("foil", "press", "behind"):
        for v in t.get(k, {}).values():
            yield from v


# 四幕：第一幕只用两片刃，串短、停得长，先让人看懂她；第二幕多了舞伴、开剪和剪一项能力；第三幕大剪；第四幕是第一幕的步子，更快、更乱、更长
def _acts():
    one, three = copy.deepcopy(MIND)
    late = ("jian1", "yao1")
    two = copy.deepcopy(one)
    for k in ("start", "leap", "A", "N"):
        one[k] = [q for q in one[k] if q["m"] not in late]
    two.update(string=(3, 5), calm=(14, 44))
    two["start"] += [dict(m="wu1", d=(0.8, 5.4), w=6, cd=700, room=4.4), dict(m="wu3", d=(0.6, 9.0), w=9, cd=500, room=2.0)]
    two["N"] += [dict(m="wu1", d=(0.8, 5.4), w=4, cd=700, room=4.4), dict(m="wu3", d=(0.6, 9.0), w=6, cd=500, room=2.0, end=True)]
    four = copy.deepcopy(two)
    for k in ("start", "N"):
        four[k] = [q for q in four[k] if q["m"] not in ("wu1", "wu3")]
    four.update(string=(5, 8), calm=(4, 20), give=4)
    four["start"] += [dict(m="duan1", d=(0.6, 4.6), w=4, cd=260), dict(m="qun2", d=(2.2, 7.4), w=4, cd=520, room=3.0)]
    four["leap"] += [dict(m="qun2", d=(2.2, 7.4), w=4, cd=520, room=3.0)]
    four["N"] += [dict(m="duan1", d=(0.4, 4.2), w=4, cd=260), dict(m="qun2", d=(2.2, 7.4), w=3, cd=520, room=3.0, end=True)]
    four["A"] += [dict(m="die1", d=(0.0, 3.4), w=5, cd=160)]
    acts = [one, two, three, four]
    for n, t in enumerate(acts, 1):
        t["dial"] = dict(DIALS[n - 1])
        if n in FEINTS:
            t["feint"] = copy.deepcopy(FEINTS[n])
        for q in list(_every(t)):
            for habit, moves in BEATS.items():
                if q["m"] in moves:
                    q["beats"] = [habit]
    one["phrases"] = copy.deepcopy(PHRASES)
    return acts


FIGHT = dict(
    beat=40,  # 一拍几格（编动作时定的，别改）
    bpm=90.0,  # 曲子一分钟多少拍，动作整体照它放快放慢；90 = 原速（两首主题曲放慢到 90 配她）
    hp=60.0,
    acts=[0.75, 0.5, 0.25],  # 血剩这么多就剪一根线，换下一幕
    fast=[1.0, 1.0, 1.0, 1.12],  # 每一幕的动作放快几倍
    ropes=[3, 2, 1, 0],  # 每一幕她身上还剩几根线：后腰、左腕、右腕，照这个次序剪
    # 失衡攒多少会瘫、瘫多久不写在这儿：全游戏一张表，在 game/feel/分级表.json 的 BOSS 那一级
    seal=dict(time=600, hits=3),  # 封住一项能力多久；砍中她几下就抢回来
    mind=_acts(),
)
