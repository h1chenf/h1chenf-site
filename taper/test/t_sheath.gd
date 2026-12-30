extends RefCounted
## 刀什么时候背在背上、什么时候在手里：没事背着，有敌人冲他来就自己拔，都不打了过一会儿自己收；背着就出招、架刀，手过右肩直接拔出来。
## 拔、收只换右胳膊，脚下该走走、该跑跑；刀尖不乱甩、不扎地。换动作那一下身子不跳、脚不蹭。

const Nums: GDScript = preload("res://hero/nums.gd")
const ARMS: PackedStringArray = ["shoulder_R", "uarm_R", "farm_R", "hand_R", "sword", "shoulder_L", "uarm_L", "farm_L", "hand_L"]

var t: Node
var h: CharacterBody3D
var foe: Node3D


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
	foe = Rival.new()
	foe.position.x = 40.0
	t.main.room.add_child(foe)
	await _rest()
	await _rival()
	await _change_mind()
	await _press()
	await _skills()
	await _steps()
	foe.free()
	await _smooth()
	await _tread()
	await _air()


# ---------------- 动作数据 ----------------

## 第 f 格里每根骨头在哪、朝哪。
func _pose(f: int) -> Array[Transform3D]:
	var fig: Node3D = h.figure
	var p: Array[Vector3] = []
	var r: Array[Quaternion] = []
	p.resize(fig._n)
	r.resize(fig._n)
	fig.read(f, p, r)
	return fig._globals(p, r)


## 这一格的刀和背上那个位置差多少：[几米, 几度]。
func _off(g: Array[Transform3D]) -> Array[float]:
	var want: Transform3D = g[h.figure._chest] * h.figure._carry
	var got: Transform3D = g[h.figure._hilt]
	return [want.origin.distance_to(got.origin), rad_to_deg(want.basis.get_rotation_quaternion().angle_to(got.basis.get_rotation_quaternion()))]


func _data() -> void:
	var m: RefCounted = h.moves
	for id: String in ["pi_back", "guard_back", "draw", "sheathe"]:
		var c: Dictionary = m.get_move(id)
		var k: int = maxi(int(c["grab"]), int(c["drop"]))
		var d: Array[float] = _off(_pose(int(c["start"]) + k))
		t.ok(k > 0 and d[0] < 0.012 and d[1] < 6.0, "%s：手搭上（放开）刀柄那一格，刀正好在背上" % id, [k, d])
	var sk: Skeleton3D = h.figure._sk
	var worst: float = 0.0
	var n: int = int(m.get_move("loco")["n"])
	t.ok(n == int(m.get_move("loco_back")["n"]), "空着手走跑跳的那一套，和拿着刀的一样多格")
	for k: int in range(0, n, 13):
		var a: Array[Transform3D] = _pose(m.loco_start + k)
		var b: Array[Transform3D] = _pose(m.loco_back + k)
		for i: int in a.size():
			if not sk.get_bone_name(i) in ARMS:
				worst = maxf(worst, a[i].origin.distance_to(b[i].origin))
	t.ok(worst < 0.002, "两套的身子、腿一格不差，只有胳膊不一样", worst)


# ---------------- 什么时候拔、什么时候收 ----------------

## 刀现在离背上那个位置几米。
func _apart() -> float:
	var sk: Skeleton3D = h.figure._sk
	return (sk.get_bone_global_pose(h.figure._chest) * h.figure._carry).origin.distance_to(sk.get_bone_global_pose(h.figure._hilt).origin)


func _tip() -> Vector3:
	var b: Transform3D = h.figure._sk.get_bone_global_pose(h.figure._hilt)
	var o: Vector3 = b.origin + b.basis.y.normalized() * h.figure.BLADE
	return Vector3(o.x * h.figure._face, o.y + h.position.y + h.figure.position.y, o.z)


## 没人打架：站、走、跑、跳、闪，刀一直贴在背上。
func _rest() -> void:
	await t.put(-6.0)
	var far: float = 0.0
	var out: PackedStringArray = []
	for a: String in ["", "right", "run", "jump", "dodge", ""]:
		if a in ["right", "run"]:
			t.hold(a)
		elif a != "":
			await t.tap(a)
		else:
			t.release()
		for i: int in 40:
			await t.ticks(1)
			far = maxf(far, _apart())
			if h.blade.held or h.blade.part != "":
				out.append(a)
	t.ok(far < 0.002 and out.is_empty(), "没人打架，站、走、跑、跳、闪，刀都贴在背上", [far, out])


## 有敌人冲他来，站着就自己拔；它不打了，过一会儿自己收。
func _rival() -> void:
	await t.put(-6.0)
	foe.on = true
	var n: int = 0
	while h.blade.part != "" or not h.blade.held:
		await t.ticks(1)
		n += 1
		if n > 100:
			break
	t.ok(h.blade.held and n < 70, "有敌人冲他来，刀自己拔出来", n)
	await t.ticks(Nums.SHEATHE + 60)
	t.ok(h.blade.held and h.blade.part == "", "还在打，刀一直在手里")
	foe.on = false
	await t.ticks(Nums.SHEATHE - 10)
	t.ok(h.blade.held and h.blade.part == "", "刚打完，先不收")
	await t.ticks(int(h.moves.get_move("sheathe")["n"]) + 30)
	t.ok(not h.blade.held and h.blade.part == "" and _apart() < 0.002, "过一会儿没事，自己收回背上", _apart())


## 收到一半又打起来：刀还在手里就直接放回身前；收到一半按了攻击，照样马上出刀。
func _change_mind() -> void:
	for a: String in ["", "attack"]:
		await t.put(-6.0)
		h.blade.held = true
		await t.ticks(1)
		while not h.blade.sheathing():
			await t.ticks(1)
		await t.ticks(20)
		if a == "":
			foe.on = true
			await t.ticks(12)
			t.ok(h.blade.held and h.blade.part == "", "收到一半又打起来，刀放回身前", h.blade.part)
			foe.on = false
		else:
			await t.tap(a)
			t.ok(h.mv.get("id", "") == "pi" and h.blade.held and h.blade.part == "", "收到一半按攻击，马上劈", h.mv.get("id", ""))
			await t.ticks(90)


## 刀背着就按攻击、架刀：和刀在手里一样快。
func _press() -> void:
	var took: PackedInt32Array = []
	for held: bool in [false, true]:
		await t.put(-6.0)
		h.blade.held = held
		await t.ticks(2)
		t.hold("attack")
		var n: int = 0
		while (h.mv.is_empty() or h.mt < 8) and n < 40:
			await t.ticks(1)
			n += 1
		t.release()
		took.append(n)
		t.ok(h.blade.held, "砍出去的时候刀在手里")
		t.ok(h.mv["start"] == h.moves.get_move("pi" if held else "pi_back")["start"], "%s用的是对的那一版" % ("刀在手里" if held else "刀背着"))
		await t.ticks(100)
	t.ok(took[0] == took[1] and took[0] <= 10, "刀背着按攻击，和刀在手里一样快打到", took)
	await t.put(-6.0)
	t.hold("parry")
	await t.ticks(8)
	t.release()
	var hand: Vector3 = h.figure.bone_at("hand_R")
	t.ok(h.blade.held and hand.x > 0.15 and hand.y > 1.2 and _tip().y < hand.y - 0.5, "刀背着按架刀，第六格刀已经挂在身前", [hand, _tip()])
	await t.ticks(60)


## 刀背着放技能：头几格把刀拔出来，之后每一格都和刀在手里放的一样。
func _skills() -> void:
	for a: String in h.moves.SKILLS:
		var seen: Array[PackedVector3Array] = [[], []]
		for held: int in 2:
			await t.put(-6.0)
			h.blade.held = held == 1
			await t.ticks(2)
			t.hold(a)
			for i: int in 24:
				await t.ticks(1)
				if i == 1:
					t.release()
				if h.mt in [15, 18, 20]:
					seen[held].append(_tip())
					seen[held].append(h.figure.bone_at("hand_R"))
			t.ok(h.blade.held and h.blade.part == "", "刀背着放%s，刀拔出来了" % h.moves.get_move(a)["title"], h.blade.part)
		var far: float = 0.0
		for i: int in mini(seen[0].size(), seen[1].size()):
			far = maxf(far, seen[0][i].distance_to(seen[1][i]))
		t.ok(seen[0].size() == 6 and seen[0].size() == seen[1].size() and far < 0.01, "%s：第 15 格起，和刀在手里放的一样" % h.moves.get_move(a)["title"], [seen[0].size(), far])


## 站着、走着、跑着、刚起步，不管踩到哪一步都能拔、能收：脚下不耽误，刀尖一格挪不过这么远，也不扎地。
func _steps() -> void:
	const MOST: float = 0.5
	for how: Array in [[""], ["right"], ["right", "run"]]:
		var name: String = ["站着", "走着", "跑着"][how.size() if how[0] != "" else 0]
		var walked: PackedFloat32Array = []
		var most: float = 0.0
		var low: float = INF
		for at: int in [-1, 8, 30, 37, 44, 51]:              # 走到第几格敌人冲过来；-1 = 没人来
			await t.put(-10.0)
			for k: String in how:
				if k != "":
					t.hold(k)
			foe.on = at == 0
			var was: Vector3 = _tip()
			for i: int in 110:
				if i == at:
					foe.on = true
				await t.ticks(1)
				var now: Vector3 = _tip()
				if h.blade.held:
					most = maxf(most, now.distance_to(was))
					low = minf(low, now.y)
				was = now
			foe.on = false
			walked.append(h.position.x)
		t.ok(most < MOST and most > 0.1, "%s拔刀，刀尖不乱甩" % name, most)
		t.ok(low > 0.0, "%s拔刀，刀尖不扎地" % name, low)
		t.ok(walked.count(walked[0]) == walked.size(), "%s拔刀，脚下一步不耽误" % name, walked)
		most = 0.0
		low = INF
		for at: int in [30, 39, 48, 57]:                     # 走到第几格开始收
			await t.put(-10.0)
			h.blade.held = true
			h._keep = at
			for k: String in how:
				if k != "":
					t.hold(k)
			await t.ticks(at - 5)
			var was: Vector3 = _tip()
			for i: int in 100:
				await t.ticks(1)
				var now: Vector3 = _tip()
				if h.blade.held:
					most = maxf(most, now.distance_to(was))
					low = minf(low, now.y)
				was = now
			t.ok(not h.blade.held, "%s收得回背上" % name)
		t.ok(most < MOST and most > 0.1, "%s收刀，刀尖不乱甩" % name, most)
		t.ok(low > 0.0, "%s收刀，刀尖不扎地" % name, low)
	t.release()


# ---------------- 换来换去 ----------------

## 招打完回到站着、再走出去，头一格挪不过这么远：换动作那一下人不闪跳。招里转过身的也一样。
func _smooth() -> void:
	const MOST: float = 0.10
	for a: String in ["yishan", "chuanzhen", "chansi", "attack", "parry", "jump"]:
		await t.put(-6.0)
		await t.tap(a)
		while h._by != "loco" or h.loco.kind() != "idle":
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
		t.ok(far < MOST, "打完站住、再走出来，头不跳：%s" % a, far)


## 出招的时候：踩着地的脚不贴着地蹭过去，刀尖不扎进地里。刀背着、在手里都一样。穿针、回针编的时候前脚就是贴着地滑出去的，不算。
func _tread() -> void:
	for held: bool in [false, true]:
		for a: String in ["attack", "parry", "yishan", "chuanzhen", "huizhen", "liebei"]:
			await t.put(-6.0)
			h.blade.held = held
			await t.ticks(4)
			await t.tap(a)
			var was: Dictionary = _soles()
			var made: Dictionary = _made()
			var scrape: float = 0.0
			var tip: float = INF
			for i: int in 14:
				await t.ticks(1)
				var now: Dictionary = _soles()
				var own: Dictionary = _made()
				for s: String in now:
					if now[s].y < 0.024 and was[s].y < 0.024:
						scrape += maxf(absf(now[s].x - was[s].x) - absf(own[s].x - made[s].x), 0.0)
				tip = minf(tip, _tip().y)
				was = now
				made = own
			t.ok(scrape < 0.06, "换动作，脚是迈过去的，不贴着地蹭：%s" % a, scrape)
			t.ok(tip > 0.0, "换动作，刀尖不扎进地里：%s" % a, tip)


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


## 动作数据里这一格两只脚本来在哪。
func _made() -> Dictionary:
	if h.mv.is_empty():
		return {"toe_R": Vector2.ZERO, "toe_L": Vector2.ZERO}
	var g: Array[Transform3D] = _pose(int(h.mv["start"]) + h.mt)
	var out: Dictionary = {}
	for nm: String in ["toe_R", "toe_L"]:
		var o: Vector3 = g[h.figure._sk.find_bone(nm)].origin
		out[nm] = Vector2(h.position.x + h.figure._face * o.x, o.y)
	return out


func _head() -> Vector3:
	return h.position + h.figure.position + h.figure.bone_at("head")
