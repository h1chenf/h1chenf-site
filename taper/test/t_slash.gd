extends RefCounted
## 平砍：地上按 J，劈、撩、刺三个轮着出。快慢、框、伤害、往前走多远一格不差，从哪儿接着按都是第八格打到。
## 用户看着动作提过三处，也在这里查：撩接在劈后面，刀不往身后抽；劈起手，刀不在腰前横着；刺完停住，刀尖平着指前面。

const LAST: int = 52                 ## 没人按，架势停到第几格；再往后就慢慢站直了

var t: Node
var h: CharacterBody3D
var clear: float = 0.0               # 站在这儿往前砍，砍不着东西


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	clear = t.get_tree().get_first_node_in_group("foe").position.x - 9.0
	await t.put(clear)
	_same()
	_blade()
	await t.put(clear)
	await _mash()
	await _one_by_one()
	await _leave()
	await _never_lost()
	await _before_land()
	await _keep_off()
	await _ink()


## 三个，连同接在前一个后面的那三版、刀还背着就劈的那一版，除了名字和动作，数都一样。
func _same() -> void:
	var one: Dictionary = h.moves.get_move("pi")
	for id: String in ["liao", "ci", "pijie", "liaojie", "cijie", "pi_back"]:
		var m: Dictionary = h.moves.get_move(id)
		var differ: PackedStringArray = []
		for x: String in ["n", "free", "chain", "until", "blend"]:
			if m[x] != one[x]:
				differ.append(x)
		for k: int in one["adv"].size():
			if absf(m["adv"][k] - one["adv"][k]) > 0.005 or k <= int(one["until"]) - 4 and m["adv"][k] != one["adv"][k]:
				differ.append("adv%d" % k)      # 收完站回去那几格，脚落在哪各自量的，差几毫米不算
		for x: String in ["t", "n", "rect", "dmg", "stop", "feel"]:
			if m["hits"][0][x] != one["hits"][0][x]:
				differ.append(x)
		t.ok(differ.is_empty() and m["hits"].size() == 1, "%s和劈，快慢、框、伤害、往前走多远都一样" % id, differ)


## 某一段第 k 格的刀：朝哪边（0 正前，90 正上）、柄在哪、刀尖多高。
func _sword(id: String, k: int) -> Dictionary:
	var f: Node3D = h.figure
	f.held = true
	f.blend(0, 0)
	f.show_frame(int(h.moves.get_move(id)["start"]) + k, 1)
	var b: Transform3D = f._sk.get_bone_global_pose(f._sk.find_bone("sword"))
	var way: Vector3 = b.basis.y.normalized()
	return {"deg": rad_to_deg(atan2(way.y, way.x)), "hand": b.origin, "tip": b.origin.y + way.y * 1.068}


func _blade() -> void:
	var back: PackedInt32Array = []
	var low: float = INF
	for k: int in 11:
		var s: Dictionary = _sword("liaojie", k)
		low = minf(low, s["tip"])
		if absf(s["deg"]) > 60.0 or s["hand"].x < 0.05:
			back.append(k)
	t.ok(back.is_empty(), "撩接在劈后面，刀一直在身前", back)
	t.ok(low > 0.0 and low < _sword("liaojie", 0)["tip"] - 0.1, "先往下沉一点再撩，刀尖不扎进地里", low)

	var flat: PackedInt32Array = []
	for k: int in 7:
		var s: Dictionary = _sword("pi", k)
		if absf(s["deg"]) < 15.0:
			flat.append(k)
	t.ok(flat.is_empty(), "劈起手，没有一格刀是横着的", flat)

	var up: float = 0.0
	for k: int in range(8, LAST + 1):
		up = maxf(up, absf(_sword("ci", k)["deg"]))
	t.ok(up < 2.0, "刺出去到停住，刀尖一直平着指前面", up)


## 一直按：一个接一个，每 22 格一刀，每刀往前一样远，中间不断。
func _mash() -> void:
	h.move_log.clear()
	var at: PackedInt32Array = []
	var x: PackedFloat32Array = []
	for i: int in 110:
		if i % 5 == 0:
			t.hold("attack")
		elif i % 5 == 2:
			t.release("attack")
		await t.ticks(1)
		if h.mt == 8 and not h.mv.is_empty():
			at.append(i)
			x.append(h.position.x)
	t.release()
	t.ok(h.move_log.slice(0, 5) == PackedStringArray(["pi", "liao", "ci", "pi", "liao"]), "一直按 J，劈、撩、刺轮着来", h.move_log)
	var even: bool = at.size() >= 4
	for i: int in range(1, at.size()):
		even = even and at[i] - at[i - 1] == 22 and absf(x[i] - x[i - 1] - 0.32) < 0.003
	t.ok(even, "每 22 格打到一下，每下往前 0.32 米", [at, x])


## 按一下、停一会儿再按：照样换下一个。刀背着、站着、架势里、快站直了，按下去都是一样久打到。
func _one_by_one() -> void:
	await t.put(clear)
	h.move_log.clear()
	var took: PackedInt32Array = []
	var from: PackedStringArray = []
	for wait: int in [0, 23, 40, 58, 70, 95]:            # 上一刀按下去以后，过几格再按
		await t.ticks(maxi(wait - 9, 0))
		t.hold("attack")
		var n: int = 0
		var id: String = ""
		while n < 40:
			await t.ticks(1)
			n += 1
			if n == 2:
				t.release()
				for k: String in ["pi", "liao", "ci", "pijie", "liaojie", "cijie", "pi_back"]:
					if h.mv.get("start", -1) == h.moves.get_move(k)["start"]:
						id = k
			if n > 2 and h.mt == 8:
				break
		took.append(n)
		from.append(id)
	t.ok(h.move_log == PackedStringArray(["pi", "liao", "ci", "pi", "liao", "ci"]), "歇一会儿再按，也是换下一个", h.move_log)
	t.ok(from == PackedStringArray(["pi_back", "liaojie", "cijie", "pijie", "liao", "ci"]), "头一刀从背上拔；架势还在就从刀停住的地方接，在站直了就从站着起手", from)
	t.ok(took.count(took[0]) == took.size(), "从哪儿按，按下去到打到都一样久", took)


## 按着方向再按 J，早一格晚一格都不会白按。
func _never_lost() -> void:
	var lost: PackedInt32Array = []
	for wait: int in range(18, 30):
		await t.put(clear)
		h.move_log.clear()
		await t.tap("attack")
		t.hold("right")
		await t.ticks(wait - 2)
		await t.tap("attack")
		await t.ticks(6)
		if h.move_log.size() != 2:
			lost.append(wait)
	t.release()
	t.ok(lost.is_empty(), "按着方向再按 J，一下都不丢", lost)


## 快落地才按 J，空中那一刀来不及砍出来、或者已经用过了：不白按，脚一沾地就砍。按完又按了跳、架刀的，落了地照后按的来。
func _before_land() -> void:
	var air: int = await _drop({})
	var wrong: Array = []
	for used: bool in [false, true]:
		for early: int in [2, 6, 11]:
			for then: String in (["", "jump", "parry"] if early > 3 else [""]):
				var keys: Dictionary = {air - early: "attack"}
				if used:
					keys[4] = "attack"
				if then != "":
					keys[air - 3] = then
				await _drop(keys)
				var did: String = "jump" if h._jumping else ("parry" if h.guarding() else ("" if h.mv.get("id", "") in ["pi", "liao", "ci"] and h.mt == 2 else "没出"))
				if did != then:
					wrong.append(["空中那一刀%s，落地前 %d 格按 J，又按了 %s" % ["用过了" if used else "没用", early, then], did, h.mv.get("id", ""), h.mt])
	t.ok(wrong.is_empty(), "快落地就按 J，脚一沾地就砍；后来又按了跳、架刀，照后按的来", wrong)
	await t.put(clear)


## 跳一下，keys = 第几格按什么，放到落地以后第三格。返回第几格落的地。
func _drop(keys: Dictionary) -> int:
	await t.put(clear)
	t.hold("jump")
	var n: int = 0
	var down: int = -1
	while n < 90 and (down < 0 or n < down + 3):
		await t.ticks(1)
		n += 1
		t.release()
		if keys.has(n):
			t.hold(keys[n])
		if down < 0 and n > 5 and h.is_on_floor():
			down = n
	t.release()
	return down


## 对着木桩一直砍：下下都砍中，人停在一刀外，不贴到它身上去。
func _keep_off() -> void:
	var post: Node3D = t.get_tree().get_first_node_in_group("foe")
	await t.put(post.position.x - 1.5)
	h.hits_log.clear()
	h.move_log.clear()
	for i: int in 34:
		await t.tap("attack")
		await t.ticks(3)
	var gap: float = post.position.x - post.HALF - h.position.x
	t.ok(absf(gap - 0.9) < 0.02, "连着砍，停在一刀外", gap)
	t.ok(h.hits_log.size() >= h.move_log.size() - 1 and h.hits_log.size() >= 6, "下下都砍中", [h.move_log.size(), h.hits_log.size()])
	await t.put(clear)


## 能再按的那一格起，按方向就走开；闪随时能闪。
func _leave() -> void:
	await t.put(clear)
	await t.tap("attack")
	await t.ticks(10)
	t.hold("right")
	await t.ticks(5)
	t.ok(not h.mv.is_empty(), "刀还没收住，按方向走不开", h.mt)
	await t.ticks(10)
	t.ok(h.mv.is_empty(), "停进架势以后，按方向就走开")
	t.release()
	await t.put(clear)
	await t.tap("attack")
	await t.ticks(3)
	await t.tap("dodge")
	t.ok(h.mv.is_empty() and h.dodge_t >= 0, "刀刚举起来也能闪")
	await t.ticks(40)


## 砍出来的墨：空着的时候只画看不见的一粒，有几粒画几粒，干了再收回去；不投影子。白画的话，有灯的房间里一半的面数都是它。
func _ink() -> void:
	var k: Node3D = t.main.ink
	var count: Callable = func() -> Array: return [k._dots.visible_instance_count, k._spots.visible_instance_count]
	k.clear()
	await t.ticks(1)
	var none: Array = count.call()
	k.splash(Vector2(clear, 1.0), 6, 3.0, 0.0, 0.6, 0.02)          # 这么细的落地不留印子
	for i: int in 3:
		k.stain(clear + i, 0.0, 0.3, 0.3, 40.0)
	await t.ticks(2)
	var some: Array = count.call()
	await t.ticks(90)
	t.ok(none == [1, 1] and some == [k.MOST, 3] and count.call() == [1, 1], "墨空着不画，溅了才画，干了收回去", [none, some, count.call()])
	var cast: Array = k.find_children("*", "MultiMeshInstance3D", true, false).filter(func(x: GeometryInstance3D) -> bool: return x.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	t.ok(cast.is_empty(), "墨点不投影子", cast)
