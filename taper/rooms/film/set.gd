extends Node3D
## 残石古亭试验房看得见的那一半：亭子、路、水田、枯树、石崖、远山、塔影、灯、逆光、雾。只管样子，不管能不能站（那在 film_room.gd）。
## 单位米。打斗的面是 z = 0，镜头在 +z 那头，路面是 y = 0，亭子正中是 x = 0。
## 模型（assets/set.glb、far.glb）和贴图不进仓库；缺了就用几块纯色方块顶着，照样搭得起来。
##
## 画面的规矩（12-30 飞宇看过两版挑的：黑就黑到底，亮的地方一粒粒亮，灯把一大圈照暖）：
##   颜色只从火来。石头木头都是灰的，逆光和雾不带颜色，只有檐下那盏灯是暖的，灯晕往外化开将近两米。
##   屋顶、台基黑到底，衬在身后的亮雾上。别为了看清人的腿去铺灰水汽、打正面的补光、把天压暗，那样整张就平了。
##   湿石板、泥坡朝着逆光的地方一粒粒亮，凹凸照扫描原样给足。左后石崖上斜着的几道亮也是它照出来的。
##   人是最黑的。腿靠台阶、台基立面上灯弹回来的一点暖显出来。
##   亭子后头的地往下溜，化进雾里，不留一条横线卡在人头上。
##   前景是水田，照出亭子、人和灯；高的前景只压在房间两头，不进中间打斗的地方。

const Kit: GDScript = preload("res://rooms/film/kit.gd")
const DRIP: Shader = preload("res://rooms/film/shade/drip.gdshader")             ## 檐口滴下来的水珠，落地溅起的那一朵
const PAPER: Shader = preload("res://rooms/film/shade/lamp_paper.gdshader")      ## 点着的灯罩
const EAVE: float = 3.7              ## 檐口离地多高。鹤倒挂要用，和 rooms/crane/ruin.gd 一样
const WATER_Y: float = -0.34         ## 水田的水面
const KEY_DIR: Vector3 = Vector3(-0.45, -0.55, 0.70)     ## 逆光往哪边照：往左、往下、朝镜头。约 33 度高
const LAMP_AT: Vector3 = Vector3(-0.6, 2.5, -3.2)
const SLOPE_BUMP: float = 1.6        ## 水边泥坡的凹凸放大多少：高档放大了画再缩回来，亮粒子会被匀掉一截，得多给一点
const HALO_BACK: Vector3 = Vector3(0.0, 0.0, -1.0)     ## 灯晕放在灯背后：摆在一处的话灯前头也糊一层亮雾，灯罩发白
const CORD: float = 1.05             ## 灯绳多长，灯绕着绳头晃
const CLIFF_AT: Vector3 = Vector3(20.0, 0.0, 0.0)      ## 左后那片石崖从模型里的位置挪多少：斜着迎光的几面要落在画面左边三分之一
## 那片石崖不跟檐下的灯抢：逆光只收到不到四成，隔着一层雾，脚下多化一点。量出来坡面比原来暗三成，比天暗一档多
const CLIFF: Dictionary[String, float] = {"key_gain": 0.38, "sheen": 0.35, "grain": 1.7, "haze": 0.12, "haze_foot": 0.28, "haze_high": 4.5, "haze_side": 0.08, "haze_light": 0.15}
const CLIFF_SOFT: float = 45.0       ## 石崖上相邻两面差不到几度就抹平
const STELE_AT: Vector3 = Vector3(-2.1, 0.0, 0.0)       ## 左头那块石碑往外挪多少：不挪的话人站在左头，黑身子叠在黑碑上，看不出人
const WIND: Vector3 = Vector3(-0.45, 0.0, 0.08)          ## 雾一秒飘几米。风从右往左，和雨斜的方向一样
## 层：1 人和敌人，2 布景（量檐高也靠它），4 雨，8 水，16 草木，64 天边的谷底和山（水里不映），128 亭子后头的草（水里不映：映了也让田埂挡住，白花一半面数）。
const L_PLANT: int = 1 | 16
const L_BACK: int = 128
const L_TILE: int = 256              ## 瓦垄、瓦当：逆光要它们自己挡自己，不然前坡一道道反白；灯照不到屋面上头，灯影里不画；水里只映屋面
const L_FAR: int = 64
const L_STEP: int = 512             ## 台基、台阶、柱础：弹光只照它们
const L_TWIG: int = 32               ## 细枝：一两个像素粗，逆光照上去断成一串白珠子，所以光不照它，只当黑影子；水里照样映

## 亭子那个包里每个件用什么料：[怎么贴, 贴图套名, 一张铺几米, 淋湿几成, 明暗乘几, 贴图没到时的灰度, 没到时多糙]
## 怎么贴：ground 从正上方贴（带积水、雨圈），tri 三面贴，uv 按模型自己的展开贴（木纹顺着木头走）。
const NEAR: Dictionary[String, Array] = {
	"road": ["ground", "monastery_stone_floor", 2.4, 0.85, 1.0, 0.25, 0.45],
	"paving": ["ground", "large_grey_tiles", 2.0, 0.5, 1.0, 0.33, 0.5],
	"platform": ["tri", "lichen_rock", 1.8, 0.6, 1.0, 0.31, 0.6], "steps": ["tri", "lichen_rock", 1.8, 0.6, 1.0, 0.31, 0.6],
	"benches": ["tri", "lichen_rock", 1.8, 0.5, 1.0, 0.31, 0.6], "bases": ["tri", "lichen_rock", 1.8, 0.5, 1.0, 0.31, 0.6],
	"stele": ["tri", "lichen_rock", 1.8, 0.6, 1.9, 0.30, 0.6], "bank": ["tri", "lichen_rock", 1.8, 0.8, 0.9, 0.27, 0.55],
	"columns": ["uv", "rough_wood", 1.0, 0.45, 0.8, 0.24, 0.6], "beams": ["uv", "rough_wood", 1.0, 0.4, 0.75, 0.22, 0.65],
	"rafters": ["uv", "rough_wood", 1.0, 0.4, 0.7, 0.21, 0.7], "roof_under": ["uv", "rough_wood", 1.0, 0.3, 0.6, 0.18, 0.8],
	"debris": ["tri", "rough_wood", 1.0, 0.6, 0.75, 0.21, 0.75],
	"roof": ["tri", "lichen_rock", 1.8, 0.8, 0.7, 0.17, 0.5], "tiles": ["tri", "lichen_rock", 1.8, 0.8, 1.7, 0.18, 0.45],
	"eave": ["tri", "lichen_rock", 1.8, 0.8, 1.2, 0.18, 0.45], "ridge": ["tri", "lichen_rock", 1.8, 0.8, 0.7, 0.19, 0.5],
	"ground": ["ground", "brown_mud_03", 3.0, 0.8, 0.8, 0.21, 0.85], "paddy_bed": ["ground", "brown_mud_03", 3.0, 1.0, 0.5, 0.10, 0.9],
	"tree": ["tri", "chinese_cedar_bark", 1.0, 0.6, 0.7, 0.15, 0.8], "mud": ["ground", "brown_mud_03", 2.0, 0.95, 0.8, 0.16, 0.6],
}
const FAR: Dictionary[String, Array] = {
	"cliff": ["far", "mossy_rock", 7.0, 0.5, 0.7, 0.19, 0.9],
	"karst_1": ["tri", "marble_cliff_05", 40.0, 0.2, 0.8, 0.30, 0.95], "karst_2": ["tri", "marble_cliff_05", 70.0, 0.2, 0.8, 0.32, 0.95],
	"karst_3": ["tri", "marble_cliff_05", 120.0, 0.2, 0.8, 0.34, 0.95],
}

var key: Vector3 = KEY_DIR           ## 这间的逆光往哪边照。照着它再做的房间（rooms/street/）换成自己的
var env: Environment
var sun: DirectionalLight3D          ## 逆光
var lamps: Array[OmniLight3D] = []   ## 火：只有它们带颜色，跟着灯芯晃
var casts: Array[Light3D] = []       ## 火里头投影子的那几盏，归“灯影”那个开关管
var halo: OmniLight3D                ## 灯晕：只照雾
var bounce: OmniLight3D              ## 台上的暖光弹回来的那一点
var kit: Kit
var water: Node3D                    ## 水田。开关表靠这个名字找它
var _mats: Dictionary[String, ShaderMaterial] = {}
var _toned: Dictionary[String, ShaderMaterial] = {}      ## 扫描件换了深浅的材质，一样的只做一份
var _noise3: NoiseTexture3D
var _puffs: Array[ShaderMaterial] = []     ## 一块一块雾的材质
var _hung: Array[Dictionary] = []     ## 挂着会晃的：{node, at 绳头在哪, slow 晃得多慢, big 晃多大, seed}
var _t: float = 0.0


func build() -> void:
	kit = Kit.new()
	_air()
	_models()
	_scans()
	_plants()
	_water()
	_lights()
	_props()
	_mist()
	_drips()
	kit.settle(self, water.top if water != null else -1000.0)


# ---------------- 几间房共用的摆法 ----------------

const UVFAR: Shader = preload("res://rooms/film/shade/surface_uvfar.gdshader")

func _have(name_: String) -> bool:
	return ResourceLoader.exists("%smodels/%s.glb" % [Kit.DIR, name_])


## 雾里的远山：不投影子，水里不映（映了整片水是黑的）。pale 是它自己带的那层雾。
func _hill(name_: String, at: Vector3, pale: Dictionary) -> void:
	if not _have(name_):
		return
	var big: Node3D = kit.whole(name_)
	big.position = at
	add_child(big)
	for m: MeshInstance3D in big.find_children("*", "MeshInstance3D", true, false):
		m.layers = L_FAR
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i: int in m.mesh.get_surface_count():
			var mist: ShaderMaterial = m.get_surface_override_material(i).duplicate() as ShaderMaterial
			mist.shader = UVFAR
			mist.set_shader_parameter("grain", 1.0)
			for k: String in pale:
				mist.set_shader_parameter(k, pale[k])
			m.set_surface_override_material(i, mist)


## 近处压住画面角的黑石头：逆光不照它，不然湿石头顶上一片白，抢人、抢灯。
func _toe(name_: String, at: Vector3) -> void:
	if not _have(name_):
		return
	var big: Node3D = kit.whole(name_, -1.0, {"lift": 0.5})
	big.position = at
	add_child(big)
	for m: MeshInstance3D in big.find_children("*", "MeshInstance3D", true, false):
		m.layers = L_TWIG


## 水岸。别加 L_STEP（人身边补的那层光）：它整条横在画面底下，又给逆光照着，再补就比人还抢眼。
func _bank(name_: String, at: Vector3) -> void:
	if not _have(name_):
		return
	var big: Node3D = kit.whole(name_)
	big.position = at
	add_child(big)


## 一截一个样的路，拼出来换掉那张一遍遍重复的路面。每样 [哪件, 正中在 x 几]：前头那半边（zc_pave_、zc_dirt_）一截 4 米，
## 路里头那半边（zc_inner_）一件 8 米，盖两截；后头还能写第三个数：往里斜下去几度，人小腿后头是水和雾的那几米用，免得多一条黑。z 是整套往镜头推多少，路的前沿才对得上。缺一件就一件都不铺，回 false，照旧用老路面。
func _ways(list: Array[Array], y: float, z: float) -> bool:
	for q: Array in list:
		if not _have(q[0]):
			return false
	for q: Array in list:
		var one: Node3D = kit.whole(q[0], -1.0, {"wet": 0.5})
		one.position = Vector3(q[1], y, z)
		if q.size() > 2:                         # 绕着跟前头那半边接的那条缝斜，缝不动
			var tip: Basis = Basis(Vector3.RIGHT, -deg_to_rad(q[2]))
			var seam: Vector3 = Vector3(0.0, 0.0, -1.05)
			one.transform = Transform3D(tip, one.position + seam - tip * seam)
		add_child(one)
	return true


# ---------------- 天、空气 ----------------

func _air() -> void:
	env = Environment.new()
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = _shader("""
shader_type sky;
uniform vec3 toward;                 // 朝着光看是哪个方向
uniform float low = 0.114;           // 贴着地平线那片雾多亮
uniform float high = 0.030;          // 头顶多暗
uniform float glow = 0.097;
void sky() {
	float up = clamp(EYEDIR.y, -0.3, 1.0);
	float t = smoothstep(0.10, 0.75, up);        // 画面里只看得见 7 度以内，这一截不变暗
	float c = mix(low, high, t) * (1.0 - 0.2 * smoothstep(0.0, 0.14, up));
	float g = max(dot(normalize(EYEDIR), normalize(toward)), 0.0);
	c += glow * pow(g, 4.0);
	COLOR = vec3(c);
}
""")
	sm.set_shader_parameter("toward", -key.normalized())
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.7               # 暗处要看得见石头木头的纹，不能一片死黑；人的材质不吃这份光，还是最黑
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
	# 镜头前一百来米用真的体积雾（灯和逆光照得进去），再远用按远近算的雾接上，远山和塔靠它一层层淡下去
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_light_color = Color(1, 1, 1)
	env.fog_light_energy = 0.114
	env.fog_sun_scatter = 0.06
	env.fog_density = 0.86
	env.fog_depth_begin = 40.0
	env.fog_depth_end = 1600.0
	env.fog_depth_curve = 0.62
	env.fog_sky_affect = 1.0                    # 天也算在雾里，不然远山比天还白
	env.fog_aerial_perspective = 0.0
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


## 雾摆在哪几块：[名字, 正中, 长宽高, 多浓, 多白, 边上几米收干净, 团不团, 往上几米稀掉]
func _fogs() -> Array[Array]:
	return [
		["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.66, 9.0, 0.35, 1000.0],
		["亭里的潮气", Vector3(0.5, 2.2, -4.25), Vector3(14, 5.0, 6.1), 0.047, 0.86, 1.5, 0.35, 1000.0],
		["地气", Vector3(0, 0.2, -12.0), Vector3(260, 3.0, 13.0), 0.075, 0.9, 1.4, 0.55, 1000.0],
	]


## 雾只放在人身后，镜头到人之间是清的，不然主角发灰。雾是一团一团的，顺着风慢慢飘。
func _mist() -> void:
	_noise3 = _clumps()
	var sh: Shader = _shader("""
shader_type fog;
uniform float density = 0.02;
uniform float bright = 1.0;          // 雾自己多白：照到光以后多亮
uniform float soft = 6.0;            // 边上几米之内收干净
uniform float clump = 0.6;           // 团不团：0 = 铺匀
uniform float thin = 1000.0;         // 从地面往上每高几米稀掉六成
uniform float own = 0.0;             // 雾自己亮多少：给逆光让墙挡住的那块雾用，别处是 0
uniform vec3 grain = vec3(22.0, 9.0, 16.0);
uniform vec3 wind = vec3(0.0);
uniform sampler3D noise : repeat_enable, filter_linear, hint_default_white;
uniform vec3 eye = vec3(0.0);        // 镜头在哪、远近上分几格，seen_from() 一格一格报进来；0 = 没报，就只量这一处
uniform float cells = 0.0;
const float REACH = 110.0;           // 雾管多远、格子越远越厚的那个数，跟环境里的 length、detail_spread 是同一对
const float SPREAD = 0.9;
vec4 dice(vec3 p) {
	vec4 q = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
	q += dot(q, q.wzxy + 33.33);
	return fract((q.xxyz + q.yzzw) * q.zywx);
}
float thick(vec3 p) {                // 这一处多浓，边上收干净的还没算
	float n = texture(noise, (p - wind * TIME) / grain).r;
	return density * exp(-max(p.y - 0.8, 0.0) / thin) * mix(1.0, smoothstep(0.25, 0.8, n) * 1.8, clump);
}
float rim(float deep) {              // 离边还有 deep 米，收掉几成
	return smoothstep(0.0, 1.0, clamp(deep / soft, 0.0, 1.0));
}
void fog() {
	float up = 1000.0;                   // 离雾顶还有几米。要让顶一起一伏的房间换掉这一句（rooms/edge/）
	float d = thick(WORLD_POSITION) * rim(min(-SDF, up));
	float twice = d * d;
	// 引擎把远近切成一格一格，1060 档一格快两米厚，每一帧只在格子里挑一个深浅去量，下一帧换一个，靠一帧一帧攒匀。
	// 薄的雾五帧里只量得着两三回，站着不动也一秒十二下地忽明忽暗；刚换进一间，头几帧正好量不着，石头脚下就先黑一下。
	// 所以自己亮的那几块（都是贴着石头脚的薄雾）把这一格从前到后量五处取平均，哪一帧来量都是同一个数。
	// 别的雾照旧：它们靠灯照亮，灯也是挑一处照的，浓淡和灯各算各的反而更晃
	if (own > 0.0 && cells > 0.5) {
		float far_ = eye.z - WORLD_POSITION.z;
		float k = floor(pow(far_ / REACH, 1.0 / SPREAD) * cells);
		d = 0.0;
		twice = 0.0;
		for (int i = 0; i < 5; i++) {
			float at = pow((k + 0.08 + float(i) * 0.19) / cells, SPREAD) * REACH;          // 引擎挑的那十六处，大致就是这五堆
			vec3 p = eye + (WORLD_POSITION - eye) * (at / far_);
			vec3 q = SIZE * 0.5 - abs(p - OBJECT_POSITION);
			float one = thick(p) * rim(min(min(q.x, up), min(q.y, q.z)));
			d += one * 0.2;
			twice += one * one * 0.2;
		}
	}
	// 引擎把雾按整数存（浓淡一格 1/1024，红绿 1/2047，蓝只有 1/1023），淡雾存下来会分层、还偏黄。先掺上乱数，几帧一叠就匀了，也不带颜色
	vec4 r = dice(WORLD_POSITION * 13.7 + fract(TIME * 7.13) * 91.0);
	DENSITY = d + r.x / 1024.0;
	EMISSION = vec3(own * (twice + d * r.x / 1024.0) / max(DENSITY, 0.0001));          // 引擎还要拿它再乘一遍 DENSITY，自己亮的雾是照浓淡的平方亮的，所以平方也照五处平均
	ALBEDO = (vec3(d * bright) + r.yzw / vec3(2047.0, 2047.0, 1023.0)) / max(DENSITY, 0.0001) * step(0.0004, d);
}
""")
	for q: Array in _fogs():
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
		_puffs.append(fm)


## 镜头在哪、雾在远近上分几格（换一档就变），每画一张之前报一声，见 _mist() 里那段。
func seen_from(eye: Vector3, cells: int) -> void:
	for m: ShaderMaterial in _puffs:
		m.set_shader_parameter("eye", eye)
		m.set_shader_parameter("cells", float(cells))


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
		elif n in ["platform", "steps", "bases"]:
			m.layers = 1 | 2 | L_STEP
		elif n == "stele":
			m.position = STELE_AT
		elif n == "twigs":
			m.layers = L_TWIG
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif n in ["roof_under", "rafters", "paving", "road", "mud", "bank", "paddy_bed", "ground"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# 塔正在重做，等挑定了新样子再放。峰林埋在雾里，平时只比天暗一丝，这间不要；谷底要留着，芦苇后头那一带靠它压深
	_far(["tower", "karst_1", "karst_2", "karst_3", "karst_4"])


## 天边那一包：石崖、峰林、谷底。skip = 哪几件不要。
func _far(skip: PackedStringArray) -> void:
	var far: Node3D = _load_glb(Kit.DIR + "far.glb")
	if far == null:
		return
	far.name = "远处"
	add_child(far)
	for m: MeshInstance3D in far.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		if n in skip:
			m.queue_free()
			continue
		if FAR.has(n):
			m.material_override = _mat(FAR[n], false)
		else:                                   # 谷底是黑的，不用贴图
			var plain: StandardMaterial3D = StandardMaterial3D.new()
			plain.albedo_color = Color(0.035, 0.035, 0.035)
			plain.roughness = 0.92
			plain.metallic_specular = 0.2
			m.material_override = plain
		if n == "cliff":
			m.position = CLIFF_AT
			m.mesh = Kit.soften(m.mesh, CLIFF_SOFT)
			for k: String in CLIFF:
				(m.material_override as ShaderMaterial).set_shader_parameter(k, CLIFF[k])
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON      # 留在第 1 层：水里也要映出来
		else:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			m.layers = L_FAR
		m.extra_cull_margin = 16.0


func _mat(q: Array, dry_floor: bool) -> ShaderMaterial:
	var id: String = "%s/%s/%s/%s/%s/%s/%s" % [q[0], q[1], q[2], q[3], q[4], q[5], dry_floor]
	if _mats.has(id):
		return _mats[id]
	var m: ShaderMaterial
	match str(q[0]):
		"ground":                               # 凹凸照扫描原样给足：湿石板上那一粒粒的亮全靠它
			m = kit.ground(q[1], Vector3(q[2], 1.0, q[2]), q[3], 0.45, SLOPE_BUMP if q == NEAR["mud"] else 1.0)
			m.set_shader_parameter("rough_mul", 0.88)
		"uv":
			m = kit._surface(Kit.S_UV, q[1], Vector3.ONE * float(q[2]))
		"far":
			m = kit._surface(Kit.S_FAR, q[1], Vector3.ONE * float(q[2]))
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
	_blocks([["地", Vector3(0, -0.5, -6.0), Vector3(90, 1, 17)], ["台基", Vector3(0, 0.225, -3.8), Vector3(10.6, 0.45, 5.7)], ["顶", Vector3(0, 5.0, -3.8), Vector3(11.4, 2.6, 6.6)]])


## list = [叫什么, 正中, 长宽高]
func _blocks(list: Array[Array]) -> void:
	var stone: ShaderMaterial = kit.stone("lichen_rock")
	for it: Array in list:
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


## 一个包里的网格，按名字拿。没有这个包就是空的。
func _meshes(pack_name: String) -> Dictionary[String, Mesh]:
	var out: Dictionary[String, Mesh] = {}
	var pack: Node3D = _load_glb(Kit.DIR + pack_name)
	if pack != null:
		for m: MeshInstance3D in pack.find_children("*", "MeshInstance3D", true, false):
			out[str(m.name)] = m.mesh
		pack.free()
	return out


# ---------------- 草木 ----------------

func _plants() -> void:
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	if mesh.is_empty():
		return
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
		_scatter("芦苇", mesh.get("reed_%d" % (k + 1)), reed[k], _plant_mat(sh, 0.10, 0.75, 1.0), L_BACK)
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
			var beat: Vector2 = Vector2(rng.randf(), rng.randf_range(1.15, 2.4))
			var px: float = x + rng.randf_range(-0.03, 0.03)
			var land: float = 0.185 if absf(px) < 1.63 else 0.0       # 正中有台阶
			_drop(st, rng, beat, Vector3(px, EAVE, rng.randf_range(-0.62, -0.26)), land)       # 风一吹，落点前后散开
		x += 0.2375
	_hang_drips(st, AABB(Vector3(-6, -0.2, -1), Vector3(12, 4.5, 1)), LAMP_AT, 0.50)


## 一滴水，加它落地溅起的那一朵。beat = [从一轮的哪儿起, 几秒一滴]，from = 从檐口哪儿掉，land = 落到多高。
func _drop(st: SurfaceTool, rng: RandomNumberGenerator, beat: Vector2, from: Vector3, land: float) -> void:
	for flower: float in [0.0, 1.0]:
		st.set_color(Color(flower, rng.randf(), 0.0))
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_uv2(beat)
			st.set_normal(Vector3(0.0, land, from.y - land))
			st.add_vertex(Vector3(from.x, from.y if flower < 0.5 else land, from.z))


## 攒好的水珠一次挂上去。box = 它们落得到哪儿，lamp = 近处的灯，light = 水珠多亮。
func _hang_drips(st: SurfaceTool, box: AABB, lamp: Vector3, light: float) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "滴水"
	m.mesh = st.commit()
	m.custom_aabb = box
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = DRIP
	sm.set_shader_parameter("lamp", lamp)
	sm.set_shader_parameter("light", light)
	m.material_override = sm
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = L_PLANT
	add_child(m)


# ---------------- 水田 ----------------

func _water() -> void:
	_pond(WATER_Y, 2.7)


## 水面：top = 多高，from = 从哪儿起往镜头这边铺。
func _pond(top: float, from: float) -> void:
	water = kit.water(top, from, 18.0, env)
	add_child(water)
	water.mat.set_shader_parameter("gain", 0.85)
	water.mat.set_shader_parameter("ripple", 1.2)      # 水面在高档是轻轻虚着的，雨圈画强一点才留得住


func _process(dt: float) -> void:
	# 挂着的东西在风里晃。灯一晃，柱子的影子跟着在地上慢慢走
	_t += dt
	for h: Dictionary in _hung:
		var w: float = _t / float(h["slow"]) + float(h["seed"])
		var tilt: Basis = Basis.from_euler(Vector3(0.4 * float(h["big"]) * sin(w * 1.13 + 0.6), 0.5 * float(h["big"]) * sin(w * 0.31), -float(h["big"]) * (0.9 + sin(w * 1.37) + 0.45 * sin(w * 2.3 + 1.0))))
		(h["node"] as Node3D).transform = Transform3D(tilt, h["at"])
	if not lamps.is_empty() and not _hung.is_empty():
		lamps[0].position = (_hung[0]["node"] as Node3D).transform * Vector3(0.0, -CORD, 0.0)
		halo.position = lamps[0].position + HALO_BACK


# ---------------- 灯 ----------------

## 逆光。shine = 湿石头上的亮粒子多亮。
func _key_light(shine: float) -> void:
	sun = DirectionalLight3D.new()
	sun.name = "逆光"
	add_child(sun)
	sun.look_at_from_position(Vector3.ZERO, key)
	sun.light_color = Color(1, 1, 1)
	sun.light_energy = 1.7
	sun.light_specular = shine
	sun.light_volumetric_fog_energy = 1.2
	sun.light_cull_mask = 0xFFFFF & ~L_TWIG        # 细枝见 L_TWIG
	sun.shadow_enabled = true
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 1.3
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 80.0
	sun.directional_shadow_fade_start = 0.95


func _lights() -> void:
	_key_light(1.0)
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
	lamp.light_cull_mask = 0xFFFFF & ~L_TWIG
	add_child(lamp)
	lamps.append(lamp)
	casts.append(lamp)
	# 灯晕：灯照进雾里往外化开的那一大圈暖。只照雾，不照东西、不投影子；真照亮木头石头的是上面那盏
	halo = OmniLight3D.new()
	halo.name = "灯晕"
	halo.position = LAMP_AT + HALO_BACK
	halo.light_color = Color(1.0, 0.64, 0.22)
	halo.light_energy = 1.0
	halo.light_volumetric_fog_energy = 8.6
	halo.light_cull_mask = 0
	halo.omni_range = 4.6
	halo.omni_attenuation = 1.0
	halo.shadow_enabled = false
	add_child(halo)
	# 灯照亮了台面和湿路，那点暖再弹回台阶和台基的立面：正中淡淡一层，人的小腿就从里头显出来，两头照旧黑到底。只照这三件，不照人
	bounce = OmniLight3D.new()
	bounce.name = "弹光"
	bounce.position = Vector3(-0.5, 0.50, 1.1)
	bounce.light_color = Color(1.0, 0.62, 0.28)
	bounce.light_energy = 0.75
	bounce.light_specular = 0.5
	bounce.light_volumetric_fog_energy = 0.0
	bounce.light_cull_mask = L_STEP
	bounce.omni_range = 4.4
	bounce.omni_attenuation = 0.9
	bounce.shadow_enabled = false
	add_child(bounce)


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
	["rock_moss_set_02", "_rock08", Vector3(-10.7, -0.46, 3.75), Vector3(130, 0, 0), 0.5],
	["rock_moss_set_02", "_rock11", Vector3(-6.7, -0.50, 3.45), Vector3(230, 0, 0), 0.45], ["rock_moss_set_02", "_rock09", Vector3(-5.9, -0.44, 3.2), Vector3(320, 0, 0), 0.34],
	["rock_moss_set_02", "_rock07", Vector3(-2.7, -0.47, 3.5), Vector3(75, 0, 0), 0.36], 
	["rock_moss_set_02", "_rock08", Vector3(7.4, -0.44, 3.25), Vector3(260, 0, 0), 0.5],
	["rock_moss_set_02", "_rock09", Vector3(12.1, -0.45, 3.4), Vector3(40, 0, 0), 0.62],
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


func _rocks() -> Array[Array]:
	return ROCKS


func _scans() -> void:
	for q: Array in _rocks():
		var fern: bool = str(q[0]).begins_with("fern")
		var m: MeshInstance3D = kit.scan(q[0], q[1], 0.6 if not fern else 0.3)
		if m == null:
			continue
		var deg: Vector3 = q[3]
		m.transform = Transform3D((Basis(Vector3.BACK, deg_to_rad(deg.z)) * Basis(Vector3.RIGHT, deg_to_rad(deg.y)) * Basis(Vector3.UP, deg_to_rad(deg.x))).scaled(Vector3.ONE * float(q[4])), q[2])
		var at: Vector3 = q[2]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if at.z < 2.0 and not fern and not str(q[0]) in ["wooden_candlestick", "root_cluster_01"] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# 蕨比石头白，逆光一透就成一团白，压暗；石头照原来的黑
		var lift: float = (0.40 if at.z > 2.5 else 0.62) if fern else 1.0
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
	var mesh: Dictionary[String, Mesh] = _meshes("props.glb")
	if mesh.is_empty():
		var plain: Node3D = kit.lantern(Vector3.ZERO)       # 小件没到：用木框纸罩顶着，灯还是亮的
		var hook: Node3D = Node3D.new()
		hook.name = "风灯"
		plain.position = Vector3(0.0, -CORD, 0.0)
		hook.add_child(plain)
		_hang(hook, LAMP_AT + Vector3(0.0, CORD, 0.0), 1.0, 0.045, 0.0)
		return
	# 灯框是黑的，雾也不糊它：一圈黑框托着，亮的那块才是灯。灯照不到自己的框（在细枝那一层）
	var wood: StandardMaterial3D = StandardMaterial3D.new()
	wood.albedo_color = Color(0.05, 0.05, 0.05)
	wood.roughness = 0.6
	wood.disable_fog = true
	var lit: ShaderMaterial = ShaderMaterial.new()
	lit.shader = PAPER
	_hang(_group("风灯", mesh, {"lamp_frame": wood, "lamp_paper": lit}, false), LAMP_AT + Vector3(0.0, CORD, 0.0), 1.0, 0.030, 0.0)


func _group(n: String, mesh: Dictionary[String, Mesh], parts: Dictionary, shadow: bool) -> Node3D:
	var g: Node3D = Node3D.new()
	g.name = n
	for k: String in parts:
		if not mesh.has(k):
			continue
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = k
		m.mesh = mesh[k]
		if k == "lamp_frame":
			m.layers = L_TWIG
		m.material_override = parts[k]
		# 点着的那盏不投影子：不然自己的框把自己的光挡住，四周全黑
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		g.add_child(m)
	return g


func _hang(g: Node3D, at: Vector3, slow: float, big: float, seed_: float) -> void:
	g.position = at
	add_child(g)
	_hung.append({"node": g, "at": at, "slow": slow, "big": big, "seed": seed_})


## 雾哪儿厚哪儿薄。引擎是停下来当场算这张图的，要二十来毫秒，所以几间房共用一张。
static var _clump: NoiseTexture3D

static func _clumps() -> NoiseTexture3D:
	if _clump == null:
		var n: FastNoiseLite = FastNoiseLite.new()
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = 0.045
		n.fractal_octaves = 3
		_clump = NoiseTexture3D.new()
		_clump.width = 64
		_clump.height = 32
		_clump.depth = 64
		_clump.seamless = true
		_clump.noise = n
	return _clump


## 同一段写法只做一份，几间房共着用。换一间就做一份新的，显卡那头得从头再编一遍。
static var _made: Dictionary[String, Shader] = {}

func _shader(code: String) -> Shader:
	if not _made.has(code):
		var s: Shader = Shader.new()
		s.code = code
		_made[code] = s
	return _made[code]
