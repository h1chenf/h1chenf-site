extends "res://dry_stage.gd"
## 看会动的家什用的看样台：别的跟 dry_stage.gd 一样，多认几种件，都是拿它们自己的脚本装的，跟进游戏一个样。
##   items：{"live": "rest"（蒙着毯子的背架）、"leak"（接漏的一溜）、"wheel"（石轮）、"hung"（挂在崖外的箱子）、"jar"（枯灰岗的破缸灯）、"basin"（吊桥桥头的铜盆灯；两盏灯的 beat 是亮几成）、"bosun"（修栈道的吊板，"up"：头顶上再接几米绳）, "at": 原点, "models": 文件夹, "tex": 文件夹, "lib_tex": 资产库的贴图, "wet": 淋湿几成}
##          {"mist": [正中], "size": [长, 高, 宽], "density", "bright", "soft", "clump"}：再添一团雾，拍挂在崖外头的东西用
##   shots："beat" 停在哪一刻：毯子是一圈里的第几格，水滴是松手以后第几秒，石轮是曲柄转到几弧度，箱子是第几秒。几样一屏的写成 {"rest": 52, "leak": 0.4}；不写就是各自歇着的样子
##          "roof"：水从多高掉下来；"haze"：灯跟前那团潮气离灯多远，"halo"、"halo_far"、"halo_fall"、"halo_at"：灯晕多亮（不写 8.6）、照多远、往外淡得多快、当中离灯多远，"lamp_fog"：灯自己照雾照多亮（它有影子，铜盆后头那半边就是黑的），"lamp_size"：灯多大一团（不写 0.05，贴着东西的灯写小一点，影子边上才不起麻点）；"rain_back"：雨只下在后头，近处的雨丝不挡着东西（摆出来给人看的照片用）；"hero_y"：主角脚下多高（站在坠下去的桥上）

const LIVE: Dictionary = {"rest": preload("res://rest.gd"), "leak": preload("res://leak.gd"), "wheel": preload("res://wheel.gd"), "hung": preload("res://hung.gd"), "jar": preload("res://lamp_open.gd"), "basin": preload("res://lamp_open.gd"), "bosun": preload("res://bosun.gd")}
const CALM: Dictionary = {"rest": 0.0, "leak": 0.62, "wheel": 0.90, "hung": 3.0, "jar": 0.0, "basin": 0.0, "bosun": 3.0}
var live: Dictionary[Node3D, String] = {}


func _put(it: Dictionary) -> void:
	if it.has("mist"):
		_bank(it)
		return
	if not it.has("live"):
		super._put(it)
		return
	var kind: String = it["live"]
	var d: Node3D = LIVE[kind].new()
	var tex: String = it["tex"]
	var dir: String = it["models"]
	var one: Callable = func(n: String) -> Node3D: return _one(it, dir.path_join(n + ".glb"))
	if kind == "rest":
		d.build(func(n: String) -> Node: return _glb(dir.path_join(n + ".glb")),
			func(n: String, nor: bool) -> Texture2D: return _tex((str(it.get("lib_tex", tex)) if n == "zc_dry_weave" else tex).path_join(n + ".png"), nor),
			func(n: String) -> Texture2D: return ResourceLoader.load(dir.path_join(n + ".res")))
		d.add_child(one.call("zc_pack_rest"))
	elif kind in ["jar", "basin"]:
		d.build(kind, one, func(n: String) -> Texture2D: return _tex(tex.path_join(n + ".png"), false))
	else:
		if kind == "bosun":
			d.up = float(it.get("up", 0.0))
		d.build(one)
	if it.has("roof"):
		d.roof = float(it["roof"])
	var at: Array = it["at"]
	d.position = Vector3(at[0], at[1], at[2])
	add_child(d)
	live[d] = kind


func _bank(it: Dictionary) -> void:                     # 照灯跟前那团潮气再做一团
	var v: FogVolume = damp.duplicate()
	var skin: ShaderMaterial = damp.material.duplicate()
	for k: String in ["density", "bright", "soft", "clump"]:
		if it.has(k):
			skin.set_shader_parameter(k, float(it[k]))
	v.material = skin
	v.position = Vector3(it["mist"][0], it["mist"][1], it["mist"][2])
	v.size = Vector3(it["size"][0], it["size"][1], it["size"][2])
	v.visible = true
	add_child(v)


func _one(it: Dictionary, glb: String) -> Node3D:      # 借 main.gd 摆一件、穿好料子，再摘下来交给脚本
	var n: int = get_child_count()
	super._put({"glb": glb, "tex": it["tex"], "wet": it.get("wet", 0.5), "damp": 1})
	var c: Node3D = get_child(n)
	remove_child(c)
	return c


func _aim(s: Dictionary) -> void:
	for c: Node in get_children():                     # 最后头那块天幕往下再接长，不然从崖边往下看会露出它的下沿，一条横线
		var plate: QuadMesh = (c as MeshInstance3D).mesh as QuadMesh if c is MeshInstance3D else null
		if plate != null and plate.size.x > 1500.0:
			c.position.y = -100.0
			plate.size.y = 1120.0
	for d: Node3D in live:
		var beat: Variant = s.get("beat", CALM)
		d.hold(float(beat.get(live[d], CALM[live[d]])) if beat is Dictionary else float(beat))
	for d: Node3D in live:                             # 水滴、水圈是着色器撑开的，涂黑的时候会变成一个大球，收起来
		for m: MeshInstance3D in d.find_children("*", "MeshInstance3D", true, false):
			var skin: ShaderMaterial = m.get_active_material(0) as ShaderMaterial
			if skin != null and str(skin.shader.resource_path).get_file() in ["drop.gdshader", "pool.gdshader", "run.gdshader", "dry_drop.gdshader", "lamp_air.gdshader"]:
				m.visible = not s.get("black", false)
	super._aim(s)
	if hero != null:
		hero.position.y = float(s.get("hero_y", 0.0))
	if rain != null:
		var back: bool = bool(s.get("rain_back", false))
		var box: ParticleProcessMaterial = rain.drops.process_material
		if (rain.drops.position.z < 0.0) != back:
			box.emission_box_extents.z = 8.5 if back else 17.0
			rain.drops.position.z = -11.5 if back else 1.0
			rain.drops.restart()
	halo.light_volumetric_fog_energy = float(s.get("halo", 8.6))
	halo.omni_range = float(s.get("halo_far", 4.6))
	halo.omni_attenuation = float(s.get("halo_fall", 1.0))
	if s.has("halo_at"):
		halo.position = lamp.position + Vector3(s["halo_at"][0], s["halo_at"][1], s["halo_at"][2])
	lamp.light_size = float(s.get("lamp_size", 0.05))
	lamp.light_volumetric_fog_energy = float(s.get("lamp_fog", 1.2 * LAMP_FOG))
	if s.has("haze"):                                 # 灯跟前那团潮气挪到哪边：[离灯多远]
		damp.position = lamp.position + Vector3(s["haze"][0], s["haze"][1], s["haze"][2])


## 会动的布涂黑：换成平涂的黑它就不动了，留着它自己的着色器，只把颜色、透过来的光压没
func _black(yes: bool, buried: bool) -> void:
	super._black(yes, buried)
	sun.visible = not yes
	for d: Node3D in live:
		for m: MeshInstance3D in d.find_children("*", "MeshInstance3D", true, false):
			m.material_override = null if not yes else m.material_override
			var skin: ShaderMaterial = m.get_surface_override_material(0) as ShaderMaterial
			if yes and skin != null and str(skin.shader.resource_path).get_file() == "dry_cloth.gdshader":
				var dark: ShaderMaterial = skin.duplicate()
				for k: String in ["lift", "through", "sky"]:
					dark.set_shader_parameter(k, 0.0)
				m.material_override = dark
