extends RefCounted
## 修锁铺外头（试验）：照残石古亭那间接出来的，换材质、开关、量帧用的都是它那一套，那些在 t_film.gd 里查过了。
## 这里查这条街自己的：没有模型也搭得起来；没有怪；平路跟第一章一样高；哪儿看景；灯和窗里那片光一起晃；哪盏灯只照谁；雨不穿过两头的屋顶。

const VILLAGE: GDScript = preload("res://rooms/village/village_room.gd")


func run(t: Node) -> void:
	var m: Node3D = t.main
	var fps: int = Engine.max_fps
	m.enter_room("street")
	var room: Node3D = m.room
	var set_: Node3D = room.stage
	t.ok(set_ is Node3D and set_.env != null and set_.sun != null and set_.window != null, "布景搭起来了：有天、有逆光、有窗里照出来的光")
	t.ok(m.foes().is_empty(), "街上只有他一个人，没有怪", m.foes())
	# 第一章的路在这一段是平的，高低一样，换过来以后走、跳、打的地方才不用重做
	var flat: bool = true
	for i: int in VILLAGE.ROAD.size() - 1:
		var a: Vector2 = VILLAGE.ROAD[i]
		var b: Vector2 = VILLAGE.ROAD[i + 1]
		if b.x > room.left and a.x < room.right:
			flat = flat and a.y == 0.0 and b.y == 0.0
	t.ok(flat, "第一章这一段路也是平的，跟这间一样高")
	for x: float in [-10.5, 4.0, 18.0, 30.5]:
		await t.put(x)
		t.near(m.hero.position.y, 0.0, 0.02, "人站在 x %.1f 的路面上" % x)
	await t.put(room.spawn.x)
	t.ok(m.cam.shot == m.cam.WIDE, "站在修锁铺窗下是看景的镜头")
	await t.put(22.0)
	t.ok(m.cam.shot == m.cam.PLAY, "走到隔壁客舍，镜头推回平时")
	# 灯：窗口那一团暖和窗里照出来的一片是同一个灯芯；两道天光只照墙、只照路，都不照人，不然人就不黑了
	await t.ticks(3)
	t.near(set_.window.light_energy / set_.WINDOW, set_.lamps[0].light_energy / set_.LAMP, 0.02, "窗里照出来的光跟着灯芯一起晃")
	var soft: Array[Node] = set_.find_children("*的天光", "DirectionalLight3D", false, false)
	t.ok(soft.size() == 2 and soft.all(func(l: DirectionalLight3D) -> bool: return not l.shadow_enabled and l.light_cull_mask & 3 == 0 and l.light_volumetric_fog_energy == 0.0), "两道天光只照墙和路，不照人、不照雾", soft.size())
	t.ok(set_.halo.light_cull_mask == 0, "灯晕那盏只照雾")
	room.look.on["灯影"] = false
	room.look.apply()
	var dark: bool = not set_.lamps[0].shadow_enabled and not set_.window.shadow_enabled
	room.look.on["灯影"] = true
	room.look.apply()
	t.ok(dark and set_.lamps[0].shadow_enabled and set_.window.shadow_enabled, "“灯影”这个开关两盏都管")
	# 量高低的那张图要盖住镜头看得到的两头，盖不到的地方雨会穿过屋顶
	var roof: Node3D = room.look.rain.roof
	t.ok(roof.position.x - roof.size.x * 0.5 <= room.left - 10.0 and roof.position.x + roof.size.x * 0.5 >= room.right + 10.0, "雨从这头到那头都量得到屋顶", [roof.position.x, roof.size.x])
	for side: String in ["left", "right"]:
		await t.put(room.left + 2.0 if side == "left" else room.right - 2.0)
		t.hold(side)
		await t.ticks(240)
		t.release()
		t.ok(m.hero.position.x > room.left - 0.6 and m.hero.position.x < room.right + 0.6, "两头有墙，走不出去", snappedf(m.hero.position.x, 0.01))
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(Engine.max_fps == fps and m.cam.attributes == null, "出了这间，渲染的开关都还原了", [Engine.max_fps, m.cam.attributes])
