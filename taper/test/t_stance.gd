extends RefCounted
## 战斗架势：什么时候压下去、什么时候松下来；架刀、平砍是不是真从架势里出来、收回架势里；换来换去的时候身子不跳。

const Nums: GDScript = preload("res://hero/nums.gd")

const LOW: float = 0.80              ## 胯低过这个高度，算压着身子；站直的时候是 0.88

var t: Node
var h: CharacterBody3D


## 假对手：木桩站得远远的，要它打就算正打着。
class Rival extends "res://foes/post.gd":
	var on: bool = false

	func fighting() -> bool:
		return on

	func step() -> void:
		pass


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	_data()
	await _calm()
	await _rival()
	await _guard()
	await _took()
	await _go()
	await _away()
	await _smooth()
	await _tread()
	await _back()
	await _air()


# ---------------- 动作数据 ----------------

## 某一段第 k 格里，几个要紧的点在哪。
func _marks(id: String, k: int) -> PackedVector3Array:
	var m: Dictionary = h.moves.get_move(id)
	return h.figure.marks(int(m["start"]) + (k if k >= 0 else int(m["n"]) + k))


func _apart(a: PackedVector3Array, b: PackedVector3Array) -> float:
	var far: float = 0.0
	for i: int in a.size():
		far = maxf(far, a[i].distance_to(b[i]))
	return far


func _data() -> void:
	var hold: PackedVector3Array = _marks("stance", 0)
	t.ok(_apart(hold, _marks("stance", -1)) < 0.002, "架势站着，一圈头尾接得上")
	for id: String in ["stance_in", "stance_guard", "stance_took", "pi", "liao", "ci", "pijie", "liaojie", "cijie", "pizhan", "liaozhan", "cizhan"]:
		var off: float = _apart(hold, _marks(id, -1))
		t.ok(off < 0.02, "%s 放完，正好落回架势" % id, off)
	for id: String in ["stance_guard", "pi", "liao", "ci"]:
		var off: float = _apart(hold, _marks(id, 0))
		t.ok(off < 0.2, "%s 从架势里出来" % id, off)


# ---------------- 什么时候压下去 ----------------

func _hips() -> float:
	return h.figure.bone_at("hips").y


## 旁边没有敌人在打：不摆架势；砍一刀，压着身子停一会儿，再自己站直。
func _calm() -> void:
	await t.put(-6.0)
	var tall: float = _hips()
	await t.ticks(30)
	t.ok(h.stance.part == "" and tall > 0.86, "没人打架，就站直了等着", [h.stance.part, tall])
	await t.tap("attack")
	await t.ticks(int(h.mv["n"]) + 4)
	t.ok(h.mv.is_empty() and h.stance.part == "stance" and _hips() < LOW, "砍完收回架势", [h.stance.part, _hips()])
	await t.ticks(Nums.KEEP_LOW - 20)
	t.ok(h.stance.part == "stance" and not h.stance.easing, "刚砍过，还压着身子")
	await t.ticks(60)
	t.ok(h.stance.part == "" and absf(_hips() - tall) < 0.02, "过一会儿没事，自己站直", [h.stance.part, _hips()])


## 有敌人在打：站着就压下去，它不打了才松；走开就走，停下来又压下去。
func _rival() -> void:
	await t.put(-6.0)
	var foe: Rival = Rival.new()
	foe.position.x = h.position.x + 6.0
	t.main.room.add_child(foe)
	foe.on = true
	await t.ticks(40)
	t.ok(h.stance.part == "stance" and _hips() < LOW, "有敌人在打，站着就压低身子", [h.stance.part, _hips()])
	var x: float = h.position.x
	await t.ticks(120)
	t.ok(h.stance.part == "stance" and absf(h.position.x - x) < 0.001, "站着不动，一直压着", h.position.x - x)
	t.hold("left")
	await t.ticks(42)
	t.release()
	await t.ticks(50)
	t.ok(h.stance.part == "stance" and h.facing == -1 and _hips() < LOW, "停下来又压下去", [h.stance.part, h.facing, _hips()])
	foe.on = false
	await t.ticks(4)
	t.ok(h.stance.easing, "它不打了，松下来")
	foe.on = true
	await t.ticks(2)
	t.ok(not h.stance.easing and h.stance.part != "", "松到一半又打起来，接着压回去")
	foe.on = false
	await t.ticks(60)
	t.ok(h.stance.part == "" and _hips() > 0.86, "站直了", [h.stance.part, _hips()])
	foe.free()


# ---------------- 架刀 ----------------

func _feet() -> PackedVector2Array:
	var out: PackedVector2Array = []
	for nm: String in ["foot_R", "foot_L"]:
		var b: Vector3 = h.figure.bone_at(nm)
		out.append(Vector2(h.position.x + b.x, h.position.y + b.y))
	return out


## 架刀按空了：从架势里举起来，再落回架势，脚不挪。
func _guard() -> void:
	await t.put(-6.0)
	h.stance.go("stance")
	h._take("stance", 0)
	h._keep = 200
	await t.ticks(3)
	var at: PackedVector2Array = _feet()
	var hand: float = h.figure.bone_at("sword").y
	await t.tap("parry")
	await t.ticks(4)
	t.ok(h.stance.part == "stance_guard" and h.figure.bone_at("hand_R").y > hand + 0.05, "按架刀，刀从架势里举起来", [h.stance.part, h.figure.bone_at("hand_R").y - hand])
	var slid: float = 0.0
	for i: int in 60:
		await t.ticks(1)
		var now: PackedVector2Array = _feet()
		slid = maxf(slid, maxf(absf(now[0].x - at[0].x), absf(now[1].x - at[1].x)))
	t.ok(h.stance.part == "stance" and slid < 0.05, "没碰上，刀落回架势，脚没挪地方", [h.stance.part, slid])


## 架住了：手被顶回来，人往后退，还是落回架势；还手的那一刀从架势里出。
func _took() -> void:
	await t.put(-6.0)
	h._keep = 200
	var foe: Rival = Rival.new()
	await t.tap("parry")
	h._parry_ok(foe, Rect2(h.position.x + 0.3, 1.0, 0.3, 0.3))
	foe.free()
	await t.ticks(1)
	t.ok(h.stance.part == "stance_took", "架住了，手被顶回来", h.stance.part)
	while not h._can_parry():
		await t.ticks(1)
	await t.tap("parry")
	var dip: float = INF
	for i: int in 8:
		dip = minf(dip, _tip())
		await t.ticks(1)
	t.ok(h.stance.part == "stance_guard" and dip > 1.5, "刚架住一下又架，刀一直举着，不先落下去", [h.stance.part, dip])
	await t.ticks(60)
	t.ok(h.stance.part == "stance" and _hips() < LOW, "退完落回架势", [h.stance.part, _hips()])
	await t.tap("attack")
	t.ok(h.mv.get("start", -1) == h.moves.get_move(h.mv.get("id", "pi"))["start"], "还手从架势里出", h.mv.get("id", ""))
	await t.ticks(90)


# ---------------- 换来换去 ----------------

## 站在这儿按住方向走 24 格，走出去多远。low = 从架势里走，不然是从站直走。
func _walk_off(way: String, run: bool, low: bool) -> float:
	await t.put(-6.0)
	h._keep = 600 if low else 0
	await t.ticks(30)
	var x: float = h.position.x
	t.hold(way)
	if run:
		t.hold("run")
	await t.ticks(24)
	return absf(h.position.x - x)


## 压着身子不耽误走路：往前、转身、走、跑，都和从站直走一样快。
func _go() -> void:
	for run: bool in [false, true]:
		for way: String in ["right", "left"]:
			var tall: float = await _walk_off(way, run, false)
			var low: float = await _walk_off(way, run, true)
			t.ok(low > tall - 0.05, "从架势里%s%s，不比从站直慢" % ["往前" if way == "right" else "转身", "跑" if run else "走"], [tall, low])


## 压着身子的时候，跳、闪、放技能都马上出得来。
func _away() -> void:
	for a: String in ["jump", "dodge", "yishan"]:
		await t.put(-6.0)
		h.stance.go("stance")
		h._take("stance", 0)
		h._keep = 400
		await t.ticks(4)
		await t.tap(a)
		await t.ticks(4)
		var out: bool = h.position.y > 0.1 if a == "jump" else (h.dodge_t >= 0 if a == "dodge" else h.mv.get("id", "") == a)
		t.ok(out and h.stance.part == "" or h._by != "stance", "压着身子也能马上出：%s" % a, [h.stance.part, h._by])
		await t.ticks(160)
		t.ok(h.stance.part == "stance", "完了又收回架势：%s" % a, h.stance.part)


## 从各种动作收进架势、再走出来，头一格挪不过这么远：换动作那一下人不闪跳。招里转过身的也一样。
func _smooth() -> void:
	const MOST: float = 0.10
	for a: String in ["yishan", "chuanzhen", "chansi", "attack", "parry", "jump"]:
		await t.put(-6.0)
		h._keep = 600
		await t.ticks(20)
		await t.tap(a)
		while h._by != "stance" or h.parry_pose > 0:
			await t.ticks(1)
		var was: Vector3 = _head()
		var far: float = 0.0
		for i: int in 50:
			if i == 30:
				t.hold("right")
			await t.ticks(1)
			far = maxf(far, was.distance_to(_head()))
			was = _head()
		t.release()
		t.ok(far < MOST, "收进架势、再走出来，头不跳：%s" % a, far)


## 换动作的时候：踩着地的脚不贴着地蹭过去，刀尖不扎进地里，身子也不先弹起来再蹲下去。
func _tread() -> void:
	for a: String in ["jump", "dodge", "right", "yishan", "chuanzhen", "huizhen"]:
		await t.put(-6.0)
		h._keep = 600
		await t.ticks(40)
		var low: float = _hips()
		if a == "right":
			t.hold(a)
			t.hold("run")
			await t.ticks(30)
			t.release()
		else:
			await t.tap(a)
		var was: Dictionary = _soles()
		var scrape: float = 0.0
		var tip: float = INF
		var up: float = 0.0
		for i: int in 14 if a in h.moves.SKILLS else 60:
			await t.ticks(1)
			var now: Dictionary = _soles()
			if h._by == "stance" or a in h.moves.SKILLS:
				for s: String in now:
					if now[s].y < 0.024 and was[s].y < 0.024:
						scrape += absf(now[s].x - was[s].x)
				tip = minf(tip, _tip())
				up = maxf(up, _hips() - low)
			was = now
		t.ok(scrape < 0.06, "换动作，脚是迈过去的，不贴着地蹭：%s" % a, scrape)
		t.ok(tip > 0.0, "换动作，刀尖不扎进地里：%s" % a, tip)
		t.ok(up < 0.07, "换动作，身子不先弹起来：%s" % a, up)


## 正打着，别的招打完也直接收回架势，不先站直；没人打的时候照旧放完、站直。
func _back() -> void:
	for a: String in h.moves.SKILLS:
		await t.put(-6.0)
		h._keep = 900
		await t.ticks(30)
		await t.tap(a)
		while not h.mv.is_empty():
			await t.ticks(1)
		var top: float = 0.0
		for i: int in 40:
			await t.ticks(1)
			top = maxf(top, _hips())
		t.ok(h.stance.part == "stance" and top < 0.82, "正打着，%s打完直接收回架势，不站直" % h.moves.get_move(a)["title"], top)
	await t.put(-6.0)
	await t.tap("yishan")
	while not h.mv.is_empty():
		await t.ticks(1)
	t.ok(_hips() > 0.86, "没人打架，招放完就站直了", _hips())


## 半空出招、砍到落地：身子不会有一格蹿高一截又掉回来。
func _air() -> void:
	for keys: Array in [["attack"], ["down", "attack"]]:
		await t.put(-6.0)
		await t.tap("jump")
		await t.ticks(9)
		var last: float = _head().y
		await t.ticks(1)
		var fast: float = _head().y - last
		last = _head().y
		for k: String in keys:
			t.hold(k)
		var worst: float = 0.0
		var id: String = ""
		for i: int in 70:
			await t.ticks(1)
			if i == 2:
				id = h.mv.get("id", "")
				t.release()
			var v: float = _head().y - last
			worst = maxf(worst, absf(v - fast))
			fast = v
			last = _head().y
		var want: String = "duanyue" if "down" in keys else "tayun"
		t.ok(id == want and worst < (0.36 if want == "duanyue" else 0.12), "半空里出%s，人不会一格里蹿高一截" % h.moves.get_move(want)["title"], [id, worst])


func _soles() -> Dictionary:
	var out: Dictionary = {}
	for nm: String in ["toe_R", "toe_L"]:
		var b: Vector3 = h.figure.bone_at(nm)
		out[nm] = Vector2(h.position.x + b.x, h.position.y + b.y)
	return out


func _tip() -> float:
	var b: Transform3D = h.figure._sk.get_bone_global_pose(h.figure._sk.find_bone("sword"))
	return h.position.y + b.origin.y + b.basis.y.normalized().y * h.figure.BLADE


func _head() -> Vector3:
	return h.position + h.figure.position + h.figure.bone_at("head")
