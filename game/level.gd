extends Node2D
## 开场可玩段的画面拼装 + 碰撞。原分层资产 + 独立的山谷、湿石和生活细节：
##   寄居巷 / 出村崖边路  = blender/diaojiao/strips.py 渲染的 3D 转像素分层长图（art/alley_*、art/road_*）
##   坡地村落            = 3D 村落场景（blender/diaojiao/village.py → strips.py village → art/village_*）
## 世界坐标（像素，34px ≈ 1 米）：寄居巷地面 y=300；村子低街 300、中街 254、上街 220；崖边路 220。
## 层的顺序和视差系数见 LAYERS；碰撞只有一条地面折线 + 两头的挡墙。
## 12-16：崖边路在塌方前整条路面一级级下到崖脚（崖脚地面 y=330），接一段空寨坡入口和落壁影那面残墙。
##   这一段和崖边路是同一张 3D 转像素长图（blender/diaojiao/descent.py → art/road_front，2486×490），
##   后排的空寨坡台地和空吊脚楼是 art/hill_back（透视渲染）。塌方往后挪到石阶后面那道旧路台子上：
##   塔前地图 v2 里它是山影小路从背面推倒的捷径。

const G: float = 300.0                      # 寄居巷地面（主角脚底）
const VIL_X: float = 1112.0                 # 村落长图左边（village.py 的 x=0 在世界 x=1180，图从 x=-2 米开始）
const ROAD_X: float = 2366.0                # 崖边路长图左边
const ROAD_G: float = 220.0                 # 崖边路地面 = 村子上街
const HILL_X: float = 3660.0                # 空寨坡后排长图左边（descent.py 的 x=37 米）
const START: Vector2 = Vector2(158, G)      # 翻窗后的落脚点
const WINDOW: Vector2 = Vector2(125, 238)   # 灯芯家亮着的那扇格窗（窗台）
const DEMO_END_X: float = 3300.0            # 自动走一遍到台阶口为止（不进战斗）
const STAIR_TOP: Vector2 = Vector2(3330, 220)   # 下崖台阶：塌方前往下拐
const STAIR_BOT: Vector2 = Vector2(3480, 330)
const STAIR_STEPS: int = 22                 # 一级 5px 高，碰撞斜面和台阶最多差 2.5px
const LOW_G: float = 330.0                  # 崖脚 / 空寨坡入口的地面
const WALL_X: float = 4050.0                # 落壁影那面残墙的中线
const RESPAWN: Vector2 = Vector2(3290, 220) # 灰盒里死了从台阶口重来
const END_X: float = 4700.0                 # 这一段的尽头（再往前是空寨坡里面，待做）
const CAM_MIN: float = 37.0                 # 镜头最左：正好是开局雨巷那一屏的构图
const CAM_MAX: float = 4070.0

## 地面折线 (x, y)。石阶在画里是一级一级的，碰撞用斜面（误差 3px 以内）。
const GROUND: Array[Vector2] = [
	Vector2(-40, 300), Vector2(1236, 300), Vector2(1316, 254), Vector2(2138, 254), Vector2(2188, 220),
	STAIR_TOP, STAIR_BOT, Vector2(4800, LOW_G), Vector2(5400, LOW_G), Vector2(6300, LOW_G),     # 12-17 往右接残亭（油画房间）的地面
]

## [文件, 世界 x, 世界 y, 视差系数, 对齐点 x（镜头中心在这里时和活动层对齐）, 在主角前面?]
const LAYERS: Array[Array] = [
	["alley_back", 0.0, G - 363.0, 0.86, 621.0, false],
	["road_back", ROAD_X, ROAD_G - 256.0, 0.80, ROAD_X + 664.0, false],
	["village_back", VIL_X, G - 403.0, 0.90, VIL_X + 691.0, false],
	["hill_back", HILL_X, ROAD_G - 363.0, 0.85, HILL_X + 596.0, false],   # 空寨坡后排（图心 x=54.5 米）
	["alley_front", 0.0, G - 363.0, 1.0, 0.0, false],
	["village_front", VIL_X, G - 403.0, 1.0, 0.0, false],
	["road_front", ROAD_X, ROAD_G - 303.0, 1.0, 0.0, false],
	["village_over", VIL_X, G - 403.0, 1.0, 0.0, false],
	["village_fg", VIL_X, G - 403.0, 1.10, VIL_X + 700.0, true],
]

const Palette: GDScript = preload("res://palette.gd")
const Facade: Shader = preload("res://shaders/architecture.gdshader")
const Paving: Shader = preload("res://shaders/paving.gdshader")
const ArtCache: GDScript = preload("res://art_cache.gd")

static func floor_at(x: float) -> float:
	for i: int in range(1, GROUND.size()):
		if x <= GROUND[i].x:
			var a: Vector2 = GROUND[i-1]
			var b: Vector2 = GROUND[i]
			return roundf(lerpf(a.y, b.y, inverse_lerp(a.x, b.x, x)))
	return GROUND[GROUND.size() - 1].y

func _grade(s: Sprite2D, spec: Array) -> void:
	var id: String = spec[0]
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = Facade
	m.set_shader_parameter("layer_kind", 0 if id.ends_with("_back") else (2 if id.ends_with("_fg") else 1))
	m.set_shader_parameter("origin",Vector2(spec[1],spec[2]))
	m.set_shader_parameter("open_slope",id=="road_back")
	m.set_shader_parameter("low_street",id=="alley_back")
	m.set_shader_parameter("cliff_foot",id=="hill_back")
	m.set_shader_parameter("gate",id=="village_over")
	m.set_shader_parameter("wood",Palette.c("shop_wood"))
	m.set_shader_parameter("mist",Palette.c("rain_mist_bg"))
	m.set_shader_parameter("slate",Palette.c("alley_mid_wall"))
	m.set_shader_parameter("amber",Palette.c("shop_lamp_glow"))
	s.material = m

func _new_layer(id: String, at: Vector2, parent: Node2D) -> Sprite2D:
	var s: Sprite2D = Sprite2D.new()
	s.texture = load_tex(id)
	s.position = at
	s.centered = false
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	parent.add_child(s)
	return s

const LAMPS: Array[Array] = [
	[131,216,117,101,.35],[131,216,52,46,.26],[1011,137,139,115,.24],
	[1337,208,52,61,.21],[1356,195,75,77,.24],[1444,194,64,64,.23],
	[1662,217,61,60,.17],[1702,185,71,80,.29],[1825,117,108,72,.23],
	[1952,185,68,83,.28],[2072,122,133,122,.25],[1989,217,65,50,.20],
	[2200,160,95,93,.22],[2264,96,157,124,.19],[2264,154,181,128,.21],
	[2425,141,105,97,.23],
]

func _light_pools() -> void:
	for spec: Array in LAMPS:
		if not room.is_empty() and (float(spec[0]) < float(room["x0"]) - 320.0 or float(spec[0]) > float(room["x1"]) + 320.0):
			continue        # 别的房间的灯
		var bulb: ColorRect = ColorRect.new()
		bulb.size = Vector2(spec[2],spec[3])
		bulb.position = (Vector2(spec[0],spec[1]) - bulb.size * 0.5).round()
		var light: ShaderMaterial = ShaderMaterial.new()
		light.shader = preload("res://shaders/lamplight.gdshader")
		light.set_shader_parameter("source", Palette.c("shop_lamp_glow"))
		light.set_shader_parameter("energy", float(spec[4]) * (0.58 if spec[0] > 1950 else 1.0))
		light.set_shader_parameter("phase", float(spec[0]))
		light.set_shader_parameter("flicker", 0.038)
		bulb.material = light
		bulb.mouse_filter = Control.MOUSE_FILTER_IGNORE
		back.add_child(bulb)

func _street() -> void:
	var s: Sprite2D = _new_layer("paving",Vector2(0,200),back)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = Paving
	m.set_shader_parameter("stone",Palette.c("ground_stone"))
	m.set_shader_parameter("wet",Palette.c("ground_wet_edge"))
	m.set_shader_parameter("wood",Palette.c("shop_wood"))
	m.set_shader_parameter("reflection_strength", 0.72)
	s.material = m

var canopy: Sprite2D
var back: Node2D        # 主角身后的层
var front: Node2D       # 主角身前的层（前景压边）
var _sprites: Array[Sprite2D] = []
var _meta: Array[Array] = []
## 12-16 分段：这一份只搭哪个房间（rooms.gd 里的一项）：只搭这个房间用到的层、灯和地面。空 = 整张图都搭（老用法）。
var room: Dictionary = {}


static func load_tex(name: String) -> Texture2D:
	# 运行时直接读 PNG：art/ 下有 .gdignore，不走编辑器导入，命令行和编辑器里都能跑。
	# 12-16 分段：经过 art_cache.gd——房间之间共用同一张图，换房间前在后台先解好
	return ArtCache.tex(name)


func _ready() -> void:
	back = Node2D.new()
	add_child(back)
	front = Node2D.new()
	front.z_index = 10
	add_child(front)
	# 所有活动层下面垫一块暗石色，镜头上下挪动时底边不露天
	var fill: ColorRect = ColorRect.new()
	fill.color = Palette.c("ground_stone")
	fill.position = Vector2(-400, G + 30)
	fill.size = Vector2(5400, 400)
	for L: Array in LAYERS:
		if not room.is_empty() and not (room["layers"] as Array).has(L[0]):
			continue        # 不是这个房间的层
		var s: Sprite2D = Sprite2D.new()
		s.texture = load_tex(str(L[0]))
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if fill.get_parent() == null and not str(L[0]).ends_with("_back"):   # 垫在第一张活动层（原来是 alley_front）下面
			back.add_child(fill)
		(front if bool(L[5]) else back).add_child(s)
		_grade(s, L)
		if str(L[0]) == "hill_back":
			# 台地石坎与垂藤跟随后排楼一起移动，避免镜头滑动时错位。
			_new_layer("terrace", Vector2.ZERO, s)
		_sprites.append(s)
		_meta.append(L)
	if fill.get_parent() == null:
		fill.free()          # 没有像素图层的房间（残亭是油画画面）用不着垫底，放掉免得退出时报泄漏
	var strips: bool = room.is_empty() or bool(room.get("strips", false))   # 三张通长图：苔草檐灯 / 路面倒影 / 前景松枝
	if strips:
		var dressing: Sprite2D = _new_layer("trim",Vector2.ZERO,back)
		var trim: ShaderMaterial = ShaderMaterial.new()
		trim.shader = preload("res://shaders/trim.gdshader")
		dressing.material = trim
	_light_pools()
	if strips:
		_street()
		canopy = _new_layer("canopy",Vector2(-102,-81),front)
	_build_collision()
	scroll(CAM_MIN + 320.0)


## 按镜头中心 x 摆好各层（视差）。活动层系数 1 = 不动。
func scroll(cam_cx: float) -> void:
	if canopy != null:
		canopy.position.x = -102.0 - roundf((cam_cx-357.0)*0.055)
	for i: int in range(_sprites.size()):
		var L: Array = _meta[i]
		var f: float = float(L[3])
		_sprites[i].position = Vector2(float(L[1]) + roundf((1.0 - f) * (cam_cx - float(L[4]))), float(L[2]))


func _build_collision() -> void:
	var body: StaticBody2D = StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	var x0: float = float(room.get("x0", 48.0))     # 房间左右两头（不设房间 = 整张图：灯芯家山墙 48 到灰盒尽头）
	var x1: float = float(room.get("x1", END_X))
	for i: int in range(GROUND.size() - 1):
		if GROUND[i + 1].x < x0 - 40.0 or GROUND[i].x > x1 + 60.0:
			continue
		var cp: CollisionPolygon2D = CollisionPolygon2D.new()
		cp.polygon = PackedVector2Array([GROUND[i], GROUND[i + 1], GROUND[i + 1] + Vector2(0, 300), GROUND[i] + Vector2(0, 300)])
		body.add_child(cp)
	# 左：灯芯家的山墙 / 房间左头；右：灰盒尽头 / 房间右头（有出口的那头，墙在出口外面，平时碰不到）
	for r: Rect2 in [Rect2(x0, -200, 20, 500), Rect2(x1, -200, 60, 600)]:
		var s: RectangleShape2D = RectangleShape2D.new()
		s.size = r.size
		var cs: CollisionShape2D = CollisionShape2D.new()
		cs.shape = s
		cs.position = r.get_center()
		body.add_child(cs)
