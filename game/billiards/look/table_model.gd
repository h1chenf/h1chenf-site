extends RefCounted
## 球桌、吊灯、球杆的模型，全用代码按 table_spec.gd 的尺寸搭：库边、袋角、袋口和物理用的是同一份数，看见的就是碰得到的。
## 样子照用户给的“灰里一张球桌”：深红木、车出来的凹槽腿、铜袋角、白线网兜、铜钟吊灯。整张桌约 1.2 万个三角面以内。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Kit: GDScript = preload("res://billiards/look/mesh_kit.gd")

const HX: float = Spec.W * 0.5
const HZ: float = Spec.L * 0.5
const RAIL: float = 0.115                      # 木头台帮多宽
const TOP: float = 0.0465                      # 台帮比台呢高多少
const LOW: float = -0.055                      # 台帮外边往下到哪
const APRON: float = -0.215                    # 裙板往下到哪
const FLOOR_Y: float = -0.80
const NET: float = -0.20                       # 网兜底

const WOOD: Color = Color(0.0, 0, 0)
const POST: Color = Color(0.25, 0, 0)
const BRASS: Color = Color(0.5, 0, 0)
const HIDE: Color = Color(0.75, 0, 0)
const MESHY: Color = Color(1.0, 0, 0)


static func hole_at(k: int) -> Vector2:
	var h: PackedFloat64Array = Spec.holes()[k]
	var p: Vector3 = Spec.to_world(h[0], h[1])
	return Vector2(p.x, p.z)


static func hole_r(k: int) -> float:
	return Spec.holes()[k][2]


# ───────────── 台呢和六条库边 ─────────────

static func cloth() -> Kit:
	var kit: Kit = Kit.new()
	var bx: float = HX + Spec.CUSHION
	var bz: float = HZ + Spec.CUSHION
	var bed: PackedVector2Array = PackedVector2Array([Vector2(-bx, -bz), Vector2(bx, -bz), Vector2(bx, bz), Vector2(-bx, bz)])
	for k: int in 6:
		bed = Geometry2D.clip_polygons(bed, Kit.circle(hole_at(k), hole_r(k), 40))[0]
	bed = Kit.tidy(bed)
	kit.cap(bed, 0.0)
	# 呢子翻进袋里的那一小截
	kit.skirt(bed, [Vector2(0.0, 0.0), Vector2(-0.003, -0.004), Vector2(-0.003, -0.022)] as Array[Vector2])
	for c: PackedVector2Array in _cushions():
		_cushion(kit, c)
	return kit


## 每条库边的库嘴线：从一头的袋口斜面，拐过袋角，沿着大边，到另一头
static func _cushions() -> Array[PackedVector2Array]:
	var ca: float = deg_to_rad(Spec.CORNER_CUT + 45.0)
	var sa: float = deg_to_rad(Spec.SIDE_CUT)
	var pc: float = Spec.CORNER_MOUTH * cos(PI / 4.0)
	var dc: float = Spec.CORNER_JAW / tan((PI / 2.0 + ca) / 2.0)
	var ds: float = Spec.SIDE_JAW / tan((PI / 2.0 + sa) / 2.0)
	var ym: float = (Spec.L - Spec.SIDE_MOUTH) / 2.0
	var c: float = Spec.CUSHION
	# 左边下半条：底袋斜面 → 袋角 → 大边 → 中袋角 → 中袋斜面（球桌坐标）
	var long: PackedVector2Array = PackedVector2Array([Vector2(-c, pc - c * tan(ca))])
	long.append_array(_arc(Vector2(-Spec.CORNER_JAW, pc + dc), Spec.CORNER_JAW, Vector2(-dc * cos(ca), pc - dc * sin(ca)), Vector2(0.0, pc + dc), 7))
	long.append_array(_arc(Vector2(-Spec.SIDE_JAW, ym - ds), Spec.SIDE_JAW, Vector2(0.0, ym - ds), Vector2(-ds * cos(sa), ym + ds * sin(sa)), 6))
	long.append(Vector2(-c, ym + c * sin(sa)))
	var short: PackedVector2Array = PackedVector2Array([Vector2(pc - c * tan(ca), -c)])
	short.append_array(_arc(Vector2(pc + dc, -Spec.CORNER_JAW), Spec.CORNER_JAW, Vector2(pc - dc * sin(ca), -dc * cos(ca)), Vector2(pc + dc, 0.0), 7))
	var half: int = short.size()
	for k: int in half:
		var p: Vector2 = short[half - 1 - k]
		short.append(Vector2(Spec.W - p.x, p.y))
	var out: Array[PackedVector2Array] = []
	for mx: int in 2:
		for my: int in 2:
			out.append(_flip(long, mx, my))
	for my: int in 2:
		out.append(_flip(short, 0, my))
	return out


static func _arc(at: Vector2, r: float, from: Vector2, to: Vector2, n: int) -> PackedVector2Array:
	var a: float = (from - at).angle()
	var turn: float = wrapf((to - at).angle() - a, -PI, PI)
	var o: PackedVector2Array = PackedVector2Array()
	for k: int in n:
		o.append(at + Vector2.from_angle(a + turn * k / (n - 1)) * r)
	return o


static func _flip(p: PackedVector2Array, mx: int, my: int) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for q: Vector2 in p:
		var w: Vector3 = Spec.to_world(Spec.W - q.x if mx == 1 else q.x, Spec.L - q.y if my == 1 else q.y)
		o.append(Vector2(w.x, w.z))
	return o


## 库边顶上离库嘴多远就多高：从库嘴斜着往后抬到木头那么高
static func _cushion_y(p: Vector2) -> float:
	var deep: float = maxf(absf(p.x) - HX, absf(p.y) - HZ)
	return lerpf(Spec.NOSE_H + 0.0032, TOP - 0.001, clampf(deep / Spec.CUSHION, 0.0, 1.0))


## 库嘴线两头伸到袋口上方的那一截裁掉，正好停在袋口边上
static func _to_hole(end: Vector2, next: Vector2) -> Vector2:
	for k: int in 6:
		var h: Vector2 = hole_at(k)
		var r: float = hole_r(k)
		if end.distance_to(h) < r and next.distance_to(h) > r:
			var a: Vector2 = end
			var b: Vector2 = next
			for _i: int in 30:
				var m: Vector2 = (a + b) * 0.5
				if m.distance_to(h) < r:
					a = m
				else:
					b = m
			return b
	return end


static func _cushion(kit: Kit, whole: PackedVector2Array) -> void:
	var line: PackedVector2Array = whole.duplicate()
	var n: int = line.size()
	line[0] = _to_hole(whole[0], whole[1])
	line[n - 1] = _to_hole(whole[n - 1], whole[n - 2])
	# 库嘴线就是球碰到的那条线；底下往里收，上面斜着接到木头
	var face: PackedVector2Array = PackedVector2Array()            # 每一点朝台面的方向
	var long: Vector2 = line[n - 1] - line[0]
	var flip: float = 1.0 if Vector2(-long.y, long.x).dot(line[0] + line[n - 1]) < 0.0 else -1.0
	for i: int in n:
		var d: Vector2 = (line[mini(i + 1, n - 1)] - line[maxi(i - 1, 0)]).normalized()
		face.append(Vector2(-d.y, d.x) * flip)
	var nose: float = Spec.NOSE_H
	var steps: Array[Vector3] = [Vector3(0.0065, -0.002, -0.24), Vector3(0.0012, nose - 0.004, -0.24), Vector3(0.0, nose, 0.35), Vector3(0.0035, nose + 0.0032, 0.96)]
	var rows: Array[PackedVector2Array] = []                      # 四道横线：x 往里缩多少、y 多高、z 法线朝上多少
	for s: Vector3 in steps:
		var row: PackedVector2Array = PackedVector2Array()
		for i: int in n:
			row.append(line[i] - face[i] * s.x)
		for e: int in [0, n - 1]:                                # 每一道都正好停在袋口的圆上：先往外接长一点，再裁
			var next: Vector2 = row[1 if e == 0 else n - 2]
			row[e] = _to_hole(row[e] + (row[e] - next).normalized() * 0.012, next)
		rows.append(row)
	for k: int in 3:
		var s: Vector3 = steps[k]
		var t: Vector3 = steps[k + 1]
		for i: int in n - 1:
			var q: Array[Vector3] = [_at(rows[k][i], s.y, false), _at(rows[k][i + 1], s.y, false), _at(rows[k + 1][i + 1], t.y, k == 2), _at(rows[k + 1][i], t.y, k == 2)]
			kit.quad(q[0], q[1], q[2], q[3], _lean(face[i], s.z), _lean(face[i + 1], s.z), _lean(face[i + 1], t.z), _lean(face[i], t.z))
	for i: int in [0, n - 1]:                                      # 两头的断面，挨着库嘴的那一条
		var o: Vector3 = _out(rows[0][i], rows[0][1 if i == 0 else n - 2])
		var foot: Vector3 = _at(rows[0][i], steps[0].y, false)
		for k: int in [1, 2]:
			kit.tri(foot, _at(rows[k][i], steps[k].y, false), _at(rows[k + 1][i], steps[k + 1].y, k == 2), o, o, o)
	var top: PackedVector2Array = PackedVector2Array()
	top.append_array(rows[3])
	top.append(whole[n - 1])                                         # 补上贴着木头的两个角，再把伸到袋口上的裁掉
	top.append(whole[0])
	for k: int in 6:
		var cut: Array[PackedVector2Array] = Geometry2D.clip_polygons(top, Kit.circle(hole_at(k), hole_r(k), 40))
		if cut.size() > 0:
			top = cut[0]
	top = Kit.tidy(top)
	var idx: PackedInt32Array = Geometry2D.triangulate_polygon(top)
	var up: Vector3 = Vector3(0, 0.99, 0)
	for k: int in range(0, idx.size(), 3):
		var q: Array[Vector3] = []
		for j: int in 3:
			var p: Vector2 = top[idx[k + j]]
			q.append(Vector3(p.x, _cushion_y(p), p.y))
		kit.tri(q[0], q[1], q[2], up, up, up)
	for i: int in top.size():                                        # 朝袋口里的断面
		var a: Vector2 = top[i]
		var b: Vector2 = top[(i + 1) % top.size()]
		for k: int in 6:
			var h: Vector2 = hole_at(k)
			if a.distance_to(h) < hole_r(k) + 0.001 and b.distance_to(h) < hole_r(k) + 0.001:
				var d: Vector2 = (h - (a + b) * 0.5).normalized()
				var side: Vector3 = Vector3(d.x, 0, d.y)
				kit.quad(_at(a, 0, true), _at(b, 0, true), _foot(b, rows), _foot(a, rows), side, side, side, side)


static func _at(p: Vector2, y: float, on_top: bool) -> Vector3:
	return Vector3(p.x, _cushion_y(p) if on_top else y, p.y)


static func _lean(f: Vector2, up: float) -> Vector3:
	var flat: float = sqrt(1.0 - up * up)
	return Vector3(f.x * flat, up, f.y * flat)


static func _out(end: Vector2, next: Vector2) -> Vector3:
	var d: Vector2 = (end - next).normalized()
	return Vector3(d.x, 0, d.y)


## 断面底下那一点：挨着库嘴的跟着库嘴底下往里收，别的直着下去
static func _foot(p: Vector2, rows: Array[PackedVector2Array]) -> Vector3:
	for i: int in [0, rows[3].size() - 1]:
		if p.distance_to(rows[3][i]) < 0.0012:
			return Vector3(rows[0][i].x, -0.002, rows[0][i].y)
	return Vector3(p.x, -0.004, p.y)


# ───────────── 木头架子、铜件、腿、网兜 ─────────────

static func _round_rect(hx: float, hz: float, r: float, n: int) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for q: int in 4:
		var at: Vector2 = Vector2((hx - r) * (1.0 if q == 0 or q == 3 else -1.0), (hz - r) * (1.0 if q < 2 else -1.0))
		for k: int in n + 1:
			o.append(at + Vector2.from_angle(PI * 0.5 * (q + float(k) / n)) * r)
	return o


static func frame() -> Kit:
	var kit: Kit = Kit.new()
	var ox: float = HX + Spec.CUSHION + RAIL
	var oz: float = HZ + Spec.CUSHION + RAIL
	var outer: PackedVector2Array = _round_rect(ox, oz, 0.085, 7)
	var inner: PackedVector2Array = PackedVector2Array([Vector2(-HX - Spec.CUSHION, -HZ - Spec.CUSHION), Vector2(HX + Spec.CUSHION, -HZ - Spec.CUSHION), Vector2(HX + Spec.CUSHION, HZ + Spec.CUSHION), Vector2(-HX - Spec.CUSHION, HZ + Spec.CUSHION)])
	var plate: Array[float] = [0.163, 0.163, 0.163, 0.163, 0.116, 0.116]       # 铜件盖住袋口周围多大
	var is_outer: Callable = func(p: Vector2) -> bool: return absf(p.x) > ox - 0.10 and _off(p, ox, oz, 0.085) > -0.004 or absf(p.y) > oz - 0.10 and _off(p, ox, oz, 0.085) > -0.004

	# 六段台帮
	var parts: Array[PackedVector2Array] = []
	for q: Array in [[-1, -1, 0], [1, -1, 0], [-1, 1, 0], [1, 1, 0], [0, -1, 1], [0, 1, 1]]:
		var box: PackedVector2Array
		if q[2] == 0:                                               # 长边的半条
			var x0: float = (HX + Spec.CUSHION) * q[0]
			var x1: float = (ox + 0.05) * q[0]
			var z1: float = (HZ + Spec.CUSHION) * q[1]
			box = PackedVector2Array([Vector2(x0, 0), Vector2(x1, 0), Vector2(x1, z1), Vector2(x0, z1)])
		else:
			var z0: float = (HZ + Spec.CUSHION) * q[1]
			var z1: float = (oz + 0.05) * q[1]
			var x: float = HX + Spec.CUSHION
			box = PackedVector2Array([Vector2(-x, z0), Vector2(x, z0), Vector2(x, z1), Vector2(-x, z1)])
		var piece: PackedVector2Array = Geometry2D.intersect_polygons(outer, box)[0]
		for k: int in 6:
			var cut: Array[PackedVector2Array] = Geometry2D.clip_polygons(piece, Kit.circle(hole_at(k), plate[k] - 0.002, 40))
			piece = cut[0]
		parts.append(Kit.tidy(piece))
	kit.paint = WOOD
	for p: PackedVector2Array in parts:
		kit.cap(Kit.shrink(p, 0.004), TOP)
		kit.skirt(p, [Vector2(0.004, TOP), Vector2(0.0012, TOP - 0.0012), Vector2(0.0, TOP - 0.004), Vector2(0.0, 0.004), Vector2(0.004, -0.004), Vector2(0.004, LOW + 0.012), Vector2(0.010, LOW)] as Array[Vector2], is_outer)
		kit.skirt(p, [Vector2(0.004, TOP), Vector2(0.0, TOP - 0.004), Vector2(0.0, 0.0)] as Array[Vector2], func(m: Vector2) -> bool: return not is_outer.call(m))

	# 裙板：比台帮缩进去，袋口那里让开，好看见网兜
	var body: PackedVector2Array = _round_rect(ox - 0.040, oz - 0.040, 0.05, 4)
	for k: int in 6:
		body = Geometry2D.clip_polygons(body, Kit.circle(hole_at(k) * (1.0 if k < 4 else 1.0), hole_r(k) + 0.016, 28))[0]
	body = Kit.tidy(body)
	kit.skirt(body, [Vector2(0.0, LOW + 0.004), Vector2(0.0, LOW - 0.012), Vector2(0.008, LOW - 0.020), Vector2(0.008, APRON + 0.028), Vector2(0.002, APRON + 0.020), Vector2(0.002, APRON + 0.006), Vector2(0.010, APRON)] as Array[Vector2])
	kit.cap(Kit.shrink(body, 0.010), APRON, false)

	# 六个铜袋角和网兜
	for k: int in 6:
		var h: Vector2 = hole_at(k)
		var r: float = hole_r(k)
		kit.paint = BRASS
		var ring: PackedVector2Array = Geometry2D.intersect_polygons(_round_rect(ox + 0.004, oz + 0.004, 0.088, 9), Kit.circle(h, plate[k], 44))[0]
		ring = Geometry2D.clip_polygons(ring, inner)[0]
		ring = Kit.tidy(Geometry2D.clip_polygons(ring, Kit.circle(h, r + 0.001, 40))[0])
		kit.cap(Kit.shrink(ring, 0.003), TOP + 0.0022)
		var by_hole: Callable = func(m: Vector2) -> bool: return m.distance_to(h) < r + 0.004
		kit.skirt(ring, [Vector2(0.003, TOP + 0.0022), Vector2(0.0, TOP - 0.001), Vector2(0.0, LOW - 0.012), Vector2(0.004, LOW - 0.018)] as Array[Vector2], func(m: Vector2) -> bool: return not by_hole.call(m))
		kit.paint = HIDE
		kit.skirt(ring, [Vector2(0.003, TOP + 0.0022), Vector2(0.0, TOP - 0.002), Vector2(0.0, -0.03)] as Array[Vector2], by_hole)
		var c: Vector3 = Vector3(h.x, 0.0, h.y)
		kit.paint = Color(HIDE.r, 0.35, 0)
		kit.lathe(c, [Vector2(r + 0.0035, -0.004), Vector2(r + 0.002, -0.050), Vector2(r - 0.004, -0.085)] as Array[Vector2], 24, true)
		kit.paint = Color(HIDE.r, 0.93, 0)
		kit.lathe(c, [Vector2(r - 0.003, -0.085), Vector2(r - 0.012, NET + 0.03), Vector2(0.018, NET + 0.004), Vector2(0.001, NET + 0.004)] as Array[Vector2], 14, true)
		kit.paint = HIDE
		kit.lathe(c, [Vector2(r + 0.006, -0.02), Vector2(r + 0.006, -0.085), Vector2(r + 0.001, -0.090)] as Array[Vector2], 18)
		kit.paint = MESHY
		kit.lathe(c, [Vector2(r, -0.088), Vector2(r - 0.004, -0.135), Vector2(r - 0.018, NET + 0.012), Vector2(0.012, NET)] as Array[Vector2], 18)

	# 六条腿：上头方的，中间车出来、带竖槽，底下圆脚
	var foot: Array[Vector2] = [Vector2(0.050, -0.335), Vector2(0.062, -0.345), Vector2(0.062, -0.357), Vector2(0.044, -0.367), Vector2(0.054, -0.378), Vector2(0.074, -0.400), Vector2(0.079, -0.435), Vector2(0.066, -0.545), Vector2(0.046, -0.655), Vector2(0.040, -0.676), Vector2(0.055, -0.688), Vector2(0.055, -0.700), Vector2(0.038, -0.712), Vector2(0.050, -0.735), Vector2(0.058, -0.765), Vector2(0.050, FLOOR_Y)]
	for z: float in [-HZ + 0.10, 0.0, HZ - 0.10]:
		for x: float in [-HX + 0.03, HX - 0.03]:
			kit.paint = POST
			var top: PackedVector2Array = _round_rect(0.078, 0.078, 0.012, 2)
			for i: int in top.size():
				top[i] += Vector2(x, z)
			kit.skirt(top, [Vector2(0.0, APRON + 0.01), Vector2(0.0, -0.318), Vector2(0.012, -0.326), Vector2(0.024, -0.336)] as Array[Vector2])
			_leg(kit, Vector3(x, 0.0, z), foot)
	return kit


## 腿中间那段带竖槽，别处是圆的
static func _leg(kit: Kit, at: Vector3, foot: Array[Vector2]) -> void:
	const SIDES: int = 24
	for k: int in foot.size() - 1:
		var s: Vector2 = foot[k]
		var t: Vector2 = foot[k + 1]
		var ns: Vector2 = Kit._lathe_n(foot, k)
		var nt: Vector2 = Kit._lathe_n(foot, k + 1)
		var carved: bool = s.y < -0.39 and t.y > -0.66
		var sides: int = SIDES if carved else 14
		for i: int in sides:
			var a: float = TAU * i / sides
			var b: float = TAU * (i + 1) / sides
			var ga: float = 0.90 if carved and i % 2 == 1 else 1.0
			var gb: float = 0.90 if carved and i % 2 == 0 else 1.0
			var ua: Vector2 = Vector2(cos(a), sin(a))
			var ub: Vector2 = Vector2(cos(b), sin(b))
			var na: Vector2 = ua
			var nb: Vector2 = ub
			if carved:                                               # 槽的两壁各朝各的
				var w: Vector2 = (ub * gb - ua * ga).normalized()
				na = Vector2(w.y, -w.x)
				if na.dot(ua) < 0.0:
					na = -na
				nb = na
			var skin: float = 0.0 if ga > 0.95 or not carved else 0.25
			kit.paint = Color(POST.r, skin, 0)
			kit.quad(at + Vector3(ua.x * s.x * ga, s.y, ua.y * s.x * ga), at + Vector3(ub.x * s.x * gb, s.y, ub.y * s.x * gb),
				at + Vector3(ub.x * t.x * gb, t.y, ub.y * t.x * gb), at + Vector3(ua.x * t.x * ga, t.y, ua.y * t.x * ga),
				Vector3(na.x * ns.x, ns.y, na.y * ns.x), Vector3(nb.x * ns.x, ns.y, nb.y * ns.x), Vector3(nb.x * nt.x, nt.y, nb.y * nt.x), Vector3(na.x * nt.x, nt.y, na.y * nt.x))


# ───────────── 灯、杆、球 ─────────────

## 铜钟吊灯，灯口在原点
static func lamp() -> Kit:
	var kit: Kit = Kit.new()
	kit.paint = Color(0, 0, 0)
	kit.lathe(Vector3.ZERO, [Vector2(0.012, 0.330), Vector2(0.018, 0.318), Vector2(0.018, 0.300), Vector2(0.030, 0.290), Vector2(0.034, 0.262), Vector2(0.024, 0.250), Vector2(0.040, 0.236), Vector2(0.056, 0.205), Vector2(0.074, 0.150), Vector2(0.104, 0.085), Vector2(0.148, 0.034), Vector2(0.168, 0.012), Vector2(0.172, 0.0), Vector2(0.166, -0.003)] as Array[Vector2], 28)
	kit.paint = Color(1, 0, 0)
	kit.lathe(Vector3.ZERO, [Vector2(0.001, 0.150), Vector2(0.024, 0.138), Vector2(0.036, 0.105), Vector2(0.030, 0.070), Vector2(0.001, 0.055)] as Array[Vector2], 14)
	kit.paint = Color(0, 0, 0)
	for k: int in 26:                                                # 链子：一环横一环竖
		var y: float = 0.335 + k * 0.034
		var w: Vector3 = Vector3(0.009, 0, 0) if k % 2 == 0 else Vector3(0, 0, 0.009)
		var d: Vector3 = Vector3(0, 0, 0.0022) if k % 2 == 0 else Vector3(0.0022, 0, 0)
		for side: float in [-1.0, 1.0]:
			var p: Vector3 = Vector3(0, y, 0) + w * side
			for f: float in [-1.0, 1.0]:
				kit.quad(p - w * 0.3 + d * f, p + w * 0.3 + d * f, p + w * 0.3 + d * f + Vector3(0, 0.032, 0), p - w * 0.3 + d * f + Vector3(0, 0.032, 0), d * f * 400.0, d * f * 400.0, d * f * 400.0, d * f * 400.0)
			kit.quad(p + w * 0.3 * side - d, p + w * 0.3 * side + d, p + w * 0.3 * side + d + Vector3(0, 0.032, 0), p + w * 0.3 * side - d + Vector3(0, 0.032, 0), w * side * 100.0, w * side * 100.0, w * side * 100.0, w * side * 100.0)
	return kit


const CUE_LEN: float = 1.47
const CUE_TIP: float = 0.0063
const CUE_BUTT: float = 0.0147


static func cue_r(s: float) -> float:
	return CUE_TIP if s < 0.25 else lerpf(CUE_TIP, CUE_BUTT, pow((s - 0.25) / (CUE_LEN - 0.25), 0.9))


## 球杆：杆头在原点，杆身朝 +z
static func cue() -> ArrayMesh:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.0006, 0.0034), Vector2(0.0028, CUE_TIP)]
	for s: float in [0.009, 0.032, 0.25, 0.5, 0.76, 0.772, 1.0, 1.25, 1.452, 1.466]:
		rings.append(Vector2(s, cue_r(s)))
	rings.append(Vector2(CUE_LEN, 0.008))
	rings.append(Vector2(CUE_LEN, 0.0))
	const SIDES: int = 14
	for ring: Vector2 in rings:
		for i: int in SIDES + 1:
			var a: float = TAU * i / SIDES
			var d: Vector3 = Vector3(cos(a), sin(a), 0.0)
			var n: Vector3 = d
			if ring.x < 0.0025:
				n = (d * ring.y * 150.0 + Vector3(0, 0, -1)).normalized()
			elif ring.x > CUE_LEN - 0.001:
				n = Vector3(0, 0, 1)
			st.set_normal(n)
			st.set_uv(Vector2(float(i) / SIDES, ring.x))
			st.add_vertex(d * ring.y + Vector3(0, 0, ring.x))
	for k: int in rings.size() - 1:
		for i: int in SIDES:
			var a: int = k * (SIDES + 1) + i
			var b: int = a + SIDES + 1
			for v: int in [a, a + 1, b, a + 1, b + 1, b]:
				st.add_index(v)
	return st.commit()


static func ball() -> ArrayMesh:
	var s: SphereMesh = SphereMesh.new()
	s.radius = Spec.R
	s.height = Spec.R * 2.0
	s.radial_segments = 32
	s.rings = 15
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s.get_mesh_arrays())
	return m


static func _off(p: Vector2, hx: float, hz: float, r: float) -> float:
	var d: Vector2 = Vector2(absf(p.x) - hx + r, absf(p.y) - hz + r)
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0) - r
