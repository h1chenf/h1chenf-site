"""地底三屏的看样清单：python3 /tmp/scenes.py 写到 stage/specs/。三屏一个路数：一柱宽光落在人身后，水面反上来的光托着头顶那片石头，两边的洞壁只到七成高。"""
import json, os
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/user/h1chenf-site/tools/art/props/stage/specs/'
G = {"tex": "@TEX@/zc_grain_dark_rock_02.png", "tile": 2.0, "bump": 0.6, "tone": 0.5}
def it(n, x, y, z, **k):
    return {"glb": f"@MODELS@/{n}.glb", "tex": "@TEX@", "at": [x, y, z], "damp": 1, "wet": 0.6, "grain": G, **k}
def water(n, x): return {"glb": f"@MODELS@/{n}.glb", "at": [x, 0, 0], "water": True}
def up(x, to_y, power, wide=24, z=6.0, to_x=None, to_z=-1.0, soft=0.8):          # 水面反上来的光：从水沿前头往上照，不照水，带水纹
    return {"from": [x, -0.5, z], "to": [x if to_x is None else to_x, to_y, to_z], "power": power, "wide": wide, "soft": soft, "shaft": 0.0, "dry": True, "size": 0.0, "ripple": 0.6, "gloss": 0.15, "blur": 5.0}
def wall(x, power=1.1): return up(x, 0.9, power, 17, 5.0, to_z=-2.6, soft=1.0)       # 洞壁只照到七成高
def air(beams, at, **k): return {**{"beams": beams, "beam": at, "haze": 0.03, "fog_z": [-17.5, 0.0], "low": 0.018, "spill": 1.2, "spill_fog": 1.7, "spill_far": 20.0, "spill_y": 2.0, "spill_gloss": 0.6}, **k}
def shore(kind, order):          # 水边一排四米一块：(正中在哪, 哪一块, 左右翻不翻)。一屏里挨着的不重样
    out = []
    for x, tail, flip in order:
        n = 'zc_rim_' + kind + ('_' + tail if tail else ''); k = {"flip": True} if flip else {}
        out.append(it(n, x, 0, 0, **k))
        if kind == 'dam':
            out.append({**water(n + '_water', x), **k})
    return out
SIDES = [[-13.4, 3.0, -4.6, 7, 14, 4], [13.6, 3.0, -3.6, 7, 14, 3]]
LAND = {"water": -0.62, "water_z": [-0.6, 16.0], "mirror": 3.0}
S = {}
# 斜顶压下来，底下是薄石檐
S['cave_slope'] = {"land": {**LAND, "mirror": 2.4}, "air": air([
    {"from": [5.0, 13.0, -9.5], "to": [1.2, 0.0, -7.5], "power": 14, "wide": 28, "shaft": 1.6, "gloss": 0.25},
    {"from": [3.6, 4.4, -8.6], "to": [0.4, -0.3, 1.0], "power": 0.6, "wide": 24, "soft": 1.0, "shaft": 0.1, "gloss": 0.1},
    {"from": [-4.2, 5.2, 6.6], "to": [-0.4, -0.3, 1.0], "power": 0.7, "wide": 24, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.3},
    up(-3.6, 4.6, 4.2, z=6.2, to_x=-1.9, wide=24), up(1.6, 3.2, 3.3, z=5.8, to_x=1.2, to_z=-1.2, wide=22), wall(5.9, 2.4), wall(-8.6, 2.0)], [1.4, -7.5], spill_gloss=0.25, spill_fog=1.05),
    "rocks": SIDES + [[6.9, 6.5, -1.4, 6.8, 5.4, 3.6, 5, 0.3], [7.3, 3.4, -4.6, 5.0, 7.4, 2.0, 8, 0.2], [10.2, 4.0, -3.4, 4.6, 10.0, 2.0, 9, 0.1], [-3.2, 9.0, -0.8, 12, 4.4, 4.6], [1.8, 8.0, -1.5, 9.0, 3.6, 3.2], [3.2, 6.7, -1.7, 4.4, 2.6, 2.8], [3.4, 6.7, -4.3, 5.0, 3.0, 1.6], [-9.5, 9.4, -9.5, 16, 3.4, 9], [12.5, 8.6, -9.5, 14, 3.4, 9]],
    "water": [], "items": shore('shelf', [(-8, '', 0), (-4, 'bay', 0), (0, 'nose', 0), (4, '', 1), (8, 'bay', 1)]) + [it("zc_roof_slope", -0.4, 0, 0), it("zc_roof_step", -8.3, 0.75, -0.3), it("zc_mite_snap", -4.6, 0, -1.3), it("zc_cavewall_fall", 6.0, 0, -2.3), it("zc_cavewall_scoop", -8.6, 0, -2.4)],
    "shots": [{"name": "slope_play", "view": 10.5, "at": [-0.6, 0, 0], "hero": [1.5, 0.0], "foot": 0.24}, {"name": "slope_near", "view": 3.4, "at": [1.7, 2.3, 0.6], "foot": 0.05, "dof": False}]}
# 天窗：黑顶裂开一道口，光从里头倒下来。左边接一级一级的平顶，右边接水冲过的那块
S['cave_sky'] = {"land": {**LAND, "mirror": 2.3}, "air": air([
    {"from": [1.9, 13.0, -9.5], "to": [0.2, 0.0, -7.5], "power": 18.5, "wide": 19.5, "shaft": 1.6},
    {"from": [0.8, 12.5, -3.4], "to": [-1.5, 0.0, -0.4], "power": 3.6, "wide": 9, "soft": 0.8, "shaft": 1.4},
    up(-5.6, 4.2, 3.6, z=6.0, wide=26), up(5.6, 4.6, 3.2, z=6.0, wide=25), wall(7.6), wall(-8.2), up(-0.6, 0.3, 1.9, 20, 7.0, to_z=0.8, soft=1.0),
    {"from": [2.4, 4.6, -8.6], "to": [-0.6, -0.2, 0.6], "power": 2.9, "wide": 14, "soft": 1.0, "shaft": 0.1, "gloss": 0.12}], [0.2, -7.5], spill_fog=1.2),
    "rocks": SIDES + [[-6.2, 8.2, -0.9, 9.6, 5.0, 4.0, 11, 0.45], [6.6, 9.9, -0.9, 9.6, 5.0, 4.4, 23, 0.30], [7.4, 8.8, -3.8, 9.0, 5.0, 2.0, 7, 0.30], [7.4, 8.8, -4.9, 9.0, 5.0, 1.8, 29, 0.30], [1.9, 7.8, -1.6, 1.5, 4.2, 2.6, 31, 0.3], [-9.5, 8.6, -9.5, 16, 3.4, 9], [11.5, 8.6, -9.5, 16, 3.4, 9]],
    "water": [], "items": [it("zc_skylight", -0.6, 2.9, -0.4), it("zc_roof_step", -6.5, -0.1, 0), it("zc_roof_pots", 5.7, 0.0, -0.1), it("zc_drip_sheet", 2.6, 2.95, -0.9), it("zc_mite_snap", 4.9, 0, -1.2)]
    + shore('dam', [(-10, 'fan', 1), (-6, '', 0), (-2, 'bowl', 0), (2, '', 1), (6, 'fan', 0), (10, '', 0)]) + [it("zc_cavewall_flow", 8.4, 0, -2.6), it("zc_cavewall_fall", -8.6, 0, -2.6)],
    "shots": [{"name": "three_sky", "view": 10.5, "at": [-0.4, 0, 0], "hero": [-1.6, 0.0], "foot": 0.24}, {"name": "sky_near", "view": 3.6, "at": [-0.6, 3.0, -0.4], "foot": 0.05, "dof": False}]}
# 一级一级的平顶，底下是泥滩。左边接水冲过的那块
S['cave_shore'] = {"land": {**LAND, "mirror": 2.4}, "air": air([
    {"from": [3.4, 13.0, -9.5], "to": [0.5, 0.0, -7.5], "power": 16, "wide": 22.5, "shaft": 1.6, "gloss": 0.35},
    {"from": [1.4, 4.6, -8.6], "to": [-0.2, -0.3, 1.0], "power": 1.6, "wide": 14, "soft": 1.0, "shaft": 0.2, "gloss": 0.3},
    {"from": [-4.2, 5.2, 6.6], "to": [0.4, -0.3, 1.0], "power": 1.5, "wide": 24, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.3},
    up(-3.4, 4.6, 3.2, z=6.2, to_x=-4.0, wide=25), up(2.2, 4.4, 3.0, z=6.0, to_x=1.4, wide=23), wall(8.4), up(5.0, 2.2, 1.3, 15, 5.4, to_x=5.4, to_z=-2.0, soft=1.0), wall(-8.6)], [0.5, -7.5], spill_gloss=0.2, spill_fog=1.1),
    "rocks": SIDES + [[8.8, 7.0, -0.9, 8.4, 5.6, 4.2], [0, 9.7, -0.8, 18, 4.4, 4.6], [0, 8.6, -3.7, 18, 4.6, 2.0, 3], [0, 8.6, -4.8, 18, 4.6, 1.8, 17], [-9.5, 8.6, -9.5, 16, 3.4, 9], [11.5, 8.6, -9.5, 16, 3.4, 9]],
    "water": [], "items": shore('mud', [(-8, '', 0), (-4, 'spit', 0), (0, 'cut', 0), (4, '', 1), (8, 'spit', 1)]) + [it("zc_roof_step", 0.6, 0, 0), it("zc_roof_pots", -7.35, 0.1, -0.1), it("zc_mite_snap", -4.3, 0, -0.9), it("zc_column_slip", 5.4, 0, -2.0), it("zc_cavewall_scoop", 8.9, 0, -2.6), it("zc_cavewall_fall", -8.8, 0, -2.6)],
    "shots": [{"name": "mud_play", "view": 10.5, "at": [-0.6, 0, 0], "hero": [-1.75, 0.0], "foot": 0.24}, {"name": "step_near", "view": 3.6, "at": [2.6, 3.2, 0.6], "foot": 0.05, "dof": False}]}
# 洞顶上一条倒着的小河：沟从左前头拐进来，绕过大锅，往右头钻出去
S['cave_pots'] = {"land": {**LAND, "mirror": 4.0}, "air": air([
    {"from": [-3.6, 13.0, -9.5], "to": [0.9, 0.0, -7.5], "power": 34, "wide": 21, "shaft": 1.6, "gloss": 0.3},
    {"from": [-2.4, 4.6, -8.6], "to": [0.8, -0.3, 1.0], "power": 0.6, "wide": 14, "soft": 1.0, "shaft": 0.2, "gloss": 0.12},
    {"from": [4.6, 5.2, 6.6], "to": [0.4, -0.3, 1.0], "power": 0.65, "wide": 24, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.3},
    up(-8.0, 5.3, 5.6, z=3.6, to_x=0.2, wide=22), up(3.2, 5.0, 1.4, z=6.2, to_x=2.6, wide=22), wall(8.4), wall(-6.6)], [0.9, -7.5], spill_gloss=0.2),
    "rocks": SIDES + [[-9.7, 2.6, -5.0, 4.4, 8.4, 2.2, 5], [0, 9.8, -0.8, 18, 4.6, 4.6], [0, 8.6, -3.7, 18, 4.6, 2.0, 3], [0, 8.6, -4.8, 18, 4.6, 1.8, 17], [-9.5, 8.6, -9.5, 16, 3.4, 9], [11.5, 8.6, -9.5, 16, 3.4, 9]],
    "water": [], "items": shore('shelf', [(-10, '', 1), (-6, 'nose', 1), (-2, '', 0), (2, 'bay', 0), (6, 'nose', 0), (10, '', 1)]) + [it("zc_roof_pots", 0.0, 0, 0), it("zc_roof_step", 7.9, -0.35, -0.2), it("zc_roof_slope", -8.45, 1.75, -0.3), it("zc_mite_snap", 4.9, 0, -1.2), it("zc_cavewall_scoop", -7.0, 0, -2.4), it("zc_cavewall_fall", 8.6, 0, -2.6)],
    "shots": [{"name": "pots_play", "view": 10.5, "at": [0.2, 0, 0], "hero": [1.4, 0.0], "foot": 0.24}, {"name": "pots_near", "view": 3.6, "at": [-0.6, 3.6, 0.0], "foot": 0.05, "dof": False}]}
# 石笋、石柱、大钟乳石：一柱光落在人身后，大钟乳石从两块洞顶接头的地方挂进光里；左边是流石盖了一半的壁
S['cave_group'] = {"land": {**LAND, "mirror": 2.3}, "air": air([
    {"from": [2.6, 13.0, -9.5], "to": [-0.4, 0.0, -7.5], "power": 16.5, "wide": 24, "shaft": 1.6},
    {"from": [-4.8, 3.2, 6.6], "to": [3.5, 1.7, -2.0], "power": 3.4, "wide": 9, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.3},
    up(-6.4, 4.4, 3.6, z=6.0, to_x=-5.6, wide=26), up(5.6, 4.8, 3.4, z=6.0, to_x=4.0, wide=26), wall(8.4), wall(-8.8, 1.6), up(-0.6, 0.3, 2.2, 20, 7.0, to_z=0.8, soft=1.0),
    {"from": [1.6, 4.6, -8.6], "to": [-1.4, -0.2, 0.6], "power": 4.0, "wide": 14, "soft": 1.0, "shaft": 0.1, "gloss": 0.12}], [-0.4, -7.5], spill_fog=1.05),
    "rocks": SIDES + [[0, 9.8, -0.8, 20, 4.6, 4.6], [0, 8.6, -3.7, 20, 4.6, 2.0, 3], [0, 8.6, -4.8, 20, 4.6, 1.8, 17], [-9.5, 8.6, -9.5, 16, 3.4, 9], [11.5, 8.6, -9.5, 16, 3.4, 9]],
    "water": [], "items": [it("zc_roof_step", -5.6, 0.1, 0), it("zc_roof_pots", 2.3, -0.15, 0), it("zc_roof_slope", 10.4, -0.3, -0.2), it("zc_column_slip", 3.5, 0, -2.6), it("zc_mite_lean", -4.3, 0, -1.0), it("zc_mite_snap", -7.6, 0, -0.7), it("zc_mite_kin", 5.2, 0, -1.2), it("zc_drip_spear", -1.3, 2.35, -1.9)]
    + shore('dam', [(-10, '', 0), (-6, 'bowl', 0), (-2, 'fan', 0), (2, '', 1), (6, 'bowl', 1), (10, 'fan', 1)]) + [it("zc_cavewall_flow", -8.9, 0, -2.6), it("zc_cavewall_fall", 8.4, 0, -2.6)],
    "shots": [{"name": "two_group", "view": 10.5, "at": [-0.6, 0, 0], "hero": [-2.6, 0.0], "foot": 0.24}]}
# 钟乳石顺着一道斜缝长的那块顶：夹在两块洞顶当中，高一截，光从后头托着；右边是水磨过的壁
S['cave_under'] = {"land": {**LAND, "mirror": 2.3}, "air": air([
    {"from": [2.6, 13.0, -9.5], "to": [-0.9, 0.0, -7.5], "power": 16.5, "wide": 23.5, "shaft": 1.6, "gloss": 0.35},
    {"from": [-2.6, 4.6, -8.6], "to": [-0.4, -0.3, 1.0], "power": 2.2, "wide": 14, "soft": 1.0, "shaft": 0.2, "gloss": 0.07},
    up(-6.2, 4.6, 3.4, z=6.0, to_x=-5.4, wide=26), up(4.8, 4.8, 3.2, z=6.0, to_x=4.4, wide=26), up(-3.2, 5.2, 2.2, z=6.0, to_x=-0.6, wide=16), wall(7.6, 1.6), wall(-7.4, 1.3)], [-0.9, -7.5], spill_gloss=0.2, spill_fog=1.1),
    "rocks": SIDES + [[0, 9.8, -0.8, 20, 4.6, 4.6], [-0.5, 8.35, -1.3, 5.4, 4.0, 3.2, 9, 0.2], [0, 8.6, -3.7, 20, 4.6, 2.0, 3], [0, 8.6, -4.8, 20, 4.6, 1.8, 17], [-9.5, 8.6, -9.5, 16, 3.4, 9], [11.5, 8.6, -9.5, 16, 3.4, 9]],
    "water": [], "items": [it("zc_roof_step", -6.1, 0.2, 0), it("zc_drip_seam", -0.55, 4.0, -1.6), it("zc_roof_pots", 5.1, 0, 0), it("zc_mite_snap", 3.4, 0, -1.2)]
    + shore('mud', [(-8, 'cut', 0), (-4, '', 1), (0, 'spit', 0), (4, 'cut', 1), (8, '', 0)]) + [it("zc_cavewall_fall", -7.6, 0, -2.6), it("zc_cavewall_scoop", 7.9, 0, -2.4)],
    "shots": [{"name": "under_play", "view": 10.5, "at": [0, 0, 0], "hero": [-1.6, 0.0], "foot": 0.24}]}
J = lambda x: json.dumps(x, ensure_ascii=False)
def rows(v, pad): return '[\n' + ',\n'.join(pad + ' ' + J(x) for x in v) + '\n' + pad + ']'
def text(d):                                                                       # 一行一件，好看好比
    air = '{' + ', '.join('"%s": %s' % (k, rows(v, '  ') if k == 'beams' else J(v)) for k, v in d['air'].items()) + '}'
    return '{\n' + ',\n'.join(' "%s": %s' % (k, air if k == 'air' else rows(v, ' ') if isinstance(v, list) and v else J(v)) for k, v in d.items()) + '\n}\n'
# 竖井：凿出来的井壁一截一截摞上去，光从井口右上头倒下来，擦着后墙走，凿子印才看得见。两边垫黑石头
def shaft(y0, *names):          # 从 y0 起一截一截往上摞：(哪一截, 左右翻不翻)
    return [it('zc_well_' + n, 0, y0 + 5.62 * i, 0, **({"flip": True} if f else {})) for i, (n, f) in enumerate(names)]
WELL = {"land": {"water": -40.0, "water_z": [-0.6, 0.0], "mirror": 0.0}, "air": air([
    {"from": [2.6, 17.0, 1.4], "to": [-0.7, 0.0, -2.0], "power": 6.4, "wide": 10, "shaft": 2.5, "gloss": 0.2, "soft": 0.8},
    {"from": [-0.2, 3.2, 8.0], "to": [2.6, 2.6, 1.0], "power": 0.6, "wide": 30, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2},          # 两条断面：往外暗下去，别照到边，不然石头像切了一刀
    {"from": [0.2, 4.4, 8.0], "to": [-2.6, 3.0, 1.0], "power": 0.6, "wide": 30, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2}], [0.0, -1.4], fog_z=[-2.6, 0.2], haze=0.05, spill=0.5, spill_fog=0.3, spill_gloss=0.2, spill_y=5.0),
    "rocks": [[-9.2, 2.8, -2.4, 10.6, 26, 1.8, 5, 0.3], [9.2, 2.8, -2.4, 10.6, 26, 1.8, 9, 0.3]], "water": []}
def solids(y0, n, left=(), right=()):
    """井两边没凿过的山，一层一块。左右放的不是同一块，上下一层也换着来：同一屏里两边翻过来用同一块，看着像照镜子（主美）。
    往前挪 22 公分，盖住井壁两头那条边。left、right 写哪几层不放"""
    two = ('zc_well_solid', 'zc_well_solid_rift')
    return [it(two[(i + (k > 0)) % 2], 6.06 * k, y0 + 5.62 * i, 0.22, **({"flip": True} if k < 0 else {})) for i in range(n) for k in (-1, 1) if i not in (left if k < 0 else right)]
S['cave_well'] = {**WELL, "items": shaft(-5.62, ('shift', 0), ('pick', 0), ('burst', 0)) + [it('zc_shaft_deck', 0, y, 0, wet=0.4) for y in (-5.62, 0.0, 5.62)] + [it('zc_shaft_ladder', 1.12, y, 0, wet=0.4) for y in (-5.62, 0.0)] + solids(-5.62, 3),
    "shots": [{"name": "well_play", "view": 10.5, "at": [-3.1, 0, 0], "hero": [-0.9, 0.0], "foot": 0.24}, {"name": "well_high", "view": 14.0, "at": [-4.0, 0, 0], "hero": [-0.9, 0.0], "foot": 0.36}]}
W3 = json.loads(json.dumps(WELL)); W3["air"]["fog_z"] = [-7.0, 0.2]; W3["air"]["haze"] = 0.04; W3["air"]["beams"][1].update(wide=24)          # 右边这盏收窄：别扫到塌口外那面壁的右头
W3["air"]["beams"] += [{"from": [8.5, 12.0, -5.0], "to": [4.6, 1.0, -4.0], "power": 13, "wide": 17, "shaft": 1.6, "gloss": 0.2}, {"from": [3.4, 3.4, 8.5], "to": [5.5, 2.8, 0.0], "power": 0.5, "wide": 13, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2}]          # 塌口外头那面壁给一点点，别是死黑
W3["rocks"] = [[-9.2, 2.8, -1.1, 10.6, 26, 3.8, 5, 0.3], [9.4, -5.6, -1.6, 11.0, 13.4, 5.4, 9, 0.3], [9.4, 11.8, -1.6, 11.0, 13.0, 5.4, 12, 0.3], [-3.6, 3.0, -4.6, 9.4, 12, 1.2, 14, 0.3], [9.4, -0.7, 0.9, 7.6, 4.2, 1.8, 21, 0.4]]
S['cave_well3'] = {**W3, "items": shaft(-5.62, ('pick', 0), ('burst', 0), ('seep', 1)) + [it('zc_shaft_deck', 0, y, 0, wet=0.4) for y in (0.0, 5.62)] + [it('zc_cavewall_scoop', 7.4, 0.9, -1.0), it('zc_cavewall_fall', 6.4, 0.6, -6.0), it('zc_rock_ramp', 5.3, -0.05, 0.9)] + solids(-5.62, 3, right=(1,)),
    "shots": [{"name": "well_burst", "view": 10.5, "at": [3.1, 0, 0], "hero": [-0.9, 0.0], "foot": 0.24}]}
W2 = json.loads(json.dumps(WELL)); W2["air"].update({"beam": [-0.4, -0.9], "spill_y": 2.4, "spill": 0.86})          # 渗水那截槽沿探出来，挡住上头的光：照后墙的那点散光往下挪到人头顶上，人身后才亮得起来
S['cave_well2'] = {**W2, "items": shaft(-5.62, ('pick', 1), ('seep', 0), ('shift', 1)) + [it('zc_shaft_deck', 0, y, 0, wet=0.4) for y in (0.0, 5.62)] + [it('zc_shaft_ladder', 1.12, y, 0, wet=0.4) for y in (-5.62, 0.0)] + solids(-5.62, 3),
    "shots": [{"name": "well_seep", "view": 10.5, "at": [3.1, 0, 0], "hero": [-1.35, 0.0], "foot": 0.24}]}
# 往旁边开了口子的那截：人从台子上一直走进去，里头亮着。井身放暗，亮的是道那头的一间洞
W4 = json.loads(json.dumps(WELL)); W4["air"].update({"fog_z": [-6.0, 0.6], "haze": 0.045, "spill": 0.30})
W4["air"]["beams"][0].update({"power": 6.4}); W4["air"]["beams"][1].update({"from": [1.0, 4.0, 8.5], "to": [2.8, 4.4, 1.0], "power": 0.40, "wide": 22})
W4["air"]["beams"] += [{"from": [9.0, 13.0, -6.0], "to": [7.2, 0.0, -4.6], "power": 9.0, "wide": 18, "shaft": 5.0, "gloss": 0.05, "soft": 1.0},          # 隔壁那间洞：一片灰雾，衬出斜着压下来的洞顶
    {"from": [8.4, 3.5, 0.3], "to": [3.6, 0.4, -0.9], "power": 9.0, "wide": 20, "shaft": 1.6, "fall": 1.3, "gloss": 0.05, "soft": 1.0, "dry": True}]          # 灰光从出口斜着伸进道里，道顶把它切成一条斜线
W4["rocks"] = [[-9.2, 2.8, -1.1, 10.6, 26, 3.8, 5, 0.3], [9.8, -5.9, -1.6, 11.8, 11.4, 5.4, 9, 0.3], [13.4, 11.6, -1.6, 12.0, 11.6, 5.4, 12, 0.3], [15.6, 3.0, -2.0, 6.0, 12, 6.0, 21, 0.4], [9.0, 3.0, -7.4, 16, 14, 1.4, 15, 0.3]]
S['cave_door'] = {**W4, "items": shaft(-5.62, ('pick', 1), ('door', 0), ('shift', 0)) + [it('zc_shaft_deck', 0, y, 0, wet=0.4, flip=True) for y in (0.0, 5.62)] + [it('zc_shaft_ladder', -1.12, y, 0, wet=0.4, flip=True) for y in (-5.62, 0.0)]
    + solids(-5.62, 3, right=(1,)) + [it('zc_roof_slope', 10.0, -0.1, -0.3, wet=0.2), it('zc_rim_shelf', 7.4, 0.06, 0.0), it('zc_rim_shelf_bay', 11.3, 0.03, -0.2), it('zc_rock_drop', 9.5, 0.05, -1.3, flip=True)],
    "shots": [{"name": "door_play", "view": 10.5, "at": [3.1, 0, 0], "hero": [0.75, 0.0], "foot": 0.24}, {"name": "door_near", "view": 4.6, "at": [3.3, 0, 0], "hero": [0.75, 0.0], "foot": 0.16, "dof": False}]}
# 井底：一根光从脖子里直直落下来。灯放低，脖子里窄而亮，往下散开就淡了，最亮的只留地上那一摊；肚子靠地上那一摊返上来的光，只露个边
FOOT_TOP = 7.02
FOOT = {"land": {"water": -0.20, "water_z": [-5.2, 0.60], "mirror": 7.0}, "air": air([
    {"from": [0.70, 12.0, 0.1], "to": [-0.02, 0.0, -0.75], "power": 25.0, "wide": 8.6, "fall": 3.0, "shaft": 2000.0, "gloss": 0.0, "soft": 0.8, "dry": True},          # 这一盏只管那根光柱，几乎不照东西；照亮地上那一摊的是最后一盏，跟天光一样不分远近，不然脖子里的木头全照白了
    {"from": [0.1, 0.35, -0.6], "to": [3.9, 4.6, -1.4], "power": 0.78, "wide": 30, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.1},
    {"from": [-0.2, 0.35, -0.6], "to": [-3.0, 3.6, -1.6], "power": 0.50, "wide": 34, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.1},
    {"from": [1.0, 3.4, 9.5], "to": [2.4, 1.4, 0.8], "power": 0.20, "wide": 34, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2},
    {"from": [-0.5, 3.0, 1.0], "to": [2.2, 0.8, -0.5], "power": 1.3, "wide": 17, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.1},
    {"from": [0.70, 12.0, 0.1], "to": [-0.02, 0.0, -0.75], "power": 2.5, "wide": 8.6, "fall": 0.5, "shaft": 0.0, "gloss": 0.3, "soft": 0.8}], [-0.05, -0.75], fog_z=[-4.6, 0.3], haze=0.05, thick=[0.86, 1.15], spill=0.3, spill_fog=0.0, spill_gloss=0.25, spill_y=1.3),
    "rocks": [[-11.0, 3.0, -1.6, 10.4, 26, 4.4, 5, 0.3], [15.4, 3.0, -1.6, 10.4, 26, 4.4, 9, 0.3], [0.0, 11.0, -5.2, 26, 10, 3.0, 12, 0.3]], "water": []}
def broken(p, x=0, y=0, z=0, **k): return it('zc_ladder_well', x, y, z, wet=0.4, lift=0.7, piece='zc_ladder_well_' + p, **k)          # 断梯子四截：a 吊在台子后头，b 掉下来搭在石肩上，c 半沉在水里，d 只剩一根杆
S['cave_foot'] = {**FOOT, "items": [it('zc_shaft_deck', 0, 7.0, 0, wet=0.4, lift=0.8, shadow=False), broken('a'), broken('b'), it('zc_well_foot', 0, 0, 0), it('zc_well_foot_belly', 0, 0, 0), it('zc_well_heap', 3.1, 0, 0), it('zc_well_pick', 0, FOOT_TOP, 0)] + solids(FOOT_TOP, 1),
    "shots": [{"name": "foot_play", "view": 10.5, "at": [3.1, 0, 0], "hero": [-0.55, 0.0], "foot": 0.24}]}
# 第二个样子：左肩塌过一大块。灯整套左右翻过来用，光柱还是从井口右后上方斜着下来
B2 = json.loads(json.dumps(FOOT))
B2["air"]["beams"][1].update({"from": [-0.3, 0.35, -0.6], "to": [-4.2, 4.0, -1.5], "power": 1.5}); B2["air"]["beams"][2].update({"from": [0.2, 0.35, -0.6], "to": [2.8, 3.4, -1.6], "power": 0.7}); B2["air"]["beams"][3].update({"from": [-1.0, 3.4, 9.5], "to": [-2.4, 1.4, 0.8]}); B2["air"]["beams"][4].update({"from": [0.6, 3.0, 1.0], "to": [-2.6, 0.8, -0.5]})
B2["land"]["mirror"] = 4.5; B2["rocks"] = [[-15.6, 3.0, -1.6, 10.4, 26, 4.4, 5, 0.3], [10.7, 3.0, -1.6, 10.4, 26, 4.4, 9, 0.3], [0.0, 11.0, -5.2, 26, 10, 3.0, 12, 0.3]]
S['cave_slump'] = {**B2, "items": [it('zc_shaft_deck', 0, 7.0, 0, wet=0.4, lift=0.8, shadow=False, flip=True), broken('a', flip=True), broken('c', -6.5, -0.20, -0.2), broken('d', -2.5, 0.02, 1.0, flip=True, turn=[126.9, 14.8, -74.5]), it('zc_well_slump', 0, 0, 0), it('zc_well_slump_belly', 0, 0, 0), it('zc_well_heap_slab', -3.45, 0, 0), it('zc_well_shift', 0, FOOT_TOP, 0)] + solids(FOOT_TOP, 1),
    "shots": [{"name": "slump_play", "view": 10.5, "at": [-3.1, 0, 0], "hero": [0.62, 0.0], "left": True, "foot": 0.24}]}
# 干的洞：地上没有水，洞壁一面挨一面。光从右上头擦着壁面下来，竖沟、断口、掀起来的边才分得出来
def ground(order): return [it('zc_cavefloor_' + n, x, y, 0, wet=0.25, **({"flip": True} if f else {})) for x, y, n, f in order]
def side(order, z=-2.55): return [it('zc_cavewall_' + n, x, y, z, wet=0.35, **({"flip": True} if f else {})) for x, y, n, f in order]
DRY_ = {"land": {"water": -40.0, "water_z": [-0.6, 0.0], "mirror": 0.0}, "water": []}
S['cave_dry'] = {**DRY_, "air": air([
    {"from": [4.9, 12.2, 0.2], "to": [-1.2, 1.0, -2.0], "power": 8.8, "wide": 17, "shaft": 0.5, "gloss": 0.2, "soft": 0.8},
    {"from": [9.0, 4.2, 5.0], "to": [5.6, 1.8, -2.2], "power": 1.35, "wide": 27, "shaft": 0.0, "gloss": 0.15, "soft": 1.0, "dry": True},
    {"from": [-3.4, 3.2, 8.0], "to": [-7.0, 1.6, -1.6], "power": 0.5, "wide": 26, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2},
    {"from": [-3.6, 0.6, 5.0], "to": [-6.4, 5.4, 0.2], "power": 0.9, "wide": 26, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.1}, {"from": [5.0, 0.6, 5.0], "to": [8.6, 5.0, 0.2], "power": 0.9, "wide": 26, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.1}], [-0.6, -2.0], fog_z=[-6.0, 0.6], haze=0.04, spill=0.5, spill_fog=0.4, spill_gloss=0.2, spill_y=2.4),
    "rocks": [[0, 2.8, -5.4, 30, 14, 2.6, 5, 0.3], [-10.0, 9.9, -2.9, 17.5, 7.0, 6.0, 9, 0.3], [13.4, 9.9, -2.9, 16, 7.0, 6.0, 8, 0.3], [1.8, 8.1, 1.3, 8.8, 6.2, 1.0, 11, 0.35], [-13.4, 3.0, -2.6, 7, 14, 5, 4], [14.0, 3.0, -2.6, 7, 14, 5, 3], [0, -3.35, 0.0, 34, 5.4, 2.6, 7, 0.2]],
    "items": ground([(-8, 0, 'spall', 1), (-4, 0, 'crust', 0), (0, 0, 'spall', 0), (4, 0, 'crust', 1), (8, 0, 'spall', 1)]) + side([(-6.6, 0, 'flute', 0), (-2.9, 0, 'flake', 0), (0.9, 0, 'post', 0), (4.5, 0, 'fall', 1), (8.2, 0, 'scoop', 1)]) + [it('zc_roof_step', -6.0, 1.0, -0.6, wet=0.2), it('zc_roof_slope', 9.3, 1.0, -0.6, wet=0.2)],          # 两块顶当中留一道口子，光从那儿斜着下来，落在挂着的石皮和断了的老柱子上；人站在光里。石皮和掉了一块的墙不挨着：两块三角的黑一左一右，像一张脸
    "shots": [{"name": "dry_play", "view": 10.5, "at": [0.2, 0, 0], "hero": [-0.45, 0.0], "foot": 0.24}]}
# 近一些的一屏：竖沟和掉下一整块的窝。灯从右后上方擦着壁面斜下来，沟和窝背着光的那半边才是黑的
S['cave_rake'] = {**DRY_, "air": air([
    {"from": [5.6, 10.6, 0.5], "to": [-0.5, 1.5, -2.2], "power": 6.6, "wide": 14.5, "shaft": 1.2, "gloss": 0.2, "soft": 0.7},
    {"from": [-6.4, 3.4, 7.0], "to": [-4.4, 1.6, -1.6], "power": 0.5, "wide": 26, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2}], [2.4, -2.0], fog_z=[-6.0, 0.6], haze=0.04, spill=0.7, spill_fog=0.5, spill_gloss=0.2, spill_y=2.4),
    "rocks": [[0, 2.8, -5.4, 30, 14, 2.6, 5, 0.3], [-13.4, 3.0, -2.6, 7, 14, 5, 4], [0, -3.35, 0.0, 34, 5.4, 2.6, 7, 0.2], [-0.5, 7.9, 1.5, 17, 6.6, 1.0, 11, 0.35]],
    "items": ground([(-8, 0, 'crust', 1), (-4, 0, 'spall', 1), (0, 0, 'crust', 0), (4, 0, 'spall', 0), (8, 0, 'crust', 1)]) + side([(-6.9, 0, 'post', 1), (-3.2, 0, 'flute', 0), (0.6, 0, 'socket', 0), (4.4, 0, 'fall', 1)]),
    "shots": [{"name": "rake_near", "view": 6.0, "at": [-1.0, 0, 0], "hero": [-0.30, 0.0], "foot": 0.17}]}
# 上坡、下坡接着走：右头那边亮一格，是走得通的
S['cave_climb'] = {**DRY_, "air": air([
    {"from": [9.0, 12.0, -3.0], "to": [4.4, 1.2, -1.6], "power": 0.02, "wide": 20, "shaft": 1440, "gloss": 0.0, "soft": 0.8},          # 这一盏只管那片亮雾，不照石头：照上去断口的尖角会一粒一粒发白
   
    {"from": [11.4, 5.6, 2.6], "to": [6.4, -0.8, -0.3], "power": 4.2, "wide": 13, "shaft": 0.0, "gloss": 0.15, "soft": 0.9, "dry": True},
    {"from": [3.6, 5.4, 4.6], "to": [-0.6, 0.6, -0.4], "power": 1.8, "wide": 24, "shaft": 0.1, "gloss": 0.15, "soft": 1.0, "dry": True},
    {"from": [-4.6, 4.0, 8.0], "to": [-4.0, 0.6, 0.0], "power": 0.6, "wide": 26, "soft": 1.0, "shaft": 0.0, "dry": True, "gloss": 0.2}], [4.6, -1.6], fog_z=[-8.0, 0.6], haze=0.045, spill=0.7, spill_fog=0.7, spill_gloss=0.2, spill_y=2.4),
    "rocks": [[-6.0, 2.6, -5.4, 16, 14, 2.6, 5, 0.3], [0, 9.8, -0.8, 30, 7.0, 6.0, 9, 0.3], [-13.4, 3.0, -2.6, 7, 14, 5, 4], [14.2, 3.0, -2.6, 7, 14, 5, 3], [2.0, -2.4, -0.7, 6.2, 4.4, 2.2, 6, 0.08], [4.9, -2.80, -0.7, 1.7, 4.0, 2.2, 15, 0.05], [5.7, -3.05, -0.7, 2.2, 4.0, 2.2, 10, 0.08], [7.2, -3.4, -0.7, 2.0, 4.0, 2.2, 11, 0.08], [-1.5, -3.05, -0.7, 2.0, 4.0, 2.2, 9, 0.08], [-3.3, -3.4, -0.7, 2.0, 4.0, 2.2, 12, 0.08],          # 坡底下垫黑的：顶上藏进地里头，前脸缩在前沿后头，不露缝也不露角
             [0, -4.35, 0.0, 34, 5.4, 2.4, 7, 0.12]],
    "items": ground([(-10, -1.2, 'spall', 1), (-6, -1.2, 'crust', 0), (-2, -1.2, 'rise', 0), (2, 0, 'spall', 0), (6, 0, 'drop', 0), (10, -1.2, 'crust', 1)]) + side([(-6.6, -1.2, 'socket', 1), (-2.8, -1.2, 'fall', 1), (8.4, -1.2, 'post', 1)]) + [it('zc_roof_step', -4.75, 0.4, -0.75, wet=0.2), it('zc_roof_slope', 3.95, 1.0, -0.6, wet=0.2)],          # 站样那个人的脚在 y 0：整个地方往下挪一米二，他正好站在坡顶上，背后是亮的
    "shots": [{"name": "climb_play", "view": 10.5, "at": [1.2, 0, 0], "hero": [1.75, 0.0], "foot": 0.34}]}
for k, d in S.items():
    t = text(d); assert json.loads(t) == json.loads(json.dumps(d)); open(OUT + k + '.json', 'w').write(t)
print('写好', list(S))
