extends Node3D
## 残石古亭试验房看得见的那一半：亭子、路、水田、枯树、石崖、远山、塔影、灯、逆光、雾。只管样子，不管能不能站（那在 film_room.gd）。
## 单位米。打斗的面是 z = 0，镜头在 +z 那头，路面是 y = 0，亭子正中是 x = 0。
## 模型（assets/set.glb、far.glb）和贴图不进仓库；缺了就用几块纯色方块顶着，照样搭得起来。
##
## 画面的规矩（主美定的）：
##   颜色只从火来。石头木头都是灰的，逆光和雾不带颜色，只有檐下那盏灯是暖的。
##   全画面最亮的只有那盏灯。逆光比它暗，从右后上方来；亭前那段路在亭子的影子里，冷光从塌角和后坡的洞漏下来。
##   人是最黑的，衬在身后的亮雾上；他身后从脚到头那条带不暗过 2 格（docs/08 的 0 到 10）。
##   亭子后头的地往下溜，化进雾里，不留一条横线卡在人头上。
##   前景是水田，照出亭子、人和灯；高的前景只压在房间两头，不进中间打斗的地方。

const Kit: GDScript = preload("res://rooms/film/kit.gd")
const EAVE: float = 3.7              ## 檐口离地多高。鹤倒挂要用，和 rooms/crane/ruin.gd 一样
const WATER_Y: float = -0.34         ## 水田的水面
const KEY_DIR: Vector3 = Vector3(-0.45, -0.55, 0.70)     ## 逆光往哪边照：往左、往下、朝镜头。约 33 度高
const LAMP_AT: Vector3 = Vector3(-0.6, 2.5, -3.2)
const CORD: float = 1.05             ## 灯绳多长，灯绕着绳头晃
const WIND: Vector3 = Vector3(-0.45, 0.0, 0.08)          ## 雾一秒飘几米。风从右往左，和雨斜的方向一样
## 层：1 人和敌人，2 布景（量檐高也靠它），4 雨，8 水，16 草木，64 天边的山、塔、水汽（逆光照不着，水里也不映），128 亭子后头的草（水里不映：映了也让田埂挡住，白花一半面数）。
const L_PLANT: int = 1 | 16
const L_BACK: int = 128
const L_TILE: int = 256              ## 瓦垄、瓦当：逆光要它们自己挡自己，不然前坡一道道反白；灯照不到屋面上头，灯影里不画；水里只映屋面
const L_FAR: int = 64
const L_TWIG: int = 32               ## 细枝：一两个像素粗，逆光照上去断成一串白珠子，所以光不照它，只当黑影子；水里照样映

## 亭子那个包里每个件用什么料：[怎么贴, 贴图套名, 一张铺几米, 淋湿几成, 明暗乘几, 贴图没到时的灰度, 没到时多糙]
## 怎么贴：ground 从正上方贴（带积水、雨圈），tri 三面贴，uv 按模型自己的展开贴（木纹顺着木头走）。
const NEAR: Dictionary[String, Array] = {
	"road": ["road", "monastery_stone_floor", 2.0, 0.9, 1.0, 0.25, 0.45],
	"paving": ["ground", "large_grey_tiles", 2.0, 0.5, 1.0, 0.33, 0.5],
	"platform": ["tri", "lichen_rock", 1.8, 0.35, 2.7, 0.31, 0.6], "steps": ["tri", "lichen_rock", 1.8, 0.28, 2.8, 0.31, 0.6],
	"benches": ["tri", "lichen_rock", 1.8, 0.4, 1.4, 0.31, 0.6], "bases": ["tri", "lichen_rock", 1.8, 0.4, 1.9, 0.31, 0.6],
	"stele": ["tri", "lichen_rock", 1.8, 0.3, 3.0, 0.30, 0.6], "bank": ["tri", "lichen_rock", 1.8, 0.35, 1.0, 0.27, 0.6],
	"columns": ["uv", "rough_wood", 1.0, 0.35, 1.5, 0.24, 0.6], "beams": ["uv", "rough_wood", 1.0, 0.3, 1.0, 0.22, 0.65],
	"rafters": ["uv", "rough_wood", 1.0, 0.3, 1.2, 0.21, 0.7], "roof_under": ["uv", "rough_wood", 1.0, 0.2, 1.0, 0.18, 0.8],
	"debris": ["tri", "lichen_rock", 1.1, 0.5, 1.9, 0.21, 0.75],
	"roof": ["tri", "lichen_rock", 1.5, 0.7, 0.45, 0.17, 0.5], "tiles": ["tri", "lichen_rock", 1.5, 0.65, 1.15, 0.18, 0.45],
	"eave": ["tri", "lichen_rock", 1.1, 0.65, 1.1, 0.18, 0.45], "ridge": ["tri", "lichen_rock", 1.3, 0.65, 0.95, 0.19, 0.5],
	"ground": ["ground", "brown_mud_03", 3.0, 0.6, 0.9, 0.21, 0.85], "paddy_bed": ["ground", "brown_mud_03", 3.0, 1.0, 0.5, 0.10, 0.9],
	"tree": ["tri", "chinese_cedar_bark", 1.0, 0.45, 0.9, 0.15, 0.8], "twigs": ["tri", "chinese_cedar_bark", 1.0, 0.0, 0.6, 0.09, 0.95], "mud": ["ground", "brown_mud_03", 2.0, 0.35, 1.0, 0.16, 0.6],
}
## 远处的东西是雾里的影子，拿身后那块天垫底：[剩几成亮（1 = 和天一样，看不见）, 雾淹到多高, 往上几米才全露出来, 纹有多粗]
const FAR: Dictionary[String, Array] = {
	"cliff": [0.30, -4.0, 14.0, 0.05], "karst_1": [0.40, -10.0, 24.0, 0.020], "karst_2": [0.54, -14.0, 36.0, 0.012], "karst_3": [0.68, -20.0, 60.0, 0.007],
	"karst_4": [0.82, -26.0, 90.0, 0.004], "tower": [0.26, -8.0, 34.0, 0.012], "valley": [0.97, 400.0, 1.0, 0.01],
}

var env: Environment
var sun: DirectionalLight3D          ## 逆光
var lamps: Array[OmniLight3D] = []   ## 火：只有它们带颜色
var kit: Kit
var fill: DirectionalLight3D         ## 补光：只打布景不打人
var water: Node3D                    ## 水田。开关表靠这个名字找它
var _mats: Dictionary[String, ShaderMaterial] = {}
var _toned: Dictionary[String, ShaderMaterial] = {}      ## 扫描件换了深浅的材质，一样的只做一份
var _noise3: NoiseTexture3D
var _clouds: NoiseTexture2D
var _puffs: NoiseTexture2D            ## 一粒粒的小鼓包，云边上用
var _under: Sky                       ## 水里那台机位看见的天
var _hung: Array[Dictionary] = []     ## 挂着会晃的：{node, at 绳头在哪, slow 晃得多慢, big 晃多大, seed}
var _t: float = 0.0


func build() -> void:
	kit = Kit.new()
	_air()
	_dome()
	_models()
	_scans()
	_plants()
	_water()
	_lights()
	_props()
	_mist()
	_drips()
	_spray()
	_creep()
	_shaft()


# ---------------- 天、空气 ----------------

func _air() -> void:
	env = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("shader_type sky;" + SKY + """
uniform float over = 0.10;           // 头顶（画面外）多亮：只用来给布景一点天光
uniform bool below = false;          // 水里那台机位用的天：它贴着水朝上看，照实画全是头顶的黑云；水里该映的是亭子后头那片亮雾，把明暗拉长了给它
void sky() {                         // 别在这儿用 TIME、POSITION：一用，引擎每帧都把环境光整张重烤一遍。会动的云在 _dome 里
	vec3 d = normalize(EYEDIR);
	if (below) {
		COLOR = vec3(sky_tone(normalize(vec3(d.x, max(d.y - 0.10, 0.0) * 0.62, d.z)), 0.8, 0.0) * 1.15);
	} else {
		COLOR = vec3(mix(sky_base(d), over, smoothstep(0.19, 0.50, d.y)));
	}
}
""")
	var cn: FastNoiseLite = FastNoiseLite.new()
	cn.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	cn.seed = 5
	cn.frequency = 0.008
	cn.fractal_octaves = 4
	_clouds = NoiseTexture2D.new()
	_clouds.width = 512
	_clouds.height = 512
	_clouds.seamless = true
	_clouds.generate_mipmaps = true
	_clouds.noise = cn
	var pn: FastNoiseLite = FastNoiseLite.new()
	pn.noise_type = FastNoiseLite.TYPE_CELLULAR
	pn.cellular_return_type = FastNoiseLite.RETURN_DISTANCE
	pn.seed = 11
	pn.frequency = 0.016
	pn.fractal_octaves = 4
	_puffs = NoiseTexture2D.new()
	_puffs.width = 512
	_puffs.height = 512
	_puffs.seamless = true
	_puffs.invert = true
	_puffs.generate_mipmaps = true
	_puffs.noise = pn
	_sky_look(sm)
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	_under = sky.duplicate() as Sky
	_under.sky_material = sm.duplicate() as ShaderMaterial
	(_under.sky_material as ShaderMaterial).set_shader_parameter("below", true)
	_under.radiance_size = Sky.RADIANCE_SIZE_32
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.8
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 4.0
	env.ssao_radius = 0.7
	env.ssao_intensity = 2.2
	env.ssao_power = 1.6
	env.glow_intensity = 0.55
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.2
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	# 镜头前一百来米是真的体积雾，灯和逆光照得进去，见 _mist。再远的山和塔自己带着雾，见 HAZE。引擎那套按远近算的雾只给水里的倒影用
	env.fog_enabled = false
	env.volumetric_fog_enabled = RenderingServer.get_current_rendering_method() == "forward_plus"
	env.volumetric_fog_density = 0.0             # 镜头到人之间不放雾，雾都在 _mist 里一块一块摆
	env.volumetric_fog_albedo = Color(1, 1, 1)
	env.volumetric_fog_length = 110.0
	env.volumetric_fog_detail_spread = 0.9
	env.volumetric_fog_anisotropy = 0.55
	env.volumetric_fog_ambient_inject = 0.35
	env.volumetric_fog_gi_inject = 0.0
	env.volumetric_fog_sky_affect = 1.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.name = "天"
	we.environment = env
	add_child(we)


## 看得见的那片天：最远处立一大片幕，云在上头慢慢走。单独做一片，是因为画在引擎的天里，云一动环境光就得每帧重烤。
func _dome() -> void:
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(3600.0, 2600.0)
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "天幕"
	m.mesh = q
	m.position = Vector3(0.0, 300.0, -2300.0)
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("shader_type spatial;\nrender_mode unshaded, cull_disabled, shadows_disabled;" + SKY + """
varying vec3 w;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	ALBEDO = vec3(sky_tone(normalize(w - CAMERA_POSITION_WORLD), 1.0, TIME * drift));
}
""")
	_sky_look(sm)
	m.material_override = sm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = L_FAR
	add_child(m)


func _sky_look(m: ShaderMaterial) -> void:
	m.set_shader_parameter("toward", -KEY_DIR.normalized())
	m.set_shader_parameter("clouds", _clouds)
	m.set_shader_parameter("puffs", _puffs)


## 天有多亮：给一个方向，答那儿的明暗。天自己、远山、塔都用这一份，所以影子永远比它身后的天暗，不会反过来。
## 画面里只看得见地平线上下七度，明暗全排在这七度里：贴着地平线、朝光那头最亮，往上、往左沉下去。
const SKY: String = """
uniform vec3 toward;                 // 朝着光看是哪个方向
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
uniform float horizon = 0.190;       // 地平线上最亮的地方
uniform float dusk = 0.42;           // 背光那头剩几成
uniform float crown = 0.20;          // 画面顶上剩几成
uniform float cloud = 0.75;          // 云的明暗差多少
uniform vec3 tower = vec3(0.226, 0.066, -0.971);      // 塔在哪个方向。光从它背后来，它身后那团云最亮，塔自己就成了影子
uniform float halo = 0.150;          // 那团云多亮
uniform float drift = 0.0045;        // 云走多快：一秒走多少，走完一个画面宽大约两分半
uniform sampler2D puffs : repeat_enable, filter_linear_mipmap;
float cl(vec2 p) { return textureLod(clouds, p, 0.0).r; }
float pf(vec2 p) { return textureLod(puffs, p, 0.0).r; }
// 不算云，天本来多亮：贴着地平线、朝光那头最亮，往上往左沉下去
float sky_base(vec3 d) {
	float side = dot(normalize(d.xz + vec2(1e-5)), normalize(toward.xz));
	float c = horizon * mix(dusk, 1.0, smoothstep(0.60, 0.985, side)) * mix(1.0, crown, smoothstep(0.012, 0.135, d.y));
	vec2 h = (d.xy - tower.xy) / vec2(0.105, 0.060);
	return c + halo * exp(-dot(h, h));
}
// 一团云有多厚：大团定形，边上翻出一层层小鼓包。小的走得比大的快一点，云就一直在变
float mass(vec2 p, float go) {
	p.x += go;
	p += (vec2(cl(p * 0.55 + vec2(0.13, 0.40)), cl(p * 0.55 + vec2(0.57, 0.21))) - 0.5) * 0.10;
	return cl(p) * 0.67 + pf(p * 1.3 + vec2(0.31 + go * 0.35, 0.31)) * 0.22 + pf(p * 3.1 + vec2(0.70 + go * 0.9, 0.70)) * 0.11;
}
// puff = 云看得见几成，go = 云走了多远
float sky_tone(vec3 d, float puff, float go) {
	float c = sky_base(d);
	float up = d.y;
	vec2 s = vec2(d.x / max(abs(d.z), 0.15) * 1.20 - up * 0.9, log(max(up, 0.0) + 0.035) * 0.48);      // 越靠近地平线，云越扁越密
	float n = mass(s, go);
	vec2 away = vec2(tower.x - d.x, (tower.y - up) * 5.0);
	float rim = n - mass(s + normalize(away + 1e-5) * vec2(0.030, 0.021), go);      // 朝着塔背后那团光的一边薄，亮一道边
	vec2 k = vec2(d.x - tower.x, (up - tower.y) * 1.5) / 0.19;
	float full = puff * smoothstep(-0.01, 0.055, up);
	float thick = smoothstep(0.32, 0.70, n) * (1.0 - 0.62 * exp(-dot(k, k) * 1.6));      // 塔背后的光把云烧薄了：云怎么走，塔的影子都认得出来
	c *= 1.0 + full * cloud * (mix(1.55, 0.30, thick) - 1.0);
	return c + full * max(rim, 0.0) * (0.10 + 0.55 * exp(-dot(k, k))) * 0.55 * (1.0 - thick * 0.5);
}
"""
const HAZE: String = "shader_type spatial;\nrender_mode unshaded, cull_disabled, shadows_disabled;" + SKY + """
uniform float keep = 0.6;
uniform float foot = 0.0;
uniform float rise = 30.0;
uniform float grit = 0.02;
uniform float round_ = 0.0;          // 塔是圆的：朝着光那一侧亮一点，几成
varying vec3 w;
varying vec3 face;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	face = MODEL_NORMAL_MATRIX * NORMAL;
}
void fragment() {
	vec3 d = normalize(w - CAMERA_POSITION_WORLD);
	float n = texture(clouds, w.xy * grit * 0.10).r;                              // 雾淹到的那条线高高低低
	float show = smoothstep(foot, foot + rise, w.y + (n - 0.5) * rise * 1.1);
	float rock = 0.86 + 0.28 * texture(clouds, vec2(w.x + w.z * 0.5, w.y * 0.35) * grit * 0.6).r;      // 竖着的石棱，淡淡的
	float lit = round_ * smoothstep(0.10, 0.95, dot(normalize(face), normalize(vec3(toward.x, 0.1, 0.35))));
	float runs = round_ > 0.0 ? 0.80 + 0.40 * texture(clouds, vec2(atan(face.x, face.z) * 1.9, w.y * 0.0016)).r : 1.0;      // 蜡一道道往下淌
	float back = show > 0.998 ? 0.0 : sky_tone(d, 1.0, TIME * drift);
	ALBEDO = vec3(mix(back, sky_base(d) * clamp((keep + lit) * rock * runs * mix(1.10, 0.86, COLOR.r), 0.0, 1.0), show));
}
"""


## 雾只放在人身后，镜头到人之间是清的，不然主角发灰。雾是一团一团的，顺着风慢慢飘。
func _mist() -> void:
	var n: FastNoiseLite = FastNoiseLite.new()
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.frequency = 0.045
	n.fractal_octaves = 3
	_noise3 = NoiseTexture3D.new()
	_noise3.width = 64
	_noise3.height = 32
	_noise3.depth = 64
	_noise3.seamless = true
	_noise3.noise = n
	var sh: Shader = _shader("""
shader_type fog;
uniform float density = 0.02;
uniform float bright = 1.0;          // 雾自己多白：照到光以后多亮
uniform float soft = 6.0;            // 边上几米之内收干净
uniform float clump = 0.6;           // 团不团：0 = 铺匀
uniform float thin = 1000.0;         // 从地面往上每高几米稀掉六成
uniform vec3 grain = vec3(22.0, 9.0, 16.0);
uniform vec3 wind = vec3(0.0);
uniform sampler3D noise : repeat_enable, filter_linear, hint_default_white;
vec4 dice(vec3 p) {
	vec4 q = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}
void fog() {
	float edge = smoothstep(0.0, 1.0, clamp(-SDF / soft, 0.0, 1.0));
	float n = texture(noise, (WORLD_POSITION - wind * TIME) / grain).r;
	float d = density * edge * exp(-max(WORLD_POSITION.y - 0.8, 0.0) / thin) * mix(1.0, smoothstep(0.25, 0.8, n) * 1.8, clump);
	// 引擎把雾按整数存（浓淡一格 1/1024，红绿 1/2047，蓝只有 1/1023），淡雾存下来会分层、还偏黄。先掺上乱数，几帧一叠就匀了，也不带颜色
	vec4 r = dice(WORLD_POSITION * 13.7 + fract(TIME * 7.13) * 91.0);
	DENSITY = d + r.x / 1024.0;
	ALBEDO = (vec3(d * bright) + r.yzw / vec3(2047.0, 2047.0, 1023.0)) / max(DENSITY, 0.0001) * step(0.0004, d);
}
""")
	# [名字, 正中, 长宽高, 多浓, 多白, 边上几米收干净, 团不团, 往上几米稀掉]
	for q: Array in [
			["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0105, 0.36, 9.0, 0.45, 4.2],
			["亭里的潮气", Vector3(0.5, 2.5, -4.0), Vector3(14, 5.6, 6.6), 0.050, 1.0, 1.6, 0.35, 1000.0],
			["地气", Vector3(0, 0.2, -12.0), Vector3(260, 3.0, 13.0), 0.075, 0.45, 1.4, 0.55, 1000.0]]:
		var v: FogVolume = FogVolume.new()
		v.name = q[0]
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		v.position = q[1]
		v.size = q[2]
		var fm: ShaderMaterial = ShaderMaterial.new()
		fm.shader = sh
		fm.set_shader_parameter("density", q[3])
		fm.set_shader_parameter("bright", q[4])
		fm.set_shader_parameter("soft", q[5])
		fm.set_shader_parameter("clump", q[6])
		fm.set_shader_parameter("thin", q[7])
		fm.set_shader_parameter("wind", WIND)
		fm.set_shader_parameter("noise", _noise3)
		v.material = fm
		add_child(v)


# ---------------- 模型和料子 ----------------

func _models() -> void:
	var near: Node3D = _load_glb(Kit.DIR + "set.glb")
	if near == null:
		_stand_ins()
		return
	near.name = "亭"
	add_child(near)
	for m: MeshInstance3D in near.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		m.material_override = _mat(NEAR.get(n, ["tri", "lichen_rock", 1.8, 0.6, 1.0, 0.3, 0.6]), n == "paving")
		if n in ["roof", "tiles", "ridge"]:
			(m.material_override as ShaderMaterial).set_shader_parameter("no_fire", 1.0)      # 灯在檐下，照不到屋面上头
		# 灯一晃，六面的影子每帧都得重画，所以只让挡得住光的大件投影子
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if n in ["roof", "debris"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		elif n in ["tiles", "eave"]:
			m.layers = L_TILE
		elif n == "twigs":
			m.layers = L_TWIG
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif n in ["roof_under", "rafters", "paving", "road", "mud", "bank", "paddy_bed", "ground"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var far: Node3D = _load_glb(Kit.DIR + "far.glb")
	if far == null:
		return
	far.name = "远处"
	add_child(far)
	var shade: Shader = _shader(HAZE)
	for m: MeshInstance3D in far.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		var q: Array = FAR.get(n, [0.6, 0.0, 30.0, 0.02])
		var fm: ShaderMaterial = ShaderMaterial.new()
		fm.shader = shade
		_sky_look(fm)
		for i: int in 4:
			fm.set_shader_parameter(["keep", "foot", "rise", "grit"][i], q[i])
		fm.set_shader_parameter("round_", 0.34 if n == "tower" else 0.0)
		m.material_override = fm
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = L_FAR


func _mat(q: Array, dry_floor: bool) -> ShaderMaterial:
	var id: String = "%s/%s/%s/%s/%s/%s/%s" % [q[0], q[1], q[2], q[3], q[4], q[5], dry_floor]
	if _mats.has(id):
		return _mats[id]
	var m: ShaderMaterial
	match str(q[0]):
		"road":                                 # 侧着贴地看，前后拉长两倍半才认得出石板的形
			m = kit.ground(q[1], Vector3(q[2], 1.0, q[2] * 2.5), q[3], 0.5, 0.4)
		"ground":
			m = kit.ground(q[1], Vector3(q[2], 1.0, q[2]))
		"uv":
			m = kit._surface(Kit.S_UV, q[1], Vector3.ONE * float(q[2]))
		_:
			m = kit.stone(q[1], q[2])
	m.set_shader_parameter("wet", q[3])
	if kit.tex(q[1], "alb") == null:            # 贴图没到：用这一件自己的灰度顶着，不用那套的
		m.set_shader_parameter("base", Color(q[5], q[5], q[5]))
		m.set_shader_parameter("rough_mul", q[6])
	else:
		m.set_shader_parameter("lift", q[4])
	if dry_floor:                               # 檐下的台面：有潮气，没有雨圈，积水少
		m.set_shader_parameter("ripple", 0.0)
		m.set_shader_parameter("puddle", 0.18)
	_mats[id] = m
	return m


## 模型不在的时候：几块差不多大的方块，只为了房间搭得起来、自检不报错。
func _stand_ins() -> void:
	var stone: ShaderMaterial = kit.stone("lichen_rock")
	for it: Array in [["地", Vector3(0, -0.5, -6.0), Vector3(90, 1, 17)], ["台基", Vector3(0, 0.225, -3.8), Vector3(10.6, 0.45, 5.7)], ["顶", Vector3(0, 5.0, -3.8), Vector3(11.4, 2.6, 6.6)]]:
		var b: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = it[2]
		b.mesh = bm
		b.name = it[0]
		b.position = it[1]
		b.material_override = stone
		add_child(b)


func _load_glb(path: String) -> Node3D:
	if ResourceLoader.exists(path):
		var ps: PackedScene = load(path) as PackedScene
		if ps != null:
			return ps.instantiate() as Node3D
	var file: String = ProjectSettings.globalize_path(path)
	if not FileAccess.file_exists(file):
		return null
	var doc: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	if doc.append_from_file(file, st) != OK:
		return null
	return doc.generate_scene(st) as Node3D


# ---------------- 草木 ----------------

func _plants() -> void:
	var pack: Node3D = _load_glb(Kit.DIR + "plants.glb")
	if pack == null:
		return
	var mesh: Dictionary[String, Mesh] = {}
	for m: MeshInstance3D in pack.find_children("*", "MeshInstance3D", true, false):
		mesh[str(m.name)] = m.mesh
	pack.free()
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 41
	var thick: FastNoiseLite = FastNoiseLite.new()          # 哪儿密哪儿稀
	thick.seed = 7
	thick.frequency = 0.16
	var sh: Shader = _shader(PLANT)
	# 亭后和两头的荒地：芦苇。越往后越淡，靠雾；亭子正后头矮一些、稀一些，不跟人抢
	var reed: Array[Array] = [[], [], [], [], []]
	for i: int in 300:
		var x: float = rng.randf_range(-27.0, 27.0)
		var z: float = rng.randf_range(-13.5, -7.4)
		var mid: float = smoothstep(4.5, 9.0, absf(x))
		if thick.get_noise_2d(x, z * 2.0) < lerpf(0.10, -0.20, mid):
			continue
		reed[rng.randi_range(0, 4)].append(_plant_at(rng, x, _land(z) - 0.10, z, rng.randf_range(0.58, 0.84) if mid < 0.5 else rng.randf_range(0.78, 1.22)))
	# 茅草：沿着荒地往下溜的那条坡沿长一溜，把平直的地平线打散；亭后也有几丛
	var grass: Array[Array] = [[], [], []]
	for i: int in 210:
		var x: float = rng.randf_range(-26.0, 26.0)
		if thick.get_noise_2d(x * 1.7, 140.0) < -0.20:
			continue
		var z: float = rng.randfn(-6.7, 0.55)
		if absf(x) < 5.8 and z > -6.95:
			z = -7.1 - rng.randf() * 0.5
		grass[rng.randi_range(0, 2)].append(_plant_at(rng, x, _land(z) - 0.05, z, rng.randf_range(0.45, 0.95) * (0.75 if absf(x) < 5.8 else 1.0)))
	# 房间两头的水里：高的一丛，离镜头近，就是一团黑，压住画面边。走到中间打的时候都在画外
	var near: Array[Array] = [[], [], [], [], []]
	for q: Array in [[-15.6, 5.2, 6], [-13.2, 7.4, 4], [15.2, 5.6, 6], [13.4, 7.8, 4], [-19.5, 3.9, 6], [19.0, 4.1, 6]]:
		for i: int in int(q[2]):
			near[rng.randi_range(0, 4)].append(_plant_at(rng, q[0] + rng.randfn(0.0, 0.7), WATER_Y - 0.12, q[1] + rng.randf_range(-0.6, 0.6), rng.randf_range(0.8, 1.12)))
	for k: int in 3:
		_scatter("茅草", mesh.get("grass_%d" % (k + 1)), grass[k], _plant_mat(sh, 0.055, 0.55, 0.8), L_BACK)
	for k: int in 5:
		_scatter("芦苇", mesh.get("reed_%d" % (k + 1)), reed[k], _plant_mat(sh, 0.085, 0.70, 1.0), L_BACK)
		_scatter("近处的芦苇", mesh.get("reed_%d" % (k + 1)), near[k], _plant_mat(sh, 0.018, 0.22, 1.0))
	# 草：压边石的缝里、台基脚下、残碑脚下、泥坡上
	var tuft: Array[Array] = [[], [], []]
	for i: int in 330:
		var x: float = rng.randf_range(-24.0, 24.0)
		if thick.get_noise_2d(x * 3.0, 60.0) < -0.12:
			continue
		var z: float = rng.randf_range(2.45, 3.35)
		tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, lerpf(-0.03, -0.30, clampf((z - 2.6) / 0.75, 0.0, 1.0)), z, rng.randf_range(0.55, 1.1)))
	for i: int in 90:
		var x: float = rng.randf_range(-5.4, 5.4)
		if absf(x) > 1.6 or rng.randf() < 0.2:
			tuft[rng.randi_range(0, 1)].append(_plant_at(rng, x, 0.0, rng.randf_range(-0.95, -0.80), rng.randf_range(0.45, 0.95)))
	for i: int in 260:
		var x: float = rng.randf_range(6.0, 25.0) * (1.0 if rng.randf() < 0.5 else -1.0)
		var z: float = rng.randf_range(-6.5, -1.15)
		if thick.get_noise_2d(x * 1.4, z * 2.0 + 30.0) > -0.05:
			tuft[rng.randi_range(0, 2)].append(_plant_at(rng, x, _land(z) - 0.03, z, rng.randf_range(0.7, 1.35)))
	for i: int in 16:                            # 屋脊、檐口上长的草
		var x: float = rng.randf_range(-2.3, 1.4)
		tuft[rng.randi_range(0, 1)].append(_plant_at(rng, x, 6.36 - 0.17 * exp(-pow((x - 2.1) / 1.7, 2.0)), -3.8, rng.randf_range(0.45, 0.9)))
	for k: int in 3:
		_scatter("草", mesh.get("tuft_%d" % (k + 1)), tuft[k], _plant_mat(sh, 0.06, 0.5, 0.35))
	# 水田里的稻茬：一行一行的，烂掉了一多半
	var stub: Array[Array] = [[], [], []]
	var z2: float = 4.7
	while z2 < 14.0:
		var x: float = -25.0 + rng.randf_range(0.0, 0.4)
		while x < 25.0:
			var keep: float = thick.get_noise_2d(x * 0.55 + 90.0, z2 * 1.3)
			if keep > lerpf(0.30, 0.10, smoothstep(1.5, 5.0, absf(x + 0.6))) and rng.randf() < 0.72:
				stub[rng.randi_range(0, 2)].append(_plant_at(rng, x + rng.randf_range(-0.05, 0.05), WATER_Y, z2 + rng.randf_range(-0.05, 0.05), rng.randf_range(0.8, 1.25)))
			x += 0.42
		z2 += 0.62
	for k: int in 3:
		_scatter("稻茬", mesh.get("stubble_%d" % (k + 1)), stub[k], _plant_mat(sh, 0.05, 0.4, 0.06))


## 亭后荒地有多高（照 build_set.py 里地面的式子，去掉了小起伏）
func _land(z: float) -> float:
	var back: float = -1.0 - z
	return 0.02 + 0.03 * minf(back, 5.0) - 0.022 * pow(maxf(0.0, back - 5.0), 1.7)


func _plant_at(rng: RandomNumberGenerator, x: float, y: float, z: float, big: float) -> Transform3D:
	var b: Basis = Basis(Vector3.UP, rng.randf_range(-0.5, 0.5)).scaled(Vector3(big, big * rng.randf_range(0.88, 1.12), big))
	return Transform3D(b, Vector3(x, y, z))


## 成片地摆：一种样子一次画完。不投影子（薄叶子的影子看不出，白花钱）。
func _scatter(n: String, mesh: Mesh, at: Array, mat: Material, on: int = L_PLANT) -> void:
	if mesh == null or at.is_empty():
		return
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = at.size()
	for i: int in at.size():
		mm.set_instance_transform(i, at[i])
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.name = n
	mi.multimesh = mm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = on                               # 不进第 2 层：雨量檐有多高的时候不算草
	add_child(mi)


func _plant_mat(sh: Shader, tone: float, through: float, sway: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("tone", tone)
	m.set_shader_parameter("through", through)
	m.set_shader_parameter("sway", sway)
	return m


const PLANT: String = """
shader_type spatial;
render_mode cull_disabled;
// 芦苇、草、稻茬：薄叶子，逆光从背后透过来，边上一层毛茸茸的亮。跟着风一阵一阵往左倒。
uniform float tone = 0.08;           // 叶子自己多深
uniform float through = 0.6;         // 逆光透过来几成
uniform float sway = 1.0;            // 梢子最多摆多少（米的量级）
void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	float h = COLOR.r;
	float gust = 0.5 + 0.5 * sin(TIME * 0.42 + root.x * 0.11) * sin(TIME * 0.23 + root.x * 0.05 + 1.3);
	float flick = sin(TIME * (1.9 + COLOR.g * 0.9) + root.x * 0.7 + COLOR.g * 6.3) * (0.35 + 0.65 * gust);
	float dx = -(0.16 * gust + 0.05 * flick) * h * h * sway;
	vec3 x = MODEL_MATRIX[0].xyz;
	VERTEX += (vec3(dx, -abs(dx) * 0.25 * h, 0.0) * mat3(MODEL_MATRIX)) / dot(x, x);
}
void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	float t = tone * mix(0.75, 1.25, COLOR.g);
	ALBEDO = vec3(t);
	BACKLIGHT = vec3(t * through * 2.0);
	ROUGHNESS = 0.55;
	SPECULAR = 0.3;
}
"""


# ---------------- 檐口的滴水、溅起来的水 ----------------

## 前檐一溜瓦当往下滴：一滴一滴落，落在台基前头、人身后，溅起一小朵水花。一次画完。
func _drips() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 9
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var x: float = -5.4
	while x < 3.4:                               # 右边塌了，没有檐
		for k: int in 2:
			var ph: float = rng.randf()
			var pace: float = rng.randf_range(1.15, 2.4)
			var px: float = x + rng.randf_range(-0.03, 0.03)
			var land: float = 0.185 if absf(px) < 1.63 else 0.0       # 正中有台阶
			var pz: float = rng.randf_range(-0.62, -0.26)            # 风一吹，落点前后散开
			for flower: float in [0.0, 1.0]:
				st.set_color(Color(flower, rng.randf(), 0.0))
				for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
					st.set_uv(c)
					st.set_uv2(Vector2(ph, pace))
					st.set_normal(Vector3(0.0, land, EAVE - land))
					st.add_vertex(Vector3(px, EAVE if flower < 0.5 else land, pz))
		x += 0.2375
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "滴水"
	m.mesh = st.commit()
	m.custom_aabb = AABB(Vector3(-6, -0.2, -1), Vector3(12, 4.5, 1))
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform vec3 lamp;                   // 灯在哪儿：近灯的水珠闪一点暖
uniform float light = 0.50;
varying float gone;                  // 水花开了几成；水珠 = -1
varying float show;
varying vec3 at;
void vertex() {
	float t = fract(TIME / UV2.y + UV2.x) * UV2.y;      // 离上一滴掉下来几秒
	float drop = NORMAL.z;                              // 要掉几米
	float hit = sqrt(drop / 4.9);
	if (COLOR.r < 0.5) {
		float fall = 4.9 * t * t;
		float tall = clamp(9.8 * t / 42.0, 0.020, 0.21);     // 落得越快拖得越长
		show = 1.0 - step(drop, fall);
		gone = -1.0;
		VERTEX.x += (UV.x - 0.5) * 0.021;
		VERTEX.y += -fall + UV.y * tall;
	} else {
		gone = (t - hit) / 0.20;
		show = step(0.0, gone) * step(gone, 1.0);
		VERTEX.x += (UV.x - 0.5) * 0.30;
		VERTEX.y += UV.y * 0.17 - 0.012;
	}
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}
void fragment() {
	if (show < 0.5) {
		discard;
	}
	float a;
	if (gone < 0.0) {
		float w = abs(UV.x * 2.0 - 1.0);
		a = 0.85 * (1.0 - w * w) * smoothstep(0.0, 0.12, UV.y) * (1.0 - 0.75 * UV.y);
	} else {                                             // 五粒水点往外上方蹦，再落下来
		vec2 p = vec2((UV.x - 0.5) * 0.30, UV.y * 0.17 - 0.012);
		a = 0.0;
		for (int i = 0; i < 5; i++) {
			float f = (float(i) - 2.0) * 0.5 + (fract(COLOR.g * 37.0 * float(i + 1)) - 0.5) * 0.5;
			float jump = (1.0 - 0.55 * abs(f)) * (0.45 + 0.75 * fract(COLOR.g * 91.0 * float(i + 2)));      // 蹦多高
			vec2 c = vec2(f * 0.135 * gone, 0.155 * jump * 4.0 * gone * (1.0 - gone));
			vec2 q = (p - c) / (vec2(0.0085, 0.0100) * (0.7 + 0.6 * fract(COLOR.g * 53.0 * float(i + 3))));
			a += exp(-dot(q, q));
		}
		a = min(a, 1.0) * (1.0 - gone * gone) * 0.55;
	}
	float d = distance(at, lamp);
	ALBEDO = vec3(light) + vec3(1.0, 0.62, 0.28) * 0.9 / (1.0 + d * d);
	ALPHA = a;
}
""")
	sm.set_shader_parameter("lamp", LAMP_AT)
	m.material_override = sm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = L_PLANT
	add_child(m)


## 大雨砸在石头、瓦上碎成的水汽：贴着台基脚、台阶、屋脊、檐口薄薄一层，一直在翻。
## 台基脚那一层还管着一件事：把人的小腿从暗的石台前头托出来。
func _spray() -> void:
	var sh: Shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
uniform vec3 lamp;
uniform float tone = 0.10;           // 水汽多亮
uniform float thick = 0.7;           // 最浓的地方盖住几成
uniform float big = 1.0;             // 团有多大
uniform float least = 0.0;           // 最稀的地方也剩几成
varying vec3 w;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float n = texture(clouds, vec2(w.x * 0.085 + TIME * 0.020, UV.y * 0.22 - TIME * 0.045) / big + w.z * 0.37).r * 0.6
			+ texture(clouds, vec2(w.x * 0.21 + TIME * 0.034, UV.y * 0.40 - TIME * 0.085) / big + 0.4).r * 0.4;
	float top = clamp(0.35 + 1.1 * n, 0.2, 1.0);                         // 每一处翻起来的高矮不一样
	float up = clamp(UV.y / top, 0.0, 1.0);
	float ends = smoothstep(0.0, 0.10, UV.x) * smoothstep(0.0, 0.10, 1.0 - UV.x);
	float d = distance(w, lamp);
	ALBEDO = vec3(tone) + vec3(1.0, 0.60, 0.26) * 0.20 / (1.0 + d * d * 0.8);
	ALPHA = thick * pow(1.0 - up, 1.3) * smoothstep(0.0, 0.16, UV.y) * max(smoothstep(0.12, 0.62, n), least) * ends;
}
""")
	# [从哪到哪（下沿）, 上沿在哪：高多少、退后多少, 多亮, 多浓, 团多大, 最稀的地方剩几成]
	for q: Array in [
			[Vector3(-10.2, 0.01, -0.22), Vector3(9.2, 0.01, -0.22), Vector3(0.0, 0.98, -0.62), 0.158, 0.90, 1.0, 0.45],
			[Vector3(-14.6, -0.15, -4.3), Vector3(-5.6, -0.15, -4.3), Vector3(0.0, 2.9, -0.3), 0.165, 0.62, 1.7],      # 枯树脚下的地气：人走到树前头，树干不能跟人糊在一起
			[Vector3(-17.6, 0.01, -0.45), Vector3(-8.4, 0.01, -0.45), Vector3(0.0, 1.15, -0.6), 0.150, 0.78, 1.4, 0.4],     # 房间左头：身后只有黑泥地，刀压低了会看不见
			[Vector3(-2.5, 6.30, -3.76), Vector3(1.75, 6.28, -3.76), Vector3(0.0, 0.34, 0.0), 0.075, 0.75, 0.6],
			[Vector3(-5.2, 3.80, -0.16), Vector3(3.3, 3.72, -0.16), Vector3(0.0, 0.26, 0.0), 0.060, 0.60, 0.6]]:
		var a: Vector3 = q[0]
		var b: Vector3 = q[1]
		var st: SurfaceTool = SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_normal(Vector3.BACK)
			st.add_vertex(a.lerp(b, c.x) + c.y * (q[2] as Vector3))
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = "水汽"
		m.mesh = st.commit()
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = sh
		sm.set_shader_parameter("clouds", _clouds)
		sm.set_shader_parameter("lamp", LAMP_AT)
		sm.set_shader_parameter("tone", q[3])
		sm.set_shader_parameter("thick", q[4])
		sm.set_shader_parameter("big", q[5])
		sm.set_shader_parameter("least", q[6] if q.size() > 6 else 0.0)
		m.material_override = sm
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = L_FAR
		add_child(m)


## 薄薄一层漫过路面的雾：台基脚下那条水汽到路边就断了，断口是一条笔直的黑线，拿它一团一团地打散。贴着地，只盖得住鞋底。
func _creep() -> void:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
uniform vec3 lamp;
varying vec3 w;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	// 镜头差不多是贴着地看过去的，纵深压扁到八分之一：团要顺着纵深拉长，看上去才是圆的一团
	vec2 p = vec2(w.x * 0.115 + TIME * 0.020, w.z * 0.022);
	float n = texture(clouds, p).r * 0.6 + texture(clouds, p * vec2(2.3, 2.6) + vec2(TIME * 0.018, 0.37)).r * 0.4;
	float z = UV.y;                                                   // 0 = 台基那边，1 = 水边
	float reach = mix(0.18, 1.05, smoothstep(0.34, 0.74, n));         // 每一处漫出来多远不一样
	float body = 1.0 - smoothstep(reach * 0.35, reach, z);
	float ends = smoothstep(0.0, 0.08, UV.x) * smoothstep(0.0, 0.25, 1.0 - UV.x);
	float d = distance(w, lamp);
	ALBEDO = vec3(0.135) + vec3(1.0, 0.60, 0.26) * 0.12 / (1.0 + d * d * 0.8);
	ALPHA = 0.66 * body * (0.55 + 0.45 * n) * smoothstep(0.0, 0.16, z) * ends;
}
""")
	m.set_shader_parameter("clouds", _clouds)
	m.set_shader_parameter("lamp", LAMP_AT)
	var qm: PlaneMesh = PlaneMesh.new()
	qm.size = Vector2(26.0, 2.9)
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.name = "漫过路面的雾"
	mi.mesh = qm
	mi.material_override = m
	mi.position = Vector3(-4.6, 0.055, 0.75)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = L_FAR
	add_child(mi)


## 塌掉的屋角漏下来的冷光：几条斜的亮气，和逆光一个方向，落在碎瓦上。比灯暗得多。
func _shaft() -> void:
	var sh: Shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_add, fog_disabled;
uniform sampler2D clouds : repeat_enable, filter_linear_mipmap;
uniform float power = 0.05;
varying vec3 w;
void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	float u = UV.x * 2.0 - 1.0;
	float side = (1.0 - u * u) * (1.0 - u * u);
	float ends = smoothstep(0.0, 0.30, UV.y) * smoothstep(0.0, 0.10, 1.0 - UV.y);
	float dust = 0.55 + 0.9 * texture(clouds, vec2(w.x * 0.10 + TIME * 0.012, w.y * 0.06 - TIME * 0.02)).r * texture(clouds, vec2(UV.x * 0.35 + 0.2, UV.y * 0.05)).r * 2.0;
	ALBEDO = vec3(power * side * ends * dust);
	ALPHA = 1.0;
}
""")
	var way: Vector3 = KEY_DIR.normalized()
	# [落到哪儿, 往回多长, 半宽, 多亮]
	for q: Array in [[Vector3(3.3, 0.25, -2.2), 15.0, 0.62, 0.075], [Vector3(4.5, 0.10, -2.0), 15.0, 0.40, 0.060], [Vector3(2.0, 0.45, -2.9), 14.0, 0.26, 0.050]]:
		var foot: Vector3 = q[0]
		var head: Vector3 = foot - way * float(q[1])
		var st: SurfaceTool = SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_normal(Vector3.BACK)
			st.add_vertex(head.lerp(foot, c.y) + Vector3((c.x * 2.0 - 1.0) * float(q[2]) * lerpf(1.0, 1.35, c.y), 0.0, 0.0))
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = "冷光"
		m.mesh = st.commit()
		var sm: ShaderMaterial = ShaderMaterial.new()
		sm.shader = sh
		sm.set_shader_parameter("clouds", _clouds)
		sm.set_shader_parameter("power", q[3])
		m.material_override = sm
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = L_FAR
		add_child(m)


# ---------------- 水田 ----------------

func _water() -> void:
	water = kit.water(WATER_Y, 2.7, 18.0, env)
	# 倒影那一遍没有体积雾，拿引擎的远近雾顶：亭子后头的草和地在水里也化掉
	water.env.fog_enabled = true
	water.env.fog_mode = Environment.FOG_MODE_DEPTH
	water.env.fog_light_color = Color(1, 1, 1)
	water.env.fog_light_energy = 0.200
	water.env.fog_density = 0.95
	water.haze = Vector2(10.0, 40.0)             # 从人身后十米起，到四十米化干净；推近拉远都一样
	water.env.fog_depth_curve = 0.6
	water.env.fog_sky_affect = 0.0
	water.env.sky = _under
	add_child(water)
	water.mat.set_shader_parameter("gain", 1.25)


func _process(dt: float) -> void:
	# 挂着的东西在风里晃。灯一晃，柱子的影子跟着在地上慢慢走
	_t += dt
	for h: Dictionary in _hung:
		var w: float = _t / float(h["slow"]) + float(h["seed"])
		var tilt: Basis = Basis.from_euler(Vector3(0.4 * float(h["big"]) * sin(w * 1.13 + 0.6), 0.5 * float(h["big"]) * sin(w * 0.31), -float(h["big"]) * (0.9 + sin(w * 1.37) + 0.45 * sin(w * 2.3 + 1.0))))
		(h["node"] as Node3D).transform = Transform3D(tilt, h["at"])
	if not lamps.is_empty() and not _hung.is_empty():
		lamps[0].position = (_hung[0]["node"] as Node3D).transform * Vector3(0.0, -CORD, 0.0)


# ---------------- 灯 ----------------

func _lights() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "逆光"
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, KEY_DIR)
	sun.light_color = Color(1, 1, 1)
	sun.light_energy = 1.7
	sun.light_specular = 1.0
	sun.light_volumetric_fog_energy = 2.6
	sun.light_cull_mask = 0xFFFFF & ~(L_FAR | L_TWIG)        # 远山和塔不吃逆光，只留雾里一层层的影子；细枝见 L_TWIG
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 1.3
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 80.0
	sun.directional_shadow_fade_start = 0.95
	var lamp: OmniLight3D = OmniLight3D.new()
	lamp.name = "灯"
	lamp.position = LAMP_AT
	lamp.light_color = Color(1.0, 0.66, 0.30)
	lamp.light_energy = 9.0
	lamp.omni_range = 6.5                         # 暖色只留一小圈
	lamp.omni_attenuation = 2.2
	lamp.light_size = 0.05
	lamp.light_specular = 1.0
	lamp.light_volumetric_fog_energy = 1.2
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.04
	lamp.shadow_blur = 1.6
	lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	lamp.shadow_caster_mask = 0xFFFFF & ~L_TILE
	add_child(lamp)
	lamps.append(lamp)
	# 补光：棚里反光板那样，从镜头这边斜着打过去，让台基立面、柱子朝我们的面、瓦看得见纹。只照布景和草木，人和鹤照不到，还是最黑
	fill = DirectionalLight3D.new()
	fill.name = "补光"
	add_child(fill)
	fill.look_at_from_position(Vector3.ZERO, Vector3(0.42, -0.38, -0.82))
	fill.light_color = Color(1, 1, 1)
	fill.light_energy = 0.30
	fill.light_specular = 0.25
	fill.light_volumetric_fog_energy = 0.0
	fill.light_cull_mask = 2 | 16 | L_BACK | L_TILE
	fill.shadow_enabled = false
	fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY


# ---------------- 扫描来的石头、枯木、蕨 ----------------

## [模型, 哪一块, 放哪, 转多少度（左右转, 前后倒, 左右歪）, 放大几倍]
const ROCKS: Array[Array] = [
	# 右头：山上滚下来的石头把路堵死了
	["rock_moss_set_01", "_rock01", Vector3(17.3, -0.25, -0.6), Vector3(68, 0, 0), 1.25], ["rock_moss_set_01", "_rock02", Vector3(19.2, -0.35, 1.0), Vector3(20, 0, 5), 1.35],
	["rock_moss_set_01", "_rock04", Vector3(16.4, -0.30, -2.6), Vector3(140, 0, 0), 1.15], ["rock_moss_set_01", "_rock05", Vector3(18.2, 1.05, -1.4), Vector3(105, 8, 14), 1.15],
	["rock_moss_set_01", "_rock03", Vector3(16.7, -0.18, 1.9), Vector3(30, 0, 0), 0.85], ["rock_moss_set_01", "_rock06", Vector3(20.6, 0.5, -2.2), Vector3(75, 0, -8), 1.6],
	["rock_moss_set_02", "_rock08", Vector3(15.1, -0.08, 1.1), Vector3(12, 0, 0), 0.55], ["rock_moss_set_02", "_rock09", Vector3(14.6, -0.06, -1.35), Vector3(200, 0, 0), 0.45],
	["rock_moss_set_02", "_rock12", Vector3(13.3, -0.05, -1.7), Vector3(80, 0, 0), 0.32], ["rock_moss_set_02", "_rock07", Vector3(15.4, -0.2, 2.6), Vector3(300, 0, 0), 0.7],
	# 左头：崖脚的大石，路从石头后面拐走
	["rock_moss_set_01", "_rock06", Vector3(-17.8, -0.3, -1.4), Vector3(250, 0, 0), 1.35], ["rock_moss_set_01", "_rock01", Vector3(-19.6, -0.4, 0.9), Vector3(110, 0, 6), 1.5],
	["boulder_01", "", Vector3(-16.9, -0.15, 1.7), Vector3(40, 0, 0), 0.95], ["rock_moss_set_01", "_rock04", Vector3(-18.6, 0.9, -1.9), Vector3(15, 6, 0), 1.2],
	["rock_moss_set_02", "_rock10", Vector3(-15.2, -0.12, -1.9), Vector3(65, 0, 0), 0.6],
	# 泥坡上、水边的散石
	["rock_moss_set_02", "_rock13", Vector3(-11.6, -0.42, 3.3), Vector3(20, 0, 0), 0.55], ["rock_moss_set_02", "_rock08", Vector3(-10.7, -0.46, 3.75), Vector3(130, 0, 0), 0.5],
	["rock_moss_set_02", "_rock11", Vector3(-6.7, -0.50, 3.45), Vector3(230, 0, 0), 0.45], ["rock_moss_set_02", "_rock09", Vector3(-5.9, -0.44, 3.2), Vector3(320, 0, 0), 0.34],
	["rock_moss_set_02", "_rock07", Vector3(-2.7, -0.47, 3.5), Vector3(75, 0, 0), 0.36], 
	["rock_moss_set_02", "_rock08", Vector3(7.4, -0.44, 3.25), Vector3(260, 0, 0), 0.5],
	["rock_moss_set_02", "_rock13", Vector3(8.6, -0.50, 3.8), Vector3(100, 0, 0), 0.5], ["rock_moss_set_02", "_rock09", Vector3(12.1, -0.45, 3.4), Vector3(40, 0, 0), 0.62],
	# 跟着山石冲下来的枯干，斜插在右头的石堆里；还有断枝
	["dead_tree_trunk_02", "", Vector3(15.9, 0.35, -1.9), Vector3(24, 0, 27), 1.25],
	["dry_branches_medium_01", "_a", Vector3(3.7, 0.0, -0.86), Vector3(100, 0, 0), 1.0], ["dry_branches_medium_01", "_b", Vector3(-6.4, 0.0, -0.95), Vector3(65, 0, 0), 1.0],
	["dry_branches_medium_01", "_c", Vector3(-3.1, 0.46, -1.45), Vector3(20, 0, 0), 0.9], ["dry_branches_medium_01", "_a", Vector3(8.6, 0.0, -1.15), Vector3(70, 0, 0), 1.2],
	["root_cluster_01", "", Vector3(-9.0, -0.98, -5.9), Vector3(10, 0, 0), 1.0],
	# 亭里留下的
	["wooden_bucket_01", "", Vector3(-3.45, 0.45, -5.0), Vector3(30, 0, 0), 1.0], ["wicker_basket_02", "", Vector3(1.9, 0.45, -4.75), Vector3(-25, 0, 0), 1.25],
	["wooden_candlestick", "", Vector3(-10.67, 0.17, -1.76), Vector3(0, 0, 0), 1.0], ["wooden_candlestick", "", Vector3(-10.93, 0.17, -1.70), Vector3(80, 0, 4), 0.8],
	# 蕨：台基脚、碑脚、泥坡上沿。逆光里叶子透亮
	["fern_02", "_a", Vector3(-5.75, -0.02, -1.35), Vector3(0, 0, 0), 1.0], ["fern_02", "_d", Vector3(-4.6, -0.02, -0.92), Vector3(90, 0, 0), 0.8],
	["fern_02", "_b", Vector3(-12.0, -0.03, -2.9), Vector3(40, 0, 0), 1.0], ["fern_02", "_c", Vector3(7.9, -0.03, -2.0), Vector3(200, 0, 0), 1.0],
	["fern_02", "_d", Vector3(4.95, 0.40, -1.5), Vector3(130, 0, 0), 0.9], ["fern_02", "_b", Vector3(10.7, -0.03, -1.9), Vector3(300, 0, 0), 1.05],
	["fern_02", "_a", Vector3(-12.9, -0.14, 2.95), Vector3(70, 0, 0), 1.0], ["fern_02", "_c", Vector3(-8.1, -0.20, 3.05), Vector3(250, 0, 0), 0.8],
	["fern_02", "_a", Vector3(-4.2, -0.20, 3.05), Vector3(160, 0, 0), 0.8], ["fern_02", "_d", Vector3(1.2, -0.19, 3.0), Vector3(20, 0, 0), 0.8],
	["fern_02", "_c", Vector3(6.2, -0.20, 3.05), Vector3(110, 0, 0), 0.8], ["fern_02", "_b", Vector3(10.3, -0.20, 3.1), Vector3(330, 0, 0), 0.8], ["fern_02", "_a", Vector3(13.8, -0.15, 2.95), Vector3(45, 0, 0), 1.0],
	["fern_02", "_c", Vector3(-14.4, -0.03, -1.5), Vector3(15, 0, 0), 1.1],
]


func _scans() -> void:
	for q: Array in ROCKS:
		var fern: bool = str(q[0]).begins_with("fern")
		var m: MeshInstance3D = kit.scan(q[0], q[1], 0.35 if not fern else 0.3)
		if m == null:
			continue
		var deg: Vector3 = q[3]
		m.transform = Transform3D((Basis(Vector3.BACK, deg_to_rad(deg.z)) * Basis(Vector3.RIGHT, deg_to_rad(deg.y)) * Basis(Vector3.UP, deg_to_rad(deg.x))).scaled(Vector3.ONE * float(q[4])), q[2])
		var at: Vector3 = q[2]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if at.z < 2.0 and not fern and not str(q[0]) in ["wooden_candlestick", "root_cluster_01"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# 蕨比石头白，逆光一透就成一团白，压暗；路后头的石头、枯干人会走到跟前，提亮；田埂和水边的在画面最前头，照原来的黑
		var lift: float = (0.40 if at.z > 2.5 else 0.62) if fern else (1.8 if at.z < 0.0 else 1.0)
		if fern:
			m.layers = L_PLANT
		for i: int in m.mesh.get_surface_count():
			var skin: ShaderMaterial = m.get_surface_override_material(i)
			var own: String = "%d|%.2f" % [skin.get_instance_id(), lift]
			if not _toned.has(own):
				_toned[own] = skin.duplicate() as ShaderMaterial
				_toned[own].set_shader_parameter("lift", lift)
				kit.surfaces.append(_toned[own])         # “火光带出本色”那个开关照这张单子改
			m.set_surface_override_material(i, _toned[own])
		add_child(m)


# ---------------- 挂着的灯和白纸灯笼 ----------------

func _props() -> void:
	var pack: Node3D = _load_glb(Kit.DIR + "props.glb")
	if pack == null:
		var plain: Node3D = kit.lantern(Vector3.ZERO)       # 小件没到：用木框纸罩顶着，灯还是亮的
		var hook: Node3D = Node3D.new()
		hook.name = "风灯"
		plain.position = Vector3(0.0, -CORD, 0.0)
		hook.add_child(plain)
		_hang(hook, LAMP_AT + Vector3(0.0, CORD, 0.0), 1.0, 0.045, 0.0)
		return
	var mesh: Dictionary[String, Mesh] = {}
	for m: MeshInstance3D in pack.find_children("*", "MeshInstance3D", true, false):
		mesh[str(m.name)] = m.mesh
	pack.free()
	var wood: ShaderMaterial = _mat(["uv", "rough_wood", 0.6, 0.2, 0.9, 0.18, 0.7], false)
	var lit: ShaderMaterial = ShaderMaterial.new()
	lit.shader = _shader("""
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 点着的灯罩：火苗后头最亮，往四边暗下去；纸有纹。全画面最亮的就是这一块。
uniform vec3 warm : source_color = vec3(1.0, 0.70, 0.36);
uniform float power = 7.5;
void fragment() {
	vec2 q = UV - vec2(0.5, 0.42);
	float core = exp(-dot(q * vec2(1.7, 1.25), q * vec2(1.7, 1.25)) * 7.0);
	float flick = 0.94 + 0.04 * sin(TIME * 7.3) + 0.02 * sin(TIME * 17.1);
	float fibre = 0.94 + 0.06 * sin(UV.x * 90.0 + sin(UV.y * 23.0) * 2.0);
	vec3 c = mix(warm * vec3(1.0, 0.72, 0.5), vec3(1.0, 0.86, 0.62), core);
	ALBEDO = c * (0.16 + core) * power * flick * fibre;
}
""")
	var white: ShaderMaterial = ShaderMaterial.new()
	white.shader = _shader("""
shader_type spatial;
render_mode cull_disabled;
// 没点的白纸灯笼：湿纸，光从背后透过来一点。
uniform float tone = 0.42;
void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	float rib = 0.80 + 0.20 * abs(sin(UV.y * 3.14159 * 5.0));
	float stain = 0.72 + 0.28 * smoothstep(0.2, 0.8, fract(sin(floor(UV.x * 8.0) * 12.9898) * 43758.5453) + (0.5 - UV.y) * 0.8);
	ALBEDO = vec3(tone * rib * stain);
	BACKLIGHT = vec3(0.30 * rib);
	ROUGHNESS = 0.8;
	SPECULAR = 0.2;
}
""")
	_hang(_group("风灯", mesh, {"lamp_frame": wood, "lamp_paper": lit}, false), LAMP_AT + Vector3(0.0, CORD, 0.0), 1.0, 0.030, 0.0)
	# 送行的白纸灯笼：左檐角下挂着一只，没点；还有一只掉在台上压瘪了。右边那间不挂：鹤的头正好在那个高度，会叠在一起
	_hang(_group("白灯笼", mesh, {"paper_a": white, "paper_a_wood": wood}, true), Vector3(-4.95, 3.52, -1.15), 0.8, 0.055, 2.1)
	var fallen: Node3D = _group("掉下来的白灯笼", mesh, {"paper_c": white, "paper_c_wood": wood}, true)
	fallen.transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(84), deg_to_rad(35), 0.0)), Vector3(-2.35, 0.60, -1.25))
	add_child(fallen)


func _group(n: String, mesh: Dictionary[String, Mesh], parts: Dictionary, shadow: bool) -> Node3D:
	var g: Node3D = Node3D.new()
	g.name = n
	for k: String in parts:
		if not mesh.has(k):
			continue
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = k
		m.mesh = mesh[k]
		m.material_override = parts[k]
		# 点着的那盏不投影子：不然自己的框把自己的光挡住，四周全黑
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.add_child(m)
	return g


func _hang(g: Node3D, at: Vector3, slow: float, big: float, seed_: float) -> void:
	g.position = at
	add_child(g)
	_hung.append({"node": g, "at": at, "slow": slow, "big": big, "seed": seed_})


func _shader(code: String) -> Shader:
	var s: Shader = Shader.new()
	s.code = code
	return s
