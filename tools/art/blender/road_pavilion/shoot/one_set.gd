extends "res://rooms/film/set.gd"
## 残石古亭那片地、水、草、雨、雾、光，一样不动，只把中间那座亭子换成别的。只在云端拍图，不交。
## what = "pavilion" 就是原样；别的名字读 rooms/one/<名字>.glb（件名决定用什么料）和 .json（灯在哪、檐口在哪滴水、哪几样草要让开）。

const S_LIME: Shader = preload("res://rooms/film/shade/surface_lime.gdshader")
const S_WORN: Shader = preload("res://rooms/film/shade/surface_worn.gdshader")
const S_WOOD: Shader = preload("res://rooms/pick/uvworn.gdshader")
const Old: GDScript = preload("res://rooms/street/street_set.gd")
const HUT: Array[String] = ["roof", "tiles", "eave", "ridge", "roof_under", "rafters", "columns", "beams", "bases", "platform", "paving", "steps", "benches", "debris"]     ## 亭子自己的件
const L_WALL: int = 1024            ## 朝镜头的墙：背着光，单给它一道很弱的天光
const L_ROAD: int = 2048
## 换上去的房子用的料：[怎么贴, 哪套, 一张铺几米, 湿几成, 明暗乘几]
const MORE: Dictionary[String, Array] = {
	"white": ["lime", "calm_plaster", 2.4, 0.10, 2.7], "white2": ["lime", "calm_plaster", 2.4, 0.10, 1.9],
	"coping": ["worn", "lichen_rock", 1.4, 0.8, 0.6], "base": ["worn", "lichen_rock", 1.8, 0.5, 2.0], "cut": ["worn", "lichen_rock", 1.6, 0.45, 2.3], "slab": ["worn", "lichen_rock", 1.8, 0.8, 0.62], "block": ["worn", "lichen_rock", 1.8, 0.5, 1.35],
	"oldwood": ["wood", "rough_wood", 1.0, 0.45, 1.95], "darkwood": ["wood", "rough_wood", 1.0, 0.45, 0.8],
	"wtiles": ["worn", "lichen_rock", 1.8, 0.8, 1.7],
}
const FLAT: Dictionary[String, Array] = {"iron": [0.035, 0.45], "keys": [0.02, 0.5], "rope": [0.10, 0.9], "cord": [0.03, 0.9], "dark": [0.012, 0.9], "shell": [0.012, 0.9]}
const NIGHT: Array[String] = ["coping", "roof", "tiles", "ridge", "wtiles"]       ## 灯照不到的
const OPEN: Array[String] = ["roof_under", "rafters", "paving", "lit", "leak", "dark", "reveal", "rope", "keys", "floor"]      ## 不投影子的

var what: String = "pavilion"
var info: Dictionary = {}
var lamp_at: Vector3 = LAMP_AT
var window: SpotLight3D
var _base: float = 0.0
var _weed_turn: int = 0


func build() -> void:
	var p: String = "res://rooms/one/%s.json" % what
	if FileAccess.file_exists(p):
		info = JSON.parse_string(FileAccess.get_file_as_string(p))
	if info.has("lamp"):
		lamp_at = _v(info["lamp"])
	super()


func _v(q: Array) -> Vector3:
	return Vector3(q[0], q[1], q[2])


func _models() -> void:
	super()
	if what == "pavilion":
		return
	for n: String in HUT:
		var had: MeshInstance3D = find_child("亭", false, false).find_child(n, true, false) as MeshInstance3D
		if had != null and not n in info.get("keep", []):
			had.free()
	var near: Node3D = _load_glb("res://rooms/one/%s.glb" % what)
	near.name = "房"
	add_child(near)
	for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name).split("-")[0]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if FLAT.has(n):
			m.material_override = _plain(FLAT[n][0], FLAT[n][1])
		elif n == "lit" or n == "leak":
			m.material_override = _glow(n == "leak")
		elif MORE.has(n):
			m.material_override = _coat(MORE[n])
		else:
			m.material_override = _mat(NEAR.get(n, ["tri", "lichen_rock", 1.8, 0.6, 1.0, 0.3, 0.6]), n == "paving")
		if n in NIGHT and m.material_override is ShaderMaterial:
			(m.material_override as ShaderMaterial).set_shader_parameter("no_fire", 1.0)
		if n in ["roof", "shell"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		if n in OPEN:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if n in ["tiles", "eave", "wtiles"]:
			m.layers = L_TILE
		elif n in ["platform", "steps", "bases"]:
			m.layers = 1 | 2 | L_STEP
		elif n in ["white", "white2", "base", "cut", "oldwood", "reveal", "block"]:
			m.layers = 1 | 2 | L_WALL
		elif n == "shell":
			m.layers = L_TILE


func _coat(q: Array) -> ShaderMaterial:
	var m: ShaderMaterial = kit._surface(S_LIME if q[0] == "lime" else (S_WOOD if q[0] == "wood" else S_WORN), q[1], Vector3.ONE * float(q[2]))
	m.set_shader_parameter("wet", q[3])
	m.set_shader_parameter("lift", q[4])
	if q[0] == "lime":
		m.set_shader_parameter("bump", 0.6)
	return m


func _plain(tone: float, rough: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(tone, tone, tone)
	m.roughness = rough
	m.metallic_specular = 0.25
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## 窗里、门缝里看得见的那片亮
func _glow(leak: bool) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
uniform float power = 2.6;
uniform vec3 warm : source_color = vec3(1.0, 0.70, 0.36);
uniform vec2 at = vec2(0.42, 0.34);
uniform vec2 fat = vec2(0.9, 1.5);
void fragment() {
	vec2 q = (UV - at) * fat;
	float core = exp(-dot(q, q) * 2.6);
	float flick = 0.94 + 0.04 * sin(TIME * 7.3) + 0.02 * sin(TIME * 17.1);
	ALBEDO = mix(warm * vec3(1.0, 0.86, 0.66), vec3(1.0, 0.80, 0.50), core) * (0.10 + core) * power * flick;
}
""")
	if leak:
		m.set_shader_parameter("power", 1.5)
		m.set_shader_parameter("at", Vector2(0.62, 0.45))
		m.set_shader_parameter("fat", Vector2(1.5, 1.2))
	return m


# ---------------- 让开：亭子没了，原来长在台基上、屋脊上的草和小件要挪走 ----------------

func _scatter(n: String, mesh: Mesh, at: Array, mat: Material, on: int = L_PLANT) -> void:
	if what != "pavilion":
		var clear: Array = info.get("clear", [-5.6, 5.6, -7.0, -0.7])       # x0, x1, z0, z1：房子占的地
		at = at.filter(func(t: Transform3D) -> bool:
			var o: Vector3 = t.origin
			return o.y < 3.0 and not (o.x > clear[0] and o.x < clear[1] and o.z > clear[2] and o.z < clear[3]))
		if n == "草":                         # weeds = [[x, y, z, 多大], …]：新房子脚下、瓦缝里自己要长的草，三种草轮着用
			_weed_turn += 1
			for i: int in range(_weed_turn - 1, info.get("weeds", []).size(), 3):
				var w: Array = info["weeds"][i]
				at.append(Transform3D(Basis(Vector3.UP, fmod(float(i) * 1.37, 1.0) - 0.5).scaled(Vector3.ONE * float(w[3])), Vector3(w[0], w[1], w[2])))
	super(n, mesh, at, mat, on)


func _scans() -> void:
	super()
	if what == "pavilion":
		return
	var clear: Array = info.get("clear", [-5.6, 5.6, -7.0, -0.7])
	for m: Node in get_children():
		if m is MeshInstance3D and (m as MeshInstance3D).mesh != null:
			var o: Vector3 = (m as MeshInstance3D).position
			if o.x > clear[0] and o.x < clear[1] and o.z > clear[2] and o.z < clear[3] and o != Vector3.ZERO:
				m.free()


func _props() -> void:
	if what == "pavilion" or info.get("hang", false):
		super()
		if what != "pavilion":
			_hung[0]["at"] = lamp_at + Vector3(0.0, CORD, 0.0)
			(_hung[0]["node"] as Node3D).position = _hung[0]["at"]


func _process(dt: float) -> void:
	super(dt)
	if what != "pavilion" and halo != null and not lamps.is_empty():
		halo.position = lamps[0].position + _v(info.get("halo_back", [0.0, 0.0, -1.0]))
	if window != null and not lamps.is_empty():
		if _base == 0.0:
			_base = lamps[0].light_energy
		window.light_energy = window.get_meta("full") * lamps[0].light_energy / maxf(_base, 0.001)


func _lights() -> void:
	super()
	if what == "pavilion":
		return
	lamps[0].position = lamp_at
	halo.position = lamp_at + _v(info.get("halo_back", [0.0, 0.0, -1.0]))
	bounce.position = _v(info.get("bounce", [lamp_at.x + 0.1, 0.5, 1.1]))
	for q: Array in info.get("tune", []):                 # [哪盏, 哪个数, 改成多少]
		var l: Light3D = {"lamp": lamps[0], "halo": halo, "bounce": bounce, "sun": sun}[q[0]]
		l.set(q[1], q[2])
	if info.get("side", 0.95) > 0.0:
		var side: DirectionalLight3D = DirectionalLight3D.new()
		side.name = "天光"
		add_child(side)
		side.look_at_from_position(Vector3.ZERO, _v(info.get("side_dir", [0.86, -0.42, -0.30])))
		side.light_energy = info.get("side", 0.95)
		side.light_specular = 0.6
		side.light_volumetric_fog_energy = 0.0
		side.light_cull_mask = L_WALL
		side.shadow_enabled = false
	if info.has("window"):                                # 屋里那盏从窗口照出来的一片：[从哪, 照到哪, 多亮]
		var w: Array = info["window"]
		window = SpotLight3D.new()
		window.name = "窗里照出来的"
		add_child(window)
		window.look_at_from_position(_v(w[0]), _v(w[1]))
		window.light_color = Color(1.0, 0.66, 0.30)
		window.light_energy = w[2]
		window.spot_range = 9.0
		window.spot_angle = 34.0
		window.spot_attenuation = 1.2
		window.light_volumetric_fog_energy = 2.5
		window.shadow_enabled = true
		window.shadow_bias = 0.04
		window.shadow_blur = 1.4
		window.set_meta("full", w[2])
		window.light_cull_mask = 0xFFFFF & ~(L_TWIG | L_TILE)
		window.shadow_caster_mask = 0xFFFFF & ~L_TILE


func _mist() -> void:
	super()
	if what == "pavilion":
		return
	for v: Node in find_children("*", "FogVolume", true, false):
		if str(v.name) == "亭里的潮气" and info.has("damp"):          # [正中, 长宽高, 多浓, 多白, 边上几米收干净, 团不团, 往上几米稀掉]
			var q: Array = info["damp"]
			(v as FogVolume).position = _v(q[0])
			(v as FogVolume).size = _v(q[1])
			var m: ShaderMaterial = (v as FogVolume).material
			for i: int in 5:
				m.set_shader_parameter(["density", "bright", "soft", "clump", "thin"][i], q[2 + i])


## 檐口往下滴水：json 里的 drips = [[x0, x1, 多高, z, 落到多高], …]
func _drips() -> void:
	if what == "pavilion":
		super()
		return
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var some: bool = false
	for q: Array in info.get("drips", []):
		var x: float = q[0]
		while x < q[1]:
			var u: float = (x - q[0]) / maxf(q[1] - q[0], 0.01)
			var top: float = lerpf(q[2], q[5] if q.size() > 5 else q[2], u) + rng.randf_range(-0.03, 0.02)
			var land: float = q[4] if q.size() > 4 else 0.0
			var ph: float = rng.randf()
			var pace: float = rng.randf_range(1.15, 2.6)
			var pz: float = q[3] + rng.randf_range(-0.14, 0.16)
			for flower: float in [0.0, 1.0]:
				st.set_color(Color(flower, rng.randf(), 0.0))
				for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
					st.set_uv(c)
					st.set_uv2(Vector2(ph, pace))
					st.set_normal(Vector3(0.0, land, top - land))
					st.add_vertex(Vector3(x, top if flower < 0.5 else land, pz))
					some = true
			x += rng.randf_range(0.06, 0.30)
	if not some:
		return
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "滴水"
	m.mesh = st.commit()
	m.custom_aabb = AABB(Vector3(-20, -0.2, -10), Vector3(40, 9.5, 12))
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader(Old.DRIP)
	sm.set_shader_parameter("lamp", lamp_at)
	sm.set_shader_parameter("light", 0.42)
	m.material_override = sm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = L_PLANT
	add_child(m)
