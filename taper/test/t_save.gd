extends RefCounted
## 灯和存档：灯跟前按一下点亮、回满血；碎了在最后用过的那盏边上醒，头一次碎、一盏没点过回修锁铺；写盘、读回来一样，写坏了用上一份。

const Lamps: GDScript = preload("res://world/lamps.gd")
const Save: GDScript = preload("res://core/save.gd")
const DIR: String = "user://自检存档"

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	_new()
	await _light()
	await _not_now()
	await _wake()
	await _apart()
	await _disk()
	await _again()
	_new()
	m.enter_room("grey")
	await t.put(0.0)


func _new() -> void:
	m.save = Save.new()
	m.save.on = false
	m.deaths = 0
	m._beaten.clear()


func _lamp(id: String) -> Node3D:
	for l: Node3D in m.lamps():
		if l.id == id:
			return l
	return null


## 站到离灯 off 米的地方。
func _by(id: String, off: float = 0.0) -> void:
	if m.room_id != Lamps.ALL[id]["room"]:
		m.enter_room(Lamps.ALL[id]["room"])
	var x: float = Lamps.ALL[id]["x"] + off - m.room.origin.x
	h.reset(Vector2(x, m.room.height(x)))
	await t.ticks(10)


func _die() -> void:
	h.hp = 0
	h._die()
	await t.ticks(m.DIE[0] + m.DIE[1] + m.DIE[2] + m.DIE[3] + 10)


## 人这会儿是不是站在这盏灯边上，能动了。
func _woke_by(id: String) -> bool:
	return m.room_id == Lamps.ALL[id]["room"] and absf(h.position.x + m.room.origin.x - Lamps.ALL[id]["x"] - Lamps.STAND) < 0.02 \
		and h.is_on_floor() and h.facing == 1 and h.hp == h.full and not h.dead and not h.pad.deaf


func _light() -> void:
	for id: String in Lamps.ALL:
		await _by(id, 2.0)
		var l: Node3D = _lamp(id)
		t.ok(l != null and l.mesh != null, "%s：地图的网格里真有这盏灯" % id)
		t.ok(l.power() == 0.0 and not l.visible, "%s：没点的时候是冷的" % id, l.power())
		h.hp = 1
		await t.tap("use")
		t.ok(not l.lit and h.hp == 1 and m.save.lamp != id, "%s：隔着两米按不到" % id)
		await _by(id, -0.5)
		h.hp = 1
		await t.tap("use")
		t.ok(l.lit and h.hp == h.full and m.save.lamp == id, "%s：跟前按一下，点着，回满血，记下来" % id, [l.lit, h.hp, m.save.lamp])
		t.ok(l.power() < 0.3, "是慢慢亮起来的", l.power())
		await t.ticks(int(l.LIGHT))
		t.ok(l.power() == 1.0 and l.visible, "亮足了", l.power())
		h.hp = 1
		await t.tap("use")
		t.ok(h.hp == h.full and l.power() < 0.8, "再按是歇脚：回满血，火晃一下", [h.hp, l.power()])
		await t.ticks(int(l.SWAY))
		t.ok(l.power() == 1.0, "晃完还亮着", l.power())
	m.enter_room("village")
	t.ok(_lamp("yakou").power() == 1.0, "走开再回来，点过的一上来就亮着")


## 半空里、出着招、正打着，都不算。
func _not_now() -> void:
	_new()
	await _by("yakou")
	h.jump()
	await t.ticks(8)
	await t.tap("use")
	t.ok(m.save.lamp == "", "跳着按不算")
	await _by("yakou")
	h.start("liebei")
	await t.ticks(4)
	await t.tap("use")
	t.ok(m.save.lamp == "", "出着招按不算")
	await _by("yajiao")
	var w: Node3D = m.foes()[0]
	w._go("idle")
	w._wait(9999.0)
	w.position.x = w.right
	h.hp = 1
	await t.tap("use")
	var l: Node3D = _lamp("yajiao")
	t.ok(m.fighting() and m.save.lamp == "" and h.hp == 1, "正打着，灯跟前歇不了脚")
	var top: float = 0.0
	for i: int in int(l.GASP):
		top = maxf(top, l.power())
		await t.ticks(1)
	t.ok(top > 0.4 and l.power() == 0.0 and not l.lit, "灯火窜一下又灭，看得出是现在不行", [top, l.power()])


func _wake() -> void:
	_new()
	await _by("yakou", 3.0)
	await _die()
	t.ok(m.room_id == "shop" and absf(h.position.x - m.room.spawn.x) < 0.02 and h.is_on_floor() and m.save.deaths == 1, "一盏没点过，回修锁铺屋里", [m.room_id, h.position])
	_new()
	await _by("yakou")
	await t.tap("use")
	await _die()
	t.ok(m.room_id == "shop" and h.hp == h.full and m.save.lamp == "yakou", "头一次碎，点过灯也拉回修锁铺", [m.room_id, m.save.lamp])
	m.enter_room("cliff")
	await t.ticks(4)
	await _die()
	t.ok(_woke_by("yakou") and _lamp("yakou").lit, "再碎，不用重新歇，在崖脚碎了，回崖边路那盏边上醒", [m.room_id, h.position])
	await _by("yajiao")
	await t.tap("use")
	m.enter_room("pavilion")
	await t.ticks(4)
	await _die()
	t.ok(_woke_by("yajiao"), "两盏都点过，回最后用过的那盏", [m.room_id, h.position])
	t.ok(h.full == int(h.Nums.shell(3)["hp"]) and m.deaths == 3 and m.save.deaths == 3, "碎过几次数着，血条照着变长", [h.full, m.deaths])
	await t.ticks(120)
	t.ok(m.room_id == "cliff" and h.hp == h.full and m.foes()[0].state == "wall", "醒来站着不动没事：影子还在墙上，也没走出门")
	await _by("yakou")
	await t.tap("use")
	await _by("yakou", -6.0)
	await _die()
	t.ok(_woke_by("yakou"), "回头再歇过前一盏，就回前一盏；同一间里碎的也一样", [m.room_id, h.position])
	m.enter_room("pavilion")
	await t.ticks(4)
	m.foes()[0]._play("death", "death")
	await t.ticks(2)
	t.ok(m.save.beaten == PackedStringArray(["pavilion"]), "鹤倒下的那一刻就记下打赢，不等化完墨")
	await _die()
	m._way = {"to": "pavilion"}
	m._through()
	await t.ticks(2)
	t.ok(m.save.beaten == PackedStringArray(["pavilion"]) and m.foes().is_empty(), "打赢过的鹤，碎了再回去也不再站着", [m.save.beaten, m.foes().size()])
	m.again()
	await t.ticks(2)
	t.ok(m.save.beaten.is_empty() and m.foes().size() == 1, "按 Z 再打一场，存档里也不算赢了", m.save.beaten)


## 单独试打的房间不沾存档：碎了回门口。木桩那间同一个键还是让木桩抡一下。
func _apart() -> void:
	_new()
	m.enter_room("crane")
	await t.ticks(4)
	await _die()
	t.ok(m.room_id == "crane" and absf(h.position.x - m.room.spawn.x) < 0.02 and m.save.deaths == 0, "单独打鹤那间，碎了回门口，不记进存档", [m.room_id, m.save.deaths])
	m.enter_room("grey")
	await t.ticks(4)
	var post: Node3D = m.foes()[0]
	await t.tap("use")
	t.ok(post.act >= 0, "木桩那间，这个键让木桩抡一下")


func _disk() -> void:
	_clean()
	_new()
	m.save.path = DIR + "/slot_1.json"
	m.save.on = true
	t.ok(not m.save.fetch() and m.save.fresh(), "盘上没有，就是从头开始")
	await _by("yakou")
	await t.tap("use")
	m.save.deaths = 1
	m.save.beat("pavilion")
	m.enter_room("cliff")
	await t.ticks(4)
	h.hp = 0
	h._die()
	var got: Save = _reopen()
	t.ok(got.lamp == "yakou" and got.deaths == 2 and "yakou" in got.lit and "pavilion" in got.beaten, "碎的那一刻已经写进盘里，关掉也躲不掉", [got.lamp, got.deaths, got.lit, got.beaten])
	await t.ticks(80)
	m._beaten.clear()
	m.deaths = 0
	m.save = got
	m.carry_on()
	await t.ticks(4)
	t.ok(_woke_by("yakou") and m.deaths == 2 and h.full == int(h.Nums.shell(2)["hp"]) and _lamp("yakou").lit and m._beaten.has("pavilion"), "关了再开：在那盏灯边醒，灯亮着，都还记得", [m.room_id, h.position, m.deaths])
	got.seen.clear()                         # 刚才走过的几间，地图已经替他记下了
	got.see("V7")
	got.see("K1")
	got.see("V7")
	t.ok(_reopen().seen == PackedStringArray(["V7", "K1"]), "走过的房间记着，一间记一次，当场写盘", _reopen().seen)
	_scribble(got.path)
	got = _reopen()
	t.ok(got.lamp == "yakou" and got.deaths == 2, "正本写坏了，用上一份", [got.lamp, got.deaths])
	got.deaths = 0
	got.die()
	t.ok(_reopen().home and _reopen().deaths == 1, "头一次碎就关了，再开还在修锁铺")
	got.rest("yakou")
	t.ok(not _reopen().home and _reopen().lamp == "yakou", "后来又歇过灯，再开在灯边，不回屋里")
	_scribble(got.path)
	got.die()
	t.ok(_reopen().deaths == 2 and not got._read(got.path + ".bak").is_empty(), "坏的正本不会盖掉上一份")
	_scribble(got.path)
	_scribble(got.path + ".bak")
	t.ok(_reopen().fresh(), "两份都坏了，从头开始，不报错")
	for odd: String in ["[]", "{\"v\": 1}", "{\"v\": 1, \"lamp\": 5, \"lit\": \"x\", \"deaths\": -3, \"beaten\": [1]}", "{\"v\": 99, \"lamp\": \"yakou\"}"]:
		_scribble(got.path, odd)
		got = _reopen()
		t.ok(got.lamp == "" and got.deaths == 0 and got.lit.is_empty(), "怪样子的档也读得过去", odd)
	m.save.lamp = "以前有过的灯"
	m.carry_on()
	await t.ticks(4)
	t.ok(m.room_id == "shop", "档里那盏灯没有了，回修锁铺", m.room_id)
	_clean()


## 菜单里：从头走要再问一句，点完灯都灭了。
func _again() -> void:
	_new()
	await _by("yajiao")
	m.save.deaths = 1
	m.save.die()
	await t.tap("use")
	for id: String in ["cliff", "crane"]:
		m.enter_room(id)
		m.pause.open()
		var b: Button = _button("第一章")
		t.ok(b != null and b.text == ("从头走第一章" if id == "cliff" else "接着走第一章"), "菜单里那一格写得对", b.text if b != null else "")
		if id == "cliff":
			b.pressed.emit()
			t.ok(m.save.lamp == "yajiao" and m.pause.visible, "点一下只是问一句")
			t.ok(_button("算了").has_focus(), "问话一出来，选中的是算了")
			await t.get_tree().process_frame
			var all: Array[Rect2] = [b.get_global_rect(), _button("退出").get_global_rect()]
			t.ok(not all.any(func(r: Rect2) -> bool: return r.intersects(_button("清掉").get_global_rect())), "确定的那一格不压在别的按钮上", all)
			_button("算了").pressed.emit()
			t.ok(_button("清掉").disabled, "算了，就收回去")
			m.pause.close()
		else:
			b.pressed.emit()
			await t.ticks(4)
			t.ok(_woke_by("yajiao") and m.deaths == 2, "接着走，回到那盏灯边", [m.room_id, h.position])
	m.pause.open()
	t.ok(_button("清掉").disabled, "没问以前，确定那一格点不动")
	_button("第一章").pressed.emit()
	_button("清掉").pressed.emit()
	await t.ticks(4)
	t.ok(not m.pause.visible and m.room_id == "shop" and m.save.fresh() and m.deaths == 0 and m.save.lit.is_empty(), "点了确定，从修锁铺重新走", [m.room_id, m.deaths])


func _button(has: String) -> Button:
	for b: Node in m.pause.find_children("*", "Button", true, false):
		if has in (b as Button).text:
			return b
	return null


func _reopen() -> Save:
	var s: Save = Save.new()
	s.path = DIR + "/slot_1.json"
	s.fetch()
	return s


func _scribble(p: String, what: String = "{\"v\": 1, \"la") -> void:
	var f: FileAccess = FileAccess.open(p, FileAccess.WRITE)
	f.store_string(what)
	f.close()


func _clean() -> void:
	for f: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(DIR + "/slot_1.json" + f):
			DirAccess.remove_absolute(DIR + "/slot_1.json" + f)
	if DirAccess.dir_exists_absolute(DIR):
		DirAccess.remove_absolute(DIR)
