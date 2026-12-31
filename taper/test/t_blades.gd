extends RefCounted
## 每一招：真的按键放出来，砍得到木桩，每一段都在表里写的那几格打到，放完能站回来。

const Keys: GDScript = preload("res://core/keys.gd")

var t: Node
var h: CharacterBody3D
var post: Node3D


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	post = t.get_tree().get_first_node_in_group("foe")
	_table()
	await _one(["attack"], "pi")
	await _one(["up", "attack"], "jinghong")
	await _one(["down", "attack"], "chuanlin")
	for id: String in h.moves.SKILLS:
		if id != "huizhen":
			await _one([id], id)
	await _combo()
	await _run_cut()
	await _air()
	await _through()
	await _guard()
	await _leave_midair()
	await _no_leap()
	await _again()


## 招式表、按键表对得上：该有的都有，没有多出来的。
func _table() -> void:
	var want: Array[String] = ["pijie", "liaojie", "cijie", "pi_back", "jingyun",
		"guard", "guard_back", "guard_took", "guard_stay", "draw", "sheathe", "vault", "vault_back", "lamp", "wake",
		"up_out", "up_in", "down_out", "down_in", "parry_break", "hurt", "hurt_on", "hurt_air", "hurt_on_air", "loco", "loco_back"]
	want.append_array(h.moves.HOW.keys())
	want.append_array(Array(h.moves.SKILLS))
	want.sort()
	var got: Array[String] = h.moves.ids()
	got.sort()
	t.ok(got == want, "招式表里就是这些招，不多不少", got)
	for id: String in h.moves.SKILLS:
		t.ok(id in Keys.actions(), "%s有键" % _title(id))
	for a: String in ["jianzhu", "yaozhu"]:
		t.ok(not a in Keys.actions(), "不要的招也没留着键")


func _title(id: String) -> String:
	return h.moves.get_move(id)["title"]


## 站在木桩左边 far 米，脸朝它。
func _stand(far: float) -> void:
	await t.put(post.position.x - far)
	h.hits_log.clear()
	h.move_log.clear()


func _hits(id: String) -> PackedInt32Array:
	var out: PackedInt32Array = []
	for r: Array in h.hits_log:
		if r[0] == id:
			out.append(r[1])
	return out


func _wait_idle(most: int = 400) -> int:
	var n: int = 0
	while n < most and (not h.mv.is_empty() or h.stop > 0 or not h.is_on_floor()):
		await t.ticks(1)
		n += 1
	return n


## 单放一招：每一段都打到，而且打到的那格在这一段开着的格数里。
func _one(keys: Array, id: String) -> void:
	await _stand(1.2)
	for k: String in keys:
		t.hold(k)
	await t.ticks(2)
	t.release()
	t.ok(h.mv.get("id", "") == id, _title(id) + "按得出来", h.mv.get("id", "没出招"))
	var n: int = await _wait_idle()
	t.ok(n < 400, _title(id) + "放得完", n)
	_on_time(id)
	t.ok(absf(h.position.z) < 0.001 and h.is_on_floor(), _title(id) + "放完站在地上")


func _on_time(id: String) -> void:
	var hits: Array = h.moves.get_move(id)["hits"]
	var got: PackedInt32Array = _hits(id)
	var want: PackedInt32Array = []
	var fits: bool = got.size() == hits.size()
	for i: int in hits.size():
		var a: int = int(hits[i]["t"])
		want.append(a)
		fits = fits and got[i] >= a and got[i] < a + int(hits[i]["n"])
	t.ok(fits, "%s每一段都打到，开在 %s" % [_title(id), str(want)], got)


## J J J：劈、撩、刺，三下都打到。快慢、怎么接、刀走哪儿在 t_slash.gd。
func _combo() -> void:
	await _stand(1.2)
	for i: int in 45:
		await t.tap("attack")
		await t.ticks(3)
		if "ci" in h.move_log:
			break
	t.ok(h.move_log == PackedStringArray(["pi", "liao", "ci"]), "连按 J 是劈、撩、刺", h.move_log)
	await _wait_idle()
	for id: String in h.moves.SLASH:
		_on_time(id)


func _run_cut() -> void:
	await _stand(4.6)
	t.hold("right")
	t.hold("run")
	await t.ticks(32)
	t.hold("attack")
	await t.ticks(2)
	t.release()
	t.ok("lueying" in h.move_log, "跑着 J 是掠影", h.move_log)
	await _wait_idle()
	_on_time("lueying")


func _air() -> void:
	await _stand(1.1)
	await t.tap("jump")
	await t.ticks(20)
	await t.tap("attack")
	await t.ticks(8)
	await t.tap("attack")
	await _wait_idle()
	_on_time("tayun")

	await _stand(1.1)
	t.hold("up")
	await t.tap("attack")
	t.release("up")
	for i: int in 14:
		await t.ticks(2)
		await t.tap("attack")
	await _wait_idle()
	t.ok(h.move_log.slice(0, 2) == PackedStringArray(["jinghong", "jingyun"]) and _hits("jingyun").size() == 2, "惊鸿接踏云两刀都打到", h.hits_log)

	await _stand(1.6)
	await t.tap("jump")
	await t.ticks(14)
	t.hold("down")
	await t.tap("attack")
	t.release("down")
	await _wait_idle()
	t.ok(_hits("duanyue").size() == 1, "断岳落地打到", h.hits_log)


## 影穿过木桩，马上 J：回马，砍身后。
func _through() -> void:
	await _stand(0.7)
	await t.tap("dodge")
	await t.ticks(9)
	await t.tap("attack")
	await t.ticks(4)
	t.ok("huima" in h.move_log, "闪过木桩再 J 是回马", h.move_log)
	await _wait_idle()
	_on_time("huima")
	t.ok(h.facing == -1, "回马收完脸朝木桩")


## 架刀、架住以后反击、回针。
func _guard() -> void:
	await _stand(0.95)
	await t.tap("huizhen")
	post.poke(h.position.x)
	var near: float = INF
	for i: int in 34:
		await t.ticks(1)
		if h.mv.get("id", "") == "huizhen" and h.mt >= 8 and h.mt <= 31:
			near = minf(near, _off_face())
	t.ok(near > 0.17 and near < 1.0, "回针举着刀等的那半秒，刀斜在身前，不挨着脸", near)
	await _wait_idle()
	await t.ticks(70)
	t.ok(_hits("huizhen").is_empty(), "回针没等到就不还手", _hits("huizhen"))

	await _stand(0.95)
	post.poke(h.position.x)
	await t.ticks(24)
	await t.tap("huizhen")
	await _wait_idle()
	_on_time("huizhen")
	await t.ticks(60)

	await _stand(0.95)
	post.poke(h.position.x)
	await t.ticks(32)
	await t.tap("parry")
	await t.ticks(10)
	await t.tap("attack")
	await _wait_idle()
	t.ok(_hits("chuanlin").size() == 1, "架住以后 J 是反击", h.hits_log)
	await t.ticks(60)


## 从侧面看，刀离头的正中间几米。
func _off_face() -> float:
	var blade: Transform3D = h.figure.blade()
	var from: Vector3 = blade.origin
	var to: Vector3 = blade * (Vector3.UP * h.figure.BLADE)
	var head: Vector3 = h.figure.bone_at("head")
	var c: Vector2 = Vector2(h.position.x + head.x, h.position.y + h.figure.position.y + head.y + 0.1)
	return c.distance_to(Geometry2D.get_closest_point_to_segment(c, Vector2(from.x, from.y), Vector2(to.x, to.y)))


## 翻鹞翻到半空按影穿：从那么高的地方闪出去，不是一格掉到地上；半空里挨打的框跟着抬高。
func _leave_midair() -> void:
	await _stand(1.2)
	await t.tap("fanyao")
	for i: int in 120:
		if h._lift > 0.8 and h.stop == 0:
			break
		await t.ticks(1)
	var up: float = h._lift
	t.ok(up > 0.8 and absf(h.hurt_rect().position.y - h.position.y - up) < 0.001, "翻鹞半空里挨打的框抬高了", up)
	await t.tap("dodge")
	t.ok(h.position.y > 0.6, "翻鹞半空影穿，从半空闪出去", h.position.y)
	await t.ticks(60)
	t.ok(h.is_on_floor(), "闪完落回地上")


## 人在半空里换动作，画着的人不许蹿：腰那根骨头一格最多动三成米。
func _no_leap() -> void:
	for c: Array in [["fanyao", 60, "dodge"], ["chansi", 93, "dodge"], ["jinghong", 32, "dodge"], ["tayun", 14, "dodge"], ["duanyue", 0, ""]]:
		var id: String = c[0]
		await _stand(6.0)
		if id in ["tayun", "duanyue"]:
			await t.tap("jump")
			await t.ticks(15)
		if id == "jinghong":
			t.hold("up")
		if id == "duanyue":
			t.hold("down")
		var was: float = _hip()
		var most: float = 0.0
		await t.tap(id if id in h.moves.SKILLS else "attack")
		var there: bool = h.mv.get("id", "") == id
		var at: int = 0
		for i: int in int(c[1]) + 10:
			if i == int(c[1]):
				was = _hip() if i > 0 else was
				there = there and not h.mv.is_empty()
				at = h.mt + 1
				if c[2] != "":
					await t.tap(c[2])
			else:
				await t.ticks(1)
			if i >= int(c[1]):
				most = maxf(most, absf(_hip() - was))
				was = _hip()
		t.ok(there and most < 0.3, "%s放到第 %d 格%s，人不蹿" % [_title(id), at, {"dodge": "按闪", "": ""}[c[2]]], most)


func _hip() -> float:
	return h.position.y + h.figure.position.y + h.figure.bone_at("hips").y


## 招放到一半重来：一闪收招要转身、翻鹞人在半空，都不能带到重来以后。
func _again() -> void:
	for id: String in ["yishan", "fanyao"]:
		await _stand(1.2)
		await t.tap(id)
		for i: int in 120:
			if h._lift > 0.8 if id == "fanyao" else h.mt >= int(h.moves.get_move(id)["turn"]) and not h.mv.is_empty():
				break
			await t.ticks(1)
		t.ok(not h.mv.is_empty(), "%s正放着" % _title(id), h.mt)
		h.reset(Vector2(-2.0, 0.0))
		t.ok(h.facing == 1 and h.position == Vector3(-2.0, 0.0, 0.0), "%s放到一半重来，脸朝右、站在地上" % _title(id), [h.facing, h.position])
	await t.ticks(20)
