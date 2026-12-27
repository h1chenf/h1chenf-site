extends RefCounted
## 送行驿门口：三套画法的画和网格一样不缺，按 1、2、3 当场换，换画法不动人也不动敌人；从屋门口走得到台地尽头，石阶不绊脚；
## 平地照得出人，石阶上照不出；勾线那套才有外头那圈粗线；走出这间房，主角还是原来的样子。

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	var ink: Shader = h.figure.ink.shader
	m.enter_room("street")
	_dressed()
	await _looks()
	await _walk()
	await _mirror()
	m.enter_room("grey")
	t.ok(h.figure.ink.shader == ink, "走出这间房，主角还是原来那身")
	await t.put(0.0)


## 该有图的地方都有图，网格都读得出来，三套都看一遍。
func _dressed() -> void:
	var r: Node3D = m.room
	var none: PackedStringArray = []
	for i: int in r.LOOKS.size():
		r.relook(i)
		for id: String in r.skin:
			var mat: ShaderMaterial = r.skin[id]
			if mat.shader.get_shader_uniform_list().is_empty():
				none.append(id + " 编不过")         # 写错一个字，那一层就整片变黑，画面不出来看不见
			for u: Dictionary in mat.shader.get_shader_uniform_list():
				if u["hint"] == PROPERTY_HINT_RESOURCE_TYPE and mat.get_shader_parameter(u["name"]) == null:
					none.append("%d %s.%s" % [i + 1, id, u["name"]])
	for c: Node in r.get_children():
		if c is MeshInstance3D and (c.mesh == null or c.mesh.get_surface_count() == 0):
			none.append(str(c.name))
	r.relook(0)
	for s: Shader in [r.FIGURE, r.Mirror.GLASS]:
		if s.get_shader_uniform_list().is_empty():
			none.append(s.resource_path + " 编不过")
	t.ok(none.is_empty(), "三套的画和网格一样不缺，画它们的那几段都编得过", none)
	var near: ArrayMesh = load(r.ART + "near.res")
	var kind: int = (near.surface_get_format(0) >> Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT) & Mesh.ARRAY_FORMAT_CUSTOM_MASK
	t.ok(kind == Mesh.ARRAY_CUSTOM_RGB_FLOAT, "外头那圈线往哪鼓，存成整精度的小数（八位的在这个渲染器里传不全）", kind)


## 按键换画法：换的只有画，人站在哪、敌人几滴血、打到第几格都不变。
func _looks() -> void:
	var r: Node3D = m.room
	var e: Node3D = m.foes()[0]
	e.passive = true
	h.reset(Vector2(-2.0, 0.0))
	await t.ticks(10)
	e.hp = 20.0
	var seen: Dictionary[String, bool] = {}
	for i: int in [1, 2, 0]:
		var at: Vector3 = h.position
		await _press(KEY_1 + i as Key)
		t.ok(r.look == i, "按 %d 换成%s" % [i + 1, r.LOOKS[i]["name"]], r.look)
		seen[r.skin["near"].get_shader_parameter("front").resource_path] = true
		t.ok((r.skin["near"].next_pass != null) == (r.LOOKS[i]["id"] == "line"), "外头那圈粗线只有勾线那套有")
		t.ok(m.foes()[0] == e and e.hp == 20.0 and h.position.distance_to(at) < 0.02, "换画法不动人，也不动敌人")
	t.ok(seen.size() == 3, "三套是三份画", seen.keys())
	t.ok(r.looks().size() == 3, "三套各有名字，写在底下和 Esc 那一页", r.looks())
	await _press(KEY_TAB)
	await _press(KEY_2)
	t.ok(m.lab.on and m.lab.speed == 2 and r.look == 0, "练功房开着的时候，1、2、3 是快慢，不换画法", [m.lab.speed, r.look])
	await _press(KEY_TAB)


func _press(key: Key) -> void:
	for down: bool in [true, false]:
		var k: InputEventKey = InputEventKey.new()
		k.physical_keycode = key
		k.pressed = down
		Input.parse_input_event(k)
		await t.ticks(2)


## 从最左走到最右：中间不卡脚，石阶上得去，台地上镜头拉远，镜头不转。
func _walk() -> void:
	var r: Node3D = m.room
	m.foes()[0].passive = true
	h.reset(Vector2(r.left + 0.6, 0.0))
	t.hold("right")
	var stuck: int = 0
	var x: float = h.position.x
	var early: bool = false
	var tilted: bool = false
	for i: int in 2400:
		await t.ticks(1)
		stuck = stuck + 1 if absf(h.position.x - x) < 0.004 else 0
		x = h.position.x
		early = early or (x < 9.0 and m.cam.shot != m.cam.PLAY)
		tilted = tilted or not m.cam.rotation.is_equal_approx(Vector3(-m.cam.TILT, 0.0, 0.0))
		if stuck > 40:
			break
	t.ok(x > r.right - 0.8 and x <= r.right, "一直往右，走得到台地尽头，中间不卡脚", snappedf(x, 0.01))
	t.near(h.position.y, r.STEPS[1].y, 0.05, "台地有多高")
	t.ok(m.cam.shot == m.cam.WIDE and not early, "上了台地镜头才拉远")
	t.release()
	stuck = 0
	t.hold("left")
	for i: int in 2400:
		await t.ticks(1)
		stuck = stuck + 1 if absf(h.position.x - x) < 0.004 else 0
		x = h.position.x
		if stuck > 40:
			break
	t.release()
	t.ok(x < r.left + 0.8 and absf(h.position.y) < 0.05, "再走回来，下得了石阶，走得到最左头", [snappedf(x, 0.01), snappedf(h.position.y, 0.01)])
	t.ok(not tilted, "走一趟镜头没转过")
	await _stairs()


## 绊不绊脚看人踩在接头上的那一格差多少毫米，走一趟碰不上。所以换着起步的地方，走的跑的，上去下来各二十四回。
func _stairs() -> void:
	var r: Node3D = m.room
	var bad: PackedStringArray = []
	for k: int in 48:
		var up: bool = k % 2 == 0
		var foot: Vector2 = Vector2(r.STEPS[0].x - 1.0, 0.0)
		var top: Vector2 = Vector2(r.STEPS[1].x + 1.5, r.STEPS[1].y)
		h.reset((foot if up else top) + Vector2(k * 0.0137, 0.0))
		t.hold("right" if up else "left")
		if k % 4 < 2:
			t.hold("run")
		var i: int = 0
		while i < 240 and (h.position.x < top.x if up else h.position.x > foot.x):
			await t.ticks(1)
			i += 1
		if i >= 240:
			bad.append("第 %d 回停在 %.2f 米" % [k, h.position.x])
		t.release()
	t.ok(bad.is_empty(), "换着地方起步上下石阶四十八回，走的跑的都不绊脚", bad)


func _mirror() -> void:
	var r: Node3D = m.room
	m.foes()[0].passive = true
	h.reset(Vector2(-2.0, 0.0))
	await t.ticks(20)
	var e: Node3D = m.foes()[0]
	t.ok(r._mirrors.size() == 2 and r._mirrors[h].visible and r._mirrors[e].visible, "平地上照得出他和倾担", r._mirrors.size())
	t.ok(r.floor_under(Vector3(7.0, 0.7, 0.0)) == -INF, "石阶上照不出")
	t.near(r.floor_under(Vector3(10.0, 2.4, 0.0)), 1.5, 0.001, "台地上跳起来，认得脚下那块地有多高")
	m.home()
	await t.ticks(4)
	t.ok(r._mirrors.size() == 2 and not r._mirrors.has(e), "换了一只新的，倒影也跟着换")
