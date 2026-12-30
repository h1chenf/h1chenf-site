# -*- coding: utf-8 -*-
"""查一遍定了的地图：69 间、88 条连线，跟 制作总表.md 里那几张房间表一间不差，主路一把锁没有。改了 map.json 或总表的房间表就跑。  python3 tools/taper/map/check.py"""
import json, os, re, sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__)); M = json.load(open(HERE + "/map.json", encoding="utf-8")); R, L = M["rooms"], M["links"]
TABLE = open(os.path.join(HERE, "..", "..", "..", "制作总表.md"), encoding="utf-8").read()
bad = []; need = lambda ok, what: ok or bad.append(what); name = lambda i: "%s %s" % (i, R[i]["name"])


def reach(start, kinds, skip=(), fire=False):
    """从 start 走得到哪些房间。near 头一回只能从 a 那头开，oneway 只能从 a 走到 b。"""
    to = {i: [] for i in R}
    for l in L:
        if l["kind"] in kinds and (fire or not l.get("after")) and not {l["a"], l["b"]} & set(skip):
            to[l["a"]].append(l["b"])
            if l["kind"] != "near" and not l.get("oneway"): to[l["b"]].append(l["a"])
    seen, q = {start}, deque([start])
    while q:
        for y in to[q.popleft()]:
            if y not in seen: seen.add(y); q.append(y)
    return seen


after = {i for i, r in R.items() if r.get("after")}; lamps = {i for i, r in R.items() if "有油灯" in r["marks"]}
need(len(R) == 69 and len(L) == 88, "该是 69 间、88 条连线，现在是 %d、%d" % (len(R), len(L)))
need(len(after) == 7, "入火后多出来的该是 7 间，现在是 %d" % len(after))
need(len(lamps) == 10, "油灯该是十盏，现在是 %d" % len(lamps))
need(sorted(M["order"]) == sorted(R), "order 里的房间跟 rooms 对不上")
for l in L:
    need(l["a"] in R and l["b"] in R and l["kind"] in ("main", "side", "near", "need", "fire"), "连线写错了：%s" % l)
    need(bool(l.get("after")) == bool({l["a"], l["b"]} & after), "入火前后标错了：%s 到 %s" % (l["a"], l["b"]))
    need(l["kind"] != "need" or l.get("tag"), "没写要先拿到什么：%s 到 %s" % (l["a"], l["b"]))
need("T42" in reach("V2", ("main",)), "只走主路到不了塔顶")
for skip, what in (("K2", "上路"), ("F3", "下路")): need("T42" in reach("V2", ("main",), (skip,)), "堵了%s就到不了塔顶" % what)
for i in reach("V2", ("main", "side", "near")):
    need(not R[i]["area"].startswith("永缀旧城"), "没拿提灯就进了地底：" + name(i))
for i in set(R) - after - reach("V2", ("main", "side", "near", "need")): bad.append("入火前走不到：" + name(i))
for i in set(R) - reach("V2", ("main", "side", "near", "need", "fire"), fire=True): bad.append("入火后走不到：" + name(i))
for i, r in R.items():
    if i not in after:
        for w in ("入火", "螺旋", "假屋", "球桌", "彼岸"): need(w not in r["name"] + r["desc"], "入火前的说明漏了后头的事：%s，%s" % (name(i), w))
rows = {i: n.strip() for i, n in re.findall(r"(?m)^\| ([A-Z]\d+) \| ([^|]+?) \|", TABLE)}
for i in sorted(set(R) | set(rows)):
    if i not in rows: bad.append("总表里没有 " + name(i))
    elif i not in R: bad.append("地图里没有 %s %s" % (i, rows[i]))
    else: need(rows[i].removesuffix("（灯）") == R[i]["name"], "名字不一样：%s 总表写 %s" % (name(i), rows[i])); need(rows[i].endswith("（灯）") == (i in lamps), "有没有灯不一样：" + name(i))
print("\n".join(bad) or "地图：69 间、88 条连线、十盏灯，跟总表一样，全部通过"); sys.exit(bool(bad))
