extends RefCounted
## 架刀：架中了马上能再架，一串快刀可以一刀一刀接；按空了要等 0.55 秒。这是裸影的；壳越厚越好架，砍得越重。

const Nums: GDScript = preload("res://hero/nums.gd")
const Body: GDScript = preload("res://foes/body.gd")
const Foe: GDScript = preload("res://foes/foe.gd")

var t: Node
var h: CharacterBody3D
var caught: int = 0
var slid: float = 0.0                ## 上一回 _meet，人往后退了多远
var skate: float = 0.0               ## 上一回 _meet，架住以后踩着地的脚一格最多蹭了多远


## 假对手：就是木桩，只是横杆第几格碰到人由 at 写死。被架住了也不顿，好量准隔几格。
class Blades extends "res://foes/post.gd":
	var at: Array = []
	var clock: int = 0

	func step() -> void:
		clock += 1
		act = WIND if clock in at else -1
		if act == WIND:
			_count += 1

	func on_parried() -> void:
		pass


## 一刀砍下来，框开着好几格的那种。
class Slow extends "res://foes/post.gd":
	var clock: int = 0

	func step() -> void:
		clock += 1
		act = WIND if clock >= 50 and clock < 56 else -1
		if clock == 50:
			_count += 1

	func on_parried() -> void:
		pass


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	h.parried.connect(_note)
	var again: int = Nums.PARRY_AGAIN
	var wait: int = h.shell["cd"]
	var got: int = await _meet([0, 12, 24], [-3, 9, 21])
	t.ok(got == 3, "0.2 秒一刀的三刀，一刀一刀都架住", got)
	got = await _meet([0, again], [-3, 2])
	t.ok(got == 2, "架中以后隔 %d 格，下一刀就架得住，顿住的时候按也算" % again, got)
	got = await _meet([0, again - 1], [-3, 2])
	t.ok(got == 1, "再早一格就架不住", got)
	got = await _meet([0], [-wait, -2])
	t.ok(got == 1, "按空了，等满 %d 格又能架" % wait, got)
	got = await _meet([0], [1 - wait, -2])
	t.ok(got == 0, "按空了，没等满架不住", got)
	await _once()
	await _shells()
	h.parried.disconnect(_note)


## 壳的四段：几次换哪一段，架刀、伤害、架住人家僵多久跟着换。
func _shells() -> void:
	t.ok(Nums.SHELL.map(func(row: Dictionary) -> String: return row["name"]) == ["裸影", "缝腕", "裹躯", "披衣"] and Nums.SHELL[0]["from"] == 0, "壳就这四段")
	for i: int in range(1, Nums.SHELL.size()):          # 次数照表里的查，改了表这儿不用跟着改
		var from: int = Nums.SHELL[i]["from"]
		t.ok(Nums.shell(from - 1) == Nums.SHELL[i - 1] and Nums.shell(from) == Nums.SHELL[i], "碎到第 %d 次换上%s" % [from, Nums.SHELL[i]["name"]])
	t.ok(Nums.shell(999) == Nums.SHELL[-1], "碎得再多也是最后一段")
	var dmg: Array[float] = []
	var daze: Array[float] = []
	for row: Dictionary in Nums.SHELL:
		h.wear(int(row["from"]))
		var early: int = -int(row["open"])
		var got: int = await _meet([0], [early])
		t.ok(got == 1 and (slid > 0.05) == (row["push"] > 0.0), "%s：提前 %d 格架得住，%s" % [row["name"], -early, "退半步" if row["push"] > 0.0 else "不退"], [got, slid])
		if row["push"] == 0.0:
			t.ok(skate < 0.006, "%s：架住了，脚钉在原地，不来回蹭" % row["name"], skate)
		got = await _meet([0], [early - 1])
		t.ok(got == 0, "%s：再早一格架不住" % row["name"], got)
		got = await _meet([0], [-int(row["cd"]) - 2, -2])
		t.ok(got == 1, "%s：按空了，等满 %d 格又能架" % [row["name"], row["cd"]], got)
		dmg.append(await _one_cut())
		var b: Body = Body.new("小怪")
		b.parried(1, h.shell["daze"])
		daze.append(b.t)
	for i: int in range(1, dmg.size()):
		t.near(dmg[i] / dmg[0], Nums.SHELL[i]["dmg"], 0.001, "%s：平砍重几成" % Nums.SHELL[i]["name"])
		t.ok(daze[i] > daze[i - 1], "%s：架住人家，僵得更久" % Nums.SHELL[i]["name"], daze)
	t.main.set_deaths(0)


## 平砍一刀，砍中的那一下多少伤害。
func _one_cut() -> float:
	await t.put(-6.0)
	var foe: Foe = preload("res://foes/post.gd").new()
	foe.position.x = h.position.x + 1.0
	t.main.room.add_child(foe)
	var seen: Array[float] = []
	var note: Callable = func(_f: Node3D, hit: Dictionary) -> void: seen.append(hit["dmg"])
	h.struck.connect(note)
	t.hold("attack")
	await t.ticks(1)
	t.release("attack")
	await t.ticks(60)
	h.struck.disconnect(note)
	foe.free()
	return seen[0] if not seen.is_empty() else 0.0


func _note(_at: Vector2) -> void:
	caught += 1


## 打久了，记着“这一刀已经算过”的单子满了要清：正砍着的这一刀不能也忘了，不然架住了还会再挨一下。
func _once() -> void:
	await t.put(-6.0)
	var foe: Slow = Slow.new()
	foe.position.x = h.position.x + 0.6
	t.main.room.add_child(foe)
	h._attacks_seen.clear()
	for i: int in 200:
		h._attacks_seen["旧的%d" % i] = true
	caught = 0
	var hurt: bool = false
	for i: int in 90:
		if i == 46:
			t.hold("parry")
		else:
			t.release("parry")
		await t.ticks(1)
		hurt = hurt or h.hurt_t > 0
	foe.free()
	t.ok(caught == 1 and not hurt, "架住的那一刀，不会再打中一回", [caught, hurt])


## 对手的刀在 blades 这几格碰上，架刀在 presses 这几格按下，都从头一刀碰上那一格数起。架中了几刀。
func _meet(blades: Array, presses: Array) -> int:
	const LEAD: int = 50
	await t.put(-6.0)
	var foe: Blades = Blades.new()
	foe.position.x = h.position.x + 0.6
	foe.at = blades.map(func(k: int) -> int: return LEAD + k)
	t.main.room.add_child(foe)
	caught = 0
	skate = 0.0
	var was: Array[Vector3] = _toes()
	for i: int in LEAD + 60:
		if i + 1 - LEAD in presses:          # 按下去，下一格才收到
			t.hold("parry")
		else:
			t.release("parry")
		await t.ticks(1)
		var now: Array[Vector3] = _toes()
		for s: int in 2:
			if caught > 0 and was[s].y < 0.024 and now[s].y < 0.024:
				skate = maxf(skate, absf(now[s].x - was[s].x))
		was = now
	slid = absf(h.position.x + 6.0)
	foe.free()
	return caught


func _toes() -> Array[Vector3]:
	return [h.position + h.figure.bone_at("toe_R"), h.position + h.figure.bone_at("toe_L")]
