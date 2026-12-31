extends RefCounted
## 一段动作接另一段。刀在手里：不管从哪一格断开、往哪边接，刀尖都不许一格蹦出去老远；往身后闪，是转过身闪出去，不是慢慢走转。
## 背着刀掉头，刀不许从身子一边跳到另一边。招收完停下的样子就是站着的样子；站着在轻轻晃，晃到哪儿走开都不跳。

const JUMP: float = 1.0              ## 刀尖一格最多比动作里本来就挪的多挪几米。架刀只有四格，从背后递过来就要这么快

var t: Node
var h: CharacterBody3D
var made: Dictionary[int, Vector2] = {}


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	_measured()
	_ends()
	_moving()
	await _cuts()
	await _back_off()
	await _slung()
	await _sway()


func _pose(f: int) -> Array[Transform3D]:
	var p: Array[Vector3] = []
	var r: Array[Quaternion] = []
	p.resize(h.figure._n)
	r.resize(h.figure._n)
	h.figure.read(f, p, r)
	return h.figure._globals(p, r)


## 从招里出来，要从几百格里挑一格最像的接着站、走、跑。这些格一进游戏就量好了，不是头一回用到才量：那样会卡一下。
func _measured() -> void:
	var late: int = 0
	for goal: int in [h.Loco.IDLE, h.Loco.WALK, h.Loco.RUN]:
		for f: int in h.loco.doors(goal):
			late += int(not h.figure._marks.has(h.moves.loco_start + f)) + int(not h.figure._marks.has(h.moves.loco_back + f))
	t.ok(late == 0, "接着站、走、跑能从哪些格接起，一进游戏就都量好了", late)


## 二十来招收完的那一格 = 站着的第一格。招里转过身的，是背对着画的，左右翻过来比。
func _ends() -> void:
	var stand: Array[Transform3D] = _pose(h.moves.loco_start + h.loco.at("idle", 0))
	var off: PackedStringArray = []
	for id: String in ["pi", "liao", "ci", "pijie", "liaojie", "cijie", "pi_back", "jinghong", "jingyun", "chuanlin", "lueying", "huima", "tayun", "guard", "guard_back",
			"guard_took", "guard_stay"] + Array(h.moves.SKILLS):
		var m: Dictionary = h.moves.get_move(id)
		var last: Array[Transform3D] = _pose(int(m["start"]) + int(m["n"]) - 1)
		var turned: Vector3 = Vector3(-1, 1, -1) if int(m["turn"]) >= 0 else Vector3.ONE
		for b: int in last.size():
			if (last[b].origin * turned).distance_to(stand[b].origin) > 0.002 and not h.figure._sk.get_bone_name(b).begins_with("skirt_"):
				off.append("%s %s" % [id, h.figure._sk.get_bone_name(b)])
				break
	t.ok(off.is_empty(), "招收完停下的样子，就是站着的样子", off)


## 挨打、架崩每一格都在动，不是一张图停好几格。
func _moving() -> void:
	for id: String in ["hurt", "hurt_on", "hurt_air", "hurt_on_air", "parry_break"]:
		var m: Dictionary = h.moves.get_move(id)
		var still: PackedInt32Array = []
		for k: int in range(1, h.Nums.HURT_TICKS):          # 后头几格放不到，僵完就接着站、接着走了
			if _made(int(m["start"]) + k).distance_to(_made(int(m["start"]) + k - 1)) < 0.001:
				still.append(k)
		t.ok(still.is_empty(), "%s，每一格都在动" % m["title"], still)


## 第 f 格刀尖在哪（只看侧面）。
func _made(f: int) -> Vector2:
	if not made.has(f):
		var g: Transform3D = _pose(f)[h.figure._hilt]
		var o: Vector3 = g.origin + g.basis.y.normalized() * h.figure.BLADE
		made[f] = Vector2(o.x, o.y)
	return made[f]


## 这会儿刀尖在屏幕上哪儿。
func _tip() -> Vector2:
	var g: Transform3D = h.figure._global(h.figure._hilt)
	var o: Vector3 = g.origin + g.basis.y.normalized() * h.figure.BLADE
	return Vector2(h.position.x + o.x * h.figure.face(), h.position.y + h.figure.position.y + o.y)


## 动作里这一格刀尖本来就要挪多少。
func _own() -> float:
	var c: Dictionary = h.mv
	var k: int = h.mt
	if c.is_empty():
		if h._by != "guard":
			var f: int = h.moves.loco_start + h.loco.id
			return 0.1 + (_made(f).distance_to(_made(f - 1)) if h.loco.id > int(h.loco.clip()[1]) else 0.2)
		c = h.moves.get_move(h._still)
		k = mini(h._still_t, int(c["n"]) - 1)
	if k < 1:
		return 0.1
	return _made(int(c["start"]) + k).distance_to(_made(int(c["start"]) + k - 1)) + absf(float(c["adv"][k]) - float(c["adv"][k - 1]))


func _press(keys: String) -> void:
	for k: String in keys.split("+"):
		t.hold(k)


## 从各种半截上断开，接各种招，两边都试。
func _cuts() -> void:
	const FROM: Array[Array] = [["", 5], ["right+run", 30], ["attack", 15], ["attack", 34], ["dodge", 8], ["chansi", 45], ["fanyao", 60], ["feisuo", 45], ["jump", 14], ["拔", 24], ["收", 24]]
	const TO: PackedStringArray = ["attack", "left+attack", "left+dodge", "parry", "left+parry", "left+yishan"]
	var worst: Array = [0.0]
	for a: Array in FROM:
		for b: String in TO:
			await t.put(-4.0)
			h.blade.held = a[0] != "拔"
			await t.ticks(2)
			if a[0] == "拔":
				h.blade.go("draw")
			elif a[0] == "收":
				h.blade.go("sheathe")
			elif a[0] != "":
				_press(a[0])
			for i: int in int(a[1]):
				await t.ticks(1)
				if i == 2 and a[0] != "right+run":
					t.release()
			t.release()
			var was: Vector2 = _tip()
			var had: bool = h.blade.held
			_press(b)
			for i: int in 16:
				await t.ticks(1)
				if i == 2:
					t.release()
				var far: float = _tip().distance_to(was) - _own()
				if had and h.blade.held and h.stop == 0 and far > worst[0]:
					worst = [snappedf(far, 0.01), a[0], a[1], b, i]
				was = _tip()
				had = h.blade.held
	t.release()
	t.ok(worst[0] < JUMP, "从哪一格断开、往哪边接，刀尖都不一格蹦出去", worst)


## 砍完、架完、招放到一半，往身后闪：先转过去，再闪出去。
func _back_off() -> void:
	for a: Array in [["attack", 15], ["parry", 16], ["chansi", 45]]:
		await t.put(0.0)
		h.blade.held = true
		await t.tap(a[0])
		await t.ticks(int(a[1]) - 2)
		var x: float = h.position.x
		_press("left+dodge")
		await t.ticks(2)
		t.release()
		var turning: bool = false                    # 画着的人正转到一半，不是一格就翻过去
		for i: int in 16:
			await t.ticks(1)
			turning = turning or "反身" in String(h.loco.clip()[0])
		t.ok(turning and h.figure.face() == -1 and h.position.x < x - 1.2, "%s半截上往身后闪，转过身闪出去" % h.moves.get_move("pi" if a[0] == "attack" else ("guard" if a[0] == "parry" else a[0]))["title"], [turning, h.figure.face(), h.position.x - x])


## 背着刀，站着、走着、跑着掉头。
func _slung() -> void:
	for how: PackedStringArray in [PackedStringArray([]), PackedStringArray(["right"]), PackedStringArray(["right", "run"])]:
		await t.put(-4.0)
		for k: String in how:
			t.hold(k)
		await t.ticks(50)
		t.release("right")
		t.hold("left")
		var far: float = 0.0
		var was: Vector2 = _tip() - Vector2(h.position.x, 0.0)
		for i: int in 24:
			await t.ticks(1)
			var now: Vector2 = _tip() - Vector2(h.position.x, 0.0)
			far = maxf(far, now.distance_to(was))
			was = now
		t.release()
		t.ok(not h.blade.held and h.figure.face() == -1 and far > 0.05 and far < 0.45, "%s掉头，背上的刀不从一边跳到另一边" % ["站着", "走着", "跑着"][how.size()], far)


## 站着轻轻晃。晃到哪儿走开，头一格手和头挪的，跟没晃的时候走开差不多。
func _sway() -> void:
	const PARTS: PackedStringArray = ["hand_R", "hand_L", "head"]
	var far: float = 0.0
	var stuck: PackedStringArray = []
	for a: String in ["right", "left", "dodge"]:
		var calm: PackedFloat32Array = []
		for k: int in [0, 60, 130, 200, 270, 340]:
			await t.put(-4.0)
			h.loco.id = h.loco.at("idle", k)
			await t.ticks(2)
			t.hold(a)
			var was: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO]
			for i: int in 2:                         # 闪是按下的那一瞬才算，隔一格才见着
				if h.loco.kind() == "idle":
					for j: int in PARTS.size():
						was[j] = h.figure.bone_at(PARTS[j])
					await t.ticks(1)
			t.release()
			if h.loco.kind() == "idle":
				stuck.append("%s %d" % [a, k])
			for j: int in PARTS.size():
				var d: float = was[j].distance_to(h.figure.bone_at(PARTS[j]))
				if k == 0:
					calm.append(d)
				far = maxf(far, d - calm[j])
	t.ok(stuck.is_empty() and far < 0.02, "站着晃到哪儿走开，头一格手和头都不跳", [far, stuck])
