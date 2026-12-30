extends RefCounted
## 残石古亭试验房：没有素材也搭得起来；只有他一个人，没有怪；人、敌人、墨点换成照得到光的材质，出了房间全换回去；每样效果都能单独开关；
## 架住的火星亮一下就灭；两头有墙；不往打鹤那间的记录里写东西。画面对不对这里看不了（无头不画），要另外真渲染一遍。

const FLAT: Shader = preload("res://look/silhouette.gdshader")
const MELT: Shader = preload("res://look/melting.gdshader")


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
	t.ok(how.call("zc_sling8")["much"] == 1.5 and how.call("zc_sling16")["as"] == "rope" and how.call("zc_fence_edge")["as"] == "rope", "吊桥、栏杆的绳头跟着风飘，藤网桥更爱动")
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
	for k: int in 8:
		look._fog()
	t.ok(look._fog_n == -1 and is_equal_approx(air.volumetric_fog_temporal_reprojection_amount, look.KEEP), "攒够九帧，回到平时的数", air.volumetric_fog_temporal_reprojection_amount)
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
	# 主角的模型要是自己带着贴图，就一块网格一份料子：身子照他自己的黑，刀和线是真东西。拿三块箱子挂在他身上试
	var bare: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool:
		var own: BaseMaterial3D = x.mesh.surface_get_material(0) as BaseMaterial3D
		return own != null and own.normal_texture != null and x.mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_TANGENT == 0)
	t.ok(bare.is_empty(), "主角带法线图的网格都有切线，不然凹凸是反的", bare)
	room.skin.restore()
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
	for x: MeshInstance3D in doll:
		x.set_meta("new", true)
	room.skin.dress(m.hero.figure)
	room.skin.sweep()
	var shade: Array = m.hero.figure.find_children("*", "MeshInstance3D", true, false).filter(func(x: MeshInstance3D) -> bool: return not x in doll)
	t.ok(not shade.is_empty() and shade.all(func(x: MeshInstance3D) -> bool: return x.material_override == m.hero.figure.ink), "新老两副身子都在的时候，老的还是一身黑影", shade.size())
	t.ok(doll.all(func(x: MeshInstance3D) -> bool: return x.material_override == null and x.get_surface_override_material(0).shader == room.skin.COAT), "带记号的那几块照贴图画")
	# 出了这间，全换回去
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(doll.all(func(x: MeshInstance3D) -> bool: return x.material_override == m.hero.figure.ink and x.get_surface_override_material(0) == null), "出了试验房，带贴图的也变回一身黑影")
	for x: MeshInstance3D in doll:
		x.free()
	t.ok(m.hero.figure.ink.shader == FLAT, "出了试验房，主角的材质换回原样")
	t.ok(m.hud.help == helped, "按键说明也还原了")
	t.ok([vp.scaling_3d_scale, vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color, Engine.max_fps] == before, "渲染的开关也都还原了")
	m.picks = real
