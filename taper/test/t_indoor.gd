extends RefCounted
## 修锁铺屋里的打光样间（试验）。换材质、开关这些跟残石古亭一套，在 t_film.gd 里查过了。
## 这里查这间自己的：三种光都搭得起来；没有怪；灯光只照该照的，弹光照不到人；走不出去；他照不出影子，出了门还原。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var was: Variant = m.args.get("light")
	var meshes: Array[Node] = m.hero.figure.find_children("*", "MeshInstance3D", true, false)
	var before: Array = meshes.map(func(x: MeshInstance3D) -> int: return x.cast_shadow)
	for pick: int in [1, 2, 3]:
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
	if was == null:
		m.args.erase("light")
	else:
		m.args["light"] = was
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(meshes.map(func(x: MeshInstance3D) -> int: return x.cast_shadow) == before, "出了这间，他的影子还原了")
