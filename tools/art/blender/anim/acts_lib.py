"""主角动作库：做好的招都登记在这里，一招一条（12-22）。

    LIB["chansi"] = {title 中文名, desc 一句话, src 哪个引擎做的, hits 判定, free 收招从哪起, ...}
    clip("chansi")  → bake3.Clip（每个 tick 的几何），交给 bake3.bake 烘成动作包

加一招：
  1. 在 skills3.py（或自己的文件）里用 body3 写好 Move，放进那个文件的 MOVES；用通用招谱（score.py）写的放进 skills_solo.py，src 写 "score:skills_solo"；
  2. 在下面 LIB 里加一条；
  3. python bake3.py --out 目录 --check 招名；
  4. 把 <目录>/<招名>/ 整个拷进游戏的 acts/，在 acts/技能按键.json 里写上键。

hits 里 t = 编排里的第几个 tick 砍中（游戏里不带顿帧，真砍到了才由 stop 顿），n = 判定开几个 tick，stop = 顿几个 tick，
rect 不写 = 按刀扫过的范围自动算；写了 = 米，[后, 下, 前, 上]，相对胯的正下方。rects = 一个函数，每个 tick 给一个框（刀飞在外面的招）。
push = 砍中把敌人推开几米（精英、BOSS 推不动）：不能超过“下一刀还够得着”，也就是 下一刀够到的 − 这一刀够到的 + 两刀之间人往前走的。
fin = True：收尾的重击，小怪会被打飞（战斗手感那套 feel/ 在的时候由它管）。body = True：这一下是拿身子撞的，不是刀砍的。
line = True：绷直的线带着刀抡过来，贴身的敌人挨的是线。
least = 出伤害那一刻刀尖至少多快（米每秒）。不写 = 8；只给烘的时候查规矩用，不进 act.json。
aim（写在招上）= 走的那一段路按敌人的远近收放，格式见 bake3.py 开头；from、to、by 都是 tick，keep 是像素。

规矩（用户 12-22 定）：刀碰到身上的那一刻就出伤害，敌人当场有反应；不许一刀过去、停下来摆姿势、再出伤害。
所以 t 写“刀正压在敌人身上”的那个 tick，不写挥完、落地以后的；bake3.honest 烘的时候会查，不合规矩不给烘。
伤害都是暂定的（普通一刀 = 1，折竹 = 1.5），等 05 定。
"""
from __future__ import annotations


def _swept(c, i):
    """刀从上一个 tick 到这个 tick 扫过的那一块（米，相对胯的正下方）：x 从哪到哪、离主角打斗的这条线（侧视平面）多远。"""
    P = [c.pts[k][j] for k in ("blade0", "tip") for j in (max(i - 1, 0), i)]
    xs = [p[0] - c.root[i] for p in P]
    return min(xs), max(xs), min(abs(p[1]) for p in P)


def along(c, t, n):
    """一闪：框跟着刀走（连着身子），人掠到哪、刀扫到哪就打到哪，不等落地。"""
    out = []
    for i in range(t, t + n):
        a, b, _ = _swept(c, i)
        out.append((min(a, 0.0), 0.1, max(b, 0.15), 1.6))
    return out


def ram(c, t, n):
    """拿身子撞（回针）：框的前沿就是这个 tick 身子最靠前的地方（0.6–1.5 米高，不算刀），肩膀贴上了才算撞着。"""
    out = []
    for i in range(t, t + n):
        V = c.V[i][:c.nbody]
        m = (V[:, 2] > 0.6) & (V[:, 2] < 1.5)
        out.append((0.0, 0.2, float(V[m, 0].max() - c.root[i]) + 0.03, 1.6))
    return out


def fly_out(c, t, n):
    """飞梭第一下：框跟着飞出去的刀走，飞到哪打到哪；刚松手那一刻从身子前面算起。高度放宽，矮的敌人也打得到。"""
    out = []
    for i in range(t, t + n):
        a, b, _ = _swept(c, i)
        out.append((0.0 if i == t else a - 0.1, 0.3, b + 0.05, 1.4))
    return out


def fly_round(c, t, n):
    """飞梭第二下：刀拴在线上抡一圈，只有扫过打斗这条线的那几个 tick 有判定：先是身后，再是身前（身前连线带刀，从身子到刀尖）。"""
    out = []
    for i in range(t, t + n):
        a, b, off = _swept(c, i)
        out.append(None if off > 1.0 else (0.0, 0.3, b + 0.05, 1.4) if a + b > 0 else (a - 0.05, 0.3, b, 1.4))
    return out


def fly_over(c, t, n):
    """追刀第一下：松手那一格从身子一直到刀尖；飞出去以后，框就是刀自己占的那一块，高低也照实（游戏里再跟着刀挪）。"""
    out = []
    for i in range(t, t + n):
        a, b, _ = _swept(c, i)
        z = [c.pts[k][j][2] for k in ("blade0", "tip") for j in (i - 1, i)]
        out.append((0.0, 0.1, b + 0.02, 1.6) if i == t else (a - 0.02, min(z), b + 0.02, max(z)))
    return out


LIB = {
    "chansi": dict(
        title="缠丝", src="body3:skills3",
        desc="贴着地一路往左转：下撩、扫腿低扫、旋子平斩，顿一下重劈，四下",
        hits=[dict(t=14, dmg=1.0, stop=3, name="下撩", push=0.5), dict(t=31, dmg=1.0, stop=3, name="低扫", push=0.9),
              dict(t=50, dmg=1.0, stop=3, name="平斩", push=0.8), dict(t=70, dmg=2.0, stop=7, name="重劈", push=1.0, fin=True)],
        free=84, lead=4),
    "fanyao": dict(
        title="翻鹞", src="body3:skills3",
        desc="撩起离地、空中翻身倒着往下砍、落地重劈，三下",
        hits=[dict(t=18, dmg=1.0, stop=3, name="撩起", push=0.6), dict(t=38, dmg=1.5, stop=3, name="倒劈", push=0.5),
              dict(t=50, dmg=2.0, stop=7, name="重劈", push=0.9, fin=True)],
        free=66, lead=4),
    "chuanzhen": dict(
        title="穿针", src="body3:skills3",
        desc="平身刺穿过去、按地急停、拧身钻回来，背对着敌人把引线往前一拽，三下",
        hits=[dict(t=14, n=9, dmg=1.0, stop=2, name="刺穿"), dict(t=39, n=10, dmg=1.0, stop=3, name="钻回"),
              dict(t=75, n=1, dmg=2.5, stop=7, name="拽线", who="threaded", push=0.45, fin=True)],
        free=90, lead=4, through=[[13, 56]], turn=29,
        thread=dict(**{"from": 2}, show=51, tight=[71.5, 74.5], cut=75)),
    "huifeng": dict(
        title="回风", src="flow:huifeng",
        desc="断水、逆鳞之后不停，往右旋一整圈反手横斩，三下（接在断水、逆鳞后面放就只转那一圈）",
        hits=[dict(t=12, dmg=1.0, stop=3, name="断水", push=0.25), dict(t=30, dmg=1.0, stop=3, name="逆鳞", push=0.25),
              dict(t=57, dmg=1.5, stop=5, name="横斩", push=0.8, fin=True)],
        free=70, enter={"duanshui": [17, 17], "nilin": [14, 31]}),
    "liebei": dict(
        title="裂碑", src="flow:liebei",
        desc="拖刀沉身蓄住，大步踏进去一记横斩，一下，很重",
        hits=[dict(t=46, dmg=3.0, stop=7, name="横斩", push=1.2, fin=True)], free=62, lead=6),
    "yishan": dict(
        title="一闪", src="body3:skills4",
        desc="压低，一步掠过去 3.5 米，刀尖先碰上、压着敌人拖过去，碰上就出伤害；刀的劲把人带得转回来，脸朝敌人，一下",
        hits=[dict(t=14, n=14, dmg=3.0, stop=5, name="掠斩", rects=along, push=0.3, fin=True)],
        free=40, lead=4, through=[[13, 31]], turn=26),
    "feisuo": dict(
        title="飞梭", src="body3:skills4",
        desc="刀拴着引线掷出去，绷到头，抡满一圈再打一下，拽回来接住，三下；刀尖够到 6 米，抡的时候身后也打得到",
        hits=[dict(t=17, n=11, dmg=0.8, stop=2, name="掷", rects=fly_out, push=0.2), dict(t=42, n=19, dmg=0.8, stop=3, name="抡", rects=fly_round, line=True),
              dict(t=64, n=1, dmg=1.5, stop=5, name="拽", who="threaded", push=1.0, fin=True)],
        free=84, lead=2),
    "jianzhu": dict(
        title="剪烛", src="body3:skills4",
        desc="大招：六下快斩两下一顿，一步刺进去，拔刀抡圆了劈到底，刀不收，翻过刃从地上撩穿，九下",
        hits=[dict(t=12, dmg=0.5, stop=2, name="一", spare=True, push=0.15), dict(t=19, dmg=0.5, stop=2, name="二", spare=True, push=0.1),
              dict(t=30, dmg=0.5, stop=2, name="三", spare=True, push=0.2), dict(t=37, dmg=0.5, stop=2, name="四", spare=True, push=0.1),
              dict(t=51, dmg=0.5, stop=2, name="五", spare=True, push=0.1), dict(t=58, dmg=0.5, stop=2, name="六", spare=True, push=0.15),
              dict(t=69, dmg=0.5, stop=3, name="刺", spare=True, push=0.3),
              dict(t=88, dmg=1.5, stop=4, name="劈", spare=True, push=0.15),
              dict(t=100, dmg=3.0, stop=7, name="撩", push=1.6, fin=True)],
        free=116, lead=3, safe=[[72, 104]]),
    "huizhen": dict(
        title="回针", src="body3:skills4", parts=("huizhen_a", "huizhen_b"),
        desc="架刀等着；正面的轻攻击碰上来，肩膀撞开，再从左肩拉下来一刀。没人打就自己收，重攻击会把架势打破",
        hits=[dict(t=52 + 6, n=9, dmg=1.0, stop=4, name="撞", rects=ram, push=1.2, body=True), dict(t=52 + 18, dmg=2.5, stop=7, name="劈", push=1.0, fin=True)],
        guard=dict(**{"from": 4}, to=31, end=52, free=34, go=52), free=52 + 34, safe=[[52, 76]], gap=2),
    "yaozhu": dict(
        title="摇烛", src="score:skills_solo",
        desc="站不稳：往后一仰甩出一刀，转过身仰倒、刀从头顶翻过去劈，手一撑贴地扫一圈，晃起来直挺挺栽下去劈，四下；往后仰的当口打不着他",
        hits=[dict(t=17, dmg=1.0, stop=2, name="甩", push=0.5), dict(t=34, dmg=1.0, stop=3, name="倒劈", push=0.1),
              dict(t=49, dmg=1.0, stop=3, name="扫", push=0.9), dict(t=81, dmg=2.5, stop=7, name="栽", push=1.2, fin=True)],
        free=100, lead=4, safe=[[4, 13], [29, 40], [61, 73]]),
    # 下面两条是 12-24 给用户试手感的：同一招走针，一版按“力从地起”重排（skills_force.py），一版是 12-22 的原样。
    # 伤害、顿帧两版一样，差别只在动作的先后和快慢。前四下砍不死，留给最后一下，好看全五下。数都是暂定的。
    # 重排的这版前三下扎得慢（刀尖最快 6 米每秒上下，旧版 25），所以写了 least。t 都写刀尖最快的那一格；
    # 第五下是把扎在人身上的刀横着豁出来，t 写刀已经带起来的那一格（比 skills_force.HIT 里“刀刚离开人”晚两格，那时刀尖才 3.5 米每秒）。
    # 试过让前四下的框跟着刀尖走（along）：小怪挨打的框比画出来的身子大一圈，对着悬帷、缄伞量，掉血比刀碰到身子早 3 到 12 格；
    # 定在最快那一格是晚 3 格到早 6 格，所以没用 along。
    "zouzhen": dict(
        title="走针", src="score:skills_force",
        desc="按“力从地起”排的：扎腿、扎胸、扎喉咙，抽回来憋住，扑出去一记钉着人往前走，横着豁开，五下；头一下和扑出去那下从后脚蹬起，中间两下是轻的补刀",
        hits=[dict(t=26, dmg=1.0, stop=3, name="扎腿", push=0.3, spare=True, least=5.0), dict(t=47, dmg=0.6, stop=2, name="扎胸", push=0.3, spare=True, least=5.0),
              dict(t=66, dmg=0.6, stop=2, name="扎喉", push=0.3, spare=True, least=5.0), dict(t=106, dmg=1.5, stop=4, name="扑刺", push=0.3, spare=True),
              dict(t=124, dmg=2.0, stop=6, name="豁开", push=0.8, fin=True)],
        free=138, lead=4),
    "zouzhen_old": dict(
        title="走针旧版", src="score:skills_force",
        desc="12-22 那版走针原样（全身同一格到位），只为了和重排的来回比",
        hits=[dict(t=13, dmg=1.0, stop=3, name="扎腿", push=0.3, spare=True), dict(t=22, dmg=0.6, stop=2, name="扎胸", push=0.3, spare=True),
              dict(t=30, dmg=0.6, stop=2, name="扎喉", push=0.3, spare=True), dict(t=56, dmg=1.5, stop=4, name="扑刺", push=0.15, spare=True),
              dict(t=67, dmg=2.0, stop=6, name="豁开", push=0.8, fin=True)],
        free=81, lead=4),
    # 追刀、踩水：12-24 用户看了灰模，“这两套真棒”。伤害、顿帧、推多远、从第几格能走开都是暂定的。
    # 追刀掷出去的刀自己飞到敌人身上，弹回来正好落进手里（toss）。跑的那一段（30–60）按敌人的远近收放：远了跑满，近了少跑、动作放快，
    # 再近就跳过一个来回直接拧身，停在离它身子 28 像素（0.8 米）的地方接着往下打，不原地空跑。最后一跳也朝它补一点。
    # 踩水滑的那一段（10–44）收放到正好从它身边过去、停在它身后 0.8 米；最后跳回来那一段再对一次，它追过来、退开了都砍得到。
    "zhuidao": dict(
        title="追刀", src="score:skills_ground",
        desc="侧身把刀掷出去，人从刀底下抢到前头，拧身接住、转过来斜劈，撩上天撒手，跳起来两手接住劈到底，四下",
        hits=[dict(t=28, n=33, dmg=1.0, stop=3, name="掷", rects=fly_over, push=0.1), dict(t=80, dmg=1.5, stop=4, name="斜劈", push=0.3),
              dict(t=97, dmg=1.0, stop=3, name="撩", push=0.2), dict(t=157, dmg=3.0, stop=7, name="劈到底", push=1.2, fin=True)],
        free=172, lead=4, gap=28, toss=dict(**{"from": 29}, to=66, speed=15),
        aim=[dict(**{"from": 30}, to=60, by=80, side="front", keep=28, max=1.2, fast=3.5, skip=[31, 54], short=45),
             dict(**{"from": 119}, to=153, by=157, side="front", keep=28, add=60)]),
    "caishui": dict(
        title="踩水", src="score:skills_ground",
        desc="跪着滑进去平斩，从敌人身边过去，拧起来回身斩，倒着滑出去、左手摸地，一脚踩死，横着甩起来再斩一刀，三下；收招时人转过来",
        hits=[dict(t=31, n=4, dmg=1.0, stop=3, name="平斩", rect=(-0.15, 0.1, 1.08, 1.6), push=0.05),
              dict(t=60, n=4, dmg=1.5, stop=4, name="回身斩", rect=(-1.70, 0.1, 0.0, 1.7), push=0.1),
              dict(t=121, n=4, dmg=2.5, stop=7, name="甩斩", rect=(-1.70, 0.05, 0.0, 1.7), push=1.2, fin=True)],
        free=136, lead=4, through=[[8, 62]], turn=48,
        aim=[dict(**{"from": 10}, to=44, by=60, side="past", keep=28, min=0.12, max=1.3),
             dict(**{"from": 95}, to=115, by=121, side="back", keep=28, add=60)]),
}

_RIG = _HR = None


def clip(name):
    """把登记的一招算成几何（不带顿帧）。"""
    import importlib
    from bake3 import Clip, clip_from_move
    kind, where = LIB[name]["src"].split(":")
    global _RIG, _HR
    if kind == "body3":
        from bake3 import join
        from body3 import Body, Rig3
        _RIG = _RIG or Rig3()
        out = []
        for part in LIB[name].get("parts", (name,)):
            mv = importlib.import_module(where).MOVES[part](Body(_RIG))
            mv.stops = []                                    # 顿帧交给游戏：砍到了才顿
            mv.build()
            out.append(clip_from_move(mv))
        return out[0] if len(out) == 1 else join(name, out)
    if kind == "score":                                      # 用通用招谱写的（score.py）；perform 默认就不写顿帧
        return clip_from_move(importlib.import_module(where).perform(name).m)
    # 旧引擎（flow.py，要 bpy）
    import bpy
    import numpy as np
    from flow_moves import MOVES
    from hero_render import HeroRenderer
    _HR = _HR or HeroRenderer()
    R = _HR
    F, meta = MOVES[where](R)
    V, T, I, root = [], None, None, []
    pts = {k: [] for k in ("hips", "hilt", "tip", "blade0", "shoulder", "hand_L", "foot_R", "foot_L")}
    b, mw = R.spec.bones, R.rig.matrix_world
    for p in F.build(meta["n_ticks"]):
        R.poser.apply(p)
        bpy.context.view_layer.update()
        v, T, _, I = R._grab()
        V.append(v.astype(np.float32))
        root.append(p["root"][0])
        pb = R.rig.pose.bones
        at = lambda n: np.array(mw @ pb[b[n]].head)
        s = pb[b["sword"]]
        d = np.array(mw.to_3x3() @ s.matrix.to_3x3().col[1].normalized())
        g = np.array(mw @ s.head)
        for k, q in (("hips", at("root")), ("hilt", g), ("tip", g + d * R.blade_len), ("blade0", g + d * R.spec_j["sword"]["blade_from_m"]),
                     ("shoulder", at("uarm_n")), ("hand_L", np.array(mw @ pb[b["farm_f"]].tail)), ("foot_R", at("foot_n")), ("foot_L", at("foot_f"))):
            pts[k].append(q)
    nbody = len(V[0]) - 128
    return Clip(name, V, T, I, nbody, root, {k: np.array(q) for k, q in pts.items()}, R.mid)
