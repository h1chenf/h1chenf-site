extends Node
## 台球自检（不开窗口）：godot --headless --path game res://billiards/test/test.tscn
## 每条打印 [台球]，全过退出码 0。后面跟名字就只测那几样，可以分几份同时跑：
##   … res://billiards/test/test.tscn -- 对数,手法
## 有这几样：对数、手法、袋口、开球、规则、桌边

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const Match: GDScript = preload("res://billiards/rules/match.gd")
const Stroke: GDScript = preload("res://billiards/play/stroke.gd")
const Guide: GDScript = preload("res://billiards/play/guide.gd")
const Model: GDScript = preload("res://billiards/look/table_model.gd")

const R: float = Spec.R

var _n: int = 0
var _fails: Array[String] = []


func _ready() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[台球] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _run() -> void:
	var only: PackedStringArray = PackedStringArray()
	for a: String in OS.get_cmdline_user_args():
		if not a.begins_with("-"):
			only = a.split(",")
	var all: Dictionary = {"对数": _answers, "手法": _strokes, "袋口": _pockets, "开球": _breaks, "规则": _rules, "桌边": _table_side}
	for name: String in all:
		if only.is_empty() or only.has(name):
			var t: int = Time.get_ticks_msec()
			var f: Callable = all[name]
			await f.call()
			print("[台球] —— ", name, " 用了 ", (Time.get_ticks_msec() - t) / 1000.0, " 秒")
	if _fails.is_empty():
		print("[台球] 全过，", _n, " 条")
	else:
		print("[台球] ", _fails.size(), " 条没过：")
		for f: String in _fails:
			print("        ", f)
	get_tree().quit(0 if _fails.is_empty() else 1)


# ───────────── 和 pooltool 对数 ─────────────

func _answers() -> void:
	var file: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://billiards/test/answers.json"))
	var table: Dictionary = file.table
	_check(_same_set(table.rails, Spec.rails(), true) and _same_set(table.jaws, Spec.jaws(), false) and _same_set(table.holes, Spec.holes(), false), "球桌 18 条边、12 个袋角、6 个袋口和 pooltool 的位置一样")
	for model: int in 2:
		var key: String = ["mathavan", "stronge"][model]
		var shots: Array = file.shots
		var same: int = 0
		var worst: float = 0.0
		var far: Array[String] = []
		var gaps: PackedFloat64Array = PackedFloat64Array()
		for k: int in shots.size():
			var q: Dictionary = shots[k]
			var want: Dictionary = q[key]
			var s: RefCounted = Solver.new()
			s.par = Spec.BOOK.duplicate()                  # 标准答案是照原数算的
			s.par.rail_model = model
			s.set_balls(_places(q.balls))
			var c: Array = q.shot
			s.strike(0, c[0], deg_to_rad(c[1]), c[2], c[3], deg_to_rad(c[4]))
			s.run()
			var seq: String = _seq(s)
			var gap: float = 0.0
			for i: int in s.n:
				var e: Variant = want.end[i]
				if (e == null) != (s.state[i] == Solver.DOWN):
					gap = INF
				elif e != null:
					gap = maxf(gap, sqrt(pow(s.x[i] - float(e[0]), 2) + pow(s.y[i] - float(e[1]), 2)))
			if seq == want.seq:
				same += 1
			if seq != want.seq or gap > 0.01:
				far.append("第 %d 杆 差 %.1f 毫米\n      要 %s\n      得 %s" % [k, gap * 1000.0, want.seq, seq])
			gaps.append(gap)
			worst = maxf(worst, gap)
		gaps.sort()
		_check(far.is_empty(), "%s：%d 杆里 %d 杆碰撞先后完全一样，停下的位置一般差 %.3f 毫米，最多差 %.2f 毫米" % [key, shots.size(), same, gaps[gaps.size() / 2] * 1000.0, worst * 1000.0])
		for f: String in far.slice(0, 12):
			print("    ", f)


func _places(balls: Array) -> Array:
	var out: Array = []
	for b: Array in balls:
		out.append(PackedFloat64Array([b[0], b[1]]))
	return out


func _seq(s: RefCounted) -> String:
	var out: PackedStringArray = PackedStringArray()
	for e: Dictionary in s.events:
		match int(e.kind):
			Solver.E_BALL: out.append("b%d%d" % [e.a, e.b])
			Solver.E_RAIL: out.append("r%d" % e.a)
			Solver.E_JAW: out.append("j%d" % e.a)
			Solver.E_POCKET: out.append("p%d" % e.a)
	return " ".join(out)


func _same_set(want: Array, got: Array, segment: bool) -> bool:
	if want.size() != got.size():
		return false
	for w: Array in want:
		var hit: bool = false
		for g: PackedFloat64Array in got:
			if segment:
				hit = hit or _near(w, [g[0], g[1], g[2], g[3]]) or _near(w, [g[2], g[3], g[0], g[1]])
			else:
				hit = hit or _near(w, [g[0], g[1], g[2]])
		if not hit:
			print("    对不上：", w)
			return false
	return true


func _near(a: Array, b: Array) -> bool:
	for k: int in b.size():
		if absf(float(a[k]) - float(b[k])) > 1e-9:
			return false
	return true


# ───────────── 高低杆、加塞、带偏、弧线 ─────────────

## 摆几颗球打一杆，算到停
func _shot(balls: Array, speed: float, aim_deg: float, side: float = 0.0, up: float = 0.0, tilt_deg: float = 0.0, par: Dictionary = {}) -> RefCounted:
	var s: RefCounted = Solver.new()
	s.par.merge(par, true)
	s.set_balls(_places(balls))
	s.strike(0, speed, deg_to_rad(aim_deg), side, up, deg_to_rad(tilt_deg))
	s.run()
	return s


func _first(s: RefCounted, kind: int, ball: int = -1) -> Dictionary:
	for e: Dictionary in s.events:
		if int(e.kind) == kind and (ball < 0 or int(e.a) == ball or (kind == Solver.E_BALL and int(e.b) == ball)):
			return e
	return {}


## 第 i 颗球在 t 之后刚走出去的方向（度）
func _heading(s: RefCounted, i: int, t: float) -> float:
	var p: PackedFloat64Array = s.pose_at(i, t + 1e-9)
	return rad_to_deg(atan2(p[3], p[2]))


func _strokes() -> void:
	var line: Array = [[0.635, 0.6], [0.635, 1.1]]
	for model: int in 2:
		var name: String = ["Mathavan", "Stronge"][model]
		var by: Dictionary = {"rail_model": model}
		var run: Dictionary = {}
		for up: float in [0.4, 0.0, -0.4]:
			var s: RefCounted = _shot(line, 2.0, 90.0, 0.0, up, 0.0, by)
			var hit: Dictionary = _first(s, Solver.E_BALL)
			# 目标球吃底库弹回来可能再碰一次母球，只看两球碰完、母球自己走的那一段
			var t: float = hit.t
			var end: float = s.end_time
			for e: Dictionary in s.events:
				if float(e.t) > t and int(e.kind) != Solver.E_STATE and (int(e.a) == 0 or (int(e.kind) == Solver.E_BALL and int(e.b) == 0)):
					end = minf(end, e.t)
			run[up] = s.pose_at(0, end)[1] - s.pose_at(0, t)[1]
		if model == 0:
			_check(run[0.4] > 0.25, "高杆：碰完球母球接着往前跟 %.0f 厘米" % (run[0.4] * 100.0))
			_check(run[-0.4] < -0.25, "低杆：碰完球母球往回缩 %.0f 厘米" % (-run[-0.4] * 100.0))
		var out: Dictionary = {}
		var square: Dictionary = {}
		for side: float in [-0.4, 0.0, 0.4]:
			var s: RefCounted = _shot([[0.4, 0.7]], 2.5, 45.0, side, 0.0, 0.0, by)
			var e: Dictionary = _first(s, Solver.E_RAIL)
			out[side] = _heading(s, 0, e.t) - 90.0       # 出库时离库边的垂线多远
			# 再照着库边垂直打一杆：不加塞原路回来，加塞往两边开
			s = _shot([[0.6, 1.0]], 1.5, 0.0, side, 0.0, 0.0, by)
			e = _first(s, Solver.E_RAIL)
			square[side] = _heading(s, 0, e.t)
		var lines: Array[float] = [out[-0.4], out[0.0], out[0.4]]
		_check(absf(lines[0] - lines[2]) > 8.0, "%s：45 度吃库，顺塞贴着库跑、反塞收回来：出库和库边的夹角 %.0f、%.0f 度，不加塞 %.0f 度" % [name, lines[2], lines[0], lines[1]])
		var wide: float = absf(180.0 - absf(square[0.4]))
		_check(wide > 12.0 and absf(180.0 - absf(square[0.0])) < 1e-6 and absf(square[0.4] + square[-0.4]) < 1e-6, "%s：垂直打库，不加塞原路回来，左塞右塞各往两边偏 %.0f 度" % [name, wide])
	var stop: RefCounted = _shot([[0.635, 1.0], [0.635, 1.15]], 2.0, 90.0)
	var hit: Dictionary = _first(stop, Solver.E_BALL)
	var stay: float = stop.pose_at(0, float(hit.t) + 0.6)[1] - stop.pose_at(0, hit.t)[1]
	_check(absf(stay) < 0.06, "定杆：近台中杆，碰完球母球原地停住（只挪了 %.1f 厘米）" % (stay * 100.0))
	var far_draw: RefCounted = _shot([[0.635, 0.3], [0.635, 1.9]], 1.1, 90.0, 0.0, -0.4)
	hit = _first(far_draw, Solver.E_BALL)
	var back: float = far_draw.pose_at(0, float(hit.t) + 0.5)[1] - far_draw.pose_at(0, hit.t)[1]
	_check(back > 0.0, "拖杆：远台轻打低杆，转在路上被台呢磨没了，碰完还是往前（%.0f 厘米）" % (back * 100.0))
	# 打点给多少转：高低杆照真实的量（follow），左右塞照 english 放大
	var tip: RefCounted = Solver.new()
	tip.set_balls(_places([[0.635, 0.3]]))
	tip.strike(0, 1.0, PI / 2.0, 0.0, -0.5)
	var low: float = tip.wx[0] * R / tip.vy[0]
	tip.strike(0, 1.0, PI / 2.0, 0.5, 0.0)
	var twirl: float = absf(tip.wz[0]) * R / tip.vy[0]
	_check(absf(low - 1.25 * float(Spec.DEFAULT.follow)) < 1e-9 and absf(twirl - 1.25 * float(Spec.DEFAULT.english)) < 1e-9, "打点拨到最低（半个球半径）：回旋是球速的 %.2f 倍，滑完还剩 %.0f%% 的速度；左右塞拨到头是 %.2f 倍" % [low, (5.0 - 2.0 * low) / 7.0 * 100.0, twirl])
	var gentle: RefCounted = _shot([[0.635, 0.3]], 0.55, 90.0, 0.0, -0.5)
	var crawl: float = gentle.y[0] - 0.3
	_check(crawl > 0.35 and crawl < 0.6, "小力低杆：轻推、打点最低，转磨没了白球还接着往前滚，一共走 %.0f 厘米" % (crawl * 100.0))

	# 带偏：切球时目标球不完全沿两球连线走，被母球“蹭”着往母球那边偏一点
	var cut: float = 90.0 + rad_to_deg(asin(sin(deg_to_rad(30.0)) * 2.0 * R / 0.5))
	var pair: Array = [[0.635, 0.8], [0.635, 1.3]]
	var bend: Dictionary = {}
	for much: float in [0.0, 0.6, 1.0]:
		for speed: float in [0.6, 2.0, 4.5]:
			var s: RefCounted = _shot(pair, speed, cut, 0.0, 0.0, 0.0, {"throw": much})
			var e: Dictionary = _first(s, Solver.E_BALL)
			var a: PackedFloat64Array = s.pose_at(0, e.t)
			var b: PackedFloat64Array = s.pose_at(1, e.t)
			var along: float = rad_to_deg(atan2(b[1] - a[1], b[0] - a[0]))
			bend["%s %s" % [much, speed]] = _heading(s, 1, e.t) - along
	_check(absf(bend["0.0 2.0"]) < 1e-6, "带偏调到 0：目标球正好沿两球连线走")
	var soft: float = bend["0.6 0.6"]
	var mid: float = bend["0.6 2.0"]
	var hard: float = bend["0.6 4.5"]
	_check(soft > mid and mid > hard and hard > 0.0 and soft < 4.0, "带偏方向对、不刁难：切 30 度，轻、中、重打偏 %.1f、%.1f、%.1f 度" % [soft, mid, hard])
	_check(absf(bend["1.0 2.0"]) > absf(mid), "带偏调回真实值会更明显（中等力度 %.1f 度）" % bend["1.0 2.0"])
	var twist: Array[float] = []
	for side: float in [-0.4, 0.4]:
		var s: RefCounted = _shot([[0.635, 0.8], [0.635, 1.3]], 1.5, 90.0, side)
		var e: Dictionary = _first(s, Solver.E_BALL)
		twist.append(_heading(s, 1, e.t) - 90.0)
	_check(twist[0] > 0.3 and twist[1] < -0.3, "正撞加塞也会带偏：打右边目标球往左 %.1f 度，打左边往右 %.1f 度" % [twist[0], -twist[1]])

	# 弧线：抬了杆尾又加塞，母球先被打偏一点再弯回来；不抬就是直的
	var curve: Dictionary = {}
	for side: float in [-0.4, 0.4]:
		for tilt: float in [0.0, 15.0]:
			var s: RefCounted = _shot([[0.635, 0.3]], 2.0, 90.0, side, 0.0, tilt)
			curve["%s %s" % [side, tilt]] = s.pose_at(0, 0.9)[0] - 0.635
	var right: float = curve["-0.4 15.0"]
	var left: float = curve["0.4 15.0"]
	_check(absf(curve["-0.4 0.0"]) < 1e-9 and absf(curve["0.4 0.0"]) < 1e-9, "杆放平加塞：母球走直线（没做让点偏移）")
	_check(right > 0.01 and left < -0.01 and absf(right + left) < 1e-9, "抬尾 15 度加塞：打右边往右弯 %.0f 毫米，打左边往左弯 %.0f 毫米" % [right * 1000.0, -left * 1000.0])


# ───────────── 袋口 ─────────────

func _pockets() -> void:
	var holes: Array = Spec.holes()
	var into: int = 0
	var tried: int = 0
	for k: int in holes.size():
		var h: PackedFloat64Array = holes[k]
		var from: Vector2 = Vector2(Spec.W * 0.5, Spec.L * 0.5 + (0.0 if k > 3 else 0.3 * signf(h[1] - Spec.L * 0.5)))
		var aim: float = rad_to_deg(atan2(h[1] - from.y, h[0] - from.x))
		if k < 4:                                      # 底袋从 45 度的斜线上来
			from = Vector2(Spec.W * 0.5, h[1] + signf(Spec.L * 0.5 - h[1]) * absf(Spec.W * 0.5 - h[0]))
			aim = rad_to_deg(atan2(h[1] - from.y, h[0] - from.x))
		for speed: float in [0.5, 1.5, 3.0, 5.0]:
			tried += 1
			var s: RefCounted = _shot([[from.x, from.y]], speed, aim)
			if s.state[0] == Solver.DOWN and _first(s, Solver.E_JAW).is_empty() and _first(s, Solver.E_RAIL).is_empty():
				into += 1
	_check(into == tried, "正对袋口打：六个袋、轻重四档，%d 杆都直接进" % tried)

	# 往袋口旁边一点点挪着打，量这个袋有多宽、挪出去以后是不是真的磕在袋角上弹出来
	for k: int in [0, 4]:
		var h: PackedFloat64Array = holes[k]
		var name: String = "底袋" if k == 0 else "中袋"
		var dir: Vector2 = Vector2(-1, -1).normalized() if k == 0 else Vector2(-1, 0)
		var across: Vector2 = Vector2(-dir.y, dir.x)
		var clean: float = 0.0
		var edge: float = 0.0
		var popped: int = 0
		var magnet: int = 0
		for step: int in 90:
			var off: float = step * 0.001
			var from: Vector2 = Vector2(h[0], h[1]) - dir * 0.75 + across * off
			var s: RefCounted = _shot([[from.x, from.y]], 2.0, rad_to_deg(dir.angle()))
			var bump: bool = not _first(s, Solver.E_JAW).is_empty() or not _first(s, Solver.E_RAIL).is_empty()
			var pot: Dictionary = _first(s, Solver.E_POCKET)
			if not pot.is_empty() and int(pot.b) == k and float(pot.t) < 1.2:
				if not bump:
					clean = off
				edge = off
				var x: float = pot.x
				var y: float = pot.y
				var near: bool = false
				for q: PackedFloat64Array in holes:
					near = near or absf(Vector2(x - q[0], y - q[1]).length() - q[2]) < 1e-6
				if not near:
					magnet += 1
			elif bump:
				popped += 1
		_check(clean > 0.012 and clean < 0.05, "%s：偏 %.0f 毫米以内直接进，再偏就先磕袋角，磕着还能进的最多偏到 %.0f 毫米" % [name, clean * 1000.0, edge * 1000.0])
		_check(popped > 15 and magnet == 0, "%s：打偏了会磕在袋角上弹出来（90 杆里 %d 杆），没有一颗是球心还没过袋口就被吸进去的" % [name, popped])
	# 停在袋口边上：球心没过袋口圆就是没进
	var h0: PackedFloat64Array = holes[0]
	var lip: float = (h0[2] + 0.002) / sqrt(2.0)
	var s: RefCounted = _shot([[0.9, 1.2], [h0[0] + lip, h0[1] + lip]], 0.6, 20.0)
	_check(s.state[1] == Solver.STILL, "停在袋口边上、球心还差 2 毫米的球，不会自己掉进去")
	s = Solver.new()
	s.set_balls(_places([[Spec.W * 0.5, 0.9], [h0[0] + lip, h0[1] + lip]]))
	s.push(1, -0.05, -0.05)
	s.run()
	_check(s.state[1] == Solver.DOWN, "轻轻一碰它就掉进去了")


# ───────────── 满力开球 ─────────────

const BREAKS: int = 1000
var _bad: Array[Dictionary] = []


func _breaks() -> void:
	_huddles()
	Spec.rails()                                       # 表先建好，几个线程只读
	for model: int in 2:
		_bad = []
		_bad.resize(BREAKS)
		var id: int = WorkerThreadPool.add_group_task(_one_break.bind(model), BREAKS)
		WorkerThreadPool.wait_for_group_task_completion(id)
		var sum: Dictionary = {"through": 0, "overlap": 0, "moving": 0, "gave_up": 0, "hotter": 0, "potted": 0, "scratch": 0, "dry": 0}
		var longest: float = 0.0
		var most: int = 0
		var ms: PackedFloat64Array = PackedFloat64Array()
		for q: Dictionary in _bad:
			for key: String in sum:
				sum[key] += int(q[key])
			longest = maxf(longest, q.time)
			most = maxi(most, q.events)
			ms.append(q.ms)
		ms.sort()
		var name: String = ["Mathavan", "Stronge"][model]
		_check(sum.through == 0 and sum.overlap == 0, "%s：%d 次随机满力开球，穿出库边 %d 次，球压着球 %d 次" % [name, BREAKS, sum.through, sum.overlap])
		_check(sum.moving == 0 and sum.gave_up == 0 and longest < 40.0, "%s：每次都干净停稳，最久 %.1f 秒，最多 %d 件事" % [name, longest, most])
		_check(sum.hotter == 0, "%s：碰来碰去没有凭空多出劲儿来" % name)
		_check(sum.potted > BREAKS / 5, "%s：平均每次开球进 %.2f 颗，母球进袋 %.0f%%，一颗没进 %.0f%%" % [name, float(sum.potted) / BREAKS, 100.0 * sum.scratch / BREAKS, 100.0 * sum.dry / BREAKS])
		print("    算一次开球 中间值 %.1f 毫秒，最慢 %.1f 毫秒（几个线程一起跑，比单独跑慢）" % [ms[BREAKS / 2], ms[BREAKS - 1]])


## 贴在一起的一堆球同时相碰（solver.gd 的 _hit_huddle）：先拿算得出答案的摆法对数，再看摆紧的球堆炸不炸得散
func _huddles() -> void:
	var two: RefCounted = Solver.new()
	two.set_balls(_places([[0.5, 0.5], [0.5, 0.5 + 2.0 * R]]))
	two.push(0, 0.0, 3.0)
	two._hit_huddle(PackedInt32Array([0, 1]), 0.0)
	var bounce: float = (two.vy[1] - two.vy[0]) / 3.0
	_check(absf(bounce - float(two.par.ball_bounce)) < 0.002 and absf(two.vy[0] + two.vy[1] - 3.0) < 1e-9, "一堆球同时相碰的算法拿两颗球试：弹性 %.4f，和 ball_bounce 一样，劲儿一点没多没少" % bounce)
	# 一颗正撞并排贴着的两颗：照两颗两颗先后碰，会一颗快一颗慢；同时受力才是一左一右一样快，母球往回弹
	var three: RefCounted = _shot([[0.635, 0.6], [0.635 - R - 5e-6, 1.2], [0.635 + R + 5e-6, 1.2]], 2.0, 90.0)
	var hit: Dictionary = _first(three, Solver.E_BALL)
	var v0: float = three.pose_at(0, float(hit.t) - 1e-6)[3]
	var c: PackedFloat64Array = three.pose_at(0, float(hit.t) + 1e-6)
	var l: PackedFloat64Array = three.pose_at(1, float(hit.t) + 1e-6)
	var r: PackedFloat64Array = three.pose_at(2, float(hit.t) + 1e-6)
	var even: float = absf(Vector2(l[2], l[3]).length() - Vector2(r[2], r[3]).length()) / v0
	_check(even < 0.01 and absf(l[2] + r[2]) / v0 < 0.01 and c[3] / v0 < -0.1 and c[3] / v0 > -0.25, "一颗正撞并排贴着的两颗：两颗一左一右各 %.2f 倍速度飞出去（差 %.4f），母球往回弹 %.2f 倍" % [Vector2(l[2], l[3]).length() / v0, even, -c[3] / v0])
	# 摆紧的九球，正面满力开球
	const RACKS: int = 20
	var still: int = 0
	var back: int = 0
	for k: int in RACKS:
		var m: RefCounted = Match.new()
		m.rng.seed = 700 + k
		m.new_rack(2)
		m.place(Spec.W * 0.5, Spec.L * 0.25 - 0.02)
		var was: Array = m.at.duplicate(true)
		var s: RefCounted = m.shoot(7.0, PI / 2.0, 0.0, 0.0, 0.0)
		hit = _first(s, Solver.E_BALL)
		if s.pose_at(1, float(hit.t) + 1e-4)[3] < -0.5:
			back += 1
		for i: int in range(1, s.n):
			if s.state[i] != Solver.DOWN and Vector2(s.x[i] - was[i][0], s.y[i] - was[i][1]).length() < 0.05:
				still += 1
	_check(still <= RACKS / 4 and back == RACKS, "摆紧的九球正面满力开球 %d 局：一共只有 %d 颗球几乎没动，1 号每局都被球堆弹回来" % [RACKS, still])
	# 从边上开球，1 号稍微打薄一点：1 号被挤向对面中袋
	var side: int = 0
	for k: int in RACKS:
		var m: RefCounted = Match.new()
		m.rng.seed = 800 + k
		m.new_rack(2)
		m.place(0.10, Spec.L * 0.25 - 0.02)
		var to: Vector2 = Vector2(m.at[1][0] - m.at[0][0], m.at[1][1] - m.at[0][1])
		var s: RefCounted = m.shoot(7.0, to.angle() + atan2(0.3 * R, to.length()), 0.0, 0.0, 0.0)
		for e: Dictionary in s.events:
			if int(e.kind) == Solver.E_POCKET and int(e.a) == 1 and int(e.b) == 5:
				side += 1
	_check(side >= RACKS / 2, "九球从左边贴库开球、1 号打薄三成半径：%d 局里 1 号进对面中袋 %d 局" % [RACKS, side])


func _one_break(k: int, model: int) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9000 + k
	var m: RefCounted = Match.new()
	m.rng.seed = k
	m.par.rail_model = model
	m.new_rack(2)
	m.place(rng.randf_range(0.2, Spec.W - 0.2), rng.randf_range(0.2, Spec.L * 0.25))
	var cue: PackedFloat64Array = m.at[0]
	var one: PackedFloat64Array = m.at[1]
	var aim: float = atan2(one[1] - cue[1], one[0] - cue[0]) + rng.randf_range(-0.012, 0.012)
	var t: int = Time.get_ticks_usec()
	var s: RefCounted = m.shoot(rng.randf_range(6.0, 9.0), aim, rng.randf_range(-0.2, 0.2), rng.randf_range(-0.3, 0.3), rng.randf_range(0.0, 0.1))
	var q: Dictionary = {"ms": (Time.get_ticks_usec() - t) / 1000.0, "through": 0, "overlap": 0, "moving": 0, "gave_up": int(s.gave_up), "hotter": 0, "potted": 0, "scratch": 0, "dry": 0, "time": s.end_time, "events": s.events.size()}
	for i: int in s.n:
		if s.state[i] == Solver.DOWN:
			if i == 0:
				q.scratch = 1
			else:
				q.potted += 1
			continue
		if s.state[i] != Solver.STILL or s.vx[i] != 0.0 or s.vy[i] != 0.0 or s.wz[i] != 0.0:
			q.moving = 1
		for j: int in range(i + 1, s.n):
			if s.state[j] != Solver.DOWN and Vector2(s.x[i] - s.x[j], s.y[i] - s.y[j]).length() < 2.0 * R - 1e-6:
				q.overlap = 1
	q.dry = int(q.potted == 0)
	# 走过的每一段，起点和中间都不许在库边外头（袋口里头除外）
	for i: int in s.n:
		var tr: PackedFloat64Array = s.track[i]
		var w: float = 0.0
		for a: int in range(0, tr.size(), Solver.STRIDE):
			if _outside(tr[a + 2], tr[a + 3]):
				q.through = 1
			var end: float = tr[a + Solver.STRIDE] if a + Solver.STRIDE < tr.size() else tr[a]
			var mid: PackedFloat64Array = Solver.pose_in(tr, a, 0.5 * (tr[a] + end))
			if _outside(mid[0], mid[1]):
				q.through = 1
	# 十次里挑一次细查：每件事发生的时候，所有球两两不相压，总劲儿只减不增
	if k % 10 == 0:
		var had: float = INF
		var step: int = 0
		for e: Dictionary in s.events:
			step += 1
			if step % 3 != 0:
				continue
			var et: float = e.t
			var sum: float = 0.0
			var pose: Array = []
			for i: int in s.n:
				var p: PackedFloat64Array = s.pose_at(i, et)
				pose.append(p)
				if int(p[7]) != Solver.DOWN:
					sum += p[2] * p[2] + p[3] * p[3] + 0.4 * R * R * (p[4] * p[4] + p[5] * p[5] + p[6] * p[6])
			for i: int in s.n:
				for j: int in range(i + 1, s.n):
					if int(pose[i][7]) != Solver.DOWN and int(pose[j][7]) != Solver.DOWN and pow(pose[i][0] - pose[j][0], 2) + pow(pose[i][1] - pose[j][1], 2) < pow(2.0 * R - 1e-6, 2):
						q.overlap = 1
			if sum > had * (1.0 + 1e-9):
				q.hotter = 1
			had = sum
	_bad[k] = q


## 球心越过了库边、又不在袋口里
func _outside(x: float, y: float) -> bool:
	var edge: float = 0.0284
	var side: bool = x < edge or x > Spec.W - edge
	var end: bool = y < edge or y > Spec.L - edge
	if not side and not end:
		return false
	var dx: float = minf(x, Spec.W - x)
	var dy: float = minf(y, Spec.L - y)
	if dx < 0.09 and dy < 0.09:                        # 底袋口
		return dx + dy < -0.12
	if side and absf(y - Spec.L * 0.5) < Spec.SIDE_MOUTH * 0.5 + 0.004:
		return dx < -0.075
	return true


# ───────────── 九球规则 ─────────────

## 摆一个残局：只放写了的球。返回 [这一局, 判罚]
func _play(put: Dictionary, speed: float, aim_deg: float, players: int = 2, up: float = 0.0, opening: bool = false, fouls: Array = [0, 0]) -> Array:
	var m: RefCounted = Match.new()
	m.new_rack(players)
	for i: int in m.at.size():
		m.at[i] = PackedFloat64Array(put[i]) if put.has(i) else PackedFloat64Array()
	m.in_hand = ""
	m.game.opening = opening
	m.game.fouls = fouls.duplicate()
	var s: RefCounted = m.shoot(speed, deg_to_rad(aim_deg), 0.0, up, 0.0)
	var r: Dictionary = m.settle(s)
	return [m, r]


func _rules() -> void:
	var m: RefCounted = Match.new()
	m.rng.seed = 5
	m.new_rack(2)
	var spot: Vector2 = Spec.foot_spot()
	var tight: bool = true
	for i: int in range(1, 10):
		tight = tight and m.can_put(i, m.at[i][0], m.at[i][1])
	_check(tight and absf(m.at[1][0] - spot.x) < 0.001 and absf(m.at[1][1] - spot.y) < 0.001 and absf(m.at[9][0] - spot.x) < 0.001 and absf(m.at[9][1] - spot.y - 2.0 * sqrt(3.0) * R) < 0.001, "摆球：菱形，1 号压着置球点，9 号在正中，互相不压")
	_check(m.legal() == PackedInt32Array([1]) and m.in_hand == "kitchen", "开局：先碰 1 号，母球放开球线后面")
	_check(not m.can_place(0.6, Spec.L * 0.25 + 0.01) and m.can_place(0.6, Spec.L * 0.25 - 0.01), "开球时母球过了开球线放不下")
	_check(not m.can_place(0.01, 0.3), "母球不能放到库边上")

	var q: Array = _play({0: [0.635, 0.6], 1: [0.3, 1.9], 5: [0.635, 1.4]}, 1.5, 90.0)
	_check(q[1].foul == "先碰了 5 号，该先碰 1 号" and q[0].in_hand == "any" and q[0].game.turn == 1, "先碰错球：犯规，换人，母球随便放")
	m = q[0]
	var five: PackedFloat64Array = m.at[5]
	_check(not m.can_place(five[0] + 0.05, five[1]) and m.can_place(0.635, 1.27), "自由球：压着别的球放不下，空地方（开球线外面也行）放得下")
	m.place(0.635, 1.27)
	_check(m.in_hand == "" and m.at[0].size() == 2, "放下以后就能打")

	q = _play({0: [0.635, 0.6], 1: [0.3, 1.9]}, 0.4, 90.0)
	_check(q[1].foul == "没碰到球", "一颗没碰着：犯规")
	q = _play({0: [0.635, 1.2], 1: [0.635, 1.27]}, 0.25, 90.0)
	_check(q[1].foul == "碰球以后没有球吃库", "碰了球但没有球吃库：犯规")
	q = _play({0: [0.635, 1.2], 1: [0.1, 2.4]}, 1.0, rad_to_deg(atan2(0.0, -1.0)) - 0.0)
	_check(q[1].foul == "母球进袋" and q[0].in_hand == "any", "母球进了中袋：犯规")

	# 1 号送进底袋
	var corner: Array = [0.2, Spec.L - 0.2]
	q = _play({0: [0.45, Spec.L - 0.45], 1: corner, 9: [1.0, 0.8]}, 1.2, 135.0, 2, -0.2)
	_check(q[1].foul == "" and q[1].potted == [1] and q[1].again and q[0].game.turn == 0 and q[0].legal() == PackedInt32Array([9]), "合法进球：接着打，下一颗该碰 9 号")
	q = _play({0: [0.45, 1.0], 1: [0.45, 1.6], 9: [1.0, 0.8]}, 1.5, 90.0)
	_check(q[1].foul == "" and not q[1].again and q[0].game.turn == 1 and q[0].in_hand == "", "合法没进：换人，母球留在原地")
	# 1 号撞 9 号，9 号进底袋
	q = _play({0: [0.6, Spec.L - 0.6], 1: [0.35, Spec.L - 0.35], 9: corner}, 2.0, 135.0, 2, -0.2)
	_check(q[1].potted.has(9) and q[0].game.winner == 0, "先碰 1 号，借 1 号把 9 号打进：直接赢")
	q = _play({0: [0.45, Spec.L - 0.45], 1: [1.0, 0.6], 9: corner}, 1.2, 135.0, 2, -0.2)
	_check(q[1].foul != "" and q[0].game.winner == -1 and q[0].at[9].size() == 2 and absf(q[0].at[9][1] - spot.y) < 0.001, "先碰 9 号还打进了：犯规，9 号放回置球点，不算赢")
	q = _play({0: [0.45, Spec.L - 0.45], 1: [1.0, 0.6], 4: [spot.x, spot.y], 9: corner}, 1.2, 135.0, 2, -0.2)
	var nine: PackedFloat64Array = q[0].at[9]
	_check(q[0].at[4].size() == 2 and nine.size() == 2 and nine[1] > spot.y and nine[1] < spot.y + 2.0 * R + 0.002, "置球点被占着：9 号紧挨着放在它后面")

	m = Match.new()
	m.rng.seed = 3
	m.new_rack(2)
	m.place(0.635, 0.5)
	var weak: Dictionary = m.settle(m.shoot(0.8, PI / 2.0, 0.0, 0.0, 0.0))
	_check(String(weak.foul).begins_with("开球不够力"), "开球太轻，没进球也没有 4 颗吃库：犯规（%s）" % weak.foul)
	m.new_rack(2)
	m.place(0.5, 0.5)
	var full: Dictionary = m.settle(m.shoot(7.0, atan2(m.at[1][1] - 0.5, m.at[1][0] - 0.5), 0.0, 0.1, 0.0))
	_check(not String(full.foul).begins_with("开球不够力"), "满力开球不会判成不够力")

	q = _play({0: [0.635, 0.6], 1: [0.3, 1.9], 5: [0.635, 1.4]}, 1.5, 90.0, 2, 0.0, false, [2, 0])
	_check(q[0].game.winner == -1 and q[0].game.fouls[0] == 3, "连着三次犯规默认不判输，只记着")
	q = _play({0: [0.635, 0.6], 1: [0.3, 1.9], 5: [0.635, 1.4]}, 1.5, 90.0, 1)
	_check(q[1].foul != "" and q[0].in_hand == "" and q[0].game.turn == 0, "自己练：碰错了只提醒一句，不罚")
	m = q[0]
	_check(m.undo() and absf(m.at[0][1] - 0.6) < 1e-12 and m.at[5][1] == 1.4, "自己练：能退回上一杆")
	# 一局打到底：自动照着袋口打，看流程会不会卡住
	var games: int = 0
	var shots: int = 0
	for g: int in 6:
		m = Match.new()
		m.rng.seed = 100 + g
		m.new_rack(2)
		var k: int = 0
		while int(m.game.winner) < 0 and k < 400:
			k += 1
			if m.in_hand != "":
				_put_down(m)
			var low: int = m.legal()[0]
			var a: Array = _easy_aim(m, low, k == 1)
			m.settle(m.shoot(a[1], a[0], 0.0, 0.0, 0.0))
		shots += k
		games += int(int(m.game.winner) >= 0)
	_check(games == 6, "让程序自己打 6 局，每局都打出了输赢，没有卡住（一共 %d 杆）" % shots)


func _put_down(m: RefCounted) -> void:
	for k: int in 400:
		var y: float = m.rng.randf_range(0.1, Spec.L * (0.25 if m.in_hand == "kitchen" else 0.95))
		if m.place(m.rng.randf_range(0.1, Spec.W - 0.1), y):
			return


## 找切角最小的袋瞄过去；开球就照着 1 号满力打
func _easy_aim(m: RefCounted, low: int, opening: bool) -> Array:
	var c: PackedFloat64Array = m.at[0]
	var o: PackedFloat64Array = m.at[low]
	var straight: float = atan2(o[1] - c[1], o[0] - c[0])
	if opening:
		return [straight, 7.0]
	var best: float = 0.35
	var aim: float = straight + m.rng.randf_range(-0.01, 0.01)
	for h: PackedFloat64Array in Spec.holes():
		var to: Vector2 = Vector2(h[0] - o[0], h[1] - o[1]).normalized()
		var ghost: Vector2 = Vector2(o[0], o[1]) - to * 2.0 * R
		var dir: Vector2 = (ghost - Vector2(c[0], c[1])).normalized()
		if dir.dot(to) > best:
			best = dir.dot(to)
			aim = dir.angle()
	return [aim, 1.6]


# ───────────── 桌边：鼠标、键盘、镜头、画面。不开窗口，假装有人在动鼠标 ─────────────

var _b: Node3D                                 # 台球场景
var _t: float = 0.0                            # 假的时间


## 过 k 帧，每帧鼠标走 move
func _frames(k: int, move: Vector2 = Vector2.ZERO) -> void:
	for _i: int in k:
		_b._drag += move
		_t += 1.0 / 60.0
		_b.tick(1.0 / 60.0, _t)


## 换个局面：只放写了的球，直接到瞄准
func _set_up(put: Dictionary, aim_deg: float) -> void:
	_b._drop_shot()
	for i: int in _b.game.at.size():
		_b.game.at[i] = PackedFloat64Array(put[i]) if put.has(i) else PackedFloat64Array()
	_b.game.in_hand = ""
	_b.game.game.opening = false
	_b.overhead = false
	_b.replay.lay(_b.game.at)
	_b._to_aim(false)
	_b.aim = deg_to_rad(aim_deg)
	_b.side = 0.0
	_b.up = 0.0
	_b.tilt = 0.0


## 用鼠标打一杆：往后拉，再按 speed（米每秒）往前推。回来的是真正的出杆速度
func _mouse_shot(speed: float) -> float:
	_b._last_speed = -1.0
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_frames(20, Vector2(0, 0.12 / 20.0 / _b.stroke.gain))
	for _i: int in 60:
		if _b.state != _b.STROKE:
			break
		_frames(1, Vector2(0, -Stroke.hand_for(speed, _b.stroke.punch) / 60.0 / _b.stroke.gain))
	return _b._last_speed


func _until_still(most: float = 40.0) -> void:
	for _i: int in int(most * 60.0):
		if _b.state != _b.ROLLING:
			return
		_frames(1)


## 光有运杆，没有画面：每帧间隔由 gap 给，匀速往前推，看算出来多快
func _push_at(speed: float, gap: Callable) -> float:
	var s: RefCounted = Stroke.new()
	var now: float = 0.0
	s.begin(now)
	for _i: int in 12:
		var d: float = gap.call()
		now += d
		s.feed(1.2 * d / s.gain, now)
	for _i: int in 400:
		var d: float = gap.call()
		now += d
		var v: float = s.feed(-speed * d / s.gain, now)
		if v > 0.0:
			return v
	return -1.0


func _table_side() -> void:
	_strokes_by_mouse()
	var w: Window = get_window()
	var was: Array = [w.content_scale_mode, w.msaa_3d, Input.use_accumulated_input, w.scaling_3d_scale]
	_b = load("res://billiards/billiards.tscn").instantiate()
	_b.alone_auto = true
	add_child(_b)
	_b.set_process(false)
	_b.game.rng.seed = 5
	_b._rng.seed = 5
	_b.new_rack(1)
	_t = 100.0
	_whole_shot()
	_hands_on()
	_place_and_arrange()
	_back_and_modes()
	_guide_is_true()
	_replay_is_true()
	_eyes()
	var most: int = int(_b.stage.triangles["台呢"]) + int(_b.stage.triangles["桌架"]) + int(_b.stage.triangles["灯"])
	_check(most <= 12000 and int(_b.stage.triangles["每颗球"]) <= 1100, "面数在预算里：桌子加灯 %d 个三角面（最多 12000），每颗球 %d 个（最多 1100）" % [most, _b.stage.triangles["每颗球"]])
	_quality()
	_menu()
	_b.free()
	_check(was == [w.content_scale_mode, w.msaa_3d, Input.use_accumulated_input, w.scaling_3d_scale], "走的时候把主游戏的窗口设置原样还回去")


## 不常用的都能在 Esc 菜单里点到
func _menu() -> void:
	var left: Array = [0]
	_b.leave.connect(func() -> void: left[0] += 1)
	_set_up({0: [0.6, 0.7], 1: [0.62, 1.4], 9: [0.3, 2.1]}, 88.0)
	_b.game._undo = []
	_b.new_rack(1)
	_b.game.place(0.6, 0.4)
	_b._to_aim(true)
	_b._key(KEY_ESCAPE)
	var a0: float = _b.aim
	_frames(3, Vector2(50, 0))
	var open: bool = _b.menu.visible and _b.aim == a0
	_b._key(KEY_ESCAPE)
	open = open and not _b.menu.visible and left[0] == 0
	var ok: Dictionary = {}
	_b._open_menu(true)
	_b.menu.picked.emit("guide", 2)
	ok["参考线"] = _b.guide_mode == Guide.OFF and _b.menu.visible
	_b.menu.picked.emit("guide", 0)
	_b.feel.path = "user://台球手感_自检.json"
	_b.menu.picked.emit("sound", 0)
	ok["声音"] = _b.sound.volume == 0.0
	_b.menu.picked.emit("sound", 2)
	_b.menu.picked.emit("quality", 2)
	ok["画质"] = _b.easy.level == 2 and not _b.easy.auto
	_b.menu.picked.emit("arrange", 0)
	ok["摆球"] = _b.state == _b.ARRANGE and not _b.menu.visible
	_b._key(KEY_ESCAPE)
	ok["摆好了"] = _b.state == _b.AIM and not _b.menu.visible
	_b._open_menu(true)
	_b.menu.picked.emit("players", 1)
	ok["两人"] = _b.game.game.players == 2 and _b.state == _b.PLACE
	_b._open_menu(true)
	ok["两人时点不了的"] = _b.menu._keys["undo"].disabled and _b.menu._keys["guide"][1].disabled
	_b.menu.picked.emit("players", 0)
	_b._open_menu(true)
	_b.menu.picked.emit("tune", 0)
	ok["调手感"] = _b.panel.visible and not _b.menu.visible
	_b._key(KEY_ESCAPE)
	ok["关掉"] = not _b.panel.visible and not _b.menu.visible
	_b._open_menu(true)
	_b.menu.picked.emit("gauge", 0)
	var before: float = _b.stroke.gain
	for _k: int in 3:                              # 真拿场景量一遍：拉、猛推、松手
		_b._mouse(MOUSE_BUTTON_LEFT, true)
		_frames(12, Vector2(0, 400))
		_frames(6, Vector2(0, -900))
		_b._mouse(MOUSE_BUTTON_LEFT, false)
		_frames(10)
	ok["量力气"] = _b.gauge == null and _b.feel.measured and absf(_b.stroke.gain * 54000.0 - Stroke.hand_for(9.0, 0.11)) < 0.02 and before != _b.stroke.gain and _b.state == _b.PLACE
	DirAccess.remove_absolute(ProjectSettings.globalize_path(_b.feel.path))
	_b._open_menu(true)
	_b.menu.picked.emit("leave", 0)
	var bad: PackedStringArray = PackedStringArray()
	for k: String in ok:
		if not ok[k]:
			bad.append(k)
	_check(open and bad.is_empty() and left[0] == 1, "Esc 开关菜单；里面每一样点了都管用，点退出才走%s" % ("" if bad.is_empty() else "（不对的：%s）" % "、".join(bad)))


func _strokes_by_mouse() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9
	var ways: Dictionary = {
		"30 帧": func() -> float: return 1.0 / 30.0,
		"60 帧": func() -> float: return 1.0 / 60.0,
		"144 帧": func() -> float: return 1.0 / 144.0,
		"帧率乱抖": func() -> float: return rng.randf_range(0.004, 0.030),
	}
	var worst: float = 0.0
	for name: String in ways:
		for speed: float in [0.3, 1.0, 2.5, 5.0, 7.0]:
			worst = maxf(worst, absf(_push_at(speed, ways[name]) / minf(9.0, speed * (1.0 + 0.11 * speed)) - 1.0))
	_check(worst < 0.01, "手推多快就按多快出杆：30、60、144 帧和帧率乱抖都一样，最多差 %.2f%%" % (worst * 100.0))
	var s: RefCounted = Stroke.new()
	_check(s.out(0.5) < 0.53 and s.out(5.0) > 7.5 and absf(s.out(Stroke.hand_for(6.3, 0.11)) - 6.3) < 1e-9, "冲杆：轻推几乎原样（手 0.5 出 %.2f），猛推多冲出去一大截（手 5.0 出 %.1f）" % [s.out(0.5), s.out(5.0)])
	_check(is_equal_approx(_push_at(20.0, ways["60 帧"]), 9.0), "推得再猛也不超过满杆上限 9 米每秒")
	s.begin(0.0)
	var v: float = -1.0
	for k: int in 30:
		v = maxf(v, s.feed(-120.0, 0.0167 * (k + 1)))
	_check(v < 0.0 and s.pull == 0.0, "没往后拉就直接往前推，杆头停在球跟前，不出杆")
	s.begin(1.0)
	for k: int in 20:
		s.feed(60.0, 1.0 + 0.0167 * (k + 1))
	v = -1.0
	for k: int in 900:
		v = maxf(v, s.feed(-5.0, 1.4 + 0.0167 * (k + 1)))
	_check(v < 0.0, "慢慢挪过去碰到球，不算出杆")
	# 推到一半犹豫了一下再推：只算最后那一下
	s.begin(20.0)
	var now: float = 20.0
	for _k: int in 20:
		now += 1.0 / 60.0
		s.feed(60.0, now)
	for _k: int in 3:
		now += 1.0 / 60.0
		s.feed(-300.0, now)
	for _k: int in 12:
		now += 1.0 / 60.0
		s.feed(0.0, now)
	v = -1.0
	for _k: int in 60:
		now += 1.0 / 60.0
		v = s.feed(-1.0 / 60.0 / s.gain, now)
		if v > 0.0:
			break
	_check(absf(v - s.out(1.0)) < 0.02, "推到一半停住再推，只算最后那一下（按 1.0 推，出杆 %.2f）" % v)
	_gauge_hand()


## 量力气：灵敏度差八倍的鼠标，量完以后猛推一下都正好到满力
func _gauge_hand() -> void:
	var worst: float = 0.0
	var early: bool = false
	for counts: float in [14000.0, 40000.0, 110000.0]:
		var g: RefCounted = load("res://billiards/play/gauge.gd").new()
		var now: float = 5.0
		for push: float in [0.8, 1.0, 1.15]:
			g.press(now)
			for _k: int in 15:                         # 先往后拉
				now += 1.0 / 60.0
				early = g.feed(counts * 0.4 / 60.0, now) or early
			for k: int in 12:                          # 再推出去：先快后慢
				now += 1.0 / 60.0
				g.feed(-counts * push * [0.3, 0.7, 1.0, 1.0, 1.0, 0.8, 0.4, 0.1, 0.0, 0.0, 0.0, 0.0][k] / 60.0, now)
			g.let_go()
			now += 0.5
		if not g.done():
			worst = INF
			continue
		var s: RefCounted = Stroke.new()
		s.gain = g.gain(s.punch, 9.0)
		s.begin(now)
		var v: float = -1.0
		for _k: int in 40:
			now += 1.0 / 60.0
			s.feed(counts * 0.4 / 60.0, now)
		for _k: int in 40:
			now += 1.0 / 60.0
			v = s.feed(-counts / 60.0, now)
			if v > 0.0:
				break
		worst = maxf(worst, absf(v - 9.0))
	_check(worst < 0.05 and not early, "量力气：推三下取中间那下；灵敏度差八倍的鼠标，量完猛推都正好满力（最多差 %.2f 米每秒）" % worst)


func _whole_shot() -> void:
	_frames(5)
	var placing: bool = _b.state == _b.PLACE
	_frames(40, Vector2(0, 400))
	var kept: bool = _b._hand.y <= Spec.L * 0.25 + 1e-6
	_b._hand = Vector2(0.5, 0.45)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_b._mouse(MOUSE_BUTTON_LEFT, false)
	_check(placing and kept and _b.state == _b.AIM, "开球先摆母球，怎么推鼠标都出不了开球线，左键放下就能瞄准")
	var v: float = _mouse_shot(6.0)
	var rolling: bool = _b.state == _b.ROLLING
	var heard: Dictionary = {}
	var ear: Callable = func(e: Dictionary) -> void: heard[int(e.kind)] = int(heard.get(int(e.kind), 0)) + 1
	_b.happened.connect(ear)
	_until_still()
	_b.happened.disconnect(ear)
	_check(rolling and absf(v - 6.0) < 0.1 and _b.state != _b.ROLLING, "拉杆、推杆、球滚、停稳、轮到下一杆，一整杆走通（按 6.0 推，出杆 %.2f）" % v)
	_check(int(heard.get(Solver.E_BALL, 0)) >= 8 and int(heard.get(Solver.E_RAIL, 0)) >= 3, "放的时候一件件报出来：撞球 %d 次，吃库 %d 次" % [heard.get(Solver.E_BALL, 0), heard.get(Solver.E_RAIL, 0)])
	var out: Dictionary = _b.sound.heard
	_check(int(out.get("cue", 0)) == 1 and int(out.get("ball", 0)) >= 8 and int(out.get("rail", 0)) >= 3 and out.size() <= 5, "声音跟着响，只有桌上真有的那几样：出杆 %d 声，撞球 %d 声，吃库 %d 声" % [out.get("cue", 0), out.get("ball", 0), out.get("rail", 0)])


func _hands_on() -> void:
	var put: Dictionary = {0: [0.6, 0.7], 1: [0.7, 1.8], 9: [0.3, 2.1]}
	_set_up(put, 80.0)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_frames(15, Vector2(0, 50))
	var pulled: bool = _b.state == _b.STROKE and _b.stroke.armed
	_b._mouse(MOUSE_BUTTON_LEFT, false)
	_frames(3, Vector2(0, -400))
	var by_let_go: bool = _b.state == _b.AIM
	_b._key(KEY_S)
	_frames(15, Vector2(0, 50))
	var by_s: bool = _b.state == _b.STROKE
	_b._mouse(MOUSE_BUTTON_RIGHT, true)
	_frames(3, Vector2(0, -400))
	_check(pulled and by_let_go and by_s and _b.state == _b.AIM and _b.game.at[0][0] == 0.6, "运杆时松开左键、点右键都能收手，球不动；按住 S 也能运杆")
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_frames(15, Vector2(0, 50))
	_b.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
	_check(_b.state == _b.AIM, "拉着杆切到别的窗口，杆自己收回来")

	var a0: float = _b.aim
	_frames(1, Vector2(100, 0))
	var coarse: float = a0 - _b.aim
	_b.keys_held = {KEY_SHIFT: true}
	a0 = _b.aim
	_frames(1, Vector2(100, 0))
	var fine: float = a0 - _b.aim
	_b.keys_held = {}
	_frames(60)
	a0 = _b.aim
	_frames(1, Vector2(2, 0))
	var slow: float = (a0 - _b.aim) * 50.0
	_check(coarse > 0.05 and absf(fine / coarse - 0.12) < 0.001 and slow / coarse < 0.25, "鼠标往右杆往右转；慢慢移就自动转得细（只有 %.0f%%），按住 Shift 更细（12%%）" % (slow / coarse * 100.0))
	_b.aim = 0.0
	_frames(200, Vector2(60, 0))
	_check(_b.aim < -TAU, "能绕着母球一直转，不会卡住")

	_b.aim = deg_to_rad(80.0)
	_b._mouse(MOUSE_BUTTON_RIGHT, true)
	a0 = _b.aim
	_frames(60, Vector2(-30, -20))
	var hit: float = Vector2(_b.side, _b.up).length()
	var left_up: bool = _b.side > 0.3 and _b.up > 0.2
	for _k: int in 6:
		_b._mouse(MOUSE_BUTTON_WHEEL_UP, true)
	var raised: float = _b.tilt
	_b._mouse(MOUSE_BUTTON_RIGHT, false)
	_frames(30, Vector2(0, 5))
	var locked: bool = absf(Vector2(_b.side, _b.up).length() - hit) < 1e-9
	_check(left_up and hit <= 0.5 + 1e-6 and hit > 0.499 and locked and _b.aim == a0 and raised == 9.0 and _b.tilt == 9.0, "按住右键选打点：最远到半个半径，瞄准不动，滚轮抬杆尾，松开就锁住")
	_b._mouse(MOUSE_BUTTON_RIGHT, true)
	_frames(3)
	_b._mouse(MOUSE_BUTTON_RIGHT, false)
	_check(_b.side == 0.0 and _b.up == 0.0 and _b.tilt == 0.0, "轻点一下右键，打点和杆尾都回正")
	_b._mouse(MOUSE_BUTTON_RIGHT, true)
	_frames(10, Vector2(-30, 0))
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var straight_on: bool = _b.state == _b.STROKE and _b.side > 0.3
	_b._mouse(MOUSE_BUTTON_RIGHT, false)
	straight_on = straight_on and _b.state == _b.STROKE and _b.side > 0.3
	_b._mouse(MOUSE_BUTTON_LEFT, false)
	_b.side = 0.0
	_check(straight_on, "右键没松就按左键，打点照样算数，直接开始运杆")
	_b.keys_held = {}
	_b.keys_held = {KEY_W: true}
	_frames(300)
	var high: float = _b.tilt
	_b.keys_held = {KEY_X: true}
	_frames(300)
	_b.keys_held = {}
	_check(high == 20.0 and _b.tilt == 0.0, "W 抬高杆尾最多 20 度，X 放低到底是 0")

	_b._key(KEY_M)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_frames(40)
	var power: float = _b._bar()
	_b._mouse(MOUSE_BUTTON_LEFT, false)
	_check(_b.state == _b.ROLLING and absf(_b._last_speed - 9.0 * pow(power, 1.5)) < 0.01, "换成蓄力条：按住涨，松开就打（条到 %.0f%%，出杆 %.2f）" % [power * 100.0, _b._last_speed])
	_b._key(KEY_M)
	_until_still()


func _place_and_arrange() -> void:
	_set_up({0: [0.6, 0.7], 1: [0.7, 1.8], 2: [0.4, 1.2], 9: [0.3, 2.1]}, 80.0)
	_b.game.in_hand = "any"
	_b._take_cue_ball()
	_b._hand = Vector2(0.7, 1.8 - R * 1.5)
	_frames(2)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var refused: bool = _b.state == _b.PLACE and not _b._hold_ok
	_b._hand = Vector2(0.7, 1.8 - R * 2.2)
	_frames(2)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_check(refused and _b.state == _b.AIM, "自由球：压着别的球放不下，挪开一点就能放，全台都能放")
	_b._key(KEY_G)
	_b._hand = Vector2(0.4, 1.2)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var held: int = _b._held
	_b._hand = Vector2(0.3, 2.1)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var no: bool = _b._held == 2
	_b._hand = Vector2(0.9, 0.5)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var put: bool = _b._held == -1 and _b.game.at[2].size() == 2 and absf(_b.game.at[2][0] - 0.9) < 1e-6
	var tray: Vector2 = _b._tray(5)
	_b._hand = tray
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var took: bool = _b._held == 5
	_b._hand = Vector2(0.5, 1.5)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_b._hand = Vector2(0.3, 2.1)
	_frames(1)
	_b._mouse(MOUSE_BUTTON_RIGHT, true)
	var off: bool = _b.game.at[9].is_empty()
	_b._key(KEY_G)
	_check(held == 2 and no and put and took and off and _b.game.at[5].size() == 2 and _b.state == _b.AIM, "随手摆球：拿起、放下、压着放不了、从桌边拿一颗上台、右键拿下台")


func _back_and_modes() -> void:
	_set_up({0: [0.6, 0.7], 1: [0.62, 1.4], 2: [0.4, 1.2], 9: [0.3, 2.1]}, 88.0)
	_b.game._undo = []
	var was: Array = _b.game.at.duplicate(true)
	_mouse_shot(3.0)
	_until_still()
	var moved: bool = _b.game.at != was
	_b._key(KEY_Z)
	_check(moved and _b.game.at == was, "按 Z 退回上一杆，每颗球都回到原来的位置，一丝不差")
	_mouse_shot(3.0)
	_frames(20)
	_b._key(KEY_Z)
	_frames(5)
	_check(_b.state == _b.AIM and _b.game.at == was, "球还在滚的时候也能退")
	_mouse_shot(5.0)
	_frames(10)
	_b._key(KEY_R)
	_frames(5)
	_check(_b.state == _b.PLACE and _b.game.on_table().size() == 9, "球还在滚按 R，马上重新摆好九颗球")
	_b.guide_mode = Guide.LONG
	_b._key(KEY_N)
	var two: bool = _b.game.game.players == 2 and _b.guide_mode == Guide.SHORT
	_b._key(KEY_F)
	two = two and _b.guide_mode == Guide.OFF
	_b._key(KEY_F)
	two = two and _b.guide_mode == Guide.SHORT
	_b.game.place(0.6, 0.4)
	_b._to_aim(true)
	_b._key(KEY_G)
	two = two and _b.state == _b.AIM
	_mouse_shot(5.0)
	_until_still()
	was = _b.game.at.duplicate(true)
	_b._key(KEY_Z)
	_check(two and _b.game.at == was, "两人轮打：没有长参考线，不能退回，不能随手摆球")
	_b._to_aim(false)
	_b.game.game.winner = 1
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	var wait: bool = _b.state == _b.AIM
	_frames(60)
	_b._mouse(MOUSE_BUTTON_LEFT, true)
	_check(wait and _b.game.game.turn == 1 and _b.game.game.winner == -1 and _b.state == _b.PLACE, "一局打完，等一下点左键就重摆；两人轮打，上一局谁赢下一局谁开球")
	_b._key(KEY_N)
	_b.feel.path = "user://台球手感_自检.json"
	_b._key(KEY_EQUAL)
	var other: RefCounted = _b.Feel.new()
	other.path = _b.feel.path
	other.load_saved()
	_check(_b.stroke.gain > 0.00017 and absf(float(other.v.gain) - _b.stroke.gain) < 1e-9, "按 = 推杆更灵，下次打开还记得")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(_b.feel.path))
	_b.feel.reset()
	_b._feel_changed()


## 参考线画的和真打出去的一样
func _guide_is_true() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 21
	var worst: float = 0.0
	var seen: int = 0
	for _k: int in 40:
		_set_up({0: [rng.randf_range(0.2, 1.0), 0.6], 1: [rng.randf_range(0.2, 1.0), 1.4], 2: [rng.randf_range(0.2, 1.0), 2.0]}, 90.0)
		var a: PackedFloat64Array = _b.game.at[0]
		var o: PackedFloat64Array = _b.game.at[1]
		_b.aim = atan2(o[1] - a[1], o[0] - a[0]) + rng.randf_range(-0.05, 0.05)
		_b.side = rng.randf_range(-0.3, 0.3)
		_b.tilt = rng.randf_range(0.0, 10.0)
		_b._dirty = true
		_frames(1)
		if not _b.guide._ghost.visible:
			continue
		var drawn: Vector3 = _b.guide._ghost.position
		_b.shoot(_b.GUIDE_SPEED)
		_frames(1)
		var e: Dictionary = _first(_b.replay.solver, Solver.E_BALL, 0)
		var p: PackedFloat64Array = _b.replay.solver.pose_at(0, e.t)
		worst = maxf(worst, drawn.distance_to(Spec.to_world(p[0], p[1], R)))
		seen += 1
	_check(seen >= 25 and worst < 1e-6, "参考线上的虚影球就是真打出去时母球碰球的地方（%d 杆都一样）" % seen)


## 画面放的就是求解器算的：不跳、不穿、滚多远就转多少
func _replay_is_true() -> void:
	_b.new_rack(1)
	_b.game.place(0.6, 0.5)
	_b._to_aim(true)
	_frames(3)
	_b.shoot(9.0)
	_frames(1)
	var s: RefCounted = _b.replay.solver
	var last: Array = _b.replay.where.duplicate()
	var jump: float = 0.0
	var close: float = INF
	var fast: float = Vector2(s.pose_at(0, 0.0001)[2], s.pose_at(0, 0.0001)[3]).length()  # 母球刚出杆最快
	while _b.state == _b.ROLLING:
		_frames(1)
		if _b.replay.solver == null:
			break
		for i: int in s.n:
			if _b.replay.down[i] != 0:
				continue
			jump = maxf(jump, last[i].distance_to(_b.replay.where[i]))
			for j: int in range(i + 1, s.n):
				if _b.replay.down[j] == 0:
					close = minf(close, _b.replay.where[i].distance_to(_b.replay.where[j]))
		last = _b.replay.where.duplicate()
	var off: float = 0.0
	for i: int in range(1, s.n):
		if s.state[i] != Solver.DOWN and _b.game.at[i].size() == 2:
			off = maxf(off, _b.replay.where[i].distance_to(Spec.to_world(s.x[i], s.y[i], R)))
	_check(jump < fast / 60.0 + 0.0001 and close > 2.0 * R - 0.0002 and off < 0.0001, "放的时候球不跳、不叠（最快一帧走 %.0f 毫米，和 %.1f 米每秒对得上；两球最近 %.2f 毫米），停下的地方和算的一样" % [jump * 1000.0, fast, close * 1000.0])

	_set_up({0: [0.6, 0.4]}, 90.0)
	_b.shoot(1.2)
	_frames(1)
	s = _b.replay.solver
	while s.pose_at(0, _b.replay.clock)[2] != 0.0 or s.pose_at(0, _b.replay.clock)[3] > 0.0:
		if _is_rolling(s, 0, _b.replay.clock):
			break
		_frames(1)
	var from: Vector3 = _b.replay.where[0]
	var turned: Quaternion = _b.replay.turn[0]
	_frames(12)
	var way: Vector3 = _b.replay.where[0] - from
	var spun: Quaternion = _b.replay.turn[0] * turned.inverse()
	var axis: Vector3 = spun.get_axis() * signf(spun.get_angle())
	_check(absf(absf(wrapf(spun.get_angle(), -PI, PI)) - absf(wrapf(way.length() / R, -PI, PI))) < 0.02 and absf(axis.dot(way.normalized())) < 0.01, "球是真的在滚：走了 %.0f 毫米，转了 %.2f 弧度，正好对上" % [way.length() * 1000.0, way.length() / R])
	_until_still()

	# 掉进每个袋口都落进网兜，不会掉到地上去
	var good: int = 0
	for h: int in 6:
		var c: PackedFloat64Array = Spec.holes()[h]
		var mid: Vector2 = Vector2(Spec.W * 0.5, Spec.L * 0.5 if h > 3 else (0.8 if c[1] < 1.0 else 1.74))
		var d: Vector2 = (Vector2(c[0], c[1]) - mid).normalized()
		if Spec.L * 0.5 - 0.1 < c[1] and c[1] < Spec.L * 0.5 + 0.1:
			mid.y = c[1]
			d = (Vector2(c[0], c[1]) - mid).normalized()
		_set_up({0: [mid.x - d.x * 0.3, mid.y - d.y * 0.3], 1: [mid.x, mid.y], 2: [0.3, 0.3] if c[1] > 1.0 else [0.3, 2.2]}, rad_to_deg(d.angle()))
		_b.shoot(2.0)
		_until_still()
		var at: Vector3 = _b.replay.where[1]
		var from_hole: float = Vector2(at.x, at.z).distance_to(Model.hole_at(_b.replay._hole[1]))
		good += int(_b.replay.down[1] == 2 and from_hole < 0.06 and at.y < -0.05 and at.y > -0.4)
	_check(good == 6, "六个袋口都试了：球滚进去落在网兜里（%d/6）" % good)


func _is_rolling(s: RefCounted, i: int, t: float) -> bool:
	var q: PackedFloat64Array = s.track[i]
	var kind: int = -1
	for k: int in range(0, q.size(), Solver.STRIDE):
		if q[k] <= t:
			kind = int(q[k + 1])
	return kind == Solver.ROLL


## 镜头和球杆：怎么转都不钻进桌子、不钻进杆里；俯视看得见整张桌子
func _eyes() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 33
	var low: float = INF
	var near: float = INF
	var in_wood: int = 0
	for _k: int in 300:
		_set_up({0: [rng.randf_range(R, Spec.W - R), rng.randf_range(R, Spec.L - R)]}, rng.randf_range(0.0, 360.0))
		_b.pitch = rng.randf_range(0.07, 1.15)
		_b.dist = rng.randf_range(0.42, 2.6)
		_b.tilt = 20.0 * float(rng.randi() % 2)
		_frames(40)
		var eye: Vector3 = _b.camera.position
		low = minf(low, eye.y - (Model.TOP if absf(eye.x) < 0.9 and absf(eye.z) < 1.6 else -1.0))
		var tip: Vector3 = _b.stage.cue.position
		var back: Vector3 = _b.stage.cue.basis.z
		near = minf(near, eye.distance_to(Geometry3D.get_closest_point_to_segment(eye, tip, tip + back * Model.CUE_LEN)))
		for j: int in 60:
			var s: float = Model.CUE_LEN * j / 60.0
			var p: Vector3 = tip + back * s
			var over: bool = absf(p.x) > Model.HX + Spec.CUSHION and absf(p.x) < Model.HX + 0.15 and absf(p.z) < Model.HZ + 0.15
			over = over or (absf(p.z) > Model.HZ + Spec.CUSHION and absf(p.z) < Model.HZ + 0.15 and absf(p.x) < Model.HX + 0.15)
			if over and p.y - Model.cue_r(s) < Model.TOP - 0.001:
				in_wood += 1
				break
	_check(low > 0.01 and near > 0.04, "镜头试了 300 个位置，不钻进桌子，离球杆最近 %.0f 毫米" % (near * 1000.0))
	_check(in_wood == 0, "球杆试了 300 个位置，从来不穿过木头边（母球贴库也一样）")
	_b._key(KEY_SPACE)
	_frames(120)
	var cam: Camera3D = _b.camera
	var size: Vector2 = _b.get_viewport().get_visible_rect().size
	var inside: bool = true
	for x: float in [-Model.HX - 0.14, Model.HX + 0.14]:
		for z: float in [-Model.HZ - 0.14, Model.HZ + 0.14]:
			var q: Vector2 = cam.unproject_position(Vector3(x, 0.0, z))
			inside = inside and q.x > 0.0 and q.y > 0.0 and q.x < size.x and q.y < size.y
	var straight: bool = (-cam.basis.z).dot(Vector3.DOWN) > 0.9999
	_b._key(KEY_SPACE)
	_frames(120)
	_check(inside and straight and (-cam.basis.z).dot(Vector3.DOWN) < 0.98, "空格看正上方俯视，整张桌子都在画面里，再按切回来")


## 画质自己降：60 帧不动，25 帧一档一档降到底；切出去回来那一下长帧不算；自己挑过就不再动
func _quality() -> void:
	var e: RefCounted = _b.Ease.new()
	for _k: int in 600:
		e.feed(1.0 / 60.0)
	e.feed(5.0)
	for _k: int in 200:
		e.feed(1.0 / 60.0)
	var steady: bool = e.level == 0
	for _k: int in 400:
		e.feed(1.0 / 25.0)
	var low: bool = e.level == e.LEVELS.size() - 1
	_b._key(KEY_F4)
	var w: Window = get_window()
	var picked: bool = _b.easy.level == 1 and w.msaa_3d == Viewport.MSAA_2X and is_equal_approx(w.scaling_3d_scale, 0.85)
	for _k: int in 400:
		_b.easy.feed(1.0 / 25.0)
	_check(steady and low and picked and _b.easy.level == 1, "画质：60 帧时不动，跟不上就一档一档降，F4 自己挑过就不再自动")
