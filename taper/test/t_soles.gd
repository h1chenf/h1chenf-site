extends RefCounted
## 脚踩在石阶上：踩稳了的脚不滑、不陷进石头，抬着的脚不伸进石棱，膝盖不往后折；站着两只脚都放平。人走多快跟平地上一样，平地上腿一点不动。
## 顺带几条：招断开往前闪、往回闪，头朝下的也一样，人接着翻过去，不是一格翻正；掉过头来脚尖不朝后，腿不从头顶上甩过去；从台子边上出去，脚不一格换个地方；
## 跑着、闪着出招，带过去的那只脚不扎进地里；哪一段动作里脚尖都不折到脚后跟那头去；石阶上抬着刀转身，刀不一格翻到身后；
## 半空里刚转身又按回来、出着招就落了地：刀不一格甩到对面，人站到地上了脚也踩实了，不悬着；
## 顶低的地方起跳，头碰着顶，人不一格掉下去，腿不扎进地里；
## 跑、跳、闪随手乱接，身子不一格跳开，脚不从地里带过去；急停、落地接着走跑，脚不贴着地往回退；停到一半、闪完、落了地接着走跑，跑着改走，迈步的脚都不拖着脚尖往前蹭。

const Nums: GDScript = preload("res://hero/nums.gd")
const STEPS: Array[Array] = [["village", 50.6, 52.9], ["village", 76.9, 78.3], ["cliff", 113.4, 115.4], ["upper", 27.6, 29.5]]          ## 四处石阶：[哪间, 从, 到]。崖脚那处上半截在隔壁那间
const SOLE: float = 0.016            ## 脚放平，脚掌那根骨头离地多高

var t: Node
var m: Node3D
var h: CharacterBody3D
var _slid: Array = [0.0]             # 踩稳了的脚，一步里最多滑多少米
var _sunk: Array = [0.0]             # 踩着的脚最多陷进石头多少米
var _cut: Array = [0.0]              # 抬着的脚最多伸进石头多少米
var _knee: Array = [0.0]             # 膝盖最多往后折多少度
var _began: Array[Vector2] = [Vector2.INF, Vector2.INF]            # 这一步踩稳的时候脚掌在哪


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.set_physics_process(false)
	h.pad.ghost = true
	t.ok(h.figure.soles._d.size() == h.figure.frames() * 4, "脚下一步落在哪，那张表跟动作一格对一格（tools/taper/soles.py）", [h.figure.soles._d.size() / 4, h.figure.frames()])
	_flat()
	_walk()
	_ruin()
	_brake()
	_stand()
	_moves()
	_armed()
	_roll()
	_about_face()
	_kick()
	_skim()
	_touchdown()
	_spring()
	await _ledge()
	await _low_roof()
	_mash()
	_lag()
	_scrape()
	_scuff()
	_toes()
	h.pad.ghost = false
	h.pad.fake.clear()
	m.set_physics_process(true)
	m.enter_room("grey")
	await t.put(0.0)


func _put(id: String, x: float, face: int) -> void:
	if m.room_id != id:
		m.enter_room(id)
		for f: Node3D in m.foes():
			f.queue_free()
	h.pad.fake.clear()
	h.reset(Vector2(x, m.room.height(x)), face)
	_began = [Vector2.INF, Vector2.INF]
	_tick(4)


func _tick(n: int = 1) -> void:
	for i: int in n:
		h.pad.poll()
		m.tick()


func _hold(keys: PackedStringArray) -> void:
	h.pad.fake.clear()
	for k: String in keys:
		h.pad.fake[k] = true
		h.pad.press(k)


## 走 n 格，一格一格量两只脚。
func _measure(n: int, what: String) -> void:
	for i: int in n:
		var face: int = h.figure.face()
		_tick()
		if h.figure.face() != face:
			_began = [Vector2.INF, Vector2.INF]
		var o: Vector2 = Vector2(h.position.x, h.position.y + h.figure.position.y)
		for s: int in 2:
			_most(_knee, _back("RL"[s]), what, i)
			var b: Vector3 = h.figure.bone_at(["toe_R", "toe_L"][s])
			var ball: Vector2 = o + Vector2(b.x, b.y)
			var deep: float = m.room.tread(ball.x).z + SOLE - ball.y
			if not h.figure.soles.near(o):
				_began[s] = Vector2.INF
			elif not h.figure.soles._down[s]:
				_began[s] = Vector2.INF
				_most(_cut, deep, what, i)
			else:
				_most(_sunk, deep, what, i)
				if absf(deep) > 0.012:
					_began[s] = Vector2.INF
				elif _began[s] == Vector2.INF:
					_began[s] = ball
				else:
					_most(_slid, absf(ball.x - _began[s].x), what, i)


## 膝盖往后折了多少度，往前弯的是负的：小腿那根骨头只绕自己的 x 弯，动作数据里全是负的。
func _back(side: String) -> float:
	var sk: Skeleton3D = h.figure._sk
	var q: Quaternion = sk.get_bone_pose_rotation(sk.find_bone("shin_" + side))
	return rad_to_deg(2.0 * atan2(q.x, absf(q.w)) * (1.0 if q.w >= 0.0 else -1.0))


func _most(top: Array, v: float, what: String, i: int) -> void:
	if v > top[0]:
		top.assign([snappedf(v, 0.001), what, i])


func _walk() -> void:
	var slow: Array = [0.0]
	for s: Array in STEPS:
		for way: int in [1, -1]:
			for run: bool in [false, true]:
				var x: float = (s[1] if way > 0 else s[2]) - way * (2.0 if run and s[0] != "cliff" else 1.0)
				_put(s[0], x, way)
				_hold(PackedStringArray(["right" if way > 0 else "left"] + (["run"] if run else [])))
				var what: String = "%s %s%s" % [s[0], "跑" if run else "走", "右" if way > 0 else "左"]
				var in_: Array[int] = [0, 0]
				var i: int = 0
				while (h.position.x - (s[2] if way > 0 else s[1])) * way < 0.6 and i < 400:
					_measure(1, what)
					i += 1
					if in_[0] == 0 and (h.position.x - (s[1] if way > 0 else s[2])) * way > 0.0:
						in_[0] = i
					if in_[1] == 0 and (h.position.x - (s[2] if way > 0 else s[1])) * way > 0.0:
						in_[1] = i
				var long: float = Vector2(s[1], m.room.height(s[1])).distance_to(Vector2(s[2], m.room.height(s[2])))
				_most(slow, absf(long / (in_[1] - in_[0]) * 60.0 / (Nums.RUN if run else Nums.WALK) - 1.0), what, i)
	t.ok(_slid[0] < 0.02, "走上、走下、跑上、跑下石阶，踩稳了的脚不滑", _slid)
	t.ok(_sunk[0] < 0.01, "踩着的脚不陷进石头", _sunk)
	t.ok(_cut[0] < 0.01, "抬着的脚不伸进石棱", _cut)
	t.ok(_knee[0] < 3.0, "上下石阶，膝盖不往后折", _knee)
	t.ok(slow[0] < 0.08, "石阶上步子收小了，人走得一样快", slow)


## 塌了的石阶：第一章那四处，石头有的冒出路面那条线、有的塌下去，人走的线不变。资产库里残了的石阶、泥坡都是这样的（rooms/film/）。
class Ruin extends Node3D:
	const OFF: PackedFloat32Array = [0.0, 0.20, -0.16, 0.05, -0.24, 0.12, -0.08]
	var room: Node3D

	func height(x: float) -> float:
		return room.height(x)

	func stairs(from: float, to: float) -> bool:
		return room.stairs(from, to)

	func along(x: float, by: float) -> float:
		return room.along(x, by)

	func tread(x: float) -> Vector3:
		var on: Vector3 = room.tread(x)
		return on + Vector3(0.0, 0.0, OFF[posmod(roundi(on.x * 10.0), OFF.size())]) if on.y - on.x < 0.6 else on


func _ruin() -> void:
	var ruin: Ruin = Ruin.new()
	var hop: Array = [0.0]               # 抬着的脚，快慢一格最多变多少米
	var deep: Array = [0.0]              # 抬着的脚掌最多扎进石头多少
	var bad: int = 0                     # 变了一成五以上的有几回。好石阶上跑，最多变 0.13
	for s: Array in STEPS:
		for way: int in [1, -1]:
			for run_: bool in [false, true]:
				for k: int in 4:
					_put(s[0], (s[1] if way > 0 else s[2]) - way * (1.0 + k * 0.2), way)
					ruin.room = m.room
					h.figure.soles.ground = ruin
					_hold(PackedStringArray(["right" if way > 0 else "left"] + (["run"] if run_ else [])))
					var what: String = "%s %.0f %s%s 起点 %d" % [s[0], s[1], "跑" if run_ else "走", "右" if way > 0 else "左", k]
					var was: PackedVector2Array = []
					var i: int = 0
					while (h.position.x - (s[2] if way > 0 else s[1])) * way < 0.6 and i < 400 and m.room_id == s[0]:
						_tick()
						var now: PackedVector2Array = []
						for side: int in 2:
							var b: Vector3 = h.figure.bone_at(["toe_R", "toe_L"][side])
							now.append(Vector2(h.position.x + b.x, h.position.y + h.figure.position.y + b.y))
							if was.size() == 4 and i > 20:
								var d: float = (now[side] - 2.0 * was[2 + side] + was[side]).length()
								bad += int(d > 0.15)
								_most(hop, d, what, i)
							if not h.figure.soles._down[side] and i > 20:
								_most(deep, ruin.tread(now[side].x).z + SOLE - now[side].y, what, i)
						was = (was.slice(2) if was.size() == 4 else was) + now
						i += 1
	h.figure.soles.ground = m.room
	ruin.free()
	t.ok(hop[0] < 0.22 and bad < 12, "塌了的石阶，抬着的脚早一点顺着抬过冒出来的石头，不是碰到边才一格蹦起来", [hop, bad])
	t.ok(deep[0] < 0.08, "塌了的石阶，抬着的脚不扎进石头", deep)


## 走着跑着下石阶，走到哪儿都能松手停住：后脚拖在身后，别翻到胯那么高。
func _brake() -> void:
	_cut = [0.0]
	_sunk = [0.0]
	_knee = [0.0]
	var high: Array = [-INF]
	for s: Array in STEPS:
		var way: int = 1 if m.room_id == s[0] and m.room.height(s[1]) > m.room.height(s[2]) or s[0] == "cliff" else -1
		for run: bool in [false, true]:
			for k: int in 7:
				for off: int in [14, 19, 24, 30]:
					_put(s[0], (s[1] if way > 0 else s[2]) + way * (k * 0.3 - 0.4), way)
					_hold(PackedStringArray(["right" if way > 0 else "left"] + (["run"] if run else [])))
					var what: String = "%s %.0f %s 第 %d 个起点 第 %d 格松手" % [s[0], s[1], "跑" if run else "走", k, off]
					for i: int in off + 36:
						if i == off:
							h.pad.fake.clear()
						_measure(1, what)
						if m.room_id != s[0]:
							break
						var hip: float = h.figure.bone_at("hips").y
						_most(high, maxf(h.figure.bone_at("toe_R").y, h.figure.bone_at("toe_L").y) - hip, what, i)
	t.ok(high[0] < -0.22, "下石阶急停，后脚不翻到胯那么高", high)
	t.ok(_cut[0] < 0.03 and _sunk[0] < 0.03, "停的时候脚不伸进石头", [_cut, _sunk])
	t.ok(_knee[0] < 3.0, "停的时候膝盖不往后折", _knee)


func _stand() -> void:
	var off: PackedStringArray = []
	for i: int in 24:
		for face: int in [1, -1]:
			_put("village", 50.65 + i * 0.1, face)
			for s: int in 2:
				var b: Vector3 = h.figure.bone_at(["toe_R", "toe_L"][s])
				var ball: Vector2 = Vector2(h.position.x + b.x, h.position.y + h.figure.position.y + b.y)
				var on: Vector3 = m.room.tread(ball.x)
				var heel: float = ball.x - face * 0.165
				if absf(ball.y - SOLE - on.z) > 0.012 or h.figure.soles.tips[s] > 0.2 or m.room.tread(heel).z > on.z + 0.01 or m.room.tread(ball.x + face * 0.08).z > on.z + 0.01:
					off.append("%.2f%s%s 离石面 %.3f 踮 %.2f" % [h.position.x, "右" if face > 0 else "左", "RL"[s], ball.y - SOLE - on.z, h.figure.soles.tips[s]])
	t.ok(off.is_empty(), "站在石阶上哪儿都行：两只脚都放平，不悬、不顶着上一级", off)


## 石阶上出招、闪、跳，脚别伸进石头。
func _moves() -> void:
	_sunk = [0.0]
	_cut = [0.0]
	_knee = [0.0]
	for x: float in [50.9, 51.4, 51.9, 52.4]:
		for face: int in [1, -1]:
			for k: String in ["attack", "dodge", "jump", "chansi", "fanyao", "liebei", "yishan"]:
				_put("village", x, face)
				h.pad.press(k)
				_measure(100, "%s %.1f %+d" % [k, x, face])
	t.ok(_sunk[0] < 0.03, "石阶上出招，踩着的脚不陷进石头", _sunk)
	t.ok(_cut[0] < 0.03, "石阶上出招，抬着的脚不伸进石头", _cut)
	t.ok(_knee[0] < 3.0, "石阶上出招，膝盖不往后折", _knee)


## 拿着刀上下石阶，刀尖一格挪多少。跑起来那一圈里有两处小臂一格拧半圈，石阶上步子放得慢，画的那格常落在两格中间，插错了刀就乱甩。
func _armed() -> void:
	var worst: Array = [0.0]
	for s: Array in STEPS:
		for way: int in [1, -1]:
			for run: bool in [false, true]:
				for k: int in 6:
					_put(s[0], (s[1] if way > 0 else s[2]) - way * (0.8 - k * 0.13), way)
					h.blade.hold(true)
					h._keep = Nums.SHEATHE
					_hold(PackedStringArray(["right" if way > 0 else "left"] + (["run"] if run else [])))
					var was: Vector2 = Vector2.INF
					for i: int in 45:
						_tick()
						var at: Vector2 = _point() - Vector2(h.position.x, h.position.y)
						if was != Vector2.INF:
							_most(worst, at.distance_to(was), "%s %.0f %s%s 第 %d 个起点" % [s[0], s[1], "跑" if run else "走", "右" if way > 0 else "左", k], i)
						was = at
	t.ok(worst[0] < 0.5, "拿着刀上下石阶，刀不乱甩", worst)
	_turn_lifted()
	_blade()


## 脸朝上坡，刀让着石阶抬着的时候转身、往回扎、往回闪：刀从抬着的地方接着走，不一格从身前翻到身后。
func _turn_lifted() -> void:
	var worst: Array = [0.0]
	for s: Array in STEPS:
		m.enter_room(s[0])
		var way: int = 1 if m.room.height(s[2]) > m.room.height(s[1]) else -1
		for keys: Array in [[], ["down", "attack"], ["dodge"]]:
			for k: int in 5:
				_put(s[0], (s[1] if way > 0 else s[2]) + way * (0.2 + k * 0.25), way)
				h.blade.hold(true)
				h.blade.swap = 1.0
				h._keep = Nums.SHEATHE
				_tick(24)
				var was: Vector2 = _point()
				_hold(PackedStringArray(["left" if way > 0 else "right"] + keys))
				for i: int in 12:
					_tick()
					_most(worst, _point().distance_to(was), "%s %.0f %s 第 %d 个起点" % [s[0], s[1], "转身" if keys.is_empty() else "往回扎" if keys.size() > 1 else "往回闪", k], i)
					was = _point()
	t.ok(worst[0] < 0.7, "刀在石阶上抬着，转身、往回扎、往回闪，不一格翻到身后", worst)


## 刀尖在房间里哪儿。
func _point() -> Vector2:
	var tip: Vector3 = h.figure._sk.get_bone_global_pose(h.figure._hilt) * (Vector3.UP * 1.068)
	return Vector2(h.position.x + tip.x * h.figure.face(), h.position.y + tip.y + h.figure.position.y)


## 手里的刀让着石阶：走上去、站在半道上，刀指着前头；跑下来，刀拖在身后。都不伸进石头里。离石阶远的，胳膊一点不动。
func _blade() -> void:
	var sunk: Array = [0.0]
	for s: Array in STEPS:
		for way: int in [1, -1]:
			for how: String in ["站", "走", "跑"]:
				for k: int in 4:
					_put(s[0], (s[1] if way > 0 else s[2]) + way * ((s[2] - s[1]) * k / 3.0 - (0.5 if k == 0 else 0.0)), way)
					h.blade.hold(true)
					h.blade.swap = 1.0
					h._keep = Nums.SHEATHE
					if how != "站":
						_hold(PackedStringArray(["right" if way > 0 else "left"] + (["run"] if how == "跑" else [])))
					for i: int in 44:
						_tick()
						if m.room_id != s[0]:
							break
						if i < 14:                # 刚摆到半道上，刀还在往上抬
							continue
						var g: Transform3D = h.figure._sk.get_bone_global_pose(h.figure._hilt)
						for j: int in range(2, 9):
							var p: Vector3 = g * (Vector3.UP * 1.068 * j / 8.0)
							_most(sunk, m.room.tread(h.position.x + h.figure.position.x + p.x * h.figure.face()).z - h.position.y - h.figure.position.y - p.y, "%s %.0f %s%s 第 %d 个起点" % [s[0], s[1], how, "右" if way > 0 else "左", k], i)
	t.ok(sunk[0] < 0.05, "拿着刀上下石阶，刀不伸进石头里", sunk)
	_put("village", 44.0, 1)
	h.blade.hold(true)
	h.blade.swap = 1.0
	_tick(20)
	t.ok(h.figure._tilt == Vector3.ZERO and h.figure._shown_rot[h.figure._hand].is_equal_approx(h.figure._rot[h.figure._hand]), "平地上不抬刀", h.figure._tilt)


func _flat() -> void:
	_put("village", 44.0, 1)
	_hold(PackedStringArray(["right"]))
	var same: bool = true
	for i: int in 60:
		_tick()
		same = same and h.figure._shown_pos == h.figure._pos and h.figure._shown_rot == h.figure._rot
	t.ok(same, "附近没有石阶，腿一点不动")


func _roll() -> void:
	var worst: Array = [0.0]
	for c: Array in [["fanyao", 44, 72], ["fanyao", 20, 32], ["chansi", 84, 100], ["attack", 10, 30]]:
		for at: int in range(c[1], c[2], 3):
			_break_off(worst, c[0], at, false, "dodge")
			_break_off(worst, c[0], at, true, "dodge")
	t.ok(worst[0] < 42.0, "招断开往前闪、往回闪，头朝下的也一样，人都是接着翻过去、转过去，不是一格掉头", worst)
	worst = [0.0]
	for c: Array in [["dodge", 10, 20], ["up+attack", 28, 42], ["attack", 24, 40]]:
		for at: int in range(c[1], c[2], 3):
			_break_off(worst, c[0], at, true, "attack")
	t.ok(worst[0] < 36.0, "闪着、跳着、上一刀还没收完，掉头就砍，身子也是转过去的，不是一格换成新姿势", worst)


## 出了 first，第 at 格按 then（back = 往回），接下来身子一格最多转多少度。
func _break_off(worst: Array, first: String, at: int, back: bool, then: String) -> void:
	_put("village", 44.0, 1)
	for k: String in first.split("+"):
		h.pad.fake[k] = true
		h.pad.press(k)
	_tick()
	h.pad.fake.clear()
	_tick(at - 1)
	if back:
		h.pad.fake["left"] = true
		h.pad.press("left")
	h.pad.press(then)
	var was: float = _bow()
	for i: int in 24:
		_tick()
		_most(worst, absf(rad_to_deg(angle_difference(was, _bow()))), "%s 第 %d 格%s按 %s" % [first, at, "往回" if back else "往前", then], i)
		was = _bow()


## 身子在屏幕上往哪边倒，弧度。
func _bow() -> float:
	var up: Vector3 = h.figure.bone_at("head") - h.figure.bone_at("hips")
	return atan2(up.x, up.y)


## 从平地上起手：lead 是第几格按什么，到第 at 格改按 then。
func _cut_in(lead: Dictionary, at: int, then: String) -> String:
	_put("grey", -6.0, 1)
	h.blade.hold(true)
	for i: int in at:
		if lead.has(i):
			_hold(String(lead[i]).split("+"))
		_tick()
	_hold(then.split("+"))
	return "%s，第 %d 格按 %s" % [lead, at, then]


## 招出到一半掉头，转过去的那几格：脚尖不朝后，手和脚也不一格换到老远去。每条隔两格断一回，断三回。
func _about_face() -> void:
	var twist: Array = [0.0]
	var leap: Array = [0.0]
	for c: Array in [
			[{0: "jump"}, 12, "left+attack"], [{0: "jump", 8: "dodge"}, 30, "left+attack"], [{0: "jump", 10: "down+attack"}, 18, "left+attack"], [{0: "jump", 8: "attack", 24: "attack"}, 18, "left+dodge"],
			[{0: "dodge"}, 2, "left+up+attack"], [{0: "right+run", 14: "attack"}, 12, "left+up+attack"], [{0: "fanyao"}, 48, "left+dodge"], [{0: "chuanzhen"}, 78, "left+dodge"],
			[{0: "up+attack"}, 18, "left+up+attack"], [{0: "up+attack"}, 30, "left+dodge"], [{0: "up+attack", 24: "attack", 34: "attack"}, 42, "left"]]:
		for at: int in range(c[1], c[1] + 6, 2):
			var what: String = _cut_in(c[0], at, c[2])
			var was: PackedVector2Array = _spots()
			for i: int in 16:
				_tick()
				var now: PackedVector2Array = _spots()
				_most(leap, _far(was, now), what, i)
				_most(twist, maxf(_twist("R"), _twist("L")), what, i)
				was = now
	t.ok(twist[0] < 110.0, "招出到一半掉头，脚尖不朝后", twist)
	t.ok(leap[0] < 1.0, "招出到一半掉头，手和脚都不一格换到老远去", leap)


## 缠丝正踢着腿，往前闪、往回闪：那条腿收下来，不从头顶上甩过去。
func _kick() -> void:
	var over: Array = [-1.0]
	for at: int in range(76, 86):
		for way: String in ["right+dodge", "left+dodge"]:
			var what: String = _cut_in({0: "chansi"}, at, way)
			for i: int in 8:
				_tick()
				_most(over, maxf(h.figure.bone_at("foot_R").y, h.figure.bone_at("foot_L").y) - h.figure.bone_at("head").y, what, i)
	t.ok(over[0] < 0.0, "缠丝踢着腿就闪，腿不从头顶上甩过去", over)


## 快落地的时候影穿，掠完了正按着反方向：人转过去落地，刀跟着走，不一格抡半圈。
func _skim() -> void:
	var swing: Array = [0.0]
	for at: int in [43, 48, 53]:
		var what: String = _cut_in({0: "jump", 42: "right+dodge"}, at, "left")
		var was: Vector2 = _spots()[4]
		for i: int in 16:
			_tick()
			_most(swing, was.distance_to(_spots()[4]), what, i)
			was = _spots()[4]
	t.ok(swing[0] < 0.6, "快落地时影穿，掠完就掉头，刀不一格抡半圈", swing)


## 半空里的样子还没揉完就落了地：离地近的那只脚先伸下去踩住，身子再慢慢蹲，人站到地上了脚不还悬着。
## 刚转身又按回原来那边、转到一半落地的，刀还指着身后：从那儿转回来，不一格甩到身前。空中出着招落地的，腿正收着，头两格来得及伸。
func _touchdown() -> void:
	var swing: Array = [0.0]
	var hang: Array = [0.0]
	var late: Array = [0.0]
	for lead: Dictionary in [{0: "jump"}, {0: "right+run", 20: "right+run+jump"}]:
		var up: int = lead.keys().max()
		for at: int in range(36, 44):
			for gap: int in [5, 7, 8]:
				var what: String = _cut_in(lead.merged({up + at - gap: "left"}), up + at, "right")
				_landed(what, swing, hang, 2)
	for c: Array in [[{0: "jump", 11: "attack"}, 25], [{0: "jump", 17: "attack"}, 25], [{0: "jump", 23: "attack"}, 37], [{0: "jump"}, 35]]:
		_landed(_cut_in(c[0], c[1], "attack"), [9.0], late, 3)
	t.ok(swing[0] < 1.0, "半空里刚转身又按回来，正好落地，刀不一格甩到对面", swing)
	t.ok(hang[0] < 0.04, "半空里刚转身又按回来，正好落地，脚跟着踩到地上，不悬着", hang)
	t.ok(late[0] < 0.08, "空中出着招就落了地，头两格腿伸下来，第三格脚踩到地上", late)


## 落到地上：刀尖跟着胯走，一格最多挪多少，记进 swing；从落地第 from 格起，鞋底最多离地多高，记进 hang。
func _landed(what: String, swing: Array, hang: Array, from: int) -> void:
	var down: int = 0
	var was: Vector2 = _reach()
	for i: int in 40:
		_tick()
		down += int(h.is_on_floor() and h._vy <= 0.0)
		if down > 0:
			_most(swing, _reach().distance_to(was), what, down)
		if down >= from:
			_most(hang, -_deep(), what, down)
		if down > 8:
			break
		was = _reach()


## 跳下来还蹲着就出招、架刀：身子是两条腿撑起来的，不一格弹起来；脚还踩在原处，不扎进地里，也不悬着。
func _spring() -> void:
	var up: Array = [0.0]
	var off: Array = [0.0]
	for lead: Dictionary in [{0: "jump"}, {0: "right", 20: "right+jump"}]:
		for at: int in range(lead.keys().max() + 42, lead.keys().max() + 56):
			for then: String in ["attack", "up+attack", "parry"]:
				var what: String = _cut_in(lead, at, then)
				var was: float = _hips()
				for i: int in 12:
					_tick()
					if not h.is_on_floor():
						break
					_most(up, _hips() - was, what, i)
					_most(off, absf(_deep()), what, i)
					was = _hips()
	t.ok(up[1] is String and up[0] < 0.07, "跳下来还蹲着就出招、架刀，身子是腿撑起来的，不一格弹起来", up)
	t.ok(off[1] is String and off[0] < 0.05, "跳下来还蹲着就出招、架刀，脚还踩在地上", off)


## 刀尖在胯的哪一边、多远。
func _reach() -> Vector2:
	var hips: Vector3 = h.figure.bone_at("hips")
	return _spots()[4] - Vector2(h.position.x + hips.x, h.position.y + h.figure.position.y + hips.y)


## 走着、跑着从台子边上出去，往下落的头几格，手和脚都不一格换个地方。
func _ledge() -> void:
	_put("grey", -6.0, 1)
	var ledge: StaticBody3D = _slab(8.0)
	ledge.position = Vector3(-10.0, 2.75, 0.0)
	await t.ticks(2)
	var leap: Array = [0.0]
	for how: String in ["right", "right+run"]:
		for k: int in 9:
			h.pad.fake.clear()
			h.reset(Vector2(-10.0 + k * 0.14, 3.0), 1)
			_tick(5)
			_hold(how.split("+"))
			var was: PackedVector2Array = _spots()
			var out: int = 0                         # 出去几格了
			while out < 12 and h.position.x < 0.0:
				_tick()
				out += int(not h.is_on_floor())
				var now: PackedVector2Array = _spots()
				if out > 0:
					_most(leap, _far(was, now), "%s，第 %d 个起点" % [how, k], out)
				was = now
	var dug: Array = [0.0]
	for at: int in range(1, 40):                     # 掉下去的半道上出一招，落到地上：起跳那块地早在头顶上了，脚照样不扎进眼前的地里
		h.pad.fake.clear()
		h.reset(Vector2(-6.4, 3.0), 1)
		_tick(5)
		_hold(["right"])
		for i: int in 90:
			if h._air_n == at:
				h.pad.press("attack")
			_tick()
			if h.position.y < 0.01:
				_most(dug, _deep(), "掉下去第 %d 格出招" % at, i)
	ledge.free()
	t.ok(leap[1] is String and leap[0] < 0.45, "走着、跑着从台子边上出去，手和脚都不一格换个地方", leap)
	t.ok(dug[1] is String and dug[0] < 0.03, "从高处掉下来，半道上出招，落地脚不扎进地里", dug)


## 一块半米厚的板，摆在哪儿自己定。
func _slab(wide: float) -> StaticBody3D:
	var b: StaticBody3D = StaticBody3D.new()
	var c: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(wide, 0.5, 4.0)
	c.shape = box
	b.add_child(c)
	m.room.add_child(b)
	return b


## 顶离头顶不到一米，跳起来头就碰着了：画着的他接着从最高点往下落，胯不一格掉下去一大截，两只脚也不扎进起跳的地里。半空里掉头又反悔的、出了招的都一样。
func _low_roof() -> void:
	_put("grey", -6.0, 1)
	var roof: StaticBody3D = _slab(30.0)
	var drop: Array = [0.0]
	var deep: Array = [0.0]
	var tops: Array[float] = []
	for high: float in [0.1, 0.42, 0.7]:
		roof.position = Vector3(-4.0, Nums.BODY.y + high + 0.25, 0.0)
		await t.ticks(2)
		var top: float = 0.0
		for lead: Dictionary in [{0: "jump"}, {0: "right+run", 20: "right+run+jump"}, {0: "jump", 2: "left"}, {0: "jump", 2: "left", 7: "right"}, {0: "jump", 3: "attack"}, {0: "up+attack"}]:
			var what: String = "顶离头 %.2f 米，%s" % [high, _cut_in(lead, lead.keys().max(), lead[lead.keys().max()])]
			var was: float = _hips()
			for i: int in 50:
				_tick()
				top = maxf(top, h.position.y)
				_most(drop, was - _hips(), what, i)
				_most(deep, _deep() - h.position.y, what, i)
				was = _hips()
		tops.append(snappedf(top - high, 0.01))
	roof.free()
	t.ok(tops.all(func(d: float) -> bool: return absf(d) < 0.02) and drop[0] < 0.16 and deep[0] < 0.03, "顶低的地方起跳，头碰着顶，人不一格掉下去，腿不扎进地里", [tops, drop, deep])


## 胯在房间里多高。
func _hips() -> float:
	return h.position.y + h.figure.position.y + h.figure.bone_at("hips").y


## 跑、跳、闪随手乱接，表里没有正好接得上的那一格的地方：刚起跳就闪，快落地才闪、才回头，落地就跳、跳起来又闪，闪着起跳。
## 身子不一格跳到别处去，脚不从地里带过去。离地不到十二厘米才闪的，贴着地闪出去，不悬着；半空闪完，从直起身子的头一格放起，不漏格。
func _mash() -> void:
	const LEAP: Dictionary = {0: "right+run", 14: "right+run+jump"}
	var pop: Array = [0.0]
	var deep: Array = [0.0]
	var hang: PackedStringArray = []
	for c: Array in [
			[{0: "jump"}, 1, 9, ["right+dodge", "left+dodge"]], [LEAP, 15, 24, ["right+run+dodge", "left+dodge"]], [LEAP, 53, 60, ["right+run+dodge", "left+run"]],
			[{0: "jump", 38: "left"}, 41, 44, ["right+dodge", "left+dodge"]], [LEAP.merged({52: "left+run"}), 55, 58, ["right+dodge", "left+dodge"]],
			[LEAP.merged({60: "right+run+jump"}), 61, 67, ["right+run+dodge"]], [{0: "left+dodge"}, 14, 23, ["right+run+jump"]]]:
		for at: int in range(c[1], c[2]):
			for then: String in c[3]:
				var what: String = _cut_in(c[0], at, then)
				var low: bool = "dodge" in then and h.loco.flying and h.position.y < 0.12
				var was: Array[PackedVector2Array] = [_body()]
				for i: int in 26:
					var glided: bool = h.loco.hovering() and not h.is_on_floor()
					_tick()
					was.append(_body())
					_most(deep, _deep() - h.position.y, what, i)
					if i > 1:
						_most(pop, _pop(was.slice(i - 2)), what, i - 1)
					if low and i < 12 and not h.is_on_floor() or glided and h.loco.flying and h.loco.id != h.loco.at("掠落", 0):
						hang.append("%s，过了 %d 格" % [what, i])
	t.ok(pop[0] < 0.18, "跑、跳、闪随手乱接，身子不一格跳到别处去", pop)
	t.ok(deep[0] < 0.03, "跑、跳、闪随手乱接，脚不从地里带过去", deep)
	t.ok(hang.is_empty(), "快落地才闪，贴着地闪出去；半空闪完，从直起身子的头一格放起", hang)


## 跑着松手急停；跳起来落住了，人还蹲着就走、就跑；半空里按着方向，落地接着走：脚踩稳了、往前迈，都不贴着地往回退；往前迈的那只脚抬起来，不拖着脚尖蹭。
func _lag() -> void:
	var skid: Array = [0.0]
	var back: Array = [0.0]
	var drag: Array = [0.0]
	for n: int in range(40, 80):
		_put("grey", -8.0, 1)
		_hold(["right", "run"])
		_tick(n)
		h.pad.fake.clear()
		_retreat(skid, [0.0], 16, "跑了 %d 格急停" % n, 0.1)
	for c: Array in [["right", 2, 9], ["right+run", 2, 9], ["right", -14, -12]]:
		for n: int in range(c[1], c[2]):
			_put("grey", -8.0, 1)
			_hold(["jump"])
			_tick(2)
			h.pad.fake.clear()
			for i: int in 60:
				if h.is_on_floor():
					break
				if n < 0 and i == 40 + n:
					_hold(String(c[0]).split("+"))
				_tick()
			if n > 0:
				_tick(n)
				_hold(String(c[0]).split("+"))
			_retreat(back, drag, 14, "落地%s %s" % ["以前按着" if n < 0 else " %d 格按" % n, c[0]], -9.0)
	t.ok(skid[0] < 0.025, "急停，踩在前头的那只脚不往回溜", skid)
	t.ok(back[0] < 0.05, "落地接着走跑，后面那只脚不贴着地往后退", back)
	t.ok(drag[0] < 0.3, "落地接着走跑，后面那只脚抬起来往前迈，不拖着脚尖", drag)


## 急停停到哪一格都行，又走、又跑；闪出去还没站稳就走、就跑；跑着松了“跑”改走：迈步的那只脚先提起来再往前带，脚尖不贴着地蹭过去。
func _scrape() -> void:
	var drag: Array = [0.0]
	for go: String in ["right", "right+run"]:
		for n: int in range(1, 31):
			_put("grey", -12.0, 1)
			_hold(["right", "run"])
			_tick(40 + n * 7 % 36)
			h.pad.fake.clear()
			_tick(n)
			_hold(go.split("+"))
			_retreat([0.0], drag, 26, "急停到第 %d 格又按 %s" % [n, go], -9.0)
		for n: int in range(8, 30):
			_put("grey", -12.0, 1)
			_hold(["right", "dodge"] if n % 2 == 0 else ["right", "run", "dodge"])
			_tick(1)
			h.pad.fake.clear()
			_tick(n)
			_hold(go.split("+"))
			_retreat([0.0], drag, 26, "闪了 %d 格按 %s" % [n, go], -9.0)
	for n: int in range(40, 76):
		_put("grey", -12.0, 1)
		_hold(["right", "run"])
		_tick(n)
		h.pad.fake.erase("run")
		_retreat([0.0], drag, 26, "跑了 %d 格改走" % n, -9.0)
	t.ok(drag[0] < 0.15, "停到一半、闪完、跑着改走，迈步的那只脚不拖着脚尖蹭", drag)


## 往下放 n 格。back = 鞋底离地不到五厘米的时候，脚腕往回退了多少米，只看比人站的点往前 lead 米以上的脚；
## drag = 脚尖那一点贴着地（不到一厘米）一连往前蹭了多少米。刹住和闪出去的时候身后那只脚本来就拖着，那几格不算。
func _retreat(back: Array, drag: Array, n: int, what: String, lead: float) -> void:
	var f: Node3D = h.figure
	var far: Array[float] = [-INF, -INF]
	var was: Array[float] = [NAN, NAN]
	var sum: Array[float] = [0.0, 0.0]
	for i: int in n:
		_tick()
		for s: int in 2:
			var who: String = "%s，%s脚" % [what, "右左"[s]]
			var foot: float = f.bone_at("foot_" + "RL"[s]).x
			var low: float = f._lowest(s, f._global(f._leg[s][2]), f._global(f._leg[s][3])) + f.position.y
			far[s] = maxf(far[s], h.position.x + foot) if low < 0.05 and foot > lead else -INF
			if far[s] > -INF:
				_most(back, far[s] - h.position.x - foot, who, i)
			var tip: Vector3 = f._global(f._leg[s][3]) * f._under[s][2]
			if tip.y + f.position.y > 0.01 or h.loco.clip()[0] in ["刹R", "刹L", "影穿", "影穿左"]:
				was[s] = NAN
				sum[s] = 0.0
				continue
			sum[s] += maxf(h.position.x + tip.x * f.face() - was[s], 0.0) if not is_nan(was[s]) else 0.0
			was[s] = h.position.x + tip.x * f.face()
			_most(drag, sum[s], "%s（%s）" % [who, h.loco.clip()[0]], i)


## 两条腿、胸口、头在画面上哪儿，照人站的那个点算；末了一个是人离地多高。
func _body() -> PackedVector2Array:
	var out: PackedVector2Array = []
	for b: String in ["shin_R", "foot_R", "shin_L", "foot_L", "chest", "head"]:
		var at: Vector3 = h.figure.bone_at(b)
		out.append(Vector2(at.x, at.y + h.figure.position.y))
	out.append(Vector2(0.0, h.position.y))
	return out


## 挨着的四格，中间那一下跳了多远，平均几米：跟着前一下、后一下的势头走，或者在两样中间，都不算跳。
## 两条腿对调着能对上的也算对上：全黑的影子，看不出哪条是哪条。身子照人站的点算、照房间算，取小的：起跳、落地那一格，人自己就要变快慢。
func _pop(p: Array[PackedVector2Array]) -> float:
	var least: float = INF
	for how: int in 16:
		var sum: float = 0.0
		for i: int in 6:
			var at: PackedVector2Array = []
			for k: int in 4:
				var swap: bool = i < 4 and k != 1 and how >> [0, 0, 1, 2][k] & 1 == 1
				at.append(p[k][(i + 2) % 4 if swap else i] + (p[k][6] if how > 7 else Vector2.ZERO))
			var go: Vector2 = at[2] - at[1]
			sum += go.distance_to(Geometry2D.get_closest_point_to_segment(go, at[1] - at[0], at[3] - at[2]))
		least = minf(least, sum / 6.0)
	return least


## 两只手、两只脚、刀尖在房间里的哪儿。
func _spots() -> PackedVector2Array:
	var o: Vector2 = Vector2(h.position.x, h.position.y + h.figure.position.y)
	var out: PackedVector2Array = []
	for b: String in ["hand_R", "hand_L", "foot_R", "foot_L"]:
		var at: Vector3 = h.figure.bone_at(b)
		out.append(o + Vector2(at.x, at.y))
	var tip: Vector3 = h.figure._global(h.figure._hilt) * (Vector3.UP * h.figure.BLADE)
	out.append(o + Vector2(tip.x * h.figure.face(), tip.y))
	return out


## 一格里，手、脚最多挪了多远。左右两只对调了的不算：全黑的影子，看不出哪只是哪只。
func _far(was: PackedVector2Array, now: PackedVector2Array) -> float:
	var far: float = 0.0
	for s: int in [0, 2]:
		far = maxf(far, minf(maxf(was[s].distance_to(now[s]), was[s + 1].distance_to(now[s + 1])), maxf(was[s].distance_to(now[s + 1]), was[s + 1].distance_to(now[s]))))
	return far


## 脚尖跟膝盖弯的那一边，绕着小腿差多少度。腿快伸直了的，说不上膝盖朝哪边，不算。
func _twist(side: String) -> float:
	var hip: Vector3 = h.figure.bone_at("thigh_" + side)
	var knee: Vector3 = h.figure.bone_at("shin_" + side)
	var foot: Vector3 = h.figure.bone_at("foot_" + side)
	var shin: Vector3 = knee.direction_to(foot)
	var bend: Vector3 = (knee - hip).slide(hip.direction_to(foot))
	var toe: Vector3 = (h.figure.bone_at("toe_" + side) - foot).slide(shin)
	if bend.length() < 0.07 or bend.slide(shin).length() < 0.03 or toe.length() < 0.04:
		return 0.0
	return rad_to_deg(bend.slide(shin).angle_to(toe))


## 跑着、走着、闪着、上一刀还没收完就出招，往前、掉头都试：抬着的那只脚从身子底下带过去，脚尖是朝下的，半道不许扎进地里。
## 动作自己踩低的那两厘米多（劈完收脚）不算。
func _scuff() -> void:
	var worst: Array = [0.0]
	for c: Array in [["right+run", 16, 52, 6], ["right", 28, 56, 6], ["dodge", 4, 16, 4], ["down+attack", 30, 36, 3]]:
		for at: int in range(c[1], c[2], c[3]):
			for back: bool in [false, true]:
				for then: String in ["attack", "parry", "liebei", "yishan"]:
					_put("grey", -6.0, 1)
					_hold(String(c[0]).split("+"))
					_tick()
					if not "right" in c[0]:
						h.pad.fake.clear()
					_tick(at - 1)
					h.pad.fake.clear()
					if back:
						h.pad.fake["left"] = true
						h.pad.press("left")
					h.pad.press(then)
					for i: int in 12:
						_tick()
						if h.figure.on_ground:
							_most(worst, _deep(), "%s 第 %d 格%s按 %s" % [c[0], at, "往回" if back else "往前", then], i)
	t.ok(worst[0] < 0.03, "跑着、闪着出招，掉头出招，带过去的那只脚不扎进地里", worst)


## 鞋底最低的那点比平地低多少米。骨架自己站直的时候，脚跟、脚掌、脚尖平贴着地：看那三个点现在到哪了。
func _deep() -> float:
	var sk: Skeleton3D = h.figure._sk
	var low: float = INF
	for side: String in ["R", "L"]:
		var foot: int = sk.find_bone("foot_" + side)
		var toe: int = sk.find_bone("toe_" + side)
		var ball: Vector3 = sk.get_bone_global_rest(toe).origin * Vector3(1.0, 0.0, 1.0)
		var ahead: Vector3 = (sk.get_bone_global_rest(foot).origin * Vector3(1.0, 0.0, 1.0)).direction_to(ball)
		for p: Array in [[foot, ball - ahead * 0.165], [toe, ball], [toe, ball + ahead * 0.08]]:
			low = minf(low, (sk.get_bone_global_pose(p[0]) * sk.get_bone_global_rest(p[0]).affine_inverse() * (p[1] as Vector3)).y)
	return -low - h.figure.position.y


## 动作数据里每一格，脚尖跟脚掌折了多少度：再怎么踮脚，也就七八十度。平地上的招，脚尖也不扎进地里。
func _toes() -> void:
	var worst: Array = [0.0]
	var dug: Array = [0.0]
	var pos: Array[Vector3] = h.figure._pos.duplicate()
	var rot: Array[Quaternion] = h.figure._rot.duplicate()
	for f: int in h.figure.frames():
		h.figure.read(f, pos, rot)
		for l: PackedInt32Array in h.figure._leg:
			_most(worst, rad_to_deg((rot[l[3]] * Vector3.UP).angle_to(Vector3.UP)), "", f)
	t.ok(worst[0] < 85.0, "哪一段动作里，脚尖都不折到脚后跟那头去", worst)
	var sk: Skeleton3D = h.figure._sk
	for id: String in h.moves.ids():
		var mv: Dictionary = h.moves.get_move(id)
		if id.begins_with("loco") or mv.has("sill"):          # 走跑跳、翻窗，脚底下不是同一块平地
			continue
		for i: int in int(mv["n"]):
			h.figure.read(int(mv["start"]) + i, pos, rot)
			var g: Array[Transform3D] = h.figure._globals(pos, rot)
			for l: PackedInt32Array in h.figure._leg:
				var toe: Vector3 = sk.get_bone_global_rest(l[3]).origin * Vector3(1.0, 0.0, 1.0)
				var tip: Vector3 = toe + (sk.get_bone_global_rest(l[2]).origin * Vector3(1.0, 0.0, 1.0)).direction_to(toe) * 0.08
				_most(dug, -(g[l[3]] * sk.get_bone_global_rest(l[3]).affine_inverse() * tip).y, id, i)
	t.ok(dug[0] < 0.025, "哪一招里，脚尖都不扎进地里", dug)
