"""用 pooltool 算一批标准答案，存成 game/billiards/test/answers.json，给台球自检对数用。

改了球桌尺寸、物理公式才要重跑；平时自检只读存好的答案。
装 pooltool（它要的 panda3d 开发版 PyPI 上没有，所以分两步）：
    pip install panda3d numpy numba scipy attrs cattrs h5py msgpack msgpack-numpy pyyaml pillow quaternion rich click
    git clone https://github.com/ekiefl/pooltool && pip install --no-deps ./pooltool
跑法：python make_answers.py ../../game/billiards/test/answers.json
"""
import json
import math
import random
import sys

import pooltool as pt
from pooltool.evolution.engine import SimulationEngine
from pooltool.objects.table.specs import PocketTableSpecs
from pooltool.physics.resolve.ball_cushion.mathavan_2010.model import (
    Mathavan2010Circular,
    Mathavan2010Linear,
)
from pooltool.physics.resolve.resolver import default_resolver_2d

W, L, R = 1.27, 2.54, 0.028575
# 和 game/billiards/sim/table_spec.gd 一样
SPEC = PocketTableSpecs(
    l=L, w=W,
    corner_pocket_width=0.117, corner_pocket_angle=7.0,
    side_pocket_width=0.130, side_pocket_angle=14.0,
)
TABLE = pt.Table.from_table_specs(SPEC)
MODELS = ("mathavan", "stronge")


def engine(kind, fine=1):
    r = default_resolver_2d()
    r.stick_ball.squirt_throttle = 0.0
    if kind == "mathavan":  # 步子切细，免得它自己的误差算到我们头上
        step = {"max_steps": 20000 * fine, "delta_p": 2e-6 / fine}
        r.ball_linear_cushion = Mathavan2010Linear(**step)
        r.ball_circular_cushion = Mathavan2010Circular(**step)
    return SimulationEngine(resolver=r, is_3d=False)


ENGINES = {k: engine(k) for k in MODELS}
ROUGH = {k: engine(k, 0.25) for k in MODELS}


def play(kind, balls, shot, engines=ENGINES):
    b = {str(i): pt.Ball.create(str(i), xy=xy) for i, xy in enumerate(balls)}
    s = pt.System(cue=pt.Cue(cue_ball_id="0"), table=TABLE.copy(), balls=b)
    v, phi, side, up, tilt = shot
    s.cue.set_state(V0=v, phi=phi, a=side, b=up, theta=tilt)
    pt.simulate(s, engine=engines[kind], inplace=True)
    names = {"ball_ball": "b", "ball_linear_cushion": "r", "ball_circular_cushion": "j", "ball_pocket": "p"}
    # 事情按先后写成一串，比如 "b01 r1 p1"：0 号碰 1 号，1 号吃库，1 号进袋
    seq = []
    for e in s.events:
        n = names.get(str(getattr(e.event_type, "value", e.event_type)))
        if n:
            who = [i for i in e.ids if i in b][:2 if n == "b" else 1]
            seq.append(n + "".join(sorted(who)))
    end = [
        None if int(q.state.s) == 4 else [round(float(q.state.rvw[0][0]), 6), round(float(q.state.rvw[0][1]), 6)]
        for q in (s.balls[str(i)] for i in range(len(balls)))
    ]
    return {"seq": " ".join(seq), "end": end, "t": round(float(s.t), 4)}


def steady(balls, shot, answers):
    """方向偏一百万分之一度、步子切粗一点，pooltool 自己的结果就变了的杆不收：
    那种杆差一丝就碰上或者擦过，拿来对数只会对出运气。"""
    nudged = [shot[0], shot[1] + 1e-6, *shot[2:]]
    for m in MODELS:
        for s, e in ((shot, ROUGH), (nudged, ENGINES)):
            got = play(m, balls, s, e)
            if got["seq"] != answers[m]["seq"]:
                return False
            for a, b in zip(got["end"], answers[m]["end"]):
                if a and b and math.dist(a, b) > 0.002:
                    return False
    return True


def scatter(rng, n):
    out = []
    while len(out) < n:
        p = (round(rng.uniform(0.06, W - 0.06), 4), round(rng.uniform(0.06, L - 0.06), 4))
        if all(math.dist(p, q) > 2.2 * R for q in out):
            out.append(p)
    return out


def main():
    rng = random.Random(1224)
    shots = []
    skipped = 0
    while len(shots) < (int(sys.argv[2]) if len(sys.argv) > 2 else 260):
        k = len(shots)
        n = 1 + k % 4
        balls = scatter(rng, n)
        phi = rng.uniform(0, 360)
        if n > 1:  # 朝一颗球打过去，偏一点，保证碰得上
            c, o = balls[0], balls[1]
            d = math.dist(c, o)
            phi = math.degrees(math.atan2(o[1] - c[1], o[0] - c[0]) + math.asin(min(0.95, 1.9 * R / d)) * rng.uniform(-1, 1))
        far, turn = 0.5 * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        shot = [
            round(rng.uniform(0.4, 5.5 if n < 3 else 3.5), 3), round(phi, 4),
            round(far * math.cos(turn), 3), round(far * math.sin(turn), 3),
            round(rng.uniform(0, 20), 2) if k % 3 == 0 else 0.0,
        ]
        answers = {m: play(m, balls, shot) for m in MODELS}
        if not steady(balls, shot, answers):
            skipped += 1
            continue
        shots.append({"balls": balls, "shot": shot, **answers})
    print("收了", len(shots), "杆，差一丝结果就变的没收：", skipped)
    geo = {
        "rails": [[*map(float, c.p1[:2]), *map(float, c.p2[:2])] for c in TABLE.cushion_segments.linear.values()],
        "jaws": [[float(c.a), float(c.b), float(c.radius)] for c in TABLE.cushion_segments.circular.values()],
        "holes": [[float(p.a), float(p.b), float(p.radius)] for p in TABLE.pockets.values()],
    }
    with open(sys.argv[1], "w") as f:
        f.write('{"from": "pooltool b0d23067",\n"table": %s,\n"shots": [\n' % json.dumps(geo))
        f.write(",\n".join(json.dumps(s, separators=(",", ":")) for s in shots))
        f.write("\n]}\n")


main()
