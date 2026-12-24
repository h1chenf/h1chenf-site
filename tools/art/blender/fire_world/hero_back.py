"""主角从背后看的走和跑。海上长路那段人往画面里头走，游戏里只有侧面的图，所以从三维动作（anim/loco_lib.py）里直接取身子。
每隔两个 tick 存一个姿势，排成一张「横 = 第几个点、竖 = 第几个姿势」的图；引擎照主角现在在哪段动作的第几格去取，两个姿势之间插着走。
只存站、走、跑和它们之间的过渡，转身、跳、影穿没有（那段路上先用站着的顶替）。

用法：.venv/bin/python hero_back.py          存 WORK/处/主角_背/{姿势.bin, 三角.bin, 表.json}
先要有 blender/protagonist/v4/hero_rigged.blend（bin/blender-py blender/protagonist/v4/rig_hero.py，两秒）。
"""
import json
import os
import sys

import numpy as np

import plan as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'anim'))
import loco_lib as LL          # noqa: E402

STEP = 2


def main():
    L = LL.Lib.cached()
    table = json.load(open(os.path.join(HERE, '../../../../game/loco/loco.json'), encoding='utf-8'))
    rig, rows, clips = L.m.r, [], {}
    for name, _, n, loop, kind, _ in table['clips']:
        if kind not in ('idle', 'walk', 'run') or any(q in name for q in '转反闪落跳跨影掠'):
            continue
        c = L.clips[name]
        ticks = list(range(0, n, STEP)) + ([] if loop or (n - 1) % STEP == 0 else [n - 1])
        clips[name] = [len(rows), len(ticks)]
        for t in ticks:
            st = c.sts[t]
            V = np.concatenate(rig.skin(st, st['c']['fist']))
            V[:, 0] -= 0. if c.loop else c.root[t] * LL.PX
            V[:, 2] -= c.lift[t]
            rows.append(np.stack([-V[:, 1], V[:, 2], -V[:, 0], np.ones(len(V))], -1))          # 朝前（X）→ 往画面里（引擎的 -Z）
    A = np.array(rows, np.float16)
    F = np.vstack([rig.T, rig.ST + len(rig.V)]).astype(np.int32)
    d = f'{p.W}/处/主角_背'
    os.makedirs(d, exist_ok=True)
    A.tofile(f'{d}/姿势.bin')
    F.tofile(f'{d}/三角.bin')
    json.dump(dict(points=A.shape[1], rows=A.shape[0], step=STEP, clips=clips), open(f'{d}/表.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('背影', len(clips), '段', A.shape, f'{A.nbytes / 1e6:.1f} MB', '高', A[..., 1].max().round(3))


if __name__ == '__main__':
    main()
