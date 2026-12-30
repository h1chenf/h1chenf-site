extends RefCounted
## 残石古亭试验房：没有素材也搭得起来；人、鹤、墨点换成照得到光的材质，出了房间全换回去；每样效果都能单独开关；
## 架住的火星亮一下就灭；两头有墙；不往打鹤那间的记录里写东西。画面对不对这里看不了（无头不画），要另外真渲染一遍。

const FLAT: Shader = preload("res://look/silhouette.gdshader")
const MELT: Shader = preload("res://look/melting.gdshader")


func run(t: Node) -> void:
	var m: Node3D = t.main
	var vp: Viewport = m.get_viewport()
	var before: Array = [vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color]
	var kept: bool = m.picks.keep
	m.picks.keep = true
	m.enter_room("film")
	var room: Node3D = m.room
	t.ok(not m.picks.keep, "进了试验房，出的招不往记录里写")
	t.ok(room.stage != null and room.stage.env != null and room.stage.sun != null and not room.stage.lamps.is_empty(), "布景搭起来了：有天、有逆光、有灯")
	t.ok(room.stage.kit.missing.size() >= 0 and not room.stage.kit.surfaces.is_empty(), "素材在不在都有材质可用", room.stage.kit.missing)
	await t.put(-7.9)
	t.near(m.hero.position.y, 0.0, 0.02, "人站在地上")
	t.ok(m.hero.figure.ink.shader != FLAT, "主角换成了照得到光的材质")
	var old: int = 0
	var seen: int = 0
	for f: Node in m.foes():
		for x: Node in f.find_children("*", "MeshInstance3D", true, false):
			var sm: ShaderMaterial = x.material_override as ShaderMaterial
			if sm != null:
				seen += 1
				old += int(sm.shader == FLAT or sm.shader == MELT)
	t.ok(seen > 0 and old == 0, "鹤身上也都换了", [seen, old])
	# 每样效果单独关、再开，不报错；档位来回换
	var look: Node = room.look
	for p: Array in look.PARTS:
		look.on[p[0]] = false
		look.apply()
		await t.ticks(1)
		look.on[p[0]] = true
	for i: int in look.TIERS.size():
		look.tier = i
		look.apply()
		await t.ticks(1)
	for p: Array in look.STYLE:
		look.style[p[0]] = not p[2]
	look.apply()
	t.ok(room.stage.kit.surfaces[0].get_shader_parameter("fire_color") == 1.0, "“火光带出本色”这个开关传到了材质上")
	for p: Array in look.STYLE:
		look.style[p[0]] = p[2]
	look.tier = 0
	look.apply()
	# 水田倒影：开着有一台反过来的机位，关了就拆掉，来回开关不留东西；量帧从头到尾走得完
	if room.stage.get("water") != null:
		var w: Node3D = room.stage.water
		await t.ticks(2)
		t.ok(w.view != null and w.eye.global_position.y < w.top and absf(w.eye.global_position.y + m.cam.global_position.y - 2.0 * w.top) < 0.01, "倒影的机位在水面底下一样深的地方")
		look.on["倒影"] = false
		look.apply()
		await t.ticks(2)
		t.ok(w.view == null and w.find_children("*", "SubViewport", true, false).is_empty(), "关了倒影，那台机位拆干净")
		look.on["倒影"] = true
		look.apply()
		await t.ticks(2)
		t.ok(w.view != null, "再开又架起来")
	m.args["measure"] = "quick"
	await look.measure()
	m.args.erase("measure")
	t.ok(look.report.size() > look.PARTS.size() * 2 and look.measuring == "" and look.on.values().all(func(v: bool) -> bool: return v), "量帧走得完，量完开关回到原样", look.report.size())
	# 架住：火星亮一下，十来格就灭
	var lights: int = room.find_children("*", "OmniLight3D", false, false).size()
	m.hero.parried.emit(Vector2(-7.0, 1.2))
	await t.ticks(2)
	t.ok(room.find_children("*", "OmniLight3D", false, false).size() == lights + 1, "架住的那一下多一盏火星的光")
	await t.ticks(int(room.SPARK[3]) + 3)
	t.ok(room.find_children("*", "OmniLight3D", false, false).size() == lights, "火星灭了，灯没留下")
	# 两头有墙（先把鹤请走，免得走到一半挨打）
	m._clear_foes()
	t.hold("left")
	await t.ticks(240)
	t.release()
	t.ok(m.hero.position.x > room.left - 0.6, "左头走不出去", snappedf(m.hero.position.x, 0.01))
	await t.put(room.right - 2.0)
	t.hold("right")
	await t.ticks(240)
	t.release()
	t.ok(m.hero.position.x < room.right + 0.6, "右头走不出去", snappedf(m.hero.position.x, 0.01))
	# 鹤倒下重来换一只新的，新的也要换上
	m.again()
	await t.ticks(6)
	old = 0
	for f: Node in m.foes():
		for x: Node in f.find_children("*", "MeshInstance3D", true, false):
			var sm: ShaderMaterial = x.material_override as ShaderMaterial
			old += int(sm != null and (sm.shader == FLAT or sm.shader == MELT))
	t.ok(old == 0, "重来以后新的那只鹤也换了", old)
	# 出了这间，全换回去
	m.enter_room("grey")
	await t.put(0.0)
	t.ok(m.hero.figure.ink.shader == FLAT, "出了试验房，主角的材质换回原样")
	t.ok([vp.msaa_3d, vp.screen_space_aa, vp.use_taa, vp.positional_shadow_atlas_size, m.cam.attributes, m.ink._gold.albedo_color] == before, "渲染的开关也都还原了")
	m.picks.keep = kept
