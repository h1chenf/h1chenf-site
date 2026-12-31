extends RefCounted
## 从石阶换房间：按上，转过身背对镜头走进去；按下，转过来冲着镜头走出去；到了那头，从石阶上来、下来，侧过身站住。
## 站着、走着、跑着、拿着刀，脸朝哪边都一样：一格一格接得上，踩着的脚不滑，背着的刀斜挎着、不竖起来拖在两腿中间。
## 亮起来按什么都能马上走开。一共多久，跟走到头换房间一样。

const Nums: GDScript = preload("res://hero/nums.gd")
const WAYS: Array[Array] = [["village", 36.9, "up"], ["village", 75.9, "up"], ["upper", 20.9, "down"], ["upper", 59.9, "down"]]          ## 四处：[哪间, 石阶正中, 按什么]
const WINDOW: Array = ["village", 10.1, "up"]          ## 街上那扇亮着的窗：按上翻回修锁铺，也是转过身走过去
const TURNED: int = 10               ## 按下去到这一格，身子差不多转过去了，画面还没黑透

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.set_physics_process(false)
	h.pad.ghost = true
	_there()
	_halfway()
	_off_center()
	_break_off()
	_cut_back()
	_busy()
	h.pad.ghost = false
	h.pad.fake.clear()
	m.set_physics_process(true)
	m.enter_room("grey")
	await t.put(0.0)


func _tick(n: int = 1) -> void:
	for i: int in n:
		h.pad.poll()
		m.tick()


func _hold(keys: Array) -> void:
	h.pad.fake.clear()
	for k: String in keys:
		h.pad.fake[k] = true
		h.pad.press(k)


## 到这一处石阶跟前，离正中 off 米，脸朝 face。
func _put(w: Array, off: float, face: int) -> void:
	h.pad.fake.clear()
	while m._door >= 0:                  # 上一回的黑场先走完
		_tick()
	if m.room_id != w[0]:
		m.enter_room(w[0])
		for f: Node3D in m.foes():
			f.queue_free()
	h.reset(Vector2(w[1] + off, m.room.height(w[1] + off)), face)
	_tick(4)


## 在这儿按一下，走完剩下的黑场，停在换过来的那一格。
func _go(key: String) -> void:
	_hold([key])
	_tick()
	h.pad.fake.clear()
	_tick(m.DOOR[0])


## 身子转到哪儿了：1 = 背对镜头，-1 = 正对镜头，0 = 侧着。
func _turned() -> float:
	var r: Vector3 = h.figure.bone_at("uarm_R")
	var l: Vector3 = h.figure.bone_at("uarm_L")
	var d: float = (r.x - l.x) * h.figure.face()
	return d / Vector2(d, r.z - l.z).length()


## 头、两只手、两只脚、刀尖在房间里的哪儿。
func _spots() -> PackedVector3Array:
	var o: Vector3 = Vector3(h.position.x, h.position.y + h.figure.position.y, 0.0)
	var out: PackedVector3Array = []
	for b: String in ["head", "hand_R", "hand_L", "toe_R", "toe_L"]:
		out.append(o + h.figure.bone_at(b))
	var tip: Vector3 = h.figure._global(h.figure._hilt) * (Vector3.UP * h.figure.BLADE)
	out.append(o + Vector3(tip.x * h.figure.face(), tip.y, tip.z))
	return out


func _most(top: Array, v: float, what: String, i: int) -> void:
	if v > top[0]:
		top.assign([snappedf(v, 0.001), what, i])


## 四处石阶，两边都从站着、走着、跑着按下去；站着、跑着的，刀在手里再各来一遍。
func _there() -> void:
	var jump: Array = [0.0]              # 一格里，哪一点最多挪了多远：走着、跑着的本来就快，另算
	var rush: Array = [0.0]
	var tip: Array = [0.0]               # 刀尖一格最多挪多远。跑着的刀拖在身后，要从身前绕过来，另算
	var sweep: Array = [0.0]
	var slip: Array = [0.0]              # 踩着的脚一格最多滑多远
	var low: float = 9.0                 # 背着的刀，刀尖最低离地多高
	var least: float = 1.0               # 到第 TURNED 格转过去几成
	var bad: Array = []
	var long: PackedInt32Array = []
	for w: Array in WAYS:
		for face: int in [1, -1]:
			for how: String in ["站", "走", "跑", "拿刀站", "拿刀跑"]:
				var what: String = "%s %.0f 朝%s %s着" % [w[0], w[1], "右" if face > 0 else "左", how]
				var runs: bool = how.ends_with("跑")
				var moves: bool = runs or how == "走"
				var armed: bool = how.begins_with("拿刀")
				_put(w, -face * (2.4 if runs else 0.8 if moves else 0.0), face)
				if armed:
					h.blade.hold(true)
					h.blade.swap = 1.0
					h._keep = Nums.SHEATHE
					_tick(20)
				if moves:
					_hold(["right" if face > 0 else "left"] + (["run"] if runs else []))
					for i: int in 60:
						_tick()
						if absf(h.position.x - w[1]) < 0.3:
							break
				var from: float = h.position.x + m.room.origin.x
				_hold([w[2]])
				var was: PackedVector3Array = _spots()
				var all: int = 0
				for i: int in m.DOOR[0] + m.DOOR[1] + m.DOOR[2] + 26:
					_tick()
					h.pad.fake.clear()
					var now: PackedVector3Array = _spots()
					if m._door >= 0:
						all += 1
					if m._door == m.DOOR[0]:          # 这一格换过来了
						if m.room_id == w[0]:
							bad.append(what + " 没换过去")
						was = now
						continue
					for k: int in 5:
						_most(jump if not moves or m._door < 0 or m._door > m.DOOR[0] else rush, was[k].distance_to(now[k]), what, i)
					if h.blade.part == "":            # 到了以后自己把刀收回背上的，不算
						_most(sweep if moves and i < m.DOOR[0] else tip, was[5].distance_to(now[5]), what, i)
					for k: int in [3, 4]:
						if (not moves or i > m.DOOR[0]) and maxf(was[k].y, now[k].y) - h.position.y < 0.019:
							_most(slip, Vector2(was[k].x, was[k].z).distance_to(Vector2(now[k].x, now[k].z)), what, i)
					if not armed and h._by == "rest":
						low = minf(low, now[5].y - h.position.y)
					if i == TURNED:
						least = minf(least, _turned() * (1.0 if w[2] == "up" else -1.0))
						if m._black.color.a > 0.8:
							bad.append(what + " 还没转过去就黑透了")
					was = now
				long.append(all)
				if h._by != "loco" or h.loco.clip()[0] != "idle" or absf(_turned()) > 0.35 or h.facing != face:
					bad.append(what + " 到了没侧过身站好")
				if absf(h.position.x + m.room.origin.x - from) > 0.6:
					bad.append(what + " 左右挪了 %.2f 米" % (h.position.x + m.room.origin.x - from))
				if armed and not h.blade.held and h.blade.part == "":
					bad.append(what + " 刀没跟过来")
	t.ok(bad.is_empty(), "四处石阶，站着、走着、跑着、拿着刀按，都过得去，到了侧过身站好", bad)
	t.ok(least > 0.9, "画面还看得见的时候，身子已经转过去了", least)
	t.ok(jump[0] < 0.16, "头、手、脚一格一格接得上", jump)
	t.ok(rush[0] < 0.3, "走着、跑着按下去的也接得上", rush)
	t.ok(tip[0] < 0.3 and sweep[0] < 0.7, "刀尖也是", [tip, sweep])
	t.ok(slip[0] < 0.012, "踩着的脚不滑", slip)
	t.ok(low > 0.4, "背着的刀斜挎着，不竖起来拖在两腿中间", low)
	t.ok(Array(long).all(func(n: int) -> bool: return n == m.DOOR[0] + m.DOOR[1] + m.DOOR[2] - 1), "一共多久没变", long)


## 刀拔到一半、收到一半按下去：接着拔、接着收，边转边走进去。胳膊一下放掉的话，刀两格里从头顶甩到脚边。
func _halfway() -> void:
	var tip: Array = [0.0]
	var bad: Array = []
	for w: Array in WAYS + [WINDOW]:
		for part: String in ["draw", "sheathe"]:
			for walks: bool in [false, true]:
				for k: int in range(6, 48, 6):
					var what: String = "%s %.0f %s着%s到第 %d 格" % [w[0], w[1], "走" if walks else "站", "拔" if part == "draw" else "收", k]
					_put(w, -0.8 if walks else 0.0, 1)
					if part == "sheathe":
						h.blade.hold(true)
						h.blade.swap = 1.0
					h._keep = 0 if part == "sheathe" else Nums.SHEATHE
					if walks:
						_hold(["right"])
					h.blade.go(part)
					_tick(k)
					_hold([w[2]])
					var was: Vector3 = _spots()[5]
					for i: int in m.DOOR[0] - 1:
						_tick()
						h.pad.fake.clear()
						if i == 0 and (m._door < 0 or h.blade.part != part):
							bad.append(what)
						var now: Vector3 = _spots()[5]
						_most(tip, was.distance_to(now), what, i)
						was = now
	t.ok(bad.is_empty(), "刀拔到一半、收到一半按上、按下，转过身走进去，胳膊接着拔、接着收", bad)
	t.ok(tip[0] < 0.7, "刀不从头顶一下甩到脚边", tip)


## 站在石阶边上按的，也从石阶正中那一段走出来，不从栏杆柱子里穿出来。
func _off_center() -> void:
	var far: float = 0.0
	for w: Array in WAYS:
		for off: float in [-1.05, 1.05]:
			_put(w, off, 1)
			_go(w[2])
			far = maxf(far, absf(h.position.x + m.room.origin.x - (w[1] + (0.0 if w[0] == "village" else 16.0))))
			_tick(4)
			t.ok(m.room_id != w[0] and h.is_on_floor(), "站在石阶边上按，也过得去，脚踩着地", [w, off])
	t.ok(far <= m.GAP + 0.01, "从石阶正中那一段走出来", far)


## 亮起来以后，按什么都能马上走开，不用等他侧过身。
func _break_off() -> void:
	var w: Array = WAYS[0]
	for key: String in ["right", "left", "jump", "attack", "dodge", "parry"]:
		_put(w, 0.0, 1)
		_go(w[2])
		_tick(m.DOOR[1] + 6)
		var x: float = h.position.x
		_hold([key])
		_tick(1)
		if not key in ["right", "left"]:
			h.pad.fake.clear()
		_tick(9)
		var gone: bool = {"right": h.position.x > x + 0.05, "left": h.figure.face() < 0 or h.loco.turning() < 99 or h.position.x < x, "jump": h.position.y > m.room.height(h.position.x) + 0.3,
			"attack": h.mv.get("id", "") == "pi", "dodge": h.dodge_t >= 0, "parry": h._by == "guard"}[key]
		t.ok(gone, "刚从石阶上来就按 %s，马上听" % key, [h._by, h._still_t, h.position.x - x])


## 刚从石阶出来，身子还没侧过来就往回砍：人原地转过去，不横着跳开。
func _cut_back() -> void:
	var jump: Array = [0.0]
	for w: Array in WAYS:
		for face: int in [1, -1]:
			for k: int in [1, 5, 9, 14, 20]:
				_put(w, 0.0, face)
				_go(w[2])
				_tick(m.DOOR[1] + k)
				var was: Vector3 = _spots()[0]
				_hold(["left" if face > 0 else "right", "attack"])
				for i: int in 5:
					_tick()
					var now: Vector3 = _spots()[0]
					_most(jump, absf(was.x - now.x), "%s %.0f 朝%s 第 %d 格" % [w[0], w[1], "右" if face > 0 else "左", k], i)
					was = now
				t.ok(h.mv.get("id", "").begins_with("pi") and h.facing == -face, "刚从石阶出来就往回砍，转过去砍", [h.mv.get("id", ""), h.facing])
	t.ok(jump[0] < 0.2, "往回砍，人不横着跳开", jump)


## 正闪着、架着刀按的，来不及转身，照样换得过去。
func _busy() -> void:
	for key: String in ["dodge", "parry"]:
		_put(WAYS[0], 0.0, 1)
		_hold([key])
		_tick(3)
		_go("up")
		_tick(m.DOOR[1] + m.DOOR[2] + 40)
		t.ok(m.room_id == "upper" and h._by == "loco" and h.is_on_floor(), "%s 到一半按上，照样过得去" % key, [m.room_id, h._by])
