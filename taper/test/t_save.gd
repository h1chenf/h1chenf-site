extends RefCounted
## 灯和存档：灯跟前按一下，伸手点亮、回满血；碎了在最后用过的那盏边上醒，头一次碎、一盏没点过回修锁铺；写盘、读回来一样，写坏了用上一份。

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
	await _hand()
	await _feet()
	await _not_now()
	await _run_past()
	await _wake()
	await _indoors()
	await _rise()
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
	await t.ticks(m.falls() + 10)


## 人这会儿是不是站在这盏灯边上，能动了。
func _woke_by(id: String) -> bool:
	return m.room_id == Lamps.ALL[id]["room"] and absf(h.position.x + m.room.origin.x - Lamps.ALL[id]["x"] - Lamps.STAND) < 0.02 \
		and h.is_on_floor() and h.facing == 1 and h.hp == h.full and not h.dead and not h.pad.deaf


func _light() -> void:
	for id: String in Lamps.ALL:
		await _by(id, -Lamps.REACH - 0.2)
		var l: Node3D = _lamp(id)
		t.ok(l != null and l.mesh != null, "%s：地图的网格里真有这盏灯" % id)
		t.ok(l.power() == 0.0 and not l.visible, "%s：没点的时候是冷的" % id, l.power())
		h.hp = 1
		await t.tap("use")
		t.ok(not h.lighting() and h.hp == 1, "%s：离得太远按不到" % id)
		await _by(id, -0.5)
		h.hp = 1
		await t.tap("use")
		t.ok(not l.lit and h.hp == 1 and m.save.lamp != id, "%s：按下去手才抬，灯还没亮" % id)
		await _until(func() -> bool: return h._lit, 60)
		t.ok(l.lit and h.hp == h.full and m.save.lamp == id, "%s：手一碰到，点着，回满血，记下来" % id, [l.lit, h.hp, m.save.lamp])
		t.ok(l.power() < 0.3, "是慢慢亮起来的", l.power())
		await t.ticks(int(l.LIGHT))
		t.ok(l.power() == 1.0 and l.visible, "亮足了", l.power())
		await t.ticks(60)
		h.hp = 1
		await t.light()
		t.ok(h.hp == h.full and l.power() < 0.8, "再按是歇脚：回满血，火晃一下", [h.hp, l.power()])
		await t.ticks(int(l.SWAY))
		t.ok(l.power() == 1.0, "晃完还亮着", l.power())
	m.enter_room("village")
	t.ok(_lamp("yakou").power() == 1.0, "走开再回来，点过的一上来就亮着")


func _until(done: Callable, most: int) -> int:
	for i: int in most:
		if done.call():
			return i
		await t.ticks(1)
	return -1


## 从哪儿按、脸朝哪边、手里有没有刀，手都正好碰到灯穗；人对着灯，站得不远不近。碰到以前不听方向，碰到以后马上能走。
func _hand() -> void:
	_new()
	var c: Dictionary = h.moves.get_move("lamp")
	var worst: Array = [0.0]
	var slow: Array = [0]
	var off_: Array = []
	for id: String in Lamps.ALL:
		for k: int in 11:
			for face: int in [1, -1]:
				var x: float = Lamps.ALL[id]["x"] + (k - 5) * 0.17 - m.room.origin.x
				await _by(id, (k - 5) * 0.17)
				h.reset(h_at(x), face)
				if k % 2 == 0:
					h.blade.hold(true)
					h._keep = h.Nums.SHEATHE
				await t.ticks(4)
				var what: String = "%s 离灯 %.2f 朝%s" % [id, (k - 5) * 0.17, "右" if face > 0 else "左"]
				var n: int = await t.light()
				var wrist: Vector3 = h.figure.bone_at("hand_L")
				var want: Vector2 = h._lamp - Vector2(0.039 * h.facing, 0.136)          # 手腕比指头低 13.6 厘米、靠后 3.9 厘米
				var got: Vector2 = Vector2(h.position.x + wrist.x, h.position.y + wrist.y)
				var far: float = (h._lamp.x - h.position.x) * h.facing
				if n < 0 or far < 0.27 or far > 0.43:
					off_.append([what, n, far])
				if got.distance_to(want) > worst[0]:
					worst = [got.distance_to(want), what]
				if n > slow[0]:
					slow = [n, what]
	t.ok(off_.is_empty(), "离灯不到一米，哪儿按、脸朝哪边都点得着；停下来对着灯，离它三四十厘米", off_)
	t.ok(worst[0] < 0.015, "手正好碰到灯穗", worst)
	t.ok(slow[0] < 100, "最慢也用不了一秒半", slow)
	off_.clear()
	for off: float in [0.05 - Lamps.REACH, -2.5, 1.5, 3.2]:
		await _by("yakou", off)
		var n: int = await t.light()
		if n < 0 or not _lamp("yakou").lit or absf(absf(h._lamp.x - h.position.x) - 0.35) > 0.08:
			off_.append([off, n, h._lamp.x - h.position.x])
		await t.ticks(90)
	t.ok(off_.is_empty(), "隔着几米按，自己走过去点", off_)
	await _by("yakou", -0.35)
	await t.tap("use")
	var at: float = h.position.x
	t.hold("left")
	await _until(func() -> bool: return h._lit, 60)
	t.ok(h._lit and absf(h.position.x - at) < 0.02, "手没碰到以前按方向不走开，灯照样点着", [h._lit, h.position.x - at])
	await t.ticks(2)
	t.ok(h._by == "loco" and not h.lighting(), "碰到以后，按着方向的马上就走", h._by)
	await t.ticks(40)
	t.release()
	t.ok(h.position.x < at - 0.5 and h.facing == -1, "走得开", h.position.x - at)


## 边抬手边挪的那几步（往后退半步、走过来停下、掉过头来），脚踩着地就钉在原地，要挪就抬起来迈；也不许两只脚一起悬着。
## 隔着几米走过来的，走到哪一步停下都一样，身子不猛地一蹲一弹。
func _feet() -> void:
	_new()
	var slid: Array = [0.0]
	var hung: Array = [0.0]
	var bob: Array = [0.0]
	for id: String in Lamps.ALL:
		for off: float in [-3.9, -3.5, -3.1, -2.9, -2.7, -2.3, -2.1, -1.5, -1.2, -0.8, -0.65, -0.5, -0.25, -0.15, 0.0, 0.15, 0.3]:
			for face: int in [1, -1]:
				await _by(id, off)
				h.reset(h_at(h.position.x), face)
				await t.ticks(4)
				var what: String = "%s 离灯 %.2f 朝%s" % [id, off, "右" if face > 0 else "左"]
				var low: Array[float] = [_toe("R").y + 0.016, _toe("L").y + 0.016]        # 站着的时候脚尖多高，高出一厘米半以内都算踩着
				await t.tap("use")
				var was: Array[Vector2] = [_toe("R"), _toe("L")]
				var gone: Array[float] = [0.0, 0.0]
				var high: float = h.position.y + h.figure.bone_at("head").y
				for i: int in 180:
					if h._lit:
						break
					await t.ticks(1)
					var head: float = h.position.y + h.figure.bone_at("head").y
					if h._by == "rest" and absf(head - high) > bob[0]:
						bob = [snappedf(absf(head - high), 0.001), what, h._still_t]
					high = head
					var now: Array[Vector2] = [_toe("R"), _toe("L")]
					for s: int in 2:
						if h._by == "rest" and h._still_t > 0 and was[s].y < low[s] and now[s].y < low[s]:
							gone[s] += absf(now[s].x - was[s].x)
					if h._by == "rest" and minf(now[0].y - low[0], now[1].y - low[1]) + 0.016 > hung[0]:
						hung = [minf(now[0].y - low[0], now[1].y - low[1]) + 0.016, what, h._still_t]
					was = now
				if maxf(gone[0], gone[1]) > slid[0]:
					slid = [maxf(gone[0], gone[1]), what]
	t.ok(slid[0] < 0.03, "点灯以前挪的那几步，脚不贴着地滑", slid)
	t.ok(hung[0] < 0.03, "总有一只脚踩着地", hung)
	t.ok(bob[0] < 0.025, "走到哪一步停下来，身子都不猛地一蹲一弹", bob)


## 脚尖在房间里的哪儿（横着的）、离他站的地多高。
func _toe(side: String) -> Vector2:
	var at: Vector3 = h.figure.bone_at("toe_" + side)
	return Vector2(h.position.x + at.x, at.y)


func h_at(x: float) -> Vector2:
	return Vector2(x, m.room.height(x))


## 醒来：单膝着地，不按键就自己站起来，按着方向的，听得见键的那一格就走。
func _rise() -> void:
	_new()
	await _by("yakou")
	await t.light()
	m.save.deaths = 1
	var hips: Callable = func() -> float: return h.figure.bone_at("hips").y
	for go: bool in [false, true]:
		h.hp = 0
		h._die()
		await t.ticks(m.DIE[0] + m.DIE[1] + m._sew + 2)
		var x: float = h.position.x
		t.ok(hips.call() < 0.5 and h.is_on_floor() and not h.blade.held, "醒来的时候单膝着地，刀在背上", hips.call())
		if go:
			t.hold("right")
		await t.ticks(m.DIE[2] + m.DIE[3] / 2 + 3)
		t.ok((h.position.x > x + 0.01) == go, "按着方向，听得见键的那一格就走" if go else "没按就不动", h.position.x - x)
		t.release()
		await t.ticks(90)
		t.ok(hips.call() > 0.85 and h._by == "loco", "站起来了", [hips.call(), h._by])


## 半空里、出着招、正打着，都不算。点到一半跳了、闪了、挨了打，也不算。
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
	var post: Node3D = load("res://foes/post.gd").new()
	for k: String in ["jump", "dodge", "attack", "parry", ""]:
		await _by("yakou", -0.35)
		await t.tap("use")
		await t.ticks(6)
		if k == "":
			h._take_hit(h.position.x + 1.0, 1, false, post)
		else:
			await t.tap(k)
		await t.ticks(60)
		t.ok(m.save.lamp == "" and not h.lighting(), "手抬到一半%s，不点了" % (("按" + str(h.pad.Keys.SAY[k])) if k != "" else "挨了一下"), [m.save.lamp, h.lighting()])
	post.free()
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


## 崖脚的灯离右边的口子不到三米：走着、跑着快到口子了才按的，冲过去也不换房间，停下来回头点。
func _run_past() -> void:
	_new()
	var bad: Array = []
	for fast: bool in [false, true]:
		for off: float in [1.6, 2.0, 2.3, 2.55]:
			await _by("yajiao", off - (3.0 if fast else 1.5))
			for f: Node3D in m.foes():
				f.queue_free()
			var to: float = Lamps.ALL["yajiao"]["x"] + off - m.room.origin.x
			t.hold("right")
			if fast:
				t.hold("run")
			await _until(func() -> bool: return h.position.x >= to, 200)
			t.release()
			await t.tap("use")
			var n: int = await _until(func() -> bool: return h._lit or m.room_id != "cliff", 200)
			if n < 0 or m.room_id != "cliff" or h.facing != -1:
				bad.append(["跑着" if fast else "走着", off, n, m.room_id, h.position.x])
			await t.ticks(4)
	t.ok(bad.is_empty(), "快冲出口子才按点灯，不换房间，停下来回头点着", bad)


func _wake() -> void:
	_new()
	await _by("yakou", 3.0)
	await _die()
	t.ok(m.room_id == "shop" and absf(h.position.x - m.room.spawn.x) < 0.02 and h.is_on_floor() and m.save.deaths == 1, "一盏没点过，回修锁铺屋里", [m.room_id, h.position])
	_new()
	await _by("yakou")
	await t.light()
	await _die()
	t.ok(m.room_id == "shop" and h.hp == h.full and m.save.lamp == "yakou", "头一次碎，点过灯也拉回修锁铺", [m.room_id, m.save.lamp])
	m.enter_room("cliff")
	await t.ticks(4)
	await _die()
	t.ok(_woke_by("yakou") and _lamp("yakou").lit, "再碎，不用重新歇，在崖脚碎了，回崖边路那盏边上醒", [m.room_id, h.position])
	await _by("yajiao")
	await t.light()
	m.enter_room("pavilion")
	await t.ticks(4)
	await _die()
	t.ok(_woke_by("yajiao"), "两盏都点过，回最后用过的那盏", [m.room_id, h.position])
	t.ok(h.full == int(h.Nums.shell(3)["hp"]) and m.deaths == 3 and m.save.deaths == 3, "碎过几次数着，血条照着变长", [h.full, m.deaths])
	await t.ticks(120)
	t.ok(m.room_id == "cliff" and h.hp == h.full and m.foes()[0].state == "wall", "醒来站着不动没事：影子还在墙上，也没走出门")
	await _by("yakou")
	await t.light()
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


## 他碎过，修锁铺屋里看得出来（docs/02「两只钟」）：头一次，她的影子照样黑，只少一条，台上多一张纸条；换到裹躯起，影子比猫的淡。
func _indoors() -> void:
	_new()
	m.enter_room("shop")
	await t.ticks(2)
	t.ok(_shade() == [0.0, 1.0, false], "没碎过：她的影子是整的，跟猫的一样黑，台上没有纸条", _shade())
	await _by("yakou", 3.0)
	await _die()
	t.ok(m.room_id == "shop" and _shade() == [1.0, 1.0, true], "头一次碎：影子照样黑，少了一条，台上多一张纸条", [m.room_id, _shade()])
	m.enter_room("village")
	await t.ticks(2)
	m._way = {"to": "shop"}
	m._through()
	await t.ticks(2)
	t.ok(m.room_id == "shop" and _shade() == [1.0, 1.0, true], "出去再翻回来，还是那样", [m.room_id, _shade()])
	var was: float = 1.0
	for i: int in range(2, h.Nums.SHELL.size()):
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		t.ok(_shade()[0] == 1.0 and _shade()[1] < was - 0.2 and (m.room._all.get_node("shade_cat") as MeshInstance3D).material_override.get_shader_parameter("strong") == null, "%s：她的影子又淡一截，猫的不变" % h.Nums.SHELL[i]["name"], _shade())
		was = _shade()[1]
	var a: Array = (m.room._all.get_node("shade_her") as MeshInstance3D).mesh.surface_get_arrays(0)
	var inside: Vector2 = Vector2(9.0, -9.0)             # 切掉的地方里，影子最黑的那一截从多低到多高
	var all_: Vector2 = Vector2(9.0, -9.0)               # 切掉的地方整个从多低到多高
	for i: int in a[Mesh.ARRAY_VERTEX].size():
		var c: Color = a[Mesh.ARRAY_COLOR][i]
		if c.g < 0.3:
			var y: float = a[Mesh.ARRAY_VERTEX][i].y
			all_ = Vector2(minf(all_.x, y), maxf(all_.y, y))
			if c.r > 0.95:
				inside = Vector2(minf(inside.x, y), maxf(inside.y, y))
	t.ok(inside.y - inside.x > 0.8 and all_.y > inside.y + 0.03 and all_.x < inside.x - 0.03, "抽掉的那一条从肩膀顶上切到底，两头都切断了", [inside, all_])
	_new()
	m.enter_room("shop")
	await t.ticks(2)
	t.ok(_shade() == [0.0, 1.0, false], "从头走：影子又是整的，纸条没了", _shade())


## 屋里这会儿：她的影子抽没抽掉一条、还剩几成，台上有没有纸条。
func _shade() -> Array:
	var s: ShaderMaterial = m.room._her
	return [s.get_shader_parameter("less"), s.get_shader_parameter("strong"), m.room._note.visible]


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
	await t.light()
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
	await t.light()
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
