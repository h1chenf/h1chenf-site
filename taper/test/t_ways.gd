extends RefCounted
## 照资产库的件铺路（rooms/film/ 的 walks.json、walks.gd、film_room.gd 的 lay()）：随便哪两件头尾接着，接出来的线都合引擎的规矩；
## 所有的件一件挨一件铺成一长条，走过去、跑回来，不绊、不漏；踩着的脚落在真的那一级石头上，抬着的脚不扎进石头、也不一格蹦起来，膝盖不往后折。

const Film: GDScript = preload("res://rooms/film/film_room.gd")
const Walks: GDScript = preload("res://rooms/film/walks.gd")
const SOLE: float = 0.016            ## 脚放平，脚掌那根骨头离地多高

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.enter_room("film")
	var names: Array = Walks.table.keys().filter(func(n: String) -> bool: return not Walks.table[n].is_empty() and not Walks.table[n].has("jump"))
	t.ok(names.size() > 60 and Walks.table["zc_hop_crag"].has("jump") and Walks.table["zc_pave_long"].is_empty(), "表里有高低不平的件；要跳的记着，平的也记着", names.size())
	_pairs(names)
	await _walk(names)
	m.enter_room("grey")
	await t.put(0.0)


## 这一件左头、右头在哪，右头比左头高多少。
func _span(name_: String) -> Vector3:
	var line: Array = Walks.table[name_].get("line", [[INF, 0.0], [-INF, 0.0]])
	var tops: Array = Walks.table[name_].get("tops", [[INF, -INF]])
	return Vector3(minf(line[0][0], tops[0][0]), maxf(line[-1][0], tops[-1][1]), line[-1][1])


func _pairs(names: Array) -> void:
	var off: PackedStringArray = []      # 不合规矩的：太短、跟旁边那截几乎一个坡度
	var far: Array = [0.0]               # 接完以后，离那一件自己的线最远多少
	for a: String in names:
		var left: Vector3 = _span(a)
		for b: String in names:
			var right: Vector3 = _span(b)
			var at: Vector2 = Vector2(left.y - right.x, left.z)
			var line: PackedVector2Array = [Vector2(left.x - 9.0, 0.0)]
			line.append_array(Walks.join([[a, Vector2.ZERO], [b, at]]))
			line.append(at + Vector2(right.y + 9.0, right.z))
			for i: int in range(1, line.size()):
				var long: Vector2 = line[i] - line[i - 1]
				if long.x < 0.599 or i > 1 and absf(Walks._slope(line[i - 1], line[i]) - Walks._slope(line[i - 2], line[i - 1])) < 0.0199:
					off.append("%s 接 %s，第 %d 截" % [a, b, i])
			for k: Array in [[a, Vector2.ZERO], [b, at]]:
				for p: Array in Walks.table[k[0]].get("line", []):
					var gap: float = absf(_height(line, p[0] + k[1].x) - p[1] - k[1].y)
					if gap > far[0]:
						far.assign([gap, "%s 接 %s" % [a, b]])
	t.ok(off.is_empty(), "随便哪两件头尾接着，没有太短的、也没有几乎不拐弯的，引擎不绊不漏", off.slice(0, 5))
	t.ok(far[0] < 0.16, "接完以后，跟那一件自己的线差得不多", far)


func _height(line: PackedVector2Array, x: float) -> float:
	for i: int in range(1, line.size()):
		if x <= line[i].x:
			return lerpf(line[i - 1].y, line[i].y, inverse_lerp(line[i - 1].x, line[i].x, x))
	return line[-1].y


## 一件挨一件铺成一长条，悬在这间房头顶四十米，省得碰着别的。
func _walk(names: Array) -> void:
	var way: Node3D = Film.new()
	var row: Array = []
	var ends: PackedFloat64Array = []
	var at: Vector2 = Vector2(0.0, 40.0)
	for n: String in names:
		var s: Vector3 = _span(n)
		row.append([n, at - Vector2(s.x, 0.0)])
		at += Vector2(s.y - s.x, s.z)
		ends.append(at.x)
	way.lay(row)
	m.room.add_child(way)
	way.set_physics_process(false)
	way._floor()
	var had: float = h.grade
	h.grade = way.grade
	h.figure.soles.ground = way
	await t.ticks(2)
	m.set_physics_process(false)
	h.pad.ghost = true
	for run_: bool in [false, true]:
		var dir: int = -1 if run_ else 1
		var what: String = "一路跑回来" if run_ else "一路走过去"
		var to: float = -1.5 if run_ else at.x + 1.5
		var from: float = at.x + 1.5 - to
		h.pad.fake.clear()
		h.reset(Vector2(from, way.height(from)), dir)
		for k: String in ["left", "run"] if run_ else ["right"]:
			h.pad.fake[k] = true
			h.pad.press(k)
		var stuck: PackedStringArray = []
		var far: Array = [0.0]                   # 人离线最远多少
		var knee: Array = [0.0]
		var steps: int = 0
		var miss: PackedStringArray = []         # 整整一步，脚掌都没挨着石头的
		var deep: PackedStringArray = []         # 抬着的脚扎进石头里的
		var hop: PackedStringArray = []          # 脚的快慢一格变了一成五以上的，看着是蹦了一下
		var past: Array[PackedVector2Array] = [PackedVector2Array(), PackedVector2Array()]       # 脚掌前三格在哪
		var near: Array[float] = [INF, INF]      # 这一步里脚掌离石面最近多少
		var on: Array[int] = [0, 0]              # 踩住几格了
		for i: int in 60 * 400:
			if (h.position.x - to) * dir > 0.0:
				break
			var was: float = h.position.x
			h.pad.poll()
			m.tick()
			var x: float = h.position.x
			var who: String = names[mini(ends.bsearch(x), names.size() - 1)]
			if i > 20 and (absf(x - was) < 0.008 or not h.is_on_floor()):
				stuck.append("%s，第 %d 格，%s" % [who, i, h.position])
				if stuck.size() > 60:
					break
			if absf(h.position.y - way.height(x)) > far[0]:
				far.assign([absf(h.position.y - way.height(x)), who])
			for s: int in 2:
				var b: Vector3 = h.figure.bone_at(["toe_R", "toe_L"][s])
				var ball: Vector2 = Vector2(x + b.x, h.position.y + h.figure.position.y + b.y - SOLE)
				past[s].append(ball)
				if past[s].size() > 3:
					past[s].remove_at(0)
					var d: float = (past[s][2] - 2.0 * past[s][1] + past[s][0]).length()
					if i > 20 and d > 0.15:
						hop.append("%s %.0f 公分" % [who, d * 100.0])
				var up: float = ball.y - way.tread(ball.x).z
				for dx: float in [-0.012, 0.012]:         # 踩在两级的边上，挨着哪一级都算
					if absf(ball.y - way.tread(ball.x + dx).z) < absf(up):
						up = ball.y - way.tread(ball.x + dx).z
				var q: Quaternion = h.figure._sk.get_bone_pose_rotation(h.figure._sk.find_bone("shin_" + "RL"[s]))
				var bent: float = rad_to_deg(2.0 * atan2(q.x, absf(q.w)) * (1.0 if q.w >= 0.0 else -1.0))
				if bent > knee[0]:
					knee.assign([bent, who])
				var down: bool = h.figure.soles.near(Vector2(x, h.position.y)) and h.figure.soles._down[s]
				if down:
					near[s] = minf(near[s], absf(up)) if on[s] > 0 else absf(up)
				elif on[s] > 3:                          # 只踩了一两格的，是刚走到跟前、脚正要抬起来，不算一步
					steps += 1
					if near[s] > 0.03:
						miss.append("%s 差 %.0f 公分" % [who, near[s] * 100.0])
				elif up < -0.05:
					deep.append("%s %.0f 公分" % [who, -up * 100.0])
				on[s] = on[s] + 1 if down else 0
		t.ok(stuck.is_empty() and absf(h.position.x - to) < 0.5, "资产库的路、石阶、桥挨着铺成一长条，%s，没绊住，没漏下去" % what, [stuck.size(), stuck.slice(0, 3)])
		t.ok(far[0] < 0.2, what + "，人跟着线走，只在坡顶高出一点", far)
		t.ok(steps > 200 and miss.is_empty(), what + "，每一步脚都踩在真的石头上，不悬不陷", [steps, miss])
		t.ok(deep.size() < 4, what + "，抬着的脚不扎进石头，只有塌得最厉害的那段蹭得着一两格", [deep.size(), deep.slice(0, 6)])
		t.ok(hop.size() < 4, what + "，石头冒出来的地方脚早一点顺着抬过去，不是碰到边才一格蹦起来", [hop.size(), hop.slice(0, 6)])
		t.ok(knee[0] < 3.0, what + "，膝盖不往后折", knee)
	h.pad.fake.clear()
	h.pad.ghost = false
	h.grade = had
	h.figure.soles.ground = m.room
	m.set_physics_process(true)
	way.free()
