extends RefCounted
## 修锁铺屋里的打光样间（试验）。换材质、开关这些跟残石古亭一套，在 t_film.gd 里查过了。
## 这里查这间自己的：四种光都搭得起来；没有怪；灯光只照该照的，弹光照不到人；走不出去、头顶不出去；他照不出影子，出了门还原。
## 底子那种（0，不写就是它）另外查：不用面光，投影子的灯不超过两盏，外头的光不落到屋里地上。这几条一破，1060 上就先慢下来。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var was: Variant = m.args.get("light")
	var meshes: Array[Node] = m.hero.figure.find_children("*", "MeshInstance3D", true, false)
	var before: Array = meshes.map(func(x: MeshInstance3D) -> int: return x.cast_shadow)
	m.args.erase("light")
	m.enter_room("indoor")
	t.ok(m.room.stage.pick == 0, "不写是哪种光，就是定下来的那种", m.room.stage.pick)
	_base(t, m.room.stage)
	await _head(t)
	for pick: int in [0, 1, 2, 3]:
		m.args["light"] = str(pick)
		m.enter_room("indoor")
		var room: Node3D = m.room
		var set_: Node3D = room.stage
		t.ok(set_.pick == pick and set_.env != null and set_.sun != null and not set_.lamps.is_empty(), "第 %d 种光搭起来了，油灯点着" % pick)
		t.ok(m.foes().is_empty(), "屋里只有他一个人，没有怪", m.foes())
		var soft: Array[Node] = set_.find_children("*", "OmniLight3D", false, false).filter(func(l: OmniLight3D) -> bool: return l.light_cull_mask & set_.L_WALL and l.light_cull_mask & 1 == 0)
		t.ok(soft.size() > 0 and soft.all(func(l: OmniLight3D) -> bool: return l.light_cull_mask & 3 == 0 and l.light_volumetric_fog_energy == 0.0), "弹光只照墙和地，不照人、不照雾", soft.size())
		t.ok(meshes.all(func(x: MeshInstance3D) -> bool: return x.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF), "他照不出影子")
		for x: float in [-3.5, 0.0, 3.5]:
			await t.put(x)
			t.near(m.hero.position.y, 0.0, 0.02, "人站在 x %.1f 的地上" % x)
	for side: String in ["left", "right"]:
		await t.put(-2.0 if side == "left" else 2.0)
		t.hold(side)
		await t.ticks(120)
		t.release()
		t.ok(absf(m.hero.position.x) < 4.5, "走到头让墙和窗台挡住", snappedf(m.hero.position.x, 0.01))
	await t.put(3.6)
	t.hold("right")
	for i: int in 3:                         # 跳上窗台再往外走，也出不去
		await t.tap("jump")
		await t.ticks(50)
	t.release()
	t.ok(m.hero.position.x < 4.9 and m.hero.position.y > 0.6, "跳得上窗台，出不了窗", [snappedf(m.hero.position.x, 0.01), snappedf(m.hero.position.y, 0.01)])
	if was == null:
		m.args.erase("light")
	else:
		m.args["light"] = was
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(meshes.map(func(x: MeshInstance3D) -> int: return x.cast_shadow) == before, "出了这间，他的影子还原了")


## 底子那种光省不省、对不对。
func _base(t: Node, set_: Node3D) -> void:
	t.ok(set_.find_children("*", "AreaLight3D", true, false).is_empty(), "底子不用面光")
	var points: Array[Node] = set_.find_children("*", "OmniLight3D", true, false) + set_.find_children("*", "SpotLight3D", true, false)
	var dark: Array[Node] = points.filter(func(l: Light3D) -> bool: return l.shadow_enabled)
	t.ok(points.size() <= 14 and dark.size() <= 2, "底子里点光不超过 14 盏，投影子的不超过 2 盏", [points.size(), dark.size()])
	var warm: Array[Node] = points.filter(func(l: Light3D) -> bool: return l.light_color.r > l.light_color.b + 0.05)
	t.ok(not warm.is_empty() and warm.all(func(l: Light3D) -> bool: return absf(l.position.x - set_.LAMP.x) < 0.5), "只有灯那儿是暖的，别处的光都没颜色", warm.size())
	var floor_: MeshInstance3D = set_.get_node("地")
	t.ok(floor_.layers & set_.sun.light_cull_mask == 0, "外头的光不落到屋里地上")
	var street: MeshInstance3D = set_.get_node("外头的街")
	t.ok(street.layers & set_.sun.light_cull_mask != 0 and street.layers & 2 != 0, "外头的街照得到天光，也接得住雨")
	var box: MeshInstance3D = set_._block(Vector3.ZERO, Vector3.ONE, null, 5, 0.006)
	var made: Array = box.mesh.surface_get_arrays(0)
	var out: bool = true
	for i: int in made[Mesh.ARRAY_VERTEX].size():
		out = out and made[Mesh.ARRAY_NORMAL][i].dot(made[Mesh.ARRAY_VERTEX][i]) > 0.0
	box.free()
	t.ok(out, "箱子、桌子的面朝外，看见的不是里头")
	t.ok(floor_.layers & set_.L_WALL == 0 and (set_.get_node("后墙") as MeshInstance3D).layers & set_.L_WALL != 0, "补灰只照墙，照不到地")


## 跳起来头不插进顶里：碰得到的顶是 2.7，画的是 2.9，中间留给伸直了的身子。
func _head(t: Node) -> void:
	await t.put(0.0)
	await t.tap("jump")
	var top: float = 0.0
	for i: int in 60:
		top = maxf(top, t.main.hero.position.y)
		await t.ticks(1)
	t.ok(top > 0.5 and top + 1.75 < t.main.room.stage.TALL, "屋里跳得起来，头顶不出去", snappedf(top, 0.01))
