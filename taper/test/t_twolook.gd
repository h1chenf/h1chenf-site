extends "res://test/t_skylight.gd"
## “黑白片”“一道光”两种画法，小镇和戏台各一间：画一样不缺；黑白片一点颜色不留；沿街的灯隔得开，站在哪盏跟前一屏里就只有那一盏；
## 街上的灯照得出影子，塔顶漏进戏台的那道光照不出、也不跟着人；她比主角浅，叠在一起分得开；重来一回、换了间房，都不走样。

const LENS: Shader = preload("res://rooms/twolook/lens.gdshader")
const Street: GDScript = preload("res://rooms/twolook/town_two.gd")
const Stage: GDScript = preload("res://rooms/twolook/loom_two.gd")


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	_lamps_apart()
	for id: String in ["town_bw", "town_lamp"]:
		await _street(id)
	for id: String in ["loom_bw", "loom_lamp"]:
		await _stage(id)
	await _swap()
	m.enter_room("grey")
	t.ok(_lens() == null, "回到别的房间，罩在屏幕上的那层跟着走了")
	await t.put(0.0)


## 罩在整屏上的那一层，没有就是空的。
func _lens() -> ShaderMaterial:
	for l: Node in m.room.get_children():
		if l is CanvasLayer:
			for r: Node in l.get_children():
				if r is ColorRect and r.material is ShaderMaterial and r.material.shader == LENS:
					return r.material
	return null


func _lamps_apart() -> void:
	var half: float = m.cam.SHOTS[m.cam.PLAY].view * 16.0 / 9.0 * 0.5
	var least: float = INF
	for i: int in Street.LAMPS.size() - 1:
		least = minf(least, Street.LAMPS[i + 1].x - Street.LAMPS[i].x)
	t.ok(least > half, "站在一盏灯跟前，一屏里看不到第二盏", "最近的两盏隔 %.1f 米，半屏 %.1f 米" % [least, half])
	t.ok(Street.LAMPS.size() == Street.FEET.size(), "每盏灯都知道脚下的地多高")


func _street(id: String) -> void:
	m.enter_room(id)
	var r: Node3D = m.room
	_dressed(r.title)
	var lens: ShaderMaterial = _lens()
	t.ok(lens != null and is_equal_approx(lens.get_shader_parameter("drain"), 1.0 if id == "town_bw" else 0.0), r.title + "：黑白片抽掉颜色，一道光不抽")
	for i: int in range(1, 4):
		var l: Vector4 = Street.LAMPS[i]
		h.reset(Vector2(l.x + 1.0, r.floor_under(Vector3(l.x + 1.0, 9.0, 0.0)) + 0.01))
		await t.ticks(30)
		if id == "town_bw":
			t.ok(r._casts.is_empty(), r.title + "：灯只剩一个白点，不照东西，也就没有影子")
			break
		var c: Node3D = r._casts.get(h)
		t.ok(c != null and c.visible, r.title + "：第 %d 盏灯底下有他的影子" % (i + 1))
		var from: Vector3 = c._skins[0].get_shader_parameter("lamp")
		t.near(from.x, l.x, 0.001, r.title + "：影子是跟前这盏灯投的")
		t.near(c._skins[0].get_shader_parameter("ground"), h.position.y, 0.06, r.title + "：影子落在脚下那块地上")


func _stage(id: String) -> void:
	m.enter_room(id)
	var r: Node3D = m.room
	_dressed(r.title)
	var lens: ShaderMaterial = _lens()
	t.ok(lens != null and is_equal_approx(lens.get_shader_parameter("drain"), 1.0 if id == "loom_bw" else 0.0), r.title + "：黑白片抽掉颜色，一道光不抽")
	_dressed_her(r)
	t.ok(r.skin.has("beam") == (id == "loom_lamp"), r.title + "：只有一道光这套，台上才有那道光")
	if id == "loom_lamp":
		var beam: Node3D
		for c: Node in r.get_children():
			if c is MeshInstance3D and c.material_override == r.skin["beam"]:
				beam = c
		var was: Transform3D = beam.global_transform
		t.hold("right")
		for i: int in 90:
			h.hp = h.Nums.HP
			await t.ticks(1)
		t.release()
		t.ok(h.position.x > -3.0 and beam.global_transform == was and r.skin["beam"].get_shader_parameter("shaft_foot") == Stage.FOOT, r.title + "：人走开了，那道光还在原地")
	t.ok(not ("_casts" in r), r.title + "：塔顶的光照不出影子")
	m.home()
	await t.ticks(2)
	_dressed_her(r)


## 停住那一页上换画法：小镇里人留在原地，戏台重新开打；别的房间没有这一排。
func _swap() -> void:
	m.enter_room("town_bw")
	h.reset(Vector2(20.0, 1.36))
	await t.ticks(20)
	await _press("一道光")
	t.ok(m.room_id == "town_lamp" and absf(h.position.x - 20.0) < 0.1 and not m.pause.visible, "小镇换画法，人还站在原地", [m.room_id, h.position.x])
	m.enter_room("loom_lamp")
	await _press("黑白片")
	t.ok(m.room_id == "loom_bw" and m.foes().size() == 1 and absf(h.position.x - m.room.spawn.x) < 0.1, "戏台换画法，重新开打", [m.room_id, h.position.x])
	m.enter_room("crane")
	m.pause.open()
	t.ok(_find("黑白片") == null and _find("去开局小镇") != null, "打鹤那间没有画法可换，去得了小镇")
	m.pause.close()


func _find(s: String) -> Button:
	for b: Button in m.pause.find_children("*", "Button", true, false):
		if b.text == s:
			return b
	return null


func _press(s: String) -> void:
	m.pause.open()
	await t.get_tree().process_frame
	_find(s).pressed.emit()
	await t.ticks(4)


## 她身上穿的是这种画法的，最暗的地方也比主角浅。
func _dressed_her(r: Node3D) -> void:
	var her: Node3D = m.foes()[0]
	var right: bool = her.figure.skin.shader == Stage.PUPPET
	for s: ShaderMaterial in her.figure.steel:
		right = right and s.shader == Stage.PUPPET
	t.ok(right and her.strings.material_override == r.skin.get("lines"), r.title + "：她、剪子、丝线都换成了这种画法")
	if not right:
		return
	var own: Vector3 = her.figure.skin.get_shader_parameter("dark") * 0.75
	var his: Vector3 = Vector3(0.045, 0.048, 0.060)
	var ink: Variant = h.figure.ink.get_shader_parameter("tint")
	if ink is Color:
		his = Vector3(ink.r, ink.g, ink.b)
	elif ink is Vector3:
		his = ink
	var gap: float = pow(own.dot(Vector3.ONE) / 3.0, 0.4545) - his.dot(Vector3.ONE) / 3.0
	t.ok(gap > 0.05, r.title + "：她最暗的地方也比主角浅，叠在一起分得开", snappedf(gap, 0.001))
