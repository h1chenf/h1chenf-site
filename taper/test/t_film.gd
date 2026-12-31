extends RefCounted
## 残石古亭试验房：没有素材也搭得起来；只有他一个人，没有怪；人、敌人、墨点换成照得到光的材质，出了房间全换回去；每样效果都能单独开关；
## 架住的火星亮一下就灭；两头有墙；不往打鹤那间的记录里写东西。画面对不对这里看不了（无头不画），要另外真渲染一遍。

const FLAT: Shader = preload("res://look/silhouette.gdshader")
const MELT: Shader = preload("res://look/melting.gdshader")
const Kit: GDScript = preload("res://rooms/film/kit.gd")
const Look: GDScript = preload("res://rooms/film/look.gd")


## 替飞宇那份记录挨着的：只数写了几次，不真写。那份存在 user:// 里，几份工程共用，自检碰了就把他的次数清空了。
class NoWrite extends "res://core/picks.gd":
	var wrote: int = 0
	func save() -> void:
		wrote += int(keep)


func run(t: Node) -> void:
	var m: Node3D = t.main
	var vp: Viewport = m.get_viewport()
	var before: Array = [vp.scaling_3d_scale, vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color, Engine.max_fps]
	var helped: bool = m.hud.help
	var real: RefCounted = m.picks
	var spy: NoWrite = NoWrite.new()
	spy.main = m
	m.picks = spy
	m.enter_room("film")
	var room: Node3D = m.room
	var door: int = spy.wrote                # 进门以前存的是上一间的，不算
	m.picks.add("出招试一下")
	m.picks.save()
	t.ok(not spy.keep and spy.wrote == door, "进了试验房，出的招不往记录里写")
	t.ok(not m.hud.help and not room.look.table, "进门先看画面：按键说明和开关表都收着")
	t.ok(room.stage != null and room.stage.env != null and room.stage.sun != null and not room.stage.lamps.is_empty(), "布景搭起来了：有天、有逆光、有灯")
	t.ok(room.stage.kit.missing.size() >= 0 and not room.stage.kit.surfaces.is_empty(), "素材在不在都有材质可用", room.stage.kit.missing)
	# 自家资产库的件：照看样台那样穿；插在水里的换成会剪倒影的那份，扫描来的、没下水的不动；风雨一处改
	var kit: RefCounted = room.stage.kit
	var how: Callable = kit.Dress.of
	t.ok(how.call("zc_cliff_e")["grain_bump"] == 0.7 and how.call("zc_cliff_h")["wet"] == 0.5 and how.call("zc_cliff_e")["wet"] == 0.6, "穿法照最长的那个开头找")
	t.ok(how.call("zc_dock_a")["as"] == "plant" and not how.call("zc_dock_end").has("as") and how.call("zc_ruin_gable_tuft")["as"] == "leaf", "酸模是草，码头不是；墙上长的草照草叶穿")
	t.ok(how.call("zc_reed_a_far")["near"] == 0.0 and not how.call("zc_reed_a").has("near") and not how.call("zc_reed_a")["shadow"], "远处的芦苇不画水往下淌，草木都不投影子")
	t.ok(how.call("zc_sling8")["much"] == 1.5 and how.call("zc_sling16")["as"] == "rope" and how.call("zc_fence_edge")["as"] == "rope" and how.call("zc_shaft_ladder")["as"] == "rope", "吊桥、栏杆、废梯井的绳头跟着风飘，藤网桥更爱动")
	t.ok(how.call("zc_fall_a").has("grain_bump") and not how.call("zc_fallen_snag").has("grain_bump") and how.call("zc_well_wall_a")["grain_bump"] == 0.6 and how.call("zc_stair_worn_low")["wet"] == 0.5, "塌石、井壁有石头的细粒，倒树没有；长石阶照路穿")
	var tub: Array[MeshInstance3D] = []
	for q: Array in [[kit.S_UV, 1.0, -1.0], [kit.S_UV, 1.0, 3.0], [kit.S_UV, 0.0, -1.0], [kit.S_PLANT, 0.0, 3.0], [kit.S_ROPE, 1.0, -1.0]]:          # [着色器, 是不是自家的, 比水面高多少]
		var box: MeshInstance3D = MeshInstance3D.new()
		box.mesh = BoxMesh.new()
		var paint: ShaderMaterial = kit._surface(q[0], "没有这套", Vector3.ONE)
		paint.set_shader_parameter("damp_map", q[1])
		box.set_surface_override_material(0, paint)
		box.position.y = room.stage.water.top + q[2]
		room.stage.add_child(box)
		tub.append(box)
	# 一座假桥：桥面五根骨头，两头拴死；右头挂一根三节的绳
	var bridge: Skeleton3D = Skeleton3D.new()
	for q: Array in [["deck_0", 0.0, 0.0], ["deck_1", 2.0, 0.0], ["deck_2", 4.0, 0.0], ["deck_3", 6.0, 0.0], ["deck_4", 8.0, 0.0], ["hang_0", 8.0, 3.0], ["hang_1", 8.0, 2.0], ["hang_2", 8.0, 1.0]]:
		bridge.set_bone_rest(bridge.add_bone(q[0]), Transform3D(Basis.IDENTITY, Vector3(q[1], q[2], 0.0)))
	bridge.reset_bone_poses()
	var holder: Node3D = Node3D.new()
	holder.add_child(bridge)
	kit.hang(holder)
	room.stage.add_child(holder)
	kit.settle(room.stage, room.stage.water.top)
	var worn: Array = tub.map(func(x: MeshInstance3D) -> Shader: return (x.get_surface_override_material(0) as ShaderMaterial).shader)
	t.ok(worn == [kit.S_WADE, kit.S_UV, kit.S_UV, kit.S_PLANT, kit.S_ROPE], "资产库的件只有插进水里的才换材质，绳子那份自己会剪", worn.map(func(x: Shader) -> String: return x.resource_path.get_file()))
	for i: int in [0, 4]:
		t.near(tub[i].get_surface_override_material(0).get_shader_parameter("water_top"), room.stage.water.top, 0.001, "剪在水面上")
	room.look.on["雨"] = false
	room.look.apply()
	var dry: float = tub[3].get_surface_override_material(0).get_shader_parameter("rain")
	room.look.on["雨"] = true
	room.look.apply()
	t.ok(kit.greens.size() == 2 and dry == 0.0 and tub[3].get_surface_override_material(0).get_shader_parameter("rain") == 1.0, "雨一关，草叶上也不再有雨点砸", dry)
	t.ok(kit.sways.size() == 1 and kit.sways[0].wind == kit.wind, "带骨架的自己挂上了风", kit.sways)
	var off: Array[float] = []
	for much: float in [1.0, 0.0]:
		kit.weather(much, 1.0)
		kit.sways[0].step(7.0)
		for i: int in [0, 2, 4, 5, 7]:
			off.append(bridge.get_bone_pose_position(i).distance_to(bridge.get_bone_rest(i).origin))
	t.ok(off[0] < 0.0001 and off[2] < 0.0001 and off[3] < 0.0001, "桥两头、绳子上头拴着的地方不动", off)
	t.ok(off[1] > 0.003 and off[1] < 0.15 and off[4] > 0.003 and off[4] < 0.3, "桥中间和绳梢跟着风动，动得不大", off)
	t.ok(off.slice(5).max() < 0.0001, "风一停，回到原来的样子", off)
	t.near(tub[4].get_surface_override_material(0).get_shader_parameter("wind"), 0.0, 0.0001, "绳头跟桥吃的是同一阵风")
	kit.weather(1.0, 1.0)
	holder.free()
	for x: MeshInstance3D in tub:
		x.free()
	kit.settle(room.stage, room.stage.water.top)
	t.ok(kit.greens.is_empty() and kit.sways.is_empty(), "残石古亭自己没用资产库的草木和吊桥")
	kit.missing.erase("没有这套")
	await t.put(-7.9)
	t.near(m.hero.position.y, 0.0, 0.02, "人站在地上")
	t.ok(m.hero.figure.ink.shader != FLAT, "主角换成了照得到光的材质")
	t.ok(absf(m.ink._gold.albedo_color.h - room.stage.lamps[0].light_color.h) < 0.02, "架住那颗火星和檐下的灯是一种颜色的火", [m.ink._gold.albedo_color.h, room.stage.lamps[0].light_color.h])
	t.ok(m.foes().is_empty(), "这间只有他一个人，没有怪", m.foes())
	t.ok(m.cam.shot == m.cam.WIDE, "进门头一眼是看景的镜头，整座亭子都在里头")
	await t.put(5.0)
	t.ok(m.cam.shot == m.cam.PLAY, "走过了灯，镜头推回平时")
	await _bridges(t, m, room)
	await _ladder(t, kit)
	await t.put(-7.9)
	# 敌人的料子还留着，这间不用。自检自己放一只进来看它还管不管用，看完就请走
	var crane: Node3D = load("res://foes/crane/crane.gd").new()
	room.put(crane, Vector2(8.0, 0.0))
	crane.player = m.hero
	await t.ticks(2)
	var old: int = 0
	var seen: int = 0
	for x: Node in crane.find_children("*", "MeshInstance3D", true, false):
		var sm: ShaderMaterial = x.material_override as ShaderMaterial
		if sm != null:
			seen += 1
			old += int(sm.shader == FLAT or sm.shader == MELT)
	t.ok(seen > 0 and old == 0, "放只鹤进来，它身上也都换了", [seen, old])
	# 挨刀：身子一直是黑的，轮廓炸开一圈毛边，几格就收回去
	var skin: ShaderMaterial = crane.figure._ink
	crane._flash = 3.0
	await t.ticks(2)
	var out: float = skin.get_shader_parameter("burst")
	await t.ticks(12)
	t.ok(out == room.skin.BURST and skin.get_shader_parameter("burst") == 0.0 and room.skin._torn.is_empty(), "鹤挨刀那几格轮廓炸开，过后收干净", [out, skin.get_shader_parameter("burst")])
	m._clear_foes()
	# 天边只留石崖和谷底：峰林平时埋在雾里看不见，用户叫拿掉了
	var far: Node = room.stage.find_child("远处", false, false)
	if far != null:                          # 没有素材的时候没有这一包
		var left: Array = far.find_children("*", "MeshInstance3D", true, false).map(func(x: Node) -> String: return str(x.name))
		left.sort()
		t.ok(left == ["cliff", "valley"], "天边只有石崖和谷底，没有远山", left)
	# 抹平石崖用的那一手：浅折的地方并成一个朝向，贴图才不会一块块断开；真的大棱要留着，不然糊成圆柱
	var bent: Callable = func(deg: float) -> int:      # 两块板子搭成一道折，折多少度；数折线上一个点有几个朝向
		var up: Vector3 = Vector3(sin(deg_to_rad(deg)), cos(deg_to_rad(deg)), 0.0)
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, 0, 0), Vector3(0, 0, 0), Vector3(0, 0, 1), Vector3(0, 0, 0), Vector3(up.y, -up.x, 0), Vector3(0, 0, 1)])
		a[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.UP, Vector3.UP, Vector3.UP, up, up, up])
		var hard: ArrayMesh = ArrayMesh.new()
		hard.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var n: PackedVector3Array = room.stage.Kit.soften(hard, room.stage.CLIFF_SOFT).surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
		return 1 if n[1].distance_to(n[3]) < 0.01 else 2
	t.ok(bent.call(20.0) == 1 and bent.call(80.0) == 2, "石崖上浅折抹平，大棱留着", [bent.call(20.0), bent.call(80.0)])
	# 自己搭的石块、石头、柱子，面都朝外。朝里的话，近处看见的是箱子里头，受光也是反的
	var stand: Material = StandardMaterial3D.new()
	var inside: Array = []
	for q: Array in [["石块", room.stage.kit.block(Vector3.ZERO, Vector3(1.0, 0.6, 0.8), stand, 3)], ["石头", room.stage.kit.rock(Vector3.ZERO, 0.6, stand, 5)], ["柱子", room.stage.kit.column(Vector3.ZERO, 0.2, 2.0, stand, 7)]]:
		var a: Array = q[1].mesh.surface_get_arrays(0)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var full: float = 0.0                    # 照引擎认的正面算围出来多大一块，面朝里就是负的
		for i: int in range(0, ix.size(), 3):
			full += v[ix[i]].dot((v[ix[i]] - v[ix[i + 2]]).cross(v[ix[i]] - v[ix[i + 1]])) / 6.0
		if full <= 0.0:
			inside.append(q[0])
		q[1].free()
	t.ok(inside.is_empty(), "石块、石头、柱子的面都朝外", inside)
	# 每样效果单独关、再开，不报错；档位来回换
	var look: Node = room.look
	var was: Dictionary = look.on.duplicate()
	t.ok(Engine.max_fps == look.MOST and look.MOST % Engine.physics_ticks_per_second == 0, "一秒画几张是格数的整倍数，走起来不会一快一慢", Engine.max_fps)
	for p: Array in look.PARTS:
		look.on[p[0]] = not was[p[0]]
		look.apply()
		await t.ticks(1)
		look.on[p[0]] = was[p[0]]
	# 灯晕和弹光：一盏只照雾，一盏只照台基，都不能把别的东西照亮，不然黑的地方就灰了
	t.ok(room.stage.halo.light_cull_mask == 0 and not room.stage.halo.shadow_enabled and not room.stage.halo in room.stage.lamps, "放大灯晕的那盏灯只照雾，不照东西")
	t.ok(room.stage.bounce.light_cull_mask == room.stage.L_STEP and room.stage.bounce.light_volumetric_fog_energy == 0.0, "台上弹回来的暖光只照台基、台阶、柱础")
	t.ok(not look.on["景深"] and not look.on["反射"], "1060 档不虚化，湿地反光也关着")
	look.to_tier(1)
	await t.ticks(1)
	var deep: bool = look.on["景深"] and look.on["反射"]
	look.to_tier(0)
	await t.ticks(1)
	t.ok(deep and look.on == was, "换到高档，虚化和湿地反光都开着，换回来又关了", look.on)
	# 窗口一变形，雾当场重算，不从零慢慢攒。无头的时候没有体积雾，当它有，只看数对不对
	var air: Environment = room.stage.env
	look.forward = true
	vp.size_changed.emit()
	var asked: bool = look._fog_new
	look._fog()
	t.ok(asked and not look._fog_new and is_equal_approx(air.volumetric_fog_temporal_reprojection_amount, 0.5), "拖窗口的那一帧，雾先足量算一遍，再掺半遍进来", air.volumetric_fog_temporal_reprojection_amount)
	var some: int = ceili(look.KEEP / (1.0 - look.KEEP) - 0.001)
	for k: int in some - 1:
		look._fog()
	t.ok(some > 9 and look._fog_n == -1 and is_equal_approx(air.volumetric_fog_temporal_reprojection_amount, look.KEEP), "攒够 %d 帧，回到平时的数" % some, air.volumetric_fog_temporal_reprojection_amount)
	look.forward = false
	for p: Array in look.STYLE:
		look.style[p[0]] = not p[2]
	look.apply()
	t.ok(room.stage.kit.surfaces[0].get_shader_parameter("fire_color") == 1.0, "“火光带出本色”这个开关传到了材质上")
	for p: Array in look.STYLE:
		look.style[p[0]] = p[2]
	look.apply()
	# 水田倒影：开着有一台反过来的机位，关了就拆掉，来回开关不留东西；量帧从头到尾走得完
	if room.stage.get("water") != null:
		var w: Node3D = room.stage.water
		await t.ticks(2)
		t.ok(w.view != null and w.eye.global_position.y < w.top and absf(w.eye.global_position.y + m.cam.global_position.y - 2.0 * w.top) < 0.01, "倒影的机位在水面底下一样深的地方")
		m.cam.force = m.cam.WIDE
		m.cam.snap()
		await t.ticks(2)
		t.ok(w.haze == Vector2.ZERO or absf(w.env.fog_depth_begin - m.cam.global_position.z - w.haze.x) < 0.02, "镜头拉远，水里的雾还是从人身后那么远起")
		m.cam.force = m.cam.PLAY
		m.cam.snap()
		look.on["倒影"] = false
		look.apply()
		await t.ticks(2)
		t.ok(w.view == null and w.find_children("*", "SubViewport", true, false).is_empty(), "关了倒影，那台机位拆干净")
		look.on["倒影"] = true
		look.apply()
		await t.ticks(2)
		t.ok(w.view != null, "再开又架起来")
	m.args["quick"] = ""
	await look.measure()
	m.args.erase("quick")
	t.ok(look.report.size() > look.PARTS.size() * 2 and look.measuring == "" and look.on == was, "量帧走得完，量完开关回到原样", look.report.size())
	# 架住：火星亮一下，十来格就灭
	var lights: int = room.find_children("*", "OmniLight3D", false, false).size()
	m.hero.parried.emit(Vector2(-7.0, 1.2))
	await t.ticks(2)
	t.ok(room.find_children("*", "OmniLight3D", false, false).size() == lights + 1, "架住的那一下多一盏火星的光")
	await t.ticks(int(room.SPARK[3]) + 3)
	t.ok(room.find_children("*", "OmniLight3D", false, false).size() == lights, "火星灭了，灯没留下")
	# 两头有墙
	t.hold("left")
	await t.ticks(240)
	t.release()
	t.ok(m.hero.position.x > room.left - 0.6, "左头走不出去", snappedf(m.hero.position.x, 0.01))
	await t.put(room.right - 2.0)
	t.hold("right")
	await t.ticks(240)
	t.release()
	t.ok(m.hero.position.x < room.right + 0.6, "右头走不出去", snappedf(m.hero.position.x, 0.01))
	m.again()
	await t.ticks(6)
	t.ok(m.foes().is_empty() and m.hero.figure.ink.shader != FLAT, "按 Z 重来，还是只有他一个人，料子还在")
	# 主角碎开的片子。这份工程里还没有 fx/shards.gd 就先不查
	var chips: Node3D = m.get("shards")
	if chips != null:
		var code: String = chips.sheet.material_override.shader.code
		t.ok("discard" in code and not "into_mist" in code, "主角碎开的片子在这间是一块黑，不发灰（fx/shards.gdshader 改过的话，skin.gd 的 CHIPS 要跟着改）")
		t.ok(chips.find_children("*", "Camera3D", true, false).all(func(c: Camera3D) -> bool: return c.environment != null), "拍他身影的那台不算这间的雾和反光")
		var his: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool: return not "sword" in x.name)
		t.ok(room.skin._posed and not his.is_empty() and his.all(func(x: MeshInstance3D) -> bool: return x.layers & chips.LAYER != 0), "开门的时候照着他空拍过一张身影，头一回碎开不用现编", his.size())
	# 主角的模型要是自己带着贴图，就一块网格一份料子：身子照他自己的黑，刀和线是真东西。拿三块箱子挂在他身上试
	var bare: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool:
		var own: BaseMaterial3D = x.mesh.surface_get_material(0) as BaseMaterial3D
		return own != null and own.normal_texture != null and x.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_TANGENT == 0)
	t.ok(bare.is_empty(), "主角带法线图的网格都有切线，不然凹凸是反的", bare)
	room.skin.restore()
	var marked: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool: return x.has_meta("new"))          # 新身子一直挂着，按 B 换着看（hero/look.gd）。先摘了记号，当他只有一副
	for x: MeshInstance3D in marked:
		x.remove_meta("new")
	var doll: Array[MeshInstance3D] = []
	for nm: String in ["body", "sword", "thread", "shell"]:
		var x: MeshInstance3D = MeshInstance3D.new()
		var own: StandardMaterial3D = StandardMaterial3D.new()
		if nm == "body":
			own.albedo_texture = ImageTexture.create_from_image(Image.create_empty(4, 4, false, Image.FORMAT_RGB8))
		x.name = "m_" + nm
		x.mesh = ArrayMesh.new()
		x.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().get_mesh_arrays())
		x.mesh.surface_set_material(0, own)
		if nm == "shell":                    # 背刀的带子绕到壳外头，跟壳是一块网格、两份料子
			var strap: StandardMaterial3D = StandardMaterial3D.new()
			strap.resource_name = "strap"
			x.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().get_mesh_arrays())
			x.mesh.surface_set_material(1, strap)
		x.material_override = m.hero.figure.ink
		m.hero.figure.add_child(x)
		doll.append(x)
	room.skin.dress(m.hero.figure)
	room.skin.sweep()
	var got: Array = doll.map(func(x: MeshInstance3D) -> Variant:
		var c: ShaderMaterial = x.get_surface_override_material(0)
		return null if c == null or c.shader != room.skin.COAT or x.material_override != null else c.get_shader_parameter("real"))
	t.ok(got == [0.0, 1.0, 1.0, 1.0], "带贴图的主角一块网格一份料子，刀、线、缝上去的壳是真东西，身子不是", got)
	if not null in got:
		var glow: Array = doll.map(func(x: MeshInstance3D) -> Variant: return x.get_surface_override_material(0).get_shader_parameter("gloss"))
		var damp: Array = doll.map(func(x: MeshInstance3D) -> Variant: return x.get_surface_override_material(0).get_shader_parameter("dry"))
		t.ok(damp.slice(0, 3) == [0.0, 0.0, 0.0] and damp[3] > 0.5, "壳少反天光，刀照旧", damp)
		t.ok(doll[3].get_surface_override_material(1).get_shader_parameter("real") == 0.0, "绕在壳外头的背带还是他身上那一条，照样压黑")
		t.ok(glow[2] < glow[1] * 0.5, "她那根线平时是黑的，反光比刀少一大半", glow)
		var thin: Array = doll.map(func(x: MeshInstance3D) -> Variant: return x.get_surface_override_material(0).get_shader_parameter("thin"))
		t.ok(thin == [0.0, 1.0, 0.0, 0.0], "只有刀管着刀背那条窄边，不冒一串白点", thin)
	# 新老两副身子都挂着、换着看：只给带记号的穿
	room.skin.restore()
	for x: MeshInstance3D in doll + marked:
		x.set_meta("new", true)
	room.skin.dress(m.hero.figure)
	room.skin.sweep()
	var shade: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool: return not x.has_meta("new"))
	t.ok(not shade.is_empty() and shade.all(func(x: MeshInstance3D) -> bool: return x.material_override == m.hero.figure.ink), "新老两副身子都在的时候，老的还是一身黑影", shade.size())
	t.ok(doll.all(func(x: MeshInstance3D) -> bool: return x.material_override == null and x.get_surface_override_material(0).shader == room.skin.COAT), "带记号的那几块照贴图画")
	# 出了这间，全换回去
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(doll.all(func(x: MeshInstance3D) -> bool: return x.material_override == m.hero.figure.ink and x.get_surface_override_material(0) == null), "出了试验房，带贴图的也变回一身黑影")
	for x: MeshInstance3D in doll:
		x.free()
	t.ok(m.hero.figure.ink.shader == FLAT, "出了试验房，主角的材质换回原样")
	if chips != null:
		t.ok(chips.sheet.material_override.shader == load("res://fx/shards.gdshader") and chips.find_children("*", "Camera3D", true, false).all(func(c: Camera3D) -> bool: return c.environment == null), "出了试验房，碎开的片子也换回去")
	t.ok(m.hud.help == helped, "按键说明也还原了")
	t.ok([vp.scaling_3d_scale, vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color, Engine.max_fps] == before, "渲染的开关也都还原了")
	# 这种房间一间接一间走，换过去不许停：画质不还了又设，着色器几间共一份，头一间就全编好，要现算的图只算一回。停了几毫秒这里量不了（不开画面），只查这几样
	var said: int = ProjectSettings.get_setting(Look.SAID)
	m.enter_room("film")
	var had: Array = _paints(m.room)
	var drawn: Array = _drawn(m.room)
	m.enter_room("film")
	await t.put(0.0)
	t.ok(vp.scaling_3d_scale == m.room.look.fine and Engine.max_fps == m.room.look.MOST and m.room.look._soft == Vector2i.ONE * int(m.room.look.TIERS[m.room.look.tier]["soft"]), "换到下一间，画质还是这种房间的，没有还回去")
	var other: Array = _paints(m.room).filter(func(x: Shader) -> bool: return not x in had)
	t.ok(had.size() > 3 and other.is_empty(), "两间共用同一份着色器", other.map(func(x: Shader) -> String: return x.resource_path + x.code.left(60)))
	t.ok(drawn.size() >= 2 and _drawn(m.room) == drawn, "水波、雾的疏密是引擎当场算的图，两间共用，不每回现算", drawn.size())
	var files: Array = Array(ResourceLoader.list_directory(Kit.SHADE)).filter(func(f: String) -> bool: return f.ends_with(".gdshader"))
	t.ok(files.size() > 10 and Kit._brewed.size() == files.size(), "shade/ 里的着色器，头一间开门以前就全编好了", [Kit._brewed.size(), files.size()])
	t.ok(m.get_tree().root.tree_exiting.is_connected(Look._settle_up), "关游戏以前先等后台编完，不然引擎会卡着退不掉")
	t.ok(ProjectSettings.get_setting(Look.SAID) == vp.msaa_3d, "这间用几倍抗锯齿，照实告诉引擎，它才编得对", [ProjectSettings.get_setting(Look.SAID), vp.msaa_3d])
	var lump: ArrayMesh = ArrayMesh.new()
	lump.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().get_mesh_arrays())
	lump.resource_path = "res://test/抹平过没有"
	t.ok(Kit.soften(lump, 30.0) == Kit.soften(lump, 30.0) and Kit.soften(lump, 30.0) != Kit.soften(lump, 50.0), "同一个模型只抹平一回")
	m.enter_room("grey")
	await t.put(0.0)
	t.ok([vp.scaling_3d_scale, vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color, Engine.max_fps] == before and ProjectSettings.get_setting(Look.SAID) == said, "走过两间再出来，还的还是头一间以前的样子")
	m.picks = real


## 这间布景用的着色器，一份一个。
func _paints(room: Node3D) -> Array:
	var out: Array = []
	for g: Node in room.stage.find_children("*", "", true, false):
		var all: Array = [g.get("material_override"), g.get("material"), g.get("process_material")]
		if g is MeshInstance3D and g.mesh != null:
			for i: int in g.mesh.get_surface_count():
				all.append(g.get_active_material(i))
		for x: Variant in all:
			if x is ShaderMaterial and x.shader != null and not x.shader in out:
				out.append(x.shader)
	return out


## 这间布景里，引擎当场算出来的图（噪声），一张一个。
func _drawn(room: Node3D) -> Array:
	var out: Array = []
	for g: Node in room.stage.find_children("*", "", true, false):
		for x: Variant in [g.get("material_override"), g.get("material"), g.get("process_material")]:
			if not x is ShaderMaterial or x.shader == null:
				continue
			for u: Dictionary in x.shader.get_shader_uniform_list():
				var v: Variant = x.get_shader_parameter(u["name"])
				if (v is NoiseTexture2D or v is NoiseTexture3D) and not v in out:
					out.append(v)
	return out


## 桥。先是他走的那几条线：资产库的件一件接一件排成一长条，跑过去、跑回来，没绊住，没漏下去，没离过地。
## 再是浮桥：站上去脚下那一只沉一点，他的样子跟着板挪，他这个人不动；跳下来砸得深些；走开、桥拆了，样子都回到原处。
func _bridges(t: Node, m: Node3D, room: Node3D) -> void:
	var h: CharacterBody3D = m.hero
	var walks: GDScript = load("res://rooms/film/walks.gd")
	var had: float = h.grade
	var at: Vector2 = Vector2(0.0, 40.0)
	var line: PackedVector2Array = [at]
	for n: String in walks.LINES:
		var p: PackedVector2Array = walks.over(n, Vector2.ZERO)
		at.x += 3.0 - p[0].x                              # 每件前头留三米平地
		line.append_array(walks.over(n, at))
		at += p[-1]
	at += Vector2(6.0, 0.0)
	var row: Array = []                                   # 再来一串头尾直接连着的，四米一段，用 join() 接
	for q: Array in [["up1", 1], ["up2", 2], ["rib", 0], ["dn1", -1], ["dn2", -2], ["up2", 2], ["up1", 1], ["up1", 1], ["crush", 0], ["dn2", -2], ["dn2", -2]]:
		row.append(["zc_gallery_" + q[0], at])
		at += Vector2(4.0, q[1])
	line.append_array(walks.join(row))
	line.append(at + Vector2(6.0, 0.0))
	var way: Node3D = load("res://rooms/outdoors.gd").new()
	room.add_child(way)
	way.ground(line)
	h.grade = way.grade
	await t.ticks(1)
	for go: Array in [["right", 1.0, line[-1].x - 1.0], ["left", line[-1].x - 1.0, 1.0]]:
		h.reset(Vector2(go[1], way.height(go[1])))
		await t.ticks(5)
		var off: float = 0.0
		var stuck: float = NAN
		var was: float = h.position.x
		t.hold(go[0])
		t.hold("run")
		for i: int in 60 * 40:
			await t.ticks(1)
			if (h.position.x - go[2]) * (go[2] - go[1]) > 0.0:
				break
			if i > 20 and is_nan(stuck) and (absf(h.position.x - was) < 0.03 or not h.is_on_floor()):
				stuck = h.position.x
			was = h.position.x
			off = maxf(off, absf(h.position.y - way.height(h.position.x)))
		t.release()
		t.ok(is_nan(stuck) and absf(h.position.x - go[2]) < 0.5, "资产库的桥和栈道，照他走的线一路跑%s，没绊住也没漏下去" % ("过去" if go[0] == "right" else "回来"), [stuck, h.position])
		t.ok(off < 0.2, "人跟着线走，只在坡顶高出一点", off)
	way.queue_free()
	# 假的浮桥、假的绳梯：几根骨头，上头一条薄板，跟着最近的那根走，比他走的线低五公分
	var made: Callable = func(name_: String, xs: Array[float], half: float) -> Node3D:
		var sk: Skeleton3D = Skeleton3D.new()
		sk.set_bone_rest(sk.add_bone("root_b"), Transform3D.IDENTITY)
		for i: int in xs.size():
			sk.set_bone_rest(sk.add_bone("%s_%02d" % [name_, i + 1]), Transform3D(Basis.IDENTITY, Vector3(xs[i], 0.0, 0.0)))
		sk.reset_bone_poses()
		var st: SurfaceTool = SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i: int in roundi(half * 20.0):
			for q: Vector2 in [Vector2(0, -0.2), Vector2(1, -0.2), Vector2(1, 0.2), Vector2(0, -0.2), Vector2(1, 0.2), Vector2(0, 0.2)]:
				var x: float = -half + 0.1 * (i + q.x)
				st.set_normal(Vector3.UP)
				st.set_bones([clampi(floori((x + half) / (2.0 * half) * xs.size()), 0, xs.size() - 1) + 1, 0, 0, 0])
				st.set_weights([1.0, 0.0, 0.0, 0.0])
				st.add_vertex(Vector3(x, -0.05, q.y))
		var deck: MeshInstance3D = MeshInstance3D.new()
		deck.mesh = st.commit()
		sk.add_child(deck)
		deck.skin = sk.create_skin_from_rest_transforms()
		deck.skeleton = NodePath("..")
		var out: Node3D = Node3D.new()
		out.add_child(sk)
		room.stage.kit.hang(out)
		out.get_node("sway").always = true
		out.position = Vector3(2.0, 0.0, 0.0)
		room.stage.add_child(out)
		return out
	var rope: Node3D = made.call("hang", [0.0] as Array[float], 0.3)
	var holder: Node3D = made.call("raft", [-3.0, -1.0, 1.0, 3.0] as Array[float], 4.0)
	var sway: Node = holder.get_node("sway")
	room.stage.kit.settle(room.stage, room.stage.water.top)
	room.stage.kit.weather(0.0, 1.0)
	t.ok(rope.get_node("sway").top(2.0) == -INF, "绳梯不是路，他从梯子头上走过去，样子不跟着挪")
	rope.free()
	t.ok(sway.rider == h, "桥知道谁会走上来")
	t.ok(absf(sway.top(1.0) + 0.05) < 0.002 and sway.top(9.0) == -INF, "板面量对了，桥外头不算", sway.top(1.0))
	await t.put(1.0)                                      # 第二只正上头
	await t.ticks(240)
	var skin: Node3D = h.figure.get_child(0)
	t.ok(absf(h.position.y) < 0.01 and sway.dip(1.0) < -0.02 and sway.dip(1.0) > -0.05, "站上浮桥，脚下那一只沉三公分上下，他这个人不动", [h.position.y, sway.dip(1.0)])
	t.near(skin.position.y, -0.05 + sway.dip(1.0) - h.position.y, 0.002, "他的样子贴在板上")
	t.ok(sway.dip(5.0) > -0.005, "隔着一只的不沉", sway.dip(5.0))
	var stood: float = sway.dip(1.0)
	var low: float = 0.0
	h.reset(Vector2(1.0, 1.5))
	for i: int in 60:
		await t.ticks(1)
		low = minf(low, sway.dip(1.0))
	t.ok(low < stood - 0.006, "跳下来砸得比站着深", [stood, low])
	h.reset(Vector2(9.0, 0.0))
	await t.ticks(240)
	t.ok(absf(sway.dip(1.0)) < 0.005 and absf(skin.position.y) < 0.00001, "走开了，浮的起来，他的样子回到原处", [sway.dip(1.0), skin.position.y])
	await t.put(1.0)
	var on: float = skin.position.y
	holder.free()
	t.ok(on < -0.04 and absf(skin.position.y) < 0.00001, "桥拆了，他的样子也回到原处", [on, skin.position.y])
	room.stage.kit.settle(room.stage, room.stage.water.top)
	room.stage.kit.weather(1.0, 1.0)
	h.grade = had


## 踢下来的梯子：收着的时候松绳藏着；踢一脚，到落地那一格响一声，绷着的绳换成松的；踢两脚也只响一声；存过档的直接摆成放下的，不响。
func _ladder(t: Node, kit: RefCounted) -> void:
	var how: Dictionary = {"hit": 6, "at": [], "turn": []}
	for i: int in 10:
		how["at"].append([0.1 * i, -0.2 * i, 0.0])
		how["turn"].append([0.0, 0.0, 0.0, 1.0])
	var rung: Array[int] = [0]
	var made: Callable = func() -> Node3D:
		var out: Node3D = Node3D.new()
		for k: String in ["a", "b", "c", "d"]:
			var x: MeshInstance3D = MeshInstance3D.new()
			x.name = "zc_假梯子_" + k
			out.add_child(x)
		var d: Node = kit.Drop.new(how)
		d.name = "drop"
		out.add_child(d)
		d.landed.connect(func() -> void: rung[0] += 1)
		t.main.room.stage.add_child(out)
		return out
	var see: Callable = func(l: Node3D) -> Array: return [l.get_child(2).visible, l.get_child(3).visible]
	var one: Node3D = made.call()
	await t.ticks(3)
	t.ok(see.call(one) == [true, false] and not one.get_node("drop").is_down() and one.get_child(1).position == Vector3.ZERO, "没踢，梯子收着，松绳藏着")
	one.get_node("drop").kick()
	await t.ticks(4)
	one.get_node("drop").kick()
	var early: int = rung[0]
	await t.ticks(20)
	t.ok(early == 0 and rung[0] == 1 and one.get_node("drop").is_down() and see.call(one) == [false, true], "踢一脚掉下去，落地响一声，绷着的绳换成松的", rung)
	t.ok(one.get_child(1).position.is_equal_approx(Vector3(0.9, -1.8, 0.0)) and one.get_child(0).position == Vector3.ZERO, "梯子走到头，桩不动", one.get_child(1).position)
	var two: Node3D = made.call()
	two.get_node("drop").settle()
	await t.ticks(3)
	t.ok(rung[0] == 1 and two.get_node("drop").is_down() and two.get_child(1).position.is_equal_approx(Vector3(0.9, -1.8, 0.0)), "以前踢下来过的，直接摆成放下的，不响", rung)
	one.free()
	two.free()
