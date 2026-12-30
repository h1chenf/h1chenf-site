#!/usr/bin/env python3
"""第一章那几块大的摆进各自那一屏：ch1.py 出三张清单（ch1_edge 崖边路和台阶、ch1_foot 崖脚、ch1_fall 塌石），坐标照第一章底图，挪到这一屏的正中当原点。
只为了看件：路用资产库的，树、灯、栏杆那些归别的串，不摆。改了数再跑一遍就行。"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
GRAIN = {"tex": "@TEX@/zc_grain_dark_rock_02.png", "tile": 2.0, "bump": 0.7, "tone": 0.55}
LAND = {"tex": "@STOCK@/tex", "path": False, "bank": False, "back": False, "water": False}
ORIGIN = {"brow_a": (95, 2.33, 0), "brow_b": (101, 2.33, 0), "toe_a": (116, -.87, 9), "lean_a": (129, -.87, -3.8), "far_a": (124.4, -.87, -15), "fall_a": (186.1, -.87, 0)}


def piece(n, cx, g, **k):
    x, y, z = ORIGIN[n]; return dict({"glb": "@MODELS@/zc_%s.glb" % n, "tex": "@TEX@", "at": [round(x - cx, 3), round(y - g, 3), z], "damp": 1, "wet": 0.6, "grain": GRAIN}, **k)


def road(x0, x1, cx, y=0.0):
    out = []; x = x0 + 2
    while x + 2 <= x1 + .01: out.append({"glb": "@LIB@/模型/zc_road.glb", "tex": "@LIB@/贴图", "at": [round(x - cx, 2), y, 0], "damp": 1, "wet": 0.45}); x += 4
    return out


def save(name, land, mist, items, shots, **k):
    json.dump(dict({"land": dict(LAND, **land), "mist": mist, "items": items, "shots": shots}, **k), open(os.path.join(HERE, name + ".json"), "w"), ensure_ascii=False, indent=1)


# 崖边路、下崖的台阶：原点 (102.2, 2.33)
c = 102.2; far = {"haze": 0.45, "haze_foot": 0.5, "haze_from": -3.2, "haze_high": 6.0, "haze_light": 0.24, "key_gain": 0.3, "sheen": 0.3}
save("ch1_edge", {"water": -3.58, "water_z": [-5.0, 14.0]}, [[[0, 1.6, -11.0], [260, 9.0, 9.0], 0.020, 0.9, 3.5, 0.45], [[0, -2.6, -1.2], [260, 2.6, 5.0], 0.10, 0.9, 1.4, 0.45]],
     road(90.2, 110.6, c) + [piece("brow_a", c, 2.33), piece("brow_b", c, 2.33), piece("far_a", c, 2.33, shadow=False, far=far)],
     [{"name": "V12", "view": 10.5, "at": [0, 0, 0], "hero": [-1.6, 0], "wait": 14}, {"name": "V13", "view": 14, "at": [9.3, 0, 0], "hero": [7.2, 0], "wait": 14},
      {"name": "brow_near", "view": 4.6, "at": [0.0, -2.0, 1.6], "foot": 0.5, "dof": False, "wait": 12}, {"name": "brow_left", "view": 4.6, "at": [-6.0, -2.0, 1.6], "foot": 0.5, "dof": False, "wait": 12}, {"name": "far", "view": 24, "at": [22, 4, -15], "dof": False, "wait": 12}])
# 崖脚：原点 (119.3, -0.87)
c = 119.3
save("ch1_foot", {"water": -0.31, "water_z": [1.7, 18.0], "back": True}, [], road(115.4, 139.5, c) + [piece("toe_a", c, -.87), piece("lean_a", c, -.87)],
     [{"name": "C1", "view": 10.5, "at": [0, 0, 0], "hero": [-.7, 0], "wait": 14}, {"name": "lean", "view": 9, "at": [10.0, 0, -3.5], "foot": 0.12, "dof": False, "wait": 12}, {"name": "lean_near", "view": 3.6, "at": [7.4, 0, -3.5], "foot": 0.16, "dof": False, "wait": 12},
      {"name": "toe", "view": 5, "at": [-2.8, 0.2, 9.0], "foot": 0.36, "dof": False, "wait": 12}])
# 塌石：原点 (186.2, -0.87)
c = 186.2
save("ch1_fall", {"water": -0.31, "water_z": [1.7, 18.0], "back": True}, [], road(174.2, 198.3, c) + [piece("fall_a", c, -.87)],
     [{"name": "P3", "view": 10.5, "at": [0, 0, 0], "hero": [-3.6, 0], "wait": 14}, {"name": "fall", "view": 9.6, "at": [4.6, 0, -1.0], "foot": 0.06, "dof": False, "wait": 12}, {"name": "fall_near", "view": 3.6, "at": [2.0, 0, 0.6], "foot": 0.16, "dof": False, "wait": 12}, {"name": "fall_up", "view": 3.6, "at": [4.6, 4.0, -2.5], "foot": 0.5, "dof": False, "wait": 12}])
