extends RefCounted
## 早按一点的，一下都不白按：手上正忙着，差几格才腾得出来，这时候按的键记着，一腾出来就出。几样都按了，照后按的来。

const Nums: GDScript = preload("res://hero/nums.gd")
## 忙着什么 = 第几格按哪个键。挨打不用按，直接挨一下。
const BUSY: Dictionary[String, Dictionary] = {
	"平砍": {0: "attack"}, "一闪": {0: "yishan"}, "踏云落地收刀": {0: "jump", 8: "attack", 16: "attack"},
	"影穿": {0: "dodge"}, "架刀按空": {0: "parry"}, "挨打": {},
}
const KEYS: Dictionary[String, String] = {"attack": "攻击", "jump": "跳", "dodge": "影穿", "parry": "架刀", "chansi": "技能"}
const COOLING: Dictionary[String, String] = {"影穿": "dodge", "架刀按空": "parry"}          ## 刚用过，还得歇一会儿，早按不算

var t: Node
var h: CharacterBody3D
var post: Node3D
var swung: PackedStringArray = []


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	post = t.get_tree().get_first_node_in_group("foe")
	h.swung.connect(_note)
	h.pad.ghost = true
	await _early()
	await _all_through()
	await _order()
	await _landing()
	await _riposte()
	h.pad.ghost = false
	h.swung.disconnect(_note)
	await t.put(post.position.x - 9.0)


func _note(id: String) -> void:
	swung.append(id)


## 站到空地上，照 keys 按：第几格 = 哪个键（几个就用逗号隔开），走 n 格。hurt = 先挨一下。
func _press(keys: Dictionary, n: int, hurt: bool = false) -> void:
	h.pad.clear()
	await t.put(post.position.x - 9.0)
	h.blade.hold(true)
	swung.clear()
	if hurt:
		h._take_hit(h.position.x + 1.0, 0, false, post)
	for i: int in n:
		for key: String in String(keys.get(i, "")).split(",", false):
			h.pad.press(key)
		await t.ticks(1)


func _out(key: String, before: int) -> bool:
	match key:
		"jump":
			return h._jumping and h._vy > 0.0       # 正往上，不是上一跳还没落地
		"dodge":
			return h.dodge_t >= 0
		"parry":
			return h.parry_pose > 0
	return swung.size() > before


## 忙到一半，差一格、差五格腾得出来的时候按：每个键都得出来。跳记得久一点，差十二格也算；踏云的，还没落地就按了跳也算。
func _early() -> void:
	for busy: String in BUSY:
		var keys: Dictionary = BUSY[busy]
		await _press(keys, 18, busy == "挨打")
		var free: int = 18                          # 第几格腾得出来
		while not (h.is_on_floor() and h._can_jump()) and free < 120:
			await t.ticks(1)
			free += 1
		if busy in ["影穿", "架刀按空"]:
			free = Nums.DODGE_TICKS if busy == "影穿" else Nums.PARRY_POSE
		var lost: PackedStringArray = []
		for key: String in KEYS:
			if COOLING.get(busy, "") == key:
				continue
			var when: Array[int] = [1, 5]
			if key == "jump" and busy != "影穿":
				when.append(12)
				if busy == "踏云落地收刀":
					when.append(16)
			for early: int in when:
				var with: Dictionary = keys.duplicate()
				await _press(with, free - early, busy == "挨打")
				var before: int = swung.size()
				h.pad.press(key)
				var out: bool = false
				for i: int in early + 3:
					await t.ticks(1)
					out = out or _out(key, before)
				if not out:
					lost.append("差 %d 格按%s" % [early, KEYS[key]])
		t.ok(lost.is_empty(), "%s，快腾出手来的时候按什么都不白按（第 %d 格腾得出来）" % [busy, free], lost)


## 平砍一刀 22 格，中间哪一格按跳都算，收完就跳。
func _all_through() -> void:
	var lost: PackedInt32Array = []
	for k: int in range(1, 22):
		await _press({0: "attack", k: "jump"}, 26)
		if not _out("jump", 0):
			lost.append(k)
	t.ok(lost.is_empty(), "砍一刀，中间哪一格按跳都不白按", lost)


## 几样都按了：照后按的来。
func _order() -> void:
	for keys: Dictionary in [{0: "parry,attack"}, {0: "parry", 1: "attack"}, {0: "parry,jump"}, {0: "parry", 1: "jump"}] as Array[Dictionary]:
		await _press(keys, 16)
		var then: String = "attack" if "attack" in String(keys.values()[-1]) else "jump"
		t.ok(_out(then, 0), "架空了，%s按%s：刀放下来就出" % ["同一格" if keys.size() == 1 else "晚一格", KEYS[then]], [swung, h._jumping])
	await _press({0: "attack", 12: "jump", 16: "attack"}, 26)
	t.ok(h._jumping and swung == PackedStringArray(["pi", "tayun"]), "砍着按了跳、又按攻击：收完跳起来，在半空砍", [h._jumping, swung])
	await _press({0: "attack", 8: "attack", 14: "jump"}, 26)
	t.ok(h._jumping and swung.size() == 1, "先按的攻击、后按的跳：跳，排着的那一刀不出了", [h._jumping, swung])
	await _press({0: "yishan", 3: "attack", 5: "jump"}, 56)
	t.ok(not h._jumping and swung.size() == 2, "技能里跳按得太早、等不到收招：排着的那一刀照出，不两头落空", [h._jumping, swung])
	await _press({0: "dodge", 8: "jump", 10: "attack"}, 18)
	t.ok(h._jumping and swung == PackedStringArray(["tayun"]), "影穿里按了跳、又按攻击：闪完跳起来，在半空砍", [h._jumping, swung])
	await _press({0: "dodge", 1: "attack", 3: "jump"}, 18)
	t.ok(not h._jumping and swung == PackedStringArray(["pi"]), "影穿里先按攻击，跳按得太早：那一刀照出", [h._jumping, swung])
	await _press({12: "attack", 14: "jump"}, 26, true)
	t.ok(h._jumping and swung.is_empty(), "挨了打，先按攻击、后按跳：跳", [h._jumping, swung])
	await _press({0: "jump,attack"}, 3)
	t.ok(h.position.y > 0.2 and h.mv.get("id", "") == "tayun", "跳和攻击同一格按：是空中那一刀，不是摆着地上劈刀的样子飘上去", [h.position.y, h.mv.get("id", "")])


## 落地前后按了两样：早一格晚一格，总有一样出得来，不两头落空；后按的算。
func _landing() -> void:
	await _press({0: "jump"}, 12)
	var land: int = 12
	while not h.is_on_floor() and land < 90:
		await t.ticks(1)
		land += 1
	var lost: PackedStringArray = []
	for key: String in ["jump", "parry"]:
		for early: int in range(1, 10):
			await _press({0: "jump", 5: "attack", land - 10: "attack", land - early: key}, land + 5)
			if not _out(key, 0) and swung.size() < 2:
				lost.append("落地前 %d 格按%s" % [early, KEYS[key]])
	t.ok(lost.is_empty(), "落地前先按攻击、再按跳或者架刀，早一格晚一格，总有一样出来", lost)
	for used: Dictionary in [{0: "jump"}, {0: "jump", 5: "attack"}] as Array[Dictionary]:
		var keys: Dictionary = used.duplicate()
		keys[land - 4] = "jump"
		keys[land - 2] = "attack"
		await _press(keys, land + 5)
		t.ok(h._jumping and swung == PackedStringArray(["tayun", "tayun"]), "落地前先按跳、再按攻击：沾地跳起来，在半空砍", [h._jumping, swung])
	var both: Dictionary = {0: "jump", 8: "attack", 16: "attack", land - 2: "jump"}          # 空中两刀砍完落地，还要收十来格
	var then: Dictionary = both.duplicate()
	then[land + 1] = "dodge"
	await _press(then, land + 20)
	t.ok(not h._jumping and h.dodge_t < 0, "落地收着刀，先按跳、后按影穿：闪，闪完不自己跳起来", h._jumping)
	then = both.duplicate()
	then[land + 3] = "chansi"
	await _press(then, land + 20)
	t.ok(not h._jumping and swung[-1] == "chansi", "落地收着刀，先按跳、后按技能：出技能", [h._jumping, swung])


## 人家的刀还没碰上，就先按了攻击：架住了，顿完那几格马上还手。
func _riposte() -> void:
	h.pad.clear()
	await t.put(post.position.x - 1.0)
	h.blade.hold(true)
	swung.clear()
	post.poke(h.position.x)
	while post.act < post.WIND - 5:
		await t.ticks(1)
	h.pad.press("parry")
	await t.ticks(3)
	h.pad.press("attack")
	var took: int = -1                              # 架住以后几格还的手
	var hit: bool = false
	for i: int in 24:
		await t.ticks(1)
		hit = hit or h._riposte > 0
		if hit and swung.is_empty():
			took += 1
	t.ok(hit and swung == PackedStringArray(["chuanlin"]) and h._mult == Nums.RIPOSTE_MULT and took >= Nums.STOP_PARRY - 1 and took <= Nums.STOP_PARRY + 1,
		"刀还没碰上就按了攻击：架住了，顿完马上还手", [hit, swung, took])
