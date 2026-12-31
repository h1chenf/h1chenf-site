extends RefCounted
## 刀什么时候背在背上、什么时候在手里：没事背着，有敌人冲他来就自己拔，都不打了过一会儿自己收；背着就出招、架刀，手过右肩直接拔出来。
## 拔、收只换右胳膊，脚下该走走、该跑跑；刀尖不乱甩、不扎地。换动作那一下身子不跳、脚不蹭。
## 背着的时候，柄和环不挨着头：连上了，剪影里像拖着条长辫子。

const Nums: GDScript = preload("res://hero/nums.gd")
const ARMS: PackedStringArray = ["shoulder_R", "uarm_R", "farm_R", "hand_R", "sword", "shoulder_L", "uarm_L", "farm_L", "hand_L"]

var t: Node
var h: CharacterBody3D
var foe: Node3D


## 假对手：木桩站得远远的，要它打就算正打着。hit = 这一格砍过来的。
class Rival extends "res://foes/post.gd":
	var on: bool = false
	var hit: Array = []                  # 每一格砍过来的框，写法见 foe.gd

	func fighting() -> bool:
		return on

	func step() -> void:
		pass

	func attacks() -> Array[Dictionary]:
		var out: Array[Dictionary] = []
		out.assign(hit)
		return out


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	_data()
	_braid()
	foe = Rival.new()
	foe.position.x = 40.0
	t.main.room.add_child(foe)
	await _rest()
	await _rival()
	await _meet()
	await _change_mind()
	await _about_turn()
	await _midway()
	await _broken()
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


## 这一格的刀，和背上的刀顺着自己蹿了 slide 米的那个位置差多少：[几米, 几度]。
func _off(g: Array[Transform3D], slide: float) -> Array[float]:
	var fig: Node3D = h.figure
	var back: Transform3D = Transform3D(Basis(g[fig._spine].basis.get_rotation_quaternion() * fig._to_chest), g[fig._chest].origin)
	var want: Transform3D = fig._slid(back * fig._carry, slide)
	var got: Transform3D = g[fig._hilt]
	return [want.origin.distance_to(got.origin), rad_to_deg(want.basis.get_rotation_quaternion().angle_to(got.basis.get_rotation_quaternion()))]


func _data() -> void:
	var m: RefCounted = h.moves
	for id: String in ["pi_back", "guard_back", "draw", "sheathe"]:
		var c: Dictionary = m.get_move(id)
		var k: int = maxi(int(c["grab"]), int(c["drop"]))
		var d: Array[float] = _off(_pose(int(c["start"]) + k), c["slide"])
		t.ok(k > 0 and d[0] < 0.012 and d[1] < 6.0 and c["slide"] >= h.figure.GRIP, "%s：手搭上（放开）刀柄那一格，刀正好在背上" % id, [k, d, c["slide"]])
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


## 模型上归 who 这几根骨头管的点：[哪根骨头, 在它自己看来在哪]。身子、手、刀是分开的几块网格，刀不算；
## 站直时比 low 低的不算：那是领子底下那一圈，跟肩膀一样高，黑的叠黑的。
func _skin(who: PackedStringArray, low: float) -> Array[Array]:
	var sk: Skeleton3D = h.figure._sk
	var out: Array[Array] = []
	for body: MeshInstance3D in sk.find_children("*", "MeshInstance3D", true, false):
		if body.skin == null or body.name == "m_sword":
			continue
		for part: int in body.mesh.get_surface_count():
			var a: Array = body.mesh.surface_get_arrays(part)
			var points: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
			var each: int = bones.size() / points.size()
			for i: int in points.size():
				var most: int = 0
				for k: int in each:
					if weights[i * each + k] > weights[i * each + most]:
						most = k
				var bind: int = bones[i * each + most]
				var b: int = body.skin.get_bind_bone(bind)
				if b < 0:
					b = sk.find_bone(body.skin.get_bind_name(bind))
				if sk.get_bone_name(b) in who and points[i].y > low:
					out.append([b, body.skin.get_bind_pose(bind) * points[i]])
	return out


## 空着手的那一整套，每一格从侧面看：柄和环离头、脖子多远。站、走、跑的时候中间要透着光；掉头、影穿一晃而过，也不许碰上。踩着地的时候，刀尖不扎进地里去。
func _braid() -> void:
	var fig: Node3D = h.figure
	var skin: Array[Array] = _skin(["head", "neck"], 1.48)
	t.ok(skin.size() > 100, "量得到头和脖子", skin.size())
	var gap: Dictionary[bool, float] = {true: INF, false: INF}
	var low: float = INF
	var where: Array[String] = ["", "", ""]
	var kept: Array = [fig.up, fig.on_ground, fig.hitch, fig._tall]
	fig.up = 0.0
	fig.hitch = 0.0
	for i: int in h.loco.clips.size():
		var c: Array = h.loco.clips[i]
		var calm: bool = c[0] in ["idle", "walk", "run"]
		fig.on_ground = not h.loco._sky.has(i)
		for k: int in range(0, int(c[2]), 6 if c[0] == "idle" else 2):
			var g: Array[Transform3D] = _pose(h.moves.loco_back + int(c[1]) + k)
			fig._tall = fig._aback(g[fig._spine])
			var s: Transform3D = fig._on_back(g[fig._chest], g[fig._spine])
			for p: Array in skin:
				var at: Vector3 = g[p[0]] * p[1]
				var ring: Vector3 = s * Vector3(0.0, -0.185, 0.0)
				var guard: Vector3 = s * Vector3(0.0, 0.088, 0.0)
				var d: float = Geometry2D.get_closest_point_to_segment(Vector2(at.x, at.y), Vector2(ring.x, ring.y), Vector2(guard.x, guard.y)).distance_to(Vector2(at.x, at.y)) - 0.015
				if d < gap[calm]:
					gap[calm] = d
					where[int(calm)] = "%s %d" % [c[0], k]
			var tip: float = (s * (Vector3.UP * fig.BLADE)).y
			if fig.on_ground and tip < low:
				low = tip
				where[2] = "%s %d" % [c[0], k]
	fig.up = kept[0]
	fig.on_ground = kept[1]
	fig.hitch = kept[2]
	fig._tall = kept[3]
	t.ok(gap[true] > 0.05, "背着刀站、走、跑，头和刀柄之间透着光", [gap[true], where[1]])
	t.ok(gap[false] > 0.0, "背着刀掉头、影穿、跳，柄和环都不碰头、脖子", [gap[false], where[0]])
	t.ok(low > -0.08, "背着刀急停转身，刀尖不往地里扎", [low, where[2]])


# ---------------- 什么时候拔、什么时候收 ----------------

## 刀现在离背上那个位置几米。
func _apart() -> float:
	var sk: Skeleton3D = h.figure._sk
	return h.figure._on_back(sk.get_bone_global_pose(h.figure._chest), sk.get_bone_global_pose(h.figure._spine)).origin.distance_to(sk.get_bone_global_pose(h.figure._hilt).origin)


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


## 刀在胸口看来在哪。
func _on_chest() -> Vector3:
	var sk: Skeleton3D = h.figure._sk
	return (sk.get_bone_global_pose(h.figure._chest).affine_inverse() * sk.get_bone_global_pose(h.figure._hilt)).origin


## 手伸到肩后，刀自己蹿一截迎上来；收好松了手，再落下去。一格一格接得上，不会一下从背上跳进手里、从手里跳回背上。
func _meet() -> void:
	for draw: bool in [true, false]:
		await t.put(-6.0)
		h.blade.held = not draw
		h._keep = 0
		foe.on = draw
		await t.ticks(2)
		var was: Vector3 = _on_chest()
		var had: bool = h.blade.held
		var jump: float = 0.0
		var step: float = 0.0
		for i: int in 130:
			await t.ticks(1)
			var now: Vector3 = _on_chest()
			if h.blade.held != had:
				jump = now.distance_to(was)
			elif not h.blade.held:
				step = maxf(step, now.distance_to(was))
			had = h.blade.held
			was = now
		foe.on = false
		t.ok(had == draw and jump > 0.0 and jump < 0.05, "%s，刀不从%s" % (["拔刀", "背上一下跳进手里"] if draw else ["收刀", "手里一下跳回背上"]), jump)
		t.ok(step > 0.005 and step < 0.05, "%s，刀在背上一点一点%s" % (["拔刀", "蹿上来"] if draw else ["收好了", "落下去"]), step)
		await t.ticks(20)
		t.ok(h.blade.held or h.blade.hitch == 0.0, "落到底了", h.blade.hitch)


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


## 拔到一半、收到一半掉头走：手和刀从屏幕上原来的地方接着走，刀尖不从头顶甩过去，刀不离手；转过去了接着拔完、收完。
func _about_turn() -> void:
	var m: Node3D = t.main
	await t.put(0.0)
	m.set_physics_process(false)
	h.pad.ghost = true
	var tip: Array = [0.0]
	var off: Array = [0.0]
	var blink: Array = [0.0]                                 # 右手一格蹦出去、下一格又回来，来回最多多远
	var bad: Array = []
	for c: Array in [["draw", [], ["left"]], ["draw", ["right"], ["left"]], ["draw_run", ["right", "run"], ["left", "run"]],
			["sheathe", [], ["left"]], ["sheathe", ["right"], ["left"]], ["sheathe_run", ["right", "run"], ["left", "run"]]]:
		var draw: bool = c[0].begins_with("draw")
		for k: int in range(2, 64, 4):
			var what: String = "%s %s第 %d 格掉头" % [c[0], "走着，" if c[1] == ["right"] else "", k]
			_keys([])
			h.reset(Vector2.ZERO, 1)
			if not draw:
				h.blade.hold(true)
				h.blade.swap = 1.0
			h._keep = Nums.SHEATHE
			_run(4)
			_keys(c[1])
			_run(12 if not c[1].is_empty() else 0)
			if not draw:
				h._keep = 0
			h.blade.go(c[0])
			while h.blade.part != "" and h.blade.k < k:
				_run(1)
			_keys(c[2])
			var seen: Callable = func() -> Vector2: return Vector2(h.position.x + _tip().x, _tip().y)          # 画面里的刀尖
			var was: Vector2 = seen.call()
			var hands: Array[Vector2] = []
			var n: int = 0
			while (h.blade.part != "" or n < 40) and n < 160:
				_run(1)
				n += 1
				var hand: Vector3 = h.figure.bone_at("hand_R")
				hands.append(Vector2(h.position.x + hand.x, hand.y))
				var now: Vector2 = seen.call()
				if was.distance_to(now) > tip[0]:
					tip = [was.distance_to(now), what, n]
				was = now
				var apart: float = h.figure.bone_at("hand_R").distance_to(h.figure.bone_at("sword"))
				if h.blade.held and apart > off[0]:
					off = [apart, what, n]
			for i: int in range(2, hands.size()):
				var out: Vector2 = hands[i - 1] - hands[i - 2]
				var back: Vector2 = hands[i] - hands[i - 1]
				var far: float = minf(out.length(), back.length())
				if far > blink[0] and out.normalized().dot(back.normalized()) < -0.5:
					blink = [far, what, i]
			if n == 160 or h.blade.held != draw or h.facing != -1:
				bad.append([what, n, h.blade.held, h.facing])
	_keys([])
	h.pad.ghost = false
	m.set_physics_process(true)
	t.ok(tip[0] < 0.7, "拔到一半、收到一半掉头，刀尖不从头顶甩过去", tip)
	t.ok(off[0] < 0.1, "刀没离开手", off)
	t.ok(blink[0] < 0.1, "松手那一格，右胳膊不甩到身前闪一下", blink)
	t.ok(bad.is_empty(), "转过去了，接着拔完、收完", bad)


func _run(n: int) -> void:
	for i: int in n:
		h.pad.poll()
		t.main.tick()


func _keys(what: Array) -> void:
	h.pad.fake.clear()
	for k: String in what:
		h.pad.fake[k] = true
		h.pad.press(k)


## 侧面看刀指着哪边（弧度）：0 = 身前，正的 = 往上抬。
func _way() -> float:
	var y: Vector3 = h.figure._sk.get_bone_global_pose(h.figure._hilt).basis.y
	return atan2(y.y, y.x)


## 拔（收）到第 k 格，按一下 a，走 n 格。量：[刀尖来回多转了几度, 刀尖一格最多挪几米, 刀柄一格最多挪几米, 刀进身子最多几米, 刀柄最低多高]。
func _cut_in(part: String, k: int, a: String, n: int) -> Array[float]:
	await t.put(-6.0)
	foe.on = part == "draw"
	if part == "sheathe":
		h.blade.held = true
		h._keep = 0
	for w: int in 100:
		await t.ticks(1)
		if h.blade.part == part and h.blade.k >= k:
			break
	var out: Array[float] = [0.0, 0.0, 0.0, 0.0, INF]
	var way: float = _way()
	var tip: Vector3 = _tip()
	var hilt: Vector3 = h.figure.bone_at("sword")
	var turned: float = 0.0
	t.hold(a)
	var i: int = 0
	while i < n:
		await t.ticks(1)
		if h.blade.part == "":              # 按到了：从这一格量起
			i += 1
			var d: float = angle_difference(way, _way())
			turned += d
			out[0] += absf(d)
			out[1] = maxf(out[1], tip.distance_to(_tip()))
			out[2] = maxf(out[2], hilt.distance_to(h.figure.bone_at("sword")))
			out[3] = maxf(out[3], _into())
			out[4] = minf(out[4], h.figure.bone_at("sword").y)
		if i == 1:
			t.release()
		way = _way()
		tip = _tip()
		hilt = h.figure.bone_at("sword")
	out[0] = rad_to_deg(out[0] - absf(turned))
	return out


## 拔到一半、收到一半，刀还在肩后、头顶上就按了：攻击就从那儿直接举起来砍，架刀就从那儿直接递到身前，都不先绕到前头、掉到腰上再回来。
func _midway() -> void:
	for part: String in ["draw", "sheathe"]:
		var name: String = "拔" if part == "draw" else "收"
		var cut: Array[float] = [0.0, 0.0, 0.0, 0.0, INF]
		var block: Array[float] = [0.0, 0.0, 0.0, 0.0, INF]
		var ids: PackedStringArray = []
		for k: int in range(15, 38, 3) if part == "draw" else range(14, 49, 5):
			for a: String in ["attack", "parry"]:
				var got: Array[float] = await _cut_in(part, k, a, 7 if a == "attack" else 4)
				var worst: Array[float] = cut if a == "attack" else block
				for i: int in 4:
					worst[i] = maxf(worst[i], got[i])
				worst[4] = minf(worst[4], got[4])
				if a == "attack" and not h.mv.get("id", "") in ids:
					ids.append(h.mv.get("id", ""))
		t.ok(ids == PackedStringArray(["pi"]), "%s到一半按攻击，都是劈" % name, ids)
		t.ok(cut[0] < 20.0 and cut[1] < 0.8, "%s到一半按攻击，刀直接举起来，不先翻到身前" % name, cut)
		t.ok(block[2] < 0.35 and block[4] > 1.15, "%s到一半按架刀，刀直接递到身前，不先掉下去" % name, block)
		t.ok(maxf(cut[3], block[3]) < 0.04, "%s到一半按攻击、架刀，刀不从身子里穿" % name, [cut[3], block[3]])
	foe.on = true
	var off: float = 0.0
	for k: int in [20, 27, 34, 41]:                          # 跑着、刀拖在身后，一松手就砍
		await t.put(-10.0)
		h.blade.held = true
		t.hold("right")
		t.hold("run")
		await t.ticks(k)
		t.release()
		t.hold("attack")
		for i: int in 30:
			await t.ticks(1)
			if h.mv.get("id", "") == "pi" and h.mt == 8:
				break
		t.release()
		var made: Vector3 = _pose(int(h.mv["start"]) + h.mt)[h.figure._hilt].basis.y
		off = maxf(off, rad_to_deg(absf(angle_difference(_way(), atan2(made.y, made.x)))))
	t.ok(off < 1.0, "跑着松手就砍，砍到的那一格刀已经摆到位", off)
	foe.on = false


## 架重招被打开：不管刀拔到哪儿了，都不从自己身子里穿过去。
func _broken() -> void:
	var deep: float = 0.0
	for held: bool in [false, true]:
		for k: int in range(1, 6):
			await t.put(-6.0)
			h.blade.held = held
			await t.ticks(2)
			t.hold("parry")
			await t.ticks(k)
			t.release()
			foe.hit = [{"id": "%s%d" % [held, k], "rect": Rect2(h.position.x - 1.0, -1.0, 2.0, 4.0), "dmg": 1, "heavy": true, "from_x": h.position.x + h.facing}]
			await t.ticks(1)
			foe.hit = []
			t.ok(h.hurt_t > 0 and h._broken, "架重招，架不住")
			for i: int in 8:
				deep = maxf(deep, _into())
				await t.ticks(1)
	t.ok(deep < 0.06, "架重招被打开，刀不穿身子", deep)


## 刀进身子多深：腰、肚子、胸、头各当一根粗棍子量。
func _into() -> float:
	var sk: Skeleton3D = h.figure._sk
	var at: Callable = func(n: String) -> Vector3: return sk.get_bone_global_pose(sk.find_bone(n)).origin
	var up: Callable = func(n: String) -> Vector3: return sk.get_bone_global_pose(sk.find_bone(n)).basis.y.normalized()
	var deep: float = 0.0
	for c: Array in [[at.call("hips"), at.call("spine"), 0.12], [at.call("spine"), at.call("chest"), 0.12], [at.call("chest"), at.call("neck"), 0.10], [at.call("head"), at.call("head") + up.call("head") * 0.12, 0.085]]:
		var q: PackedVector3Array = Geometry3D.get_closest_points_between_segments(at.call("sword") + up.call("sword") * 0.10, at.call("sword") + up.call("sword") * h.figure.BLADE, c[0], c[1])
		deep = maxf(deep, float(c[2]) - q[0].distance_to(q[1]))
	return deep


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
	# 刚蹬起来脚还踩着地；跳起来就掉过头去出招，身子一格就翻过来了：腰都得从原来那么高接着走。一格猛地一变，跟地比、跟正往上冲的身子比都对不上，才是蹿
	for keys: Array in [[], ["attack"], ["left", "attack"], ["left", "down", "attack"], ["left", "parry"], ["left", "dodge"]]:
		var worst: Array = [0.0, 0]
		for at: int in range(0, 40, 3):
			await t.put(-6.0)
			h.blade.held = true
			await t.ticks(2)
			var was: float = _hips()
			var body: float = h.position.y
			var fast: float = 0.0
			t.hold("jump")
			for i: int in at + 10:
				if i == 2:
					t.release()
				if i == at + 2:
					for k: String in keys:
						t.hold(k)
				elif i == at + 5:
					t.release()
				await t.ticks(1)
				var v: float = _hips() - was
				var hop: float = minf(absf(v - fast), absf(v - h.position.y + body))
				if hop > worst[0] and not h.is_on_floor():
					worst = [hop, at, i, h.mv.get("id", h._by)]
				fast = v
				was = _hips()
				body = h.position.y
			t.release()
		t.ok(worst[0] < 0.2, "跳起来%s，腰不会一格蹿高一截" % ("" if keys.is_empty() else "按" + "+".join(PackedStringArray(keys))), worst)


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


func _hips() -> float:
	return h.position.y + h.figure.position.y + h.figure.bone_at("hips").y
