extends RefCounted
## “天光”两间房：画和网格都在；小镇从头走得到崖边，不卡脚，换着地方起步上下坡也不绊，出了寨门镜头拉远，天和烛塔一路跟着；戏台两头是墙；地里照出来的人跟得上，台阶上照不出。

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	await _town()
	await _loom()
	m.enter_room("grey")
	await t.put(0.0)


## 该有图的地方都有图，网格都读得出来。
func _dressed(what: String) -> void:
	var none: PackedStringArray = []
	for id: String in m.room.skin:
		var mat: ShaderMaterial = m.room.skin[id]
		for u: Dictionary in mat.shader.get_shader_uniform_list():
			if u["hint"] == PROPERTY_HINT_RESOURCE_TYPE and mat.get_shader_parameter(u["name"]) == null:
				none.append("%s.%s" % [id, u["name"]])
	for c: Node in m.room.get_children():
		if c is MeshInstance3D and (c.mesh == null or c.mesh.get_surface_count() == 0):
			none.append(str(c.name))
	t.ok(none.is_empty(), what + "：画和网格一样不缺", none)


func _town() -> void:
	m.enter_room("town")
	_dressed("小镇")
	h.reset(Vector2(0.95, 0.0))
	await t.ticks(20)
	var r: Node3D = m.room
	t.ok(r._twins.size() == 1 and r._twins[h].visible, "平地上照得出他")
	t.ok(r.floor_under(Vector3(2.8, 0.7, 0.0)) == -INF, "台阶上照不出")
	t.near(r.floor_under(Vector3(10.0, 2.0, 0.0)), 1.35, 0.001, "跳起来，认得脚下那块地有多高")
	var sky: Node3D = r._with_cam.keys()[0]
	var over: float = sky.global_position.x - m.cam.global_position.x
	t.hold("right")
	var stuck: int = 0
	var x: float = h.position.x
	var wide: bool = false
	var early: bool = false
	for i: int in 2400:
		await t.ticks(1)
		stuck = stuck + 1 if absf(h.position.x - x) < 0.004 else 0
		x = h.position.x
		wide = wide or (x > 52.0 and m.cam.shot == m.cam.WIDE)
		early = early or (x < 45.0 and m.cam.shot != m.cam.PLAY)
		if stuck > 40:
			break
	t.release()
	t.ok(x > r.END - 0.6 and x < r.END, "一直往右，走得到崖边的石栏，中间不卡脚", x)
	t.near(h.position.y, 2.35, 0.05, "崖边的路有多高")
	t.ok(wide and not early, "出了寨门镜头才拉远", [wide, early])
	await t.ticks(4)
	t.near(sky.global_position.x - m.cam.global_position.x, over, 0.05, "走到崖边，烛塔还压在原来那个地方")
	t.near(r.skin["ground"].get_shader_parameter("sky_x"), m.cam.global_position.x, 0.05, "地上照见的天跟着走")
	await _slopes()


## 绊不绊脚看人踩在接头上的那一格差多少毫米，走一趟碰不上。所以换着起步的地方，两处坡，上去下来、走的跑的，一共四十八回。
func _slopes() -> void:
	var road: Array[Vector3] = m.room.ROAD
	var bad: PackedStringArray = []
	for k: int in 48:
		var i: int = k % 2
		var up: bool = k % 4 < 2
		var foot: Vector2 = Vector2(road[i].y - 1.0, road[i].z)
		var top: Vector2 = Vector2(road[i + 1].x + 1.5, road[i + 1].z)
		h.reset((foot if up else top) + Vector2(k * 0.0137, 0.0))
		t.hold("right" if up else "left")
		if k % 8 < 4:
			t.hold("run")
		var n: int = 0
		while n < 260 and (h.position.x < top.x if up else h.position.x > foot.x):
			await t.ticks(1)
			n += 1
		t.release()
		if n >= 260:
			bad.append("第 %d 回停在 %.2f 米" % [k, h.position.x])
	t.ok(bad.is_empty(), "换着地方起步，两处坡上下四十八回都不绊脚", bad)


func _loom() -> void:
	m.enter_room("loom")
	_dressed("戏台")
	var r: Node3D = m.room
	var e: Node3D = m.foes()[0]
	await t.ticks(4)
	t.ok(r._twins.size() == 2, "地里照得出他和她", r._twins.size())
	for s: String in ["left", "right"]:
		h.reset(Vector2(-5.4 if s == "left" else 5.6, 0.0))
		t.hold(s)
		for i: int in 120:
			h.hp = h.Nums.HP
			await t.ticks(1)
		t.release()
		t.ok(absf(h.position.x) < r.HALF and absf(h.position.x) > r.HALF - 0.6, "台子到塔楼的墙为止，" + ("左" if s == "left" else "右"), h.position.x)
	m.home()
	await t.ticks(4)
	t.ok(r._twins.size() == 2 and not r._twins.has(e), "换了一个她，倒影也跟着换")
