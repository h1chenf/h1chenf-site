extends "res://ui/pen.gd"
## 试验房的渲染开关和耗时表。每样效果能单独开关，屏幕左上角写着这一帧显卡花了几毫秒；按 9 把每样轮流关一遍，量出各自花多少。
## 档位都在运行时设，不改 project.godot；出这间房时全部还原。
##
##   0 收起、叫出这张表    5 6 上下挑一样    7 开关它    8 换档（1060 档、高档）    9 量一遍
##
## 命令行（-- 后面）：--film-off=雾,反射,颗粒 进门就关掉这几样；--film-on=火光带出本色 进门就开；--film-tier=1 用高档；--film-fine=1 不放大了画；--film-aa=3 换一种抗锯齿（照 AA 的顺序数）。

const FILM: Shader = preload("res://rooms/film/shade/film.gdshader")
const Rain: GDScript = preload("res://rooms/film/rain.gd")
## 一样效果：[名字, 写给人看的话]。顺序就是量帧时一样一样往上加的顺序。
const PARTS: Array[Array] = [
	["灯影", "油灯投的影子"],
	["逆光影", "逆光投的影子"],
	["雾", "体积雾：灯和逆光照得进去的雾"],
	["反射", "湿地反光：屏幕反射，湿路映得出台基和灯"],
	["倒影", "水田倒影：把场景反着再画一遍"],
	["暗缝", "缝里和接地处压暗"],
	["光晕", "火苗和火星周围的光晕"],
	["景深", "远处虚掉"],
	["雨", "雨丝和水点"],
	["胶片", "反差的弯、颗粒、暗角"],
	["抗锯齿", "边缘抹平"],
]
## 只管样子、不单独算耗时的几样：[名字, 写给人看的话, 默认开不开]。都还没给飞宇看过，哪样留哪样不留等他定。
const STYLE: Array[Array] = [
	["火光带出本色", "火照到的地方露出石头木头自己的颜色（关着就只是暖灰）", false],
	["颗粒", "胶片颗粒，和过场动画是一档", true],
	["暗角", "四角压暗", true],
	["反差", "反差的弯：暗的更沉，亮的更亮", true],
]
const POST: Dictionary[String, float] = {"grain": 0.015, "vignette": 0.32, "curve": 0.35}      ## 后三样开着时的数
const AA: PackedStringArray = ["关", "FXAA", "SMAA", "MSAA 2 倍", "MSAA 4 倍", "TAA"]
## 两档。1060 档是照 GTX 1060 6 GB、1080p、60 帧定的。
## lamp_fog：油灯照亮雾的劲头乘几。雾的格子越细，灯跟前那一圈算出来越亮，高档要压下来，两档的灯晕才一样大。
## pixels：三维画面放大到几百万个像素再缩回窗口，细枝、瓦垄、雨丝的边才干净（3.7 = 2560×1440）；最多放大一倍半，窗口本来就大的不放大。0 = 不放大。
const TIERS: Array[Dictionary] = [
	{"name": "1060 档", "fog_size": 64, "fog_depth": 64, "ssr_half": true, "ssr_steps": 32, "atlas": 2048, "soft": RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		"sun_atlas": 2048, "sun_splits": DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, "sun_far": 46.0, "mirror": [0.5, 0, 4.0],
		"dof": RenderingServer.DOF_BLUR_QUALITY_LOW, "aa": 2, "aniso": Viewport.ANISOTROPY_8X, "rain": 3600, "ssao": RenderingServer.ENV_SSAO_QUALITY_LOW, "lamp_fog": 1.0, "pixels": 0.0,
		"off": ["景深", "反射"]},          # 低质量的景深隔点取样，远处一根细雨丝会断成一串珠子，关了更清楚；屏幕反射是这一档里最贵的一样
	{"name": "高档", "fog_size": 128, "fog_depth": 128, "ssr_half": false, "ssr_steps": 64, "atlas": 4096, "soft": RenderingServer.SHADOW_QUALITY_SOFT_HIGH,
		"sun_atlas": 4096, "sun_splits": DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS, "sun_far": 80.0, "mirror": [1.0, 1024, 1.0],
		"dof": RenderingServer.DOF_BLUR_QUALITY_MEDIUM, "aa": 2, "aniso": Viewport.ANISOTROPY_16X, "rain": 3600, "ssao": RenderingServer.ENV_SSAO_QUALITY_HIGH, "lamp_fog": 0.45, "pixels": 3.7,
		"off": []},
]
## 一秒最多画几张：跟游戏的格数一样。人、鹤、镜头一格才动一回，多画的那几张只有雨和水汽在变，看不出更顺；
## 显卡白白多跑一倍，笔记本几分钟就烫得处理器自己降速，那才是真的卡（12-30 在飞宇电脑上限 120 时量到的）。要改只能改成六十的整倍数，不然一格画一张、一格画两张，看着抖。
const MOST: int = 60
const KEEP: float = 0.97             ## 雾每一帧留几成上一帧的，剩下的现算。引擎原来是 0.9：它每一帧换个地方取雾，墙脚那种一两米厚的薄雾就一秒明暗十来下，0.97 小到看不出
const SAY: float = 10.0              ## 进门头几秒在左下角写一行有哪几个键，写完就收，画面上不留字
const WARM: int = 40                 ## 换了开关以后头几帧不算
const TAKE: int = 120                ## 每样量几帧
const SOFT: PackedStringArray = ["rendering/lights_and_shadows/positional_shadow/soft_shadow_filter_quality", "rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality"]        ## 灯的影子、逆光的影子边上糊几档，工程设置里叫什么
const SAID: String = "rendering/anti_aliasing/quality/msaa_3d"          ## 引擎照工程里写的这个倍数提前编着色器。跟这儿真用的对不上，编好的全白编，头一回走进一间要当场再编一批，所以照实告诉它

var main: Node3D
var stage: Node3D                    ## 布景（set.gd）
var forward: bool = false            ## 是不是用 Forward+ 开的；不是的话雾、反射、景深都没有
var on: Dictionary[String, bool] = {}
var tier: int = 0
var aa: int = 1
var fine: float = 1.0                ## 这会儿三维画面放大几倍画
var style: Dictionary[String, bool] = {}         ## STYLE 里那几样这会儿开没开
var rain: Rain
var cost: Dictionary[String, float] = {}         ## 上回量出来的：每样花几毫秒
var total: Vector2 = Vector2.ZERO                ## 上回量的：全关、全开各几毫秒
var _tick: int = 0                               # 上一帧几时画完的（微秒）
var _pace: Array = []                            # 量帧以前的 [等不等屏幕, 限几帧]
var measuring: String = ""
var table: bool = false              ## 开关表开着没有
var report: PackedStringArray = []
var _post: ColorRect
var _layer: CanvasLayer
var _attr: CameraAttributesPractical
var _pick: int = 0
var _gpu: Array[float] = []
var _was: Dictionary = {}
static var _owed: Dictionary = {}                # 上一间退了场、还没还回去的那一份，见 restore()
static var _worn: Dictionary[String, Array] = {} # 每间房的普通料子，攥着不放：一份都不剩，引擎就把配给它们的着色器也扔了，下回进来又得现编
static var _soft: Vector2i = Vector2i(ProjectSettings.get_setting(SOFT[0]), ProjectSettings.get_setting(SOFT[1]))          # 影子边上现在糊几档，见 _soften()
var _lamp_energy: Array[float] = []
var _lamp_fog: Array[float] = []
var _fog_new: bool = false                       # 雾的格子刚重开，下一帧要补，见 _fog()
var _fog_n: int = -1                             # 重开以后攒了几帧，-1 = 攒够了
var _noise: FastNoiseLite = FastNoiseLite.new()
var _t: float = 0.0


## said = 连着走换过来的，左下角那行字头一间写过了，不再写。
func start(m: Node3D, set_: Node3D, said: bool = false) -> void:
	_t = SAY if said else 0.0
	main = m
	stage = set_
	forward = RenderingServer.get_current_rendering_method() == "forward_plus"
	tier = clampi(int(main.args.get("film-tier", "0")), 0, TIERS.size() - 1)
	for p: Array in PARTS:
		on[p[0]] = usual(p[0])
	for p: Array in STYLE:
		style[p[0]] = p[2]
	for off: String in main.args.get("film-off", "").split(",", false):
		if on.has(off):
			on[off] = false
		elif style.has(off):
			style[off] = false
	for yes: String in main.args.get("film-on", "").split(",", false):
		if on.has(yes):
			on[yes] = true
		elif style.has(yes):
			style[yes] = true
	var vp: Viewport = main.get_viewport()
	var top: Window = main.get_tree().root
	if not top.tree_exiting.is_connected(_settle_up):
		top.tree_exiting.connect(_settle_up)
	vp.size_changed.connect(_size)
	_was = _owed if not _owed.is_empty() else {"scale": vp.scaling_3d_scale, "msaa": vp.msaa_3d, "ssaa": vp.screen_space_aa, "taa": vp.use_taa, "deband": vp.use_debanding, "aniso": vp.anisotropic_filtering_level,
		"atlas": vp.positional_shadow_atlas_size, "attr": main.cam.attributes, "fps": Engine.max_fps, "said": ProjectSettings.get_setting(SAID)}
	_owed = {}
	Engine.max_fps = MOST
	_attr = CameraAttributesPractical.new()
	main.cam.attributes = _attr
	for l: OmniLight3D in stage.lamps:
		_lamp_energy.append(l.light_energy)
		_lamp_fog.append(l.light_volumetric_fog_energy)
	_noise.frequency = 1.0
	# 后期铺在三维画面上面、界面底下
	_layer = CanvasLayer.new()
	_layer.layer = -1
	add_child(_layer)
	_post = ColorRect.new()
	_post.set_anchors_preset(Control.PRESET_FULL_RECT)
	_post.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pm: ShaderMaterial = ShaderMaterial.new()
	pm.shader = FILM
	_post.material = pm
	_layer.add_child(_post)
	aa = clampi(int(main.args.get("film-aa", str(TIERS[tier]["aa"]))), 0, AA.size() - 1)
	_new_rain()
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	apply()
	if not _worn.has(main.room_id):
		_worn[main.room_id] = _plain()


## 这一档平时开不开这一样。
func usual(part: String) -> bool:
	return not part in TIERS[tier]["off"]


## 换一档。这一档平时不开的关掉，上一档平时不开的开回来，别的照人自己拨的。
func to_tier(i: int) -> void:
	var had: Array = TIERS[tier]["off"]
	tier = i
	for p: Array in PARTS:
		if (p[0] in had) != (p[0] in TIERS[tier]["off"]):
			on[p[0]] = usual(p[0])
	aa = TIERS[tier]["aa"]
	_new_rain()
	apply()


func _new_rain() -> void:
	if rain != null:
		rain.queue_free()
	rain = Rain.new(TIERS[tier]["rain"])
	rain.cover(main.room.left, main.room.right)
	stage.add_child(rain)


## 照 on 和档位，把每样设一遍。
func apply() -> void:
	var t: Dictionary = TIERS[tier]
	var vp: Viewport = main.get_viewport()
	var env: Environment = stage.env
	for i: int in stage.lamps.size():
		stage.lamps[i].light_volumetric_fog_energy = _lamp_fog[i] * t["lamp_fog"]
	for l: Light3D in stage.casts:
		l.shadow_enabled = on["灯影"]
	stage.sun.shadow_enabled = on["逆光影"]
	stage.sun.directional_shadow_mode = t["sun_splits"]
	stage.sun.directional_shadow_max_distance = t["sun_far"]
	env.volumetric_fog_enabled = on["雾"] and forward
	env.ssr_enabled = on["反射"] and forward
	env.ssr_max_steps = t["ssr_steps"]
	# 引擎默认贴着脚的倒影只有四成半，离得远的倒影又淡得快；这间要的是一面镜子：脚下就是实的，远处的亮雾也映得到
	env.ssr_fade_in = 0.02
	env.ssr_fade_out = 0.3
	env.ssr_depth_tolerance = 0.5
	if stage.get("water") != null:
		stage.water.set_planar(on["倒影"])
		stage.water.set_cost(t["mirror"][0], t["mirror"][1], t["mirror"][2])
	env.ssao_enabled = on["暗缝"] and forward
	env.glow_enabled = on["光晕"]
	_attr.dof_blur_far_enabled = on["景深"] and forward
	_attr.dof_blur_near_enabled = on["景深"] and forward
	rain.set_on(on["雨"])
	stage.kit.falling = on["雨"]
	stage.kit.weather(stage.kit.wind, stage.kit.rain)
	_post.visible = on["胶片"]
	var mode: int = aa if on["抗锯齿"] else 0
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_DISABLED][mode]
	ProjectSettings.set_setting(SAID, vp.msaa_3d)            # 只改内存里的，不写进工程文件
	if forward:
		vp.screen_space_aa = [Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_FXAA, Viewport.SCREEN_SPACE_AA_SMAA, Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_DISABLED, Viewport.SCREEN_SPACE_AA_DISABLED][mode]
		vp.use_taa = mode == 5
	vp.use_debanding = true
	_size()
	vp.anisotropic_filtering_level = t["aniso"]
	vp.positional_shadow_atlas_size = t["atlas"]
	_soften(Vector2i(t["soft"], t["soft"]))
	RenderingServer.directional_shadow_atlas_set_size(t["sun_atlas"], true)
	RenderingServer.environment_set_volumetric_fog_volume_size(t["fog_size"], t["fog_depth"])
	RenderingServer.environment_set_volumetric_fog_filter_active(true)
	RenderingServer.environment_set_ssr_half_size(t["ssr_half"])
	RenderingServer.environment_set_ssao_quality(t["ssao"], true, 0.5, 2, 50.0, 300.0)
	RenderingServer.camera_attributes_set_dof_blur_quality(t["dof"], false)
	RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_BOX)      # 虚得很轻，方的和六角的看不出差别，方的便宜得多
	for sm: ShaderMaterial in stage.kit.surfaces:
		sm.set_shader_parameter("fire_color", 1.0 if style["火光带出本色"] else 0.0)
	var pm: ShaderMaterial = _post.material
	pm.set_shader_parameter("grain", POST["grain"] if style["颗粒"] else 0.0)
	pm.set_shader_parameter("vignette", POST["vignette"] if style["暗角"] else 0.0)
	pm.set_shader_parameter("curve", POST["curve"] if style["反差"] else 0.0)
	queue_redraw()


## 窗口拖大拖小、按 F11，都重算一次放大几倍。
func _size() -> void:
	var vp: Viewport = main.get_viewport()
	var n: Vector2 = Vector2(vp.get("size"))
	fine = clampf(sqrt(TIERS[tier]["pixels"] * 1000000.0 / maxf(n.x * n.y, 1.0)), 1.0, float(main.args.get("film-fine", "1.5"))) if on["抗锯齿"] else 1.0
	vp.scaling_3d_scale = fine
	rain.set_fine(fine)
	_fog_new = true


## 雾是一帧一帧攒匀的。窗口的长宽比一变、换一档，引擎就把攒着的全扔了从零开始：三十来帧里雾是薄的，藏在后头的东西全露出来；
## 天还要更晚一帧，头一帧一点雾都没有。所以重开的那一帧先画一遍不给看，算几成就是几成，后头几帧再一点点平均进去。
func _fog() -> void:
	if _fog_new:
		_fog_new = false
		if not (forward and on["雾"]):
			return
		_fog_n = 0
		stage.env.volumetric_fog_temporal_reprojection_amount = 0.0
		RenderingServer.force_draw(false)
	if _fog_n < 0:
		return
	_fog_n += 1
	var old: float = _fog_n / (_fog_n + 1.0)                 # 攒了几帧就按几帧平均：头一回对半，再往后三分之二、四分之三……
	stage.env.volumetric_fog_temporal_reprojection_amount = minf(old, KEEP)
	if old >= KEEP:
		_fog_n = -1


## 出这间，镜头、窗口、引擎画质都还回去。等这一格的事做完再还：下一间要是也归这个文件管（连着走），它一进来就接过去，不还了。
## 一还一设，引擎当是画质变了，编好的着色器全扔掉重编，换房间那一下就白白多愣一截。
func restore() -> void:
	var vp: Viewport = main.get_viewport()
	vp.size_changed.disconnect(_size)
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), false)
	_owed = _was
	_give_back.bind(weakref(main)).call_deferred()


static func _give_back(of: WeakRef) -> void:
	var m: Node3D = of.get_ref()
	if m == null or _owed.is_empty():
		return
	var vp: Viewport = m.get_viewport()
	vp.scaling_3d_scale = _owed["scale"]
	vp.msaa_3d = _owed["msaa"]
	vp.screen_space_aa = _owed["ssaa"]
	vp.use_taa = _owed["taa"]
	vp.use_debanding = _owed["deband"]
	vp.anisotropic_filtering_level = _owed["aniso"]
	vp.positional_shadow_atlas_size = _owed["atlas"]
	m.cam.attributes = _owed["attr"]
	Engine.max_fps = _owed["fps"]
	ProjectSettings.set_setting(SAID, _owed["said"])
	_owed = {}
	var ps: Callable = func(k: String) -> Variant: return ProjectSettings.get_setting(k)
	_soften(Vector2i(ps.call(SOFT[0]), ps.call(SOFT[1])))
	RenderingServer.directional_shadow_atlas_set_size(ps.call("rendering/lights_and_shadows/directional_shadow/size"), true)
	RenderingServer.environment_set_volumetric_fog_volume_size(ps.call("rendering/environment/volumetric_fog/volume_size"), ps.call("rendering/environment/volumetric_fog/volume_depth"))
	RenderingServer.environment_set_ssr_half_size(ps.call("rendering/environment/screen_space_reflection/half_size"))


## 关游戏的那一刻叫一次。引擎有个毛病：后台还排着没编完的着色器就关，它会一直等下去，窗口没了、人还在内存里（4.7.2 量过，刚换完房间就关，十回卡八九回）。
## 所以先往那条队的最后头塞一件空活，等它轮到，前头的就都做完了。
static func _settle_up() -> void:
	WorkerThreadPool.wait_for_task_completion(WorkerThreadPool.add_task(func() -> void: pass, false))


## 影子边上糊几档，x 灯、y 逆光。引擎这两个开关一拨，哪怕拨的还是原来那个数，编好的着色器也全扔掉重编，所以记着现在是几，一样就不碰。
static func _soften(to: Vector2i) -> void:
	if to.x != _soft.x:
		RenderingServer.positional_soft_shadow_filter_set_quality(to.x)
	if to.y != _soft.y:
		RenderingServer.directional_soft_shadow_filter_set_quality(to.y)
	_soft = to


## 这间布景里的普通料子（StandardMaterial3D）。
func _plain() -> Array:
	var out: Array = []
	for x: MeshInstance3D in stage.find_children("*", "MeshInstance3D", true, false):
		var one: Material = x.get_active_material(0) if x.mesh != null and x.mesh.get_surface_count() > 0 else null
		if one is StandardMaterial3D and not one in out:
			out.append(one)
	return out


## 每一帧：景深跟着镜头的远近走，灯芯轻轻晃，雨跟着镜头。
func _process(delta: float) -> void:
	_t += delta
	var cam: Camera3D = main.cam
	var far_: float = cam.position.z            # 镜头离打斗的面多远
	_attr.dof_blur_near_distance = far_ - 4.0       # 水田从岸边往镜头这头慢慢虚掉：泥坡上的亮粒子化得开，中间的雨圈还看得见
	_attr.dof_blur_near_transition = 14.0
	_attr.dof_blur_far_distance = far_ + 5.5
	_attr.dof_blur_far_transition = 26.0
	_attr.dof_blur_amount = 0.075
	for i: int in stage.lamps.size():
		var k: float = 1.0 + 0.10 * _noise.get_noise_1d(_t * 5.3 + i * 40.0) + 0.05 * _noise.get_noise_1d(_t * 17.0 + i * 9.0)
		stage.lamps[i].light_energy = _lamp_energy[i] * k
	rain.follow(cam.position.x)
	stage.seen_from(cam.global_position, TIERS[tier]["fog_depth"])
	_fog()
	_gpu.append(gpu_frame())
	if _gpu.size() > 120:
		_gpu.pop_front()
	if visible and Engine.get_process_frames() % 6 == 0:
		queue_redraw()


func _unhandled_input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	if k == null or not k.pressed or k.echo or measuring != "":
		return
	match k.physical_keycode:
		KEY_0:
			table = not table
		KEY_5:
			_pick = posmod(_pick - 1, PARTS.size() + STYLE.size())
		KEY_6:
			_pick = posmod(_pick + 1, PARTS.size() + STYLE.size())
		KEY_7:
			if _pick >= PARTS.size():
				var id: String = STYLE[_pick - PARTS.size()][0]
				style[id] = not style[id]
			elif PARTS[_pick][0] == "抗锯齿" and on["抗锯齿"] and aa < AA.size() - 1:
				aa += 1                     # 抗锯齿先一种一种换，换到头再关
			else:
				on[PARTS[_pick][0]] = not on[PARTS[_pick][0]]
				if PARTS[_pick][0] == "抗锯齿" and on["抗锯齿"]:
					aa = 1
			apply()
		KEY_8:
			to_tier((tier + 1) % TIERS.size())
		KEY_9:
			measure()
		_:
			return
	queue_redraw()
	get_viewport().set_input_as_handled()


# ---------------- 量 ----------------

## 这会儿显卡画一帧几毫秒：最近一百来帧里居中的那个。
func gpu_now() -> float:
	return mid(_gpu)


## 上一帧显卡花了几毫秒：主画面，加上水田倒影单独画的那一遍。
func gpu_frame() -> float:
	var ms: float = RenderingServer.viewport_get_measured_render_time_gpu(main.get_viewport().get_viewport_rid())
	if stage.get("water") != null:
		ms += stage.water.gpu()
	return ms


## 上一帧处理器花的：[排画面, 逻辑和物理]，毫秒。后一个引擎一秒才换一回，报的是那一秒里最慢的一格，不是这一格的。
func cpu_frame() -> Vector2:
	var ms: float = RenderingServer.viewport_get_measured_render_time_cpu(main.get_viewport().get_viewport_rid()) + RenderingServer.get_frame_setup_time_cpu()
	return Vector2(ms, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)


func mid(list: Array[float], at: float = 0.5) -> float:
	if list.is_empty():
		return 0.0
	var s: Array[float] = list.duplicate()
	s.sort()
	return s[mini(int(s.size() * at), s.size() - 1)]


## 这会儿的开关下量一回：先空几帧，再记 TAKE 帧。返回 [显卡居中的一帧, 一百帧里最慢的, 从头到尾一整帧居中的]，毫秒。
## 显卡那两个数不含雨点自己的计算（那一步在画面开画之前）；一整帧的什么都含，但显卡很快时它量到的是处理器。
func sample() -> Vector3:
	var quick: bool = main.args.has("quick")         # --quick：云端只试跑一遍，不求数准
	for i: int in 3 if quick else WARM:
		await get_tree().process_frame
	var got: Array[float] = []
	var whole: Array[float] = []
	_tick = Time.get_ticks_usec()
	for i: int in 3 if quick else TAKE:
		await get_tree().process_frame
		got.append(gpu_frame())
		whole.append((Time.get_ticks_usec() - _tick) / 1000.0)
		_tick = Time.get_ticks_usec()
	return Vector3(mid(got), mid(got, 0.99), mid(whole))


## 量的时候不等屏幕、不限帧：显卡闲着会降频，画得慢，量出来的数会偏大。量完要放回去。
func rush(yes: bool) -> void:
	if yes:
		_pace = [DisplayServer.window_get_vsync_mode(), Engine.max_fps]
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	elif not _pace.is_empty():
		DisplayServer.window_set_vsync_mode(_pace[0])
		Engine.max_fps = _pace[1]
		_pace = []


## 报告头两行：什么显卡、哪一档、多大的画面。
func heading() -> PackedStringArray:
	return ["%s，%s，%s" % [RenderingServer.get_video_adapter_name(), "Forward+" if forward else "不是 Forward+，雾、反射、景深都没开", TIERS[tier]["name"]],
		"画面 %d×%d，三维放大 %.2f 倍画，抗锯齿用 %s，%s" % [main.get_viewport().size.x, main.get_viewport().size.y, fine, AA[aa], RenderingServer.get_current_rendering_driver_name()], ""]


## 量一遍：全关起，一样一样往上加，记每加一样多花多少；再从全开一样一样单独关，记省下多少。
func measure() -> void:
	if measuring != "":
		return
	var keep: Dictionary[String, bool] = on.duplicate()
	rush(true)
	report = heading()
	for p: Array in PARTS:
		on[p[0]] = false
	apply()
	measuring = "全关"
	var base: Vector3 = await sample()
	var last: float = base.x
	report.append("全关：%.2f 毫秒，最慢 %.2f，整帧 %.2f" % [base.x, base.y, base.z])
	for p: Array in PARTS:
		if not usual(p[0]):
			continue
		on[p[0]] = true
		apply()
		measuring = p[0]
		queue_redraw()
		var v: Vector3 = await sample()
		report.append("加上%s：%.2f 毫秒（多 %.2f），最慢 %.2f，整帧 %.2f" % [p[0], v.x, v.x - last, v.y, v.z])
		last = v.x
	total = Vector2(base.x, last)
	report.append_array(["", "平时这样开着：%.2f 毫秒" % last])
	for p: Array in PARTS:
		var extra: bool = not usual(p[0])            # 平时关着的，量的是开了要多花多少
		on[p[0]] = extra
		apply()
		measuring = p[0]
		queue_redraw()
		var v: Vector3 = await sample()
		cost[p[0]] = absf(last - v.x)
		report.append("%s%s：%.2f 毫秒（%s %.2f），整帧 %.2f" % ["另开" if extra else "单关", p[0], v.x, "多" if extra else "省", absf(last - v.x), v.z])
		on[p[0]] = not extra
	on = keep
	apply()
	rush(false)
	measuring = ""
	queue_redraw()


# ---------------- 写在屏幕上 ----------------

func _draw() -> void:
	var s: float = size.y / 1080.0
	var px: int = int(clampf(21.0 * s, 15.0, 40.0))
	if not table and measuring == "" and forward:
		if _t < SAY:
			write(Vector2(26.0 * s, size.y - px * 2.0), "F2 按键说明　0 渲染开关和耗时　8 换档，现在是%s　F11 全屏" % TIERS[tier]["name"], px, Color(PAPER, clampf((SAY - _t) * 0.5, 0.0, 1.0)))
		return
	var x: float = 26.0 * s
	var y: float = 150.0 * s
	var lines: Array[Array] = []         # [字, 颜色]
	var ms: float = gpu_now()
	lines.append(["显卡画一帧 %.2f 毫秒，这会儿每秒 %d 帧　%s　%s" % [ms, Engine.get_frames_per_second(), TIERS[tier]["name"], RenderingServer.get_video_adapter_name()], PAPER])
	if not forward:
		lines.append(["这间要从它自己的“……试验房.bat”开才有雾、反射和景深，现在不是", Color(1.0, 0.86, 0.44)])
	if measuring != "":
		lines.append(["正在量：%s……" % measuring, Color(1.0, 0.86, 0.44)])
	for i: int in PARTS.size() + STYLE.size():
		var row: Array = PARTS[i] if i < PARTS.size() else STYLE[i - PARTS.size()]
		var name_: String = row[0]
		var yes: bool = on[name_] if i < PARTS.size() else style[name_]
		var say: String = "%s %s　%s" % ["▶" if i == _pick else "　", "开" if yes else "关", row[1]]
		if name_ == "抗锯齿" and yes:
			say += "：" + AA[aa] + ("，放大 %.2f 倍画" % fine if fine > 1.0 else "")
		if cost.has(name_):
			say += "　%.2f 毫秒" % cost[name_]
		lines.append([say, PAPER if yes else DIM])
	if total != Vector2.ZERO:
		lines.append(["上回量的：全关 %.2f，全开 %.2f 毫秒。60 帧要每帧不超过 16.7 毫秒" % [total.x, total.y], DIM])
	lines.append(["0 收起这张表　5 6 上下挑　7 开关　8 换档　9 量一遍", DIM])
	for l: Array in lines:
		write(Vector2(x, y), l[0], px, l[1])
		y += px * 1.42
