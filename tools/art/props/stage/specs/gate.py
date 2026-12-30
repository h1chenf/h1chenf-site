#!/usr/bin/env python3
"""出城门洞那座山，摆在一屏 14 米的看景镜头里：gate.py 出 gate.json。原点是村里 x -43.5。石墙和拱门是白墙房子那条的黑影子，涂成灰的，只看位置和深浅。"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
WALL = "/mnt/project-files/art-tools/一个世界_12-30/屯堡_黑影子/模型/洞口石墙.glb"
far = {"haze": 0.10, "haze_foot": 0.35, "haze_from": -3.0, "haze_high": 7.0, "haze_light": 0.26, "key_gain": 0.3, "sheen": 0.3}
rock = lambda n, x, **k: dict({"glb": "@MODELS@/zc_gate_%s.glb" % n, "tex": "@TEX@", "at": [x, 0, 0], "damp": 1, "wet": 0.6}, **k)
wall = lambda n, clay, **k: dict({"glb": WALL, "piece": n, "clay": clay, "at": [0, 0, 0], "shadow": False}, **k)
json.dump({"land": {"tex": "@STOCK@/tex", "path": True, "bank": True, "back": True, "water": -0.34, "water_z": [2.1, 18.0]},
    "mist": [[[0, 1.0, -1.4], [60, 3.4, 3.0], 0.10, 0.9, 1.3, 0.35, 0.020], [[2, 3.0, -16.0], [260, 12.0, 14.0], 0.020, 0.9, 5.0, 0.45, 0.0]],
    "items": [rock("a", -6.0), rock("b", 4.5), rock("c", 13.0, shadow=False, far=far), wall("stone", 0.34), wall("cap", 0.16), wall("dark", 0.02), wall("white", 1.0, lift=40.0), wall("glow", 1.0, lift=8.0)],
    "shots": [{"name": "G1", "view": 14, "at": [0, 0, 0], "hero": [0.95, 0], "wait": 14}, {"name": "gate_left", "view": 7, "at": [-6.5, 0, -1.5], "foot": 0.10, "dof": False, "wait": 12}, {"name": "gate_right", "view": 7, "at": [4.5, 0, -1.5], "foot": 0.10, "dof": False, "wait": 12},
              {"name": "gate_top", "view": 7, "at": [0.5, 5.0, -1.5], "foot": 0.10, "dof": False, "wait": 12}]},
    open(os.path.join(HERE, "gate.json"), "w"), ensure_ascii=False, indent=1)
