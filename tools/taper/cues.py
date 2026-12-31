"""招里头、站在原地的那几段里，除了风声和砍中以外的动静，各在第几格响。照动作量，写给 taper/hero/hero.gd。

出 taper/hero/data/cues.json：每一段一串 [第几格, 哪一样, 再大小几分贝]。of 是照哪一份动作算的，自检拿它看表有没有过时。
    walk run land       一只脚踩下去：轻的、重的、从高处落下来的。声音就是走路跑步那几套，跟着壳变重
    skid slip           脚掌贴着地滑出去：一长道、蹭一下。声音收住的那一刻对着脚停住的那一刻
    jump                离地：身上的东西往上一提，跟平时起跳一个声音
    slam                断岳，整把刀砍进地里
    fling whirl yank catch      飞梭：刀脱手、抡一圈、拽回来、接到手里
    taut tug            穿针：线一寸寸绷紧、猛地一拽。线穿着谁才响
    rise                碎了再醒，从地上站起来
脚踩下去是哪一格，照 soles.py 出的那张表，两边一格不差；刀和线的，照招式表里的判定和线。
pick_moves.py 换完动作自己会叫它。单跑也行：python3 tools/taper/cues.py，会把每一段的都列出来。"""
import gzip
import hashlib
import json
from array import array
from math import hypot, log10
from pathlib import Path

import soles

LOW = 0.016             # 脚底最低的那一点离地不到这么高，算贴着地
GLIDE = 1.0             # 贴着地还走得比这个快，是在滑。一秒几米
RUB = (5, 0.35)         # 滑了这么多格、这么远才响。再短的是脚离地、落地时蹭的那一下
BOTH = (4, 0.12)        # 两只脚前后接着滑：一只不够长，合起来够 RUB 那么长也响。每只至少滑这么多格、这么远
HARD = 8.0              # 滑得这么快，停住的那一声就算在滑步里，不另响一步
BLOWS = ("hurt", "parry_break")         # 挨打、架崩那几段
STAMP = 2.0             # 挨了打抢出去撑住的那只脚，脚底往下这么快碰着地，就是跺下去的。一秒几米
SKID, SLIP = 16, 9      # 滑一长道、蹭一下那两种声音，从头到收住各是几格
RISE = 12               # 站起来那一声，最响的一刻在第几格
FLING = 7               # 刀脱手以前，胳膊往前送的那几格也算在那一声里
WHIRL = 17              # 抡一圈那一声比打得着人早几格起头
TAUT = 16               # 线从松到绷断
NO_SWING = ["feisuo"]   # 这几招的风声自己有一套，不放平常那种挥刀声
STROLL = ["up_out", "up_in", "down_out", "down_in"]         # 就是走着的，迈得再快也是走路的脚步声


def where(row, bones, parents, name):
    """这一格里某根骨头在哪。"""
    b, at = bones.index(name), (0.0, 0.0, 0.0)
    while b >= 0:
        p = soles.turn(tuple(row[b * 7 + 3:b * 7 + 7]), at)
        at = (p[0] + row[b * 7], p[1] + row[b * 7 + 1], p[2] + row[b * 7 + 2])
        b = parents[b]
    return at


def pose(d, floats, bones, parents, sole, c):
    """一段里每一格：两只脚的脚跟、脚掌、脚尖在哪（算上人往前走的），胯多高，刀柄离右手多远。"""
    n, adv = c["n"], c.get("adv") or [0.0] * c["n"]
    feet, hips, away = {"R": [], "L": []}, [], []
    for t in range(n):
        row = d[(c["start"] + t) * floats:(c["start"] + t + 1) * floats]
        for s in "RL":
            feet[s].append([(p[0] + adv[t], p[1], p[2]) for p in sole[s].points(soles.feet(row, bones, parents, s))])
        hips.append(where(row, bones, parents, "hips")[1])
        a, b = where(row, bones, parents, "sword"), where(row, bones, parents, "hand_R")
        away.append(hypot(*(a[i] - b[i] for i in range(3))))
    return feet, hips, away


def slides(feet, n):
    """[从, 到, 哪只脚, 滑了几米, 最快一秒几米]：脚底贴着地、又没有哪一点踩实了。两只脚合起来才够长的，记在滑得远的那只头上。"""
    runs = []
    for s, p in feet.items():
        fast = [0.0] * n
        for t in range(1, n):
            v = [hypot(p[t][k][0] - p[t - 1][k][0], p[t][k][2] - p[t - 1][k][2]) * 60 for k in range(3) if p[t][k][1] < LOW]
            if v and min(v) >= GLIDE:
                fast[t] = max(v)
        t = 0
        while t < n:
            if fast[t]:
                e = t
                while e + 1 < n and (fast[e + 1] or e + 2 < n and fast[e + 2]):
                    e += 1
                if e - t + 1 >= BOTH[0] and sum(fast[t:e + 1]) / 60 >= BOTH[1]:
                    runs.append((t, e, s, sum(fast[t:e + 1]) / 60, max(fast[t:e + 1])))
                t = e
            t += 1
    enough = lambda a, e, far: e - a + 1 >= RUB[0] and far >= RUB[1]
    got = [r for r in runs if enough(r[0], r[1], r[3])]
    for r in runs:
        for q in runs:
            a, e = min(r[0], q[0]), max(r[1], q[1])
            if r[2] == "R" and q[2] == "L" and max(r[0], q[0]) <= min(r[1], q[1]) and enough(a, e, r[3] + q[3]) and not any(g[0] <= e and a <= g[1] for g in got):
                got.append((a, e, max(r, q, key=lambda g: g[3])[2], max(r[3], q[3]), max(r[4], q[4])))
    return sorted(got)


def steps(go, feet, up, n):
    """[第几格, 哪只脚, 落下来之前多快, 往下多急, 脚抬了多高, 之前人离地多高]。go = 落脚表里这一段，up = 每一格人离地多高。"""
    got = []
    for k, s in enumerate("RL"):
        ball = [q[1] for q in feet[s]]
        for t in range(1, n):
            if go[t][k] <= 0 < go[t - 1][k]:
                a = max(t - 6, 0)
                far = sum(hypot(*(ball[u + 1][i] - ball[u][i] for i in range(3))) for u in range(a, t))
                down = max([ball[u][1] - ball[u + 1][1] for u in range(max(t - 4, 0), t)] + [0.0]) * 60
                got.append((t, s, far / (t - a) * 60, down, max(b[1] for b in ball[a:t]), max(up[max(t - 8, 0):t + 1])))
    return sorted(got)


def stamps(feet, n):
    """挨打、架崩：抬起来的那只脚抢一步撑住，落了地人还在往后滑，落脚表里要等它停住才算踩实，那时候早过了。这儿看脚底真碰着地的那一格。[第几格, 哪只脚]"""
    got = []
    for s, p in feet.items():
        low = [min(q[1] for q in t) for t in p]
        for t in range(2, n):
            down = max(p[t - 1][k][1] - p[t][k][1] for k in range(3)) * 60
            if low[t] < LOW <= low[t - 1] and max(low[max(t - 5, 0):t]) > 0.03 and down >= STAMP:
                got.append((t, s))
    return got


def walk(name, c, go, feet):
    """这一段里脚上的动静。"""
    n = c["n"]
    up = c.get("foot") or c.get("lift") or [0.0] * n
    air = [0, -1]                                   # 人真在半空的那几格，落地那一声另有人管（hero.gd 的 _land）
    if "land" in c or "plunge" in c:
        air = [int(c.get("launch", {}).get("t", 0)), int(c["land"] if "land" in c else c["plunge"]["land"]) + 3]
    hits = [int(h["t"]) for h in c.get("hits", [])]
    rubs = [g for g in slides(feet, n) if not air[0] <= g[0] <= air[1]]
    out, heard, keep = [], [], []
    for a, e, s, far, top in rubs:
        if any(x <= e and a <= y and q > top for x, y, z, _, q in rubs if z != s):          # 两只脚一起滑，只响快的那只
            continue
        long = e - a >= 9 and far >= 0.8
        out.append([max(e - (SKID if long else SLIP) + 1, 0), "skid" if long else "slip", round(max(min(14 * log10(top / 15), 2.0), -10.0))])
    for t, s, fast, down, lift, high in steps(go, feet, up, n):
        if air[0] <= t <= air[1]:
            continue
        if name != "wake" and (fast < 1.0 and down < 1.0 or lift < 0.03 and down < 0.6):          # 挪一挪、贴着地蹭过来的，不算踩。站起来那一下慢，也得响
            continue
        if any(z == s and q >= HARD and abs(t - e) <= 3 for _, e, z, _, q in rubs):
            continue
        kind = "walk" if name in STROLL else "land" if high > 0.2 or fast > 9 and down > 2.5 else "run" if fast > 3 else "walk"
        db = {"land": 0, "run": -1, "walk": -2}[kind]
        if name.startswith(("guard",) + BLOWS):
            kind, db = "walk", -4                   # 架刀的时候小一点，别抢打铁声。挨了打，重的是撑住的那一脚（stamps），前头那只只是收回来
        elif any(0 <= h - t <= 2 for h in hits):
            db -= 3                                 # 跟砍中挨得太近，让一让
        heard.append([t, kind, db])
    if name.startswith(BLOWS):
        heard += [[t, "run", -3] for t, _ in stamps(feet, n)]          # 挨打声在前头半拍，它小一点
    loud = ["walk", "run", "land"]
    for e in sorted(heard):
        if not keep or e[0] - keep[-1][0] >= 4:
            keep.append(e)
        elif loud.index(e[1]) > loud.index(keep[-1][1]):          # 两只脚差不多一起落，响重的那只
            keep[-1] = e
    off = [t for t in range(1, n) if up[t] > 0.05 >= up[t - 1] and min(up[t + 1:t + 7] or [0.0]) > 0.05]
    return out + keep + [[t, "jump", -3] for t in off]


def hands(name, c, hips, away):
    """刀、线、起身。"""
    hits = [int(h["t"]) for h in c.get("hits", [])]
    if name == "duanyue":
        return [[hits[0], "slam", 0]]
    if name == "feisuo":
        go = next(t for t, q in enumerate(c["rope"]) if q)
        back = next(t for t in range(hits[2], c["n"]) if away[t] < away[0] + 0.03)
        return [[go - FLING, "fling", 0], [hits[1] - WHIRL, "whirl", 0], [hits[2] - 1, "yank", 0], [back, "catch", 0]]
    if name == "chuanzhen":
        cut = int(c["thread"]["cut"])
        return [[cut - TAUT, "taut", 0], [cut - 1, "tug", 0]]
    if name == "wake":
        up = [hips[min(t + 3, c["n"] - 1)] - hips[max(t - 3, 0)] for t in range(c["n"])]          # 胯往上走得最快的那一格
        return [[up.index(max(up)) - RISE, "rise", 0]]
    return []


def table(out: Path) -> dict:
    m = json.loads((out / "moves.json").read_text("utf-8"))
    d, go = array("f"), array("f")
    d.frombytes(gzip.decompress((out / "poses.bin.gz").read_bytes()))
    go.frombytes(gzip.decompress((out / "soles.bin.gz").read_bytes()))
    loco = json.loads((out / "loco.json").read_text("utf-8"))
    idle = next(int(c[1]) for c in loco["clips"] if c[0] == "idle") + m["clips"]["loco"]["start"]
    flat = d[idle * m["floats"]:(idle + 1) * m["floats"]]
    sole = {s: soles.Sole(soles.feet(flat, m["bones"], m["parents"], s)) for s in "RL"}
    clips = {}
    for name, c in m["clips"].items():
        if name in ("loco", "loco_back", "vault", "vault_back"):          # 走跑、翻窗的脚步 hero.gd 自己看
            continue
        feet, hips, away = pose(d, m["floats"], m["bones"], m["parents"], sole, c)
        plan = [(go[(c["start"] + t) * 4], go[(c["start"] + t) * 4 + 2]) for t in range(c["n"])]
        e = sorted(walk(name, c, plan, feet) + hands(name, c, hips, away))
        if e:
            clips[name] = e
    return {"of": hashlib.md5((out / "poses.bin.gz").read_bytes()).hexdigest(), "no_swing": NO_SWING, "clips": clips}


def write(out: Path) -> dict:
    """out = taper/hero/data：照那里头的动作、落脚表重出一份。"""
    t = table(out)
    say = lambda v: json.dumps(v, ensure_ascii=False, separators=(", ", ": "))
    (out / "cues.json").write_text('{\n"of": %s,\n"no_swing": %s,\n"clips": {\n%s\n}\n}\n' % (say(t["of"]), say(t["no_swing"]), ",\n".join(f' "{k}": {say(v)}' for k, v in t["clips"].items())), "utf-8")
    return t


if __name__ == "__main__":
    for name, e in write(Path(__file__).resolve().parents[2] / "taper/hero/data")["clips"].items():
        print(f"{name:12s}", " ".join(f"{t}{k}{'' if db == 0 else f'{db:+d}'}" for t, k, db in e))
