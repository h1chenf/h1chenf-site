extends RefCounted
## 12-17 洇影批量：残亭往右接的两屏里站哪些怪（oil_room.gd 生、画；room.gd 加进房间；main.gd 给 player / fx）。
## 坐标是油画米（0 = 残亭游戏镜头正中；鹤在 2 米上下，右边石台 2.9 米起，接的第一屏到 18.75 米，第二屏到 28.15 米）。
## 每条：[怪名（oil/foes/<名>.gd、oil/art/foes/<名>/）, 站位米, 开打距离米（0 = 用脚本里的默认）, 活动范围左, 右（可省 = 脚本里的默认）]
## 顺序 = 主角往右走遇到的顺序（自检也按这个顺序一只只打）。设计稿 d004 的生态：伏闩贴地伏在前面，负笼堵路、悬帷悬在它头顶、
## 缄伞在后排点射（“前压后点”），过了矮墙是精英倾担，第二屏最宽的那段留给滞渡（缆绳、钉桩要地方）。
## 开打距离是错开的：一次醒两三只，不会一进来全醒；都在主角走过鹤身后（3 米往右）以后才醒。

const Foe: GDScript = preload("res://oil/foes/foe.gd")

const ROSTER: Array = [
	["fushuan", 9.0, 4.0],                 # 伏闩：主角到 5 米醒，往左平冲 3.6 米
	["fulong", 11.5, 4.5],                 # 负笼：主角到 7 米醒
	["xuanwei", 12.8, 4.0, 10.5, 15.5],    # 悬帷：悬在负笼头顶，主角到 8.8 米醒
	["jiansan", 15.0, 6.0],                # 缄伞：负笼身后点射，主角到 9 米醒（6 米往左不抛墨弹）
	["qingdan", 19.0, 4.5],                # 倾担（精英）：矮墙前，主角到 14.5 米醒
	["zhidu", 23.5, 4.5],                  # 滞渡（精英）：第二屏，主角到 19 米醒
]


static func art_list() -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	var seen: Dictionary = {}
	for r: Array in ROSTER:
		var n: String = r[0]
		if seen.has(n):
			continue
		seen[n] = true
		for c: String in Foe.clip_names_of(n):
			out.append("oil/art/foes/%s/%s" % [n, c])
	return out


static func spawn(x0_px: float, gy: float) -> Array:
	var out: Array = []
	for r: Array in ROSTER:
		var f: Node2D = (load("res://oil/foes/%s.gd" % r[0]) as GDScript).new()
		f.setup(str(r[0]), x0_px, gy, float(r[1]))
		if r.size() > 2 and float(r[2]) > 0.0:
			f.wake_dist = float(r[2])
		if r.size() > 4:
			f.arena_min_m = float(r[3])
			f.arena_max_m = float(r[4])
		out.append(f)
	return out
