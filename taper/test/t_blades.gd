extends RefCounted
## 每一招新旧两版：真的按键放出来，砍得到木桩，每一段都在表里写的那几格打到，放完能站回来。

const Moves: GDScript = preload("res://hero/moves.gd")

var t: Node
var h: CharacterBody3D
var post: Node3D


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	post = t.get_tree().get_first_node_in_group("foe")
	var was: Dictionary = h.moves.use.duplicate()
	for ver: String in ["old", "new"]:
		for id: String in h.moves.judged():
			h.moves.use[id] = ver
		var n: String = Moves.VER[ver]
		await _one(["attack"], "duanshui", n + "断水")
		await _one(["up", "attack"], "jinghong", n + "惊鸿")
		await _one(["down", "attack"], "chuanlin", n + "穿林")
		for id: String in h.moves.skills():
			if id != "huizhen":
				await _one([id], id, n + h.moves.title(id))
		await _combo(ver, n)
		await _run_cut(ver, n)
		await _air(ver, n)
		await _through(ver, n)
		await _guard(ver, n)
		await _leave_midair(n)
	for id: String in was:
		h.moves.use[id] = was[id]


## 站在木桩左边 far 米，脸朝它。
func _stand(far: float) -> void:
	await t.put(post.position.x - far)
	h.hits_log.clear()
	h.move_log.clear()


func _hits(id: String) -> PackedInt32Array:
	var out: PackedInt32Array = []
	for r: Array in h.hits_log:
		if r[0] == id:
			out.append(r[2])
	return out


func _wait_idle(most: int = 400) -> int:
	var n: int = 0
	while n < most and (not h.mv.is_empty() or h.stop > 0 or not h.is_on_floor()):
		await t.ticks(1)
		n += 1
	return n


## 单放一招：每一段都打到，而且打到的那格在这一段开着的格数里。
func _one(keys: Array, id: String, what: String) -> void:
	await _stand(1.2)
	for k: String in keys:
		t.hold(k)
	await t.ticks(2)
	t.release()
	var m: Dictionary = h.moves.pick(id)
	t.ok(h.mv.get("key", "") == m["key"], what + "按得出来", h.mv.get("key", "没出招"))
	var n: int = await _wait_idle()
	t.ok(n < 400, what + "放得完", n)
	_on_time(id, m["hits"], what)
	t.ok(absf(h.position.z) < 0.001 and h.is_on_floor(), what + "放完站在地上")


func _on_time(id: String, hits: Array, what: String) -> void:
	var got: PackedInt32Array = _hits(id)
	var want: PackedInt32Array = []
	var fits: bool = got.size() == hits.size()
	for i: int in hits.size():
		var a: int = int(hits[i]["t"])
		want.append(a)
		fits = fits and got[i] >= a and got[i] < a + int(hits[i]["n"])
	t.ok(fits, "%s每一段都打到，开在 %s" % [what, str(want)], got)


## J J J：断水、逆鳞、折竹。
func _combo(ver: String, n: String) -> void:
	await _stand(1.2)
	for i: int in 45:
		await t.tap("attack")
		await t.ticks(3)
		if "zhezhu" in h.move_log:
			break
	t.ok(h.move_log == PackedStringArray(["duanshui", "nilin", "zhezhu"]), n + "连按 J 是断水、逆鳞、折竹", h.move_log)
	await _wait_idle()
	_on_time("nilin", h.moves.get_move("nilin", ver)["hits"], n + "逆鳞")
	t.ok(_hits("zhezhu").size() == 1, n + "接折竹打到", _hits("zhezhu"))


func _run_cut(_ver: String, n: String) -> void:
	await _stand(4.6)
	t.hold("right")
	t.hold("run")
	await t.ticks(32)
	t.hold("attack")
	await t.ticks(2)
	t.release()
	t.ok("lueying" in h.move_log, n + "跑着 J 是掠影", h.move_log)
	await _wait_idle()
	t.ok(_hits("lueying").size() == 1, n + "掠影打到", _hits("lueying"))


func _air(_ver: String, n: String) -> void:
	await _stand(1.1)
	await t.tap("jump")
	await t.ticks(20)
	await t.tap("attack")
	await t.ticks(8)
	await t.tap("attack")
	await _wait_idle()
	t.ok(_hits("tayun").size() == 2, n + "踏云两刀都打到", _hits("tayun"))

	await _stand(1.1)
	t.hold("up")
	await t.tap("attack")
	t.release("up")
	for i: int in 14:
		await t.ticks(2)
		await t.tap("attack")
	await _wait_idle()
	var id: String = "jingyun" if "jingyun" in h.move_log else "tayun"
	t.ok(h.move_log.size() >= 2 and h.move_log[1] == id and _hits(id).size() == 2, n + "惊鸿接踏云两刀都打到", h.hits_log)

	await _stand(1.6)
	await t.tap("jump")
	await t.ticks(14)
	t.hold("down")
	await t.tap("attack")
	t.release("down")
	await _wait_idle()
	t.ok(_hits("duanyue").size() == 1, n + "断岳落地打到", h.hits_log)


## 影穿过木桩，马上 J：回马，砍身后。
func _through(_ver: String, n: String) -> void:
	await _stand(0.7)
	await t.tap("dodge")
	await t.ticks(9)
	await t.tap("attack")
	await t.ticks(4)
	t.ok("huima" in h.move_log, n + "闪过木桩再 J 是回马", h.move_log)
	await _wait_idle()
	t.ok(_hits("huima").size() == 1, n + "回马打到", _hits("huima"))
	t.ok(h.facing == -1, n + "回马收完脸朝木桩")


## 架刀、架住以后反击、回针。
func _guard(_ver: String, n: String) -> void:
	await _stand(0.95)
	await t.tap("huizhen")
	post.strike(h.position.x)
	await t.ticks(1)
	await t.ticks(15)
	await _wait_idle()
	await t.ticks(70)
	t.ok(_hits("huizhen").is_empty(), n + "回针没等到就不还手", _hits("huizhen"))

	await _stand(0.95)
	post.strike(h.position.x)
	await t.ticks(24)
	await t.tap("huizhen")
	await _wait_idle()
	t.ok(_hits("huizhen").size() == 2, n + "回针架住，撞、劈都打到", _hits("huizhen"))
	await t.ticks(60)

	await _stand(0.95)
	post.strike(h.position.x)
	await t.ticks(32)
	await t.tap("parry")
	await t.ticks(10)
	await t.tap("attack")
	await _wait_idle()
	t.ok(_hits("chuanlin").size() == 1, n + "架住以后 J 是反击", h.hits_log)
	await t.ticks(60)


## 翻鹞翻到半空按影穿：从那么高的地方闪出去，不是一格掉到地上；半空里挨打的框跟着抬高。
func _leave_midair(n: String) -> void:
	await _stand(1.2)
	await t.tap("fanyao")
	for i: int in 120:
		if h._lift > 0.8 and h.stop == 0:
			break
		await t.ticks(1)
	var up: float = h._lift
	t.ok(up > 0.8 and absf(h.hurt_rect().position.y - h.position.y - up) < 0.001, n + "翻鹞半空里挨打的框抬高了", up)
	await t.tap("dodge")
	t.ok(h.position.y > 0.6, n + "翻鹞半空影穿，从半空闪出去", h.position.y)
	await t.ticks(60)
	t.ok(h.is_on_floor(), n + "闪完落回地上")
