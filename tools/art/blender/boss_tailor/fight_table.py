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
  parry 架住以后：go = 晃一下，拍子照走；open = 被弹开，这一招就断了；drop = 飞着的刃被打落；spin = 打着转摔出去
"""

HITS = {
    "sanbu": [
        dict(id="1", win=(35, 45), src="R", kind="gold", dmg=1, lim=(0.0, 2.8), glint=(18, "R"), parry="go"),
        dict(id="2", win=(74, 84), src="L", kind="gold", dmg=1, lim=(0.0, 2.8), glint=(61, "L"), parry="go"),
        dict(id="3", win=(114, 124), src="RL", kind="gold", dmg=1, lim=(0.0, 2.8), glint=(100, "L"), parry="open"),
    ],
    "huaxian": [
        dict(
            id="1",
            win=(46, 68),
            src="R",
            kind="gold",
            dmg=1,
            lim=(-0.2, 2.8),
            glint=(28, "R"),
            parry="open",
            side="start",
        )
    ],
    "fangxian": [
        dict(id="1", win=(47, 63), src="R", kind="gold", dmg=1, abs=True, glint=(24, "R"), parry="drop", side="blade"),
        dict(id="2", win=(95, 111), src="R", kind="gold", dmg=1, abs=True, glint=(80, "R"), parry="drop", side="blade"),
    ],
    "hejian": [dict(id="1", win=(53, 60), src="RL", kind="red", dmg=2, lim=(0.0, 2.6), glint=(24, "O"))],
    "yaowu": [dict(id="1", win=(90, 107), src="hands", kind="grab", dmg=1, rect=(0.0, 0.2, 1.0, 1.9), glint=(30, "H"))],
    "beici": [dict(id="1", win=(24, 34), src="R", kind="gold", dmg=1, lim=(-2.6, 0.0), glint=(11, "R"), parry="open")],
    "tiaokong": [
        dict(id="1", win=(24, 34), src="RL", kind="gold", dmg=1, lim=(-0.2, 2.8), glint=(8, "R"), parry="open")
    ],
    "hejian3": [
        dict(id="1", win=(33, 43), src="RL", kind="gold", dmg=1, lim=(0.0, 3.2), glint=(18, "R"), parry="go"),
        dict(id="2", win=(72, 83), src="RL", kind="gold", dmg=1, lim=(0.0, 3.2), glint=(60, "R"), parry="go"),
        dict(id="3", win=(119, 128), src="RL", kind="red", dmg=2, lim=(0.0, 3.2), glint=(100, "O")),
    ],
    "fangchui": [
        dict(id="1", win=(41, 66), src="body", kind="gold", dmg=1, glint=(20, "R"), parry="spin", side="start")
    ],
    "fenxian": [
        dict(id="1", win=(86, 100), src="RL", kind="red", dmg=1, abs=True, glint=(40, "C0")),
        dict(id="2", win=(126, 140), src="RL", kind="red", dmg=1, abs=True, glint=(52, "C1")),
        dict(id="3", win=(166, 177), src="RL", kind="red", dmg=1, abs=True, glint=(64, "C2")),
    ],
    "zhuicai": [dict(id="1", win=(48, 57), src="RL", kind="red", dmg=2, glint=(20, "C0"), fat=0.12)],
}
for _m in ("sanbu", "hejian3"):
    HITS[_m + "_jin"] = HITS[_m]  # 小步版：拍子一样，框照它自己的步子算
    # 转半圈回身的版本：第一下在身前，后两下在（原来的）身后
    HITS[_m + "_hui"] = [HITS[_m][0]] + [dict(h, lim=(-h["lim"][1], 0.0)) for h in HITS[_m][1:]]

# 每段动作进游戏时的说明。
#   scale  根位移可以按离主角多远缩放到几倍（踩线滑、腾空的才行，踩实了脚的不行）
#   ref    线、粉线、飞着的刃相对什么：origin = 这段动作的起点，root = 她的胯
#   flip   走完以后人是背对原来方向的：接下一段之前把朝向翻过来
#   stuck  这几个 tick 里她收不了招，是还手的时候
#   near   [小步版叫什么, 起手时主角在多近以内用它, 转圈那会儿在多近以内用它, 它最远够得着多远]：
#          近了、前面没地方了，就用小步版，不从人身上穿过去
#   follow [哪个 tick, 回身版叫什么]：转圈的时候看一眼主角在哪，到她背后去了就只转半圈、面朝他接着打，远近变了就换步子大小
#   track  [从哪个 tick, 到哪个 tick, 每个 tick 最多挪几米]：人在天上、还没扎下来的这一段，跟着主角挪落点；过了就锁死
#   aim    [哪个 tick 看主角站在哪, 表里原来对着多远, 最多往回挪, 最多往前挪]：粉线和飞着的剪子整个挪到他那儿，之后不再动
CLIPS = {
    "zhan1": {},
    "zhan2": {},
    "huaxing": dict(scale=(0.12, 1.4)),
    "huaxing2": dict(scale=(0.12, 1.4)),
    "sanbu": dict(stuck=(126, 172), near=("sanbu_jin", 1.9, 1.4, 2.5), follow=(50, "sanbu_hui")),
    "sanbu_jin": dict(stuck=(126, 172), follow=(50, "sanbu_hui")),
    "sanbu_hui": dict(stuck=(126, 172), flip=True),
    "huaxian": dict(scale=(0.8, 1.15), flip=True, stuck=(84, 116)),
    "fangxian": {},
    "hejian": dict(stuck=(62, 112)),
    "yaowu": dict(scale=(0.35, 1.3), ref="root", stuck=(108, 160)),
    "yaowu_zhong": {},
    "zhuanli": {},
    "beici": dict(stuck=(38, 70)),
    "tiaokong": dict(stuck=(44, 84)),
    "jia": {},
    "tan": {},
    "jinjin": {},
    "hejian3": dict(stuck=(130, 176), near=("hejian3_jin", 1.9, 1.4, 2.7), follow=(50, "hejian3_hui")),
    "hejian3_jin": dict(stuck=(130, 176), follow=(50, "hejian3_hui")),
    "hejian3_hui": dict(stuck=(130, 176), flip=True),
    "fangchui": dict(scale=(0.6, 1.1), flip=True, stuck=(76, 122)),
    "fenxian": dict(aim=(38, 3.55, -2.6, 2.4)),
    "zhuicai": dict(scale=(0.3, 1.9), ref="root", stuck=(58, 158), track=(24, 40, 0.05)),
    "jia2": {},
    "tan2": {},
    "bai": {},
}

FIGHT = dict(
    beat=40,  # 一拍
    hp=84.0,
    phase2=0.5,  # 血剩这么多转阶段
    # 失衡攒多少会瘫、瘫多久、架住弹开多久不写在这儿：全游戏一张表，在 game/feel/分级表.json 的 BOSS 那一级
    parry_open=54,  # 被弹开以后多久不出招
    seal=dict(time=600, hits=3),  # 封住一项能力多久；砍中她几下就抢回来
    blend=dict(default=8, flip=14, jia=4, tan=6, idle=12),
    # 每一招：min / max 主角在多远（米，她面前为正）才出；room 身前要有多少空地（back = 身后）；cd 隔多久才再出
    moves=dict(
        sanbu=dict(min=0.0, max=3.0),
        huaxian=dict(min=2.6, max=7.0, room=7.4),
        fangxian=dict(min=3.0, max=6.6, room=2.0),
        hejian=dict(min=0.4, max=3.4, room=2.0),
        yaowu=dict(min=1.2, max=4.6, room=3.2, cd=900),
        zhuanli=dict(min=-0.2, max=2.4, back=3.0, cd=240),
        hejian3=dict(min=0.0, max=3.4),
        fangchui=dict(min=2.2, max=7.6, room=8.6),
        fenxian=dict(min=0.6, max=6.4, room=3.0, cd=600),
        zhuicai=dict(min=0.8, max=6.2, room=1.5),
        # 下面两个不是招，是挪地方
        tuo=dict(min=-0.2, max=2.4, back=3.4),  # 二阶段转身滑开，腾出地方
        jin=dict(min=3.2, max=12.0),  # 踩着线滑到主角跟前
    ),
    # 一句一句地打，不是一招一招随便挑：每句几招连着来（在拍子上接），打完整句才歇，歇的时候是还手的时候。
    # seq 里每一条是 [招, 打完歇几拍]；写成 "甲|乙" 的，甲够不着就换乙，都不行就跳过去。w 是份量，刚打过的那一句少挑。
    p1=[
        dict(w=5, seq=[["sanbu", 2]]),  # 圆舞三步
        dict(w=4, seq=[["sanbu", 0], ["hejian", 2]]),  # 三步跳完，接一把合剪
        dict(w=5, seq=[["zhuanli", 0], ["fangxian|hejian", 0], ["huaxian|sanbu", 2]]),  # 退开、飞刃、踩着线滑回来
        dict(w=4, seq=[["fangxian", 0], ["huaxian|sanbu", 2]]),  # 本来就离得远：直接飞刃
        dict(w=3, seq=[["huaxian", 0], ["sanbu", 2]]),
        dict(w=4, seq=[["jin", 0], ["sanbu", 0], ["hejian", 2]]),  # 离得远：滑到跟前，跳三步
        dict(w=2, seq=[["yaowu", 2]]),  # 邀舞
    ],
    p2=[
        dict(w=5, seq=[["hejian3", 2]]),  # 圆舞合剪
        dict(w=6, seq=[["fenxian", 0], ["zhuicai", 2]]),  # 先弹粉线，再下剪
        dict(w=5, seq=[["tuo", 0], ["fangchui|zhuicai", 0], ["hejian3|zhuicai", 2]]),  # 滑开，打着转刺回来
        dict(w=3, seq=[["fangchui", 0], ["fangchui|hejian3", 2]]),  # 纺锤一来一回
        dict(w=3, seq=[["zhuicai", 2]]),
        dict(w=3, seq=[["jin", 0], ["hejian3", 2]]),
    ],
    behind=dict(beici=dict(max=2.2, cd=240)),
    air=dict(tiaokong=dict(max=2.4, cd=240)),
    pester=dict(hits=5, within=150),  # 这么久里挨了这么多刀就抽身：一阶段转离，二阶段滑开再杀回来
)
