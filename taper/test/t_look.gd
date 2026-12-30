extends RefCounted
## 按 B 换着看新老主角：打开是老的；两副模型同一副骨架；换过去、换回来，人往哪走、每根骨头、手里的刀都跟没按一样，只有背着的刀贴到各自的背上。
## 刀正拔、正收、背着直接劈和架的时候按了先记着，做完再换。菜单开着不理。存档里一个字不多。新身子也过一遍背刀那些检查。

const Keys: GDScript = preload("res://core/keys.gd")
const Save: GDScript = preload("res://core/save.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const Sheath: GDScript = preload("res://test/t_sheath.gd")
const DIR: String = "user://自检换人"

var t: Node
var m: Node3D
var h: CharacterBody3D
var fig: Node3D
var foe: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	fig = h.figure
	t.ok(h.look.now == 0 and h.look.want == 0 and _seen() == [true, false], "打开就是老主角，新的收着", [h.look.now, _seen()])
	_bones()
	_soles()
	_shut()
	foe = Sheath.Rival.new()
	foe.position.x = 40.0
	m.enter_room("grey")
	m.room.add_child(foe)
	await _calm()
	await _reaching()
	await _holder()
	foe.free()
	await _elsewhere()
	await _saved()
	await _on_new()
	t.ok(h.look.now == 0 and _seen() == [true, false], "最后换回老的", h.look.now)
	m.enter_room("grey")
	await t.put(0.0)


## 按一下 B。
func _b() -> void:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = KEY_B
	e.pressed = true
	m._unhandled_input(e)


## 老的、新的，各看不看得见。
func _seen() -> Array:
	return h.look._kept.map(func(k: Dictionary) -> bool: return k["model"].visible)


# ---------------- 两副模型 ----------------

## 骨头一根对一根，站直的样子一样；料子是同一份；换着网格握拳。
func _bones() -> void:
	var a: Skeleton3D = h.look._kept[0]["_sk"]
	var b: Skeleton3D = h.look._kept[1]["_sk"]
	var off: float = 0.0
	var names: bool = a.get_bone_count() == b.get_bone_count()
	for i: int in mini(a.get_bone_count(), b.get_bone_count()):
		names = names and a.get_bone_name(i) == b.get_bone_name(i) and a.get_bone_parent(i) == b.get_bone_parent(i)
		off = maxf(off, a.get_bone_global_rest(i).origin.distance_to(b.get_bone_global_rest(i).origin))
	t.ok(names and a.get_bone_count() == 31 and off < 0.0005, "两副模型骨头一样：31 根，名字、上下级、长短都对得上", [a.get_bone_count(), b.get_bone_count(), off])
	for k: int in 2:
		var parts: Array[Node] = h.look._kept[k]["_sk"].find_children("*", "MeshInstance3D", true, false)
		t.ok(parts.size() >= 3 and parts.all(func(x: MeshInstance3D) -> bool: return x.material_override == fig.ink and x.has_meta("new") == (k == 1)), "%s：每块都是一身黑影，新的才带记号" % h.look.NAMES[k], parts.size())
		t.ok(h.look._kept[k]["_body"].get_blend_shape_count() >= 2 and h.look._kept[k]["_body"] in parts, "%s：手能握拳" % h.look.NAMES[k])
	t.ok(h.look._kept[0]["_holder"] == null and h.look._kept[1]["_holder"].get_blend_shape_count() == 1, "托刀的那片薄皮新的才有，会塌下去")
	var same: int = 0
	var size: int = fig._step
	for id: String in h.look._slides[1]:
		var c: Dictionary = h.moves.get_move(id)
		var x: int = int(c["start"]) * size
		var y: int = x + int(c["n"]) * size
		same += int(h.look._kept[0]["_d"].slice(x, y) != h.look._kept[1]["_d"].slice(x, y))
	t.ok(same == 4 and h.look._kept[0]["_d"].size() == h.look._kept[1]["_d"].size(), "手伸到背后够刀的四段是照新位置重算的", same)


## 站、走、跑，两副模型的鞋底踩得一样低。
func _soles() -> void:
	var low: Array[PackedFloat32Array] = [[], []]
	var s: RefCounted = Sheath.new()
	s.h = h
	for k: int in 2:
		if k == 1:
			_b()
		var skin: Array[Array] = s._skin(["foot_R", "foot_L", "toe_R", "toe_L"], -1.0)
		for c: Array in h.loco.clips:
			if c[0] in ["idle", "walk", "run"]:
				for i: int in range(0, int(c[2]), 40 if c[0] == "idle" else 5):
					var g: Array[Transform3D] = s._pose(h.moves.loco_back + int(c[1]) + i)
					var y: float = INF
					for p: Array in skin:
						y = minf(y, (g[p[0]] * p[1]).y)
					low[k].append(y)
	_b()
	var sunk: float = INF
	var float_: float = 0.0
	for i: int in low[0].size():
		sunk = minf(sunk, low[1][i])
		if low[0][i] < 0.003:                    # 老的这一格踩着地
			float_ = maxf(float_, low[1][i])
	t.ok(low[0].size() > 20 and sunk > -0.004 and float_ < 0.004, "站、走、跑，老的踩着地的那几格新的也踩着，鞋底不陷、不飘", [low[0].size(), sunk, float_])


## 菜单开着，B 不理；设置里也改不到 B 上。
func _shut() -> void:
	for page: Control in [m.pause, m.title, m.options, m.map]:
		var was: bool = page.visible
		page.visible = true
		_b()
		page.visible = was
		t.ok(h.look.want == 0 and h.look.now == 0, "%s开着，B 不理" % page.get_script().resource_path.get_file())
	t.ok(not Keys.rebind("attack", KEY_B), "改键改不到 B 上")
	_b()
	t.ok(h.look.now == 1 and _seen() == [false, true] and m.hud._flash == "新主角" and m.hud._flash_t > 0, "按一下，当场换成新的，字闪一下", [h.look.now, m.hud._flash])
	_b()
	t.ok(h.look.now == 0 and _seen() == [true, false] and m.hud._flash == "老主角", "再按一下，换回老的", [h.look.now, m.hud._flash])


# ---------------- 一样的按键走两遍 ----------------

## 走一遍，走到 at 里的那几格按 B。做什么：set = 摆好以后先干什么，keys = 第几格按住（松开）哪个动作。每一格记下人在哪、每根骨头、刀在不在手里、背着的刀离该在的地方多远。
func _play(set_: Callable, keys: Dictionary, n: int, at: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	await set_.call()
	for i: int in n:
		for k: Array in keys.get(i, []):
			if k[1]:
				t.hold(k[0])
			else:
				t.release(k[0])
		var at_once: bool = false
		if i in at:
			var was: int = h.look.now
			_b()
			at_once = h.look.now != was
		await t.ticks(1)
		var sk: Skeleton3D = fig._sk
		var g: Array[Transform3D] = []
		for b: int in fig._n:
			g.append(sk.get_bone_global_pose(b))
		out.append({"at": m.room.origin + h.position + fig.position, "face": fig._face, "g": g, "held": h.blade.held, "now": h.look.now, "once": at_once, "busy": h._reaching(),
			"off": 0.0 if h.blade.held else fig._on_back(g[fig._chest], g[fig._spine]).origin.distance_to(g[fig._hilt].origin)})
	t.release()
	foe_on(false)
	return out


func foe_on(on: bool) -> void:
	if is_instance_valid(foe):
		foe.on = on


## 不按 B 走一遍，按着走一遍，一格一格比。wait = 该不该等手上的事做完。
func _twice(what: String, set_: Callable, keys: Dictionary, n: int, at: Array, wait: bool = false) -> void:
	var a: Array[Dictionary] = await _play(set_, keys, n, [])
	var b: Array[Dictionary] = await _play(set_, keys, n, at)
	var body: float = 0.0
	var blade: float = 0.0
	var back: float = 0.0
	var turns: PackedInt32Array = []
	for i: int in n:
		body = maxf(body, a[i]["at"].distance_to(b[i]["at"]) + absi(a[i]["face"] - b[i]["face"]))
		for k: int in fig._n:
			if k != fig._hilt:
				body = maxf(body, a[i]["g"][k].origin.distance_to(b[i]["g"][k].origin))
		var tip: float = (a[i]["g"][fig._hilt] * (Vector3.UP * fig.BLADE)).distance_to(b[i]["g"][fig._hilt] * (Vector3.UP * fig.BLADE))
		if a[i]["held"] or b[i]["now"] == 0:         # 在手里、或者还没换：跟没按一样
			blade = maxf(blade, tip + absi(int(a[i]["held"]) - int(b[i]["held"])))
		else:
			back = maxf(back, b[i]["off"])
		if b[i]["now"] != (b[i - 1]["now"] if i > 0 else 0):
			turns.append(i)
	t.ok(body < 0.0005, "%s，按 B 换来换去，人和每根骨头跟没按一样" % what, body)
	t.ok(blade < 0.0005 and back < 0.002, "%s，刀在手里的不动，背着的一直贴在背上，不闪" % what, [blade, back])
	if wait:
		var k: int = turns[0] if turns.size() == 1 else 0
		t.ok(k > int(at[0]) and not a[k - 1]["busy"] and a[k - 2]["busy"], "%s，先记着，手上的事一完就换" % what, [at, turns])
	else:
		t.ok(turns == PackedInt32Array(at) and at.all(func(i: int) -> bool: return b[i]["once"]), "%s，按下去当场就换" % what, [at, turns])
	if h.look.want != 0:
		_b()
	await t.ticks(1)
	t.ok(h.look.now == 0, "%s，换得回来" % what)


## 摆在木桩那间的一头。held = 刀在手里。
func _grey(held: bool = false, then: Callable = Callable()) -> Callable:
	return func() -> void:
		await t.put(-8.0)
		h.blade.held = held
		h._keep = 999 if held else 0
		await t.ticks(2)
		if then.is_valid():
			then.call()


func _calm() -> void:
	var on: Callable = func(a: String) -> Array: return [a, true]
	var off: Callable = func(a: String) -> Array: return [a, false]
	await _twice("站着", _grey(), {}, 40, [5, 25])
	await _twice("走着", _grey(), {0: [on.call("right")]}, 60, [15, 40])
	await _twice("跑着掉头", _grey(), {0: [on.call("right"), on.call("run")], 40: [off.call("right"), on.call("left")]}, 80, [20, 46, 52, 70])
	await _twice("跳起来", _grey(), {0: [on.call("jump")], 4: [off.call("jump")]}, 60, [6, 20])
	await _twice("影穿", _grey(), {0: [on.call("dodge")], 2: [off.call("dodge")]}, 50, [4, 12])
	await _twice("刀在手里连着砍", _grey(true), {0: [on.call("attack")], 2: [off.call("attack")], 16: [on.call("attack")], 18: [off.call("attack")]}, 70, [6, 22])
	await _twice("挨了一下", _grey(false, func() -> void: h._take_hit(h.position.x + 1.0, 1, false, foe)), {}, 50, [8, 20])


func _reaching() -> void:
	for at: int in [3, 14, 40]:
		await _twice("拔刀第 %d 格" % at, _grey(false, foe_on.bind(true)), {}, 90, [at], true)
	for at: int in [4, 40, 84]:
		await _twice("收刀第 %d 格" % at, _grey(true, func() -> void: h._keep = 0), {}, 130, [at], true)
	for at: int in [2, 5]:
		await _twice("刀背着就劈，第 %d 格" % at, _grey(), {0: [["attack", true]], 2: [["attack", false]]}, 120, [at], true)
		await _twice("刀背着就架，第 %d 格" % at, _grey(), {0: [["parry", true]], 2: [["parry", false]]}, 60, [at], true)
	for a: String in ["chansi", "chuanzhen", "huifeng"]:
		await _twice("刀背着就放%s" % h.moves.get_move(a)["title"], _grey(), {0: [[a, true]], 2: [[a, false]]}, 40, [2], true)


## 新身子背上托刀的薄皮：刀背着就撑着，拔走了塌下去贴着背，不然腰后头鼓一个包；收回来又撑起来。
func _holder() -> void:
	await _grey().call()
	_b()
	var x: MeshInstance3D = fig._holder
	await t.ticks(2)
	var on_back: float = x.get_blend_shape_value(0)
	foe_on(true)
	while not h.blade.held:
		await t.ticks(1)
	await t.ticks(int(fig.SLACK))
	var out: float = x.get_blend_shape_value(0)
	foe_on(false)
	h._keep = 0
	while h.blade.held:
		await t.ticks(1)
	await t.ticks(int(fig.SLACK))
	t.ok(on_back == 0.0 and out == 1.0 and x.get_blend_shape_value(0) == 0.0, "刀拔走，托刀的皮塌下去贴着背；收回来又撑起来", [on_back, out, x.get_blend_shape_value(0)])
	await t.ticks(60)
	_b()


## 点灯、醒来、翻窗、上石阶。
func _elsewhere() -> void:
	var by_lamp: Callable = func(then: Callable) -> Callable:
		return func() -> void:
			if m.room_id != Lamps.ALL["yakou"]["room"]:
				m.enter_room(Lamps.ALL["yakou"]["room"])
			var x: float = Lamps.ALL["yakou"]["x"] - 0.35 - m.room.origin.x
			h.reset(Vector2(x, m.room.height(x)))
			await t.ticks(10)
			if then.is_valid():
				then.call()
	await _twice("点灯", by_lamp.call(Callable()), {0: [["use", true]], 2: [["use", false]]}, 100, [12, 45])
	await _twice("醒来", by_lamp.call(func() -> void: h.wake()), {}, 110, [10, 50])
	var shop: Callable = func() -> void:
		m.enter_room("shop")
		await t.put(4.22)
	await _twice("翻窗", shop, {0: [["jump", true]], 1: [["jump", false]]}, 80, [10, 30])


## 换成新的走一遍翻窗、点灯，存下来的跟老的走一遍一个字不差。
func _saved() -> void:
	var was: String = Save.keep_in(DIR)
	var kept: Save = m.save
	var got: PackedStringArray = []
	for k: int in 2:
		_clean()
		m.save = Save.new()
		m.save.on = true
		m._beaten.clear()
		if k == 1:
			_b()
		m.enter_room("shop")
		await t.put(4.22)
		await t.tap("jump")
		await t.ticks(80)
		m.save.rest("yakou")
		got.append(FileAccess.get_file_as_string(m.save.path))
	_b()
	t.ok(got[0].length() > 20 and got[0] == got[1] and h.look.now == 0, "新的走过一间房再换回来，存档里一个字不多", got)
	_clean()
	Save.keep_in(was)
	m.save = kept


func _clean() -> void:
	for f: String in DirAccess.get_files_at(DIR) if DirAccess.dir_exists_absolute(DIR) else []:
		DirAccess.remove_absolute(DIR + "/" + f)


## 换成新的，把背刀那一整套检查再过一遍。
func _on_new() -> void:
	m.enter_room("grey")
	await t.put(0.0)
	_b()
	t.ok(h.look.now == 1, "换成新的")
	await Sheath.new().run(t)
	await t.put(0.0)
	_b()
