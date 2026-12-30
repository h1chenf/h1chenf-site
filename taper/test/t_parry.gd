extends RefCounted
## 架刀：架中了马上能再架，一串快刀可以一刀一刀接；按空了要等 0.55 秒。

const Nums: GDScript = preload("res://hero/nums.gd")

var t: Node
var h: CharacterBody3D
var caught: int = 0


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
	var wait: int = Nums.PARRY_CD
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
	h.parried.disconnect(_note)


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
	for i: int in LEAD + 60:
		if i + 1 - LEAD in presses:          # 按下去，下一格才收到
			t.hold("parry")
		else:
			t.release("parry")
		await t.ticks(1)
	foe.free()
	return caught
