"""主角动作库：做好的招都登记在这里，一招一条（12-22）。

    LIB["chansi"] = {title 中文名, desc 一句话, src 哪个引擎做的, hits 判定, free 收招从哪起, ...}
    clip("chansi")  → bake3.Clip（每个 tick 的几何），交给 bake3.bake 烘成动作包

加一招：
  1. 在 skills3.py（或自己的文件）里用 body3 写好 Move，放进那个文件的 MOVES；
  2. 在下面 LIB 里加一条；
  3. python bake3.py --out 目录 --check 招名；
  4. 把 <目录>/<招名>/ 整个拷进游戏的 acts/，在 acts/技能按键.json 里写上键。

hits 里 t = 编排里的第几个 tick 砍中（游戏里不带顿帧，真砍到了才由 stop 顿），n = 判定开几个 tick，stop = 顿几个 tick，
rect 不写 = 按刀扫过的范围自动算；写了 = 米，[后, 下, 前, 上]，相对胯的正下方。
伤害都是暂定的（普通一刀 = 1，折竹 = 1.5），等 05 定。
"""
from __future__ import annotations

LIB = {
    "chansi": dict(
        title="缠丝", src="body3:skills3",
        desc="贴着地一路往左转：下撩、扫腿低扫、旋子平斩，顿一下重劈，四下",
        hits=[dict(t=14, dmg=1.0, stop=3, name="下撩"), dict(t=31, dmg=1.0, stop=3, name="低扫"),
              dict(t=50, dmg=1.0, stop=3, name="平斩"), dict(t=70, dmg=2.0, stop=7, name="重劈")],
        free=84, lead=4),
    "fanyao": dict(
        title="翻鹞", src="body3:skills3",
        desc="撩起离地、空中翻身倒着往下砍、落地重劈，三下",
        hits=[dict(t=18, dmg=1.0, stop=3, name="撩起"), dict(t=38, dmg=1.5, stop=3, name="倒劈"),
              dict(t=50, dmg=2.0, stop=8, name="重劈")],
        free=66, lead=4),
    "chuanzhen": dict(
        title="穿针", src="body3:skills3",
        desc="平身刺穿过去、按地急停、拧身钻回来，背对着敌人把引线往前一拽，三下",
        hits=[dict(t=14, n=9, dmg=1.0, stop=2, name="刺穿"), dict(t=39, n=10, dmg=1.0, stop=3, name="钻回"),
              dict(t=75, n=1, dmg=2.5, stop=7, name="拽线", who="threaded")],
        free=90, lead=4, through=[[13, 56]], turn_end=True,
        thread=dict(**{"from": 2}, show=51, tight=[71.5, 74.5], cut=75)),
    "huifeng": dict(
        title="回风", src="flow:huifeng",
        desc="断水、逆鳞之后不停，往右旋一整圈反手横斩，三下（接在断水、逆鳞后面放就只转那一圈）",
        hits=[dict(t=12, dmg=1.0, stop=3, name="断水"), dict(t=30, dmg=1.0, stop=3, name="逆鳞"),
              dict(t=57, dmg=1.5, stop=5, name="横斩")],
        free=70, enter={"duanshui": [17, 17], "nilin": [14, 31]}),
    "liebei": dict(
        title="裂碑", src="flow:liebei",
        desc="拖刀沉身蓄住，大步踏进去一记横斩，一下，很重",
        hits=[dict(t=46, dmg=3.0, stop=8, name="横斩")], free=62, lead=6),
    "yishan": dict(
        title="一闪", src="flow:yishan",
        desc="压低，一步掠过去 3.6 米，人过了刀才到，一下",
        hits=[dict(t=33, n=4, dmg=3.0, stop=7, name="掠斩", rect=[-3.9, 0.1, 0.9, 1.6])], free=56, lead=6, through=[[19, 38]]),
}

_RIG = _HR = None


def clip(name):
    """把登记的一招算成几何（不带顿帧）。"""
    import importlib
    from bake3 import Clip, clip_from_move
    kind, where = LIB[name]["src"].split(":")
    global _RIG, _HR
    if kind == "body3":
        from body3 import Body, Rig3
        _RIG = _RIG or Rig3()
        mv = importlib.import_module(where).MOVES[name](Body(_RIG))
        mv.stops = []                                        # 顿帧交给游戏：砍到了才顿
        mv.build()
        return clip_from_move(mv)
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
