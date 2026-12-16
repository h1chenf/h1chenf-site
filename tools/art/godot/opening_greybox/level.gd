extends Node2D
## 开场可玩段的画面拼装 + 碰撞。画面全部来自已有的定稿资产，不在这里画色块：
##   寄居巷 / 出村崖边路  = blender/diaojiao/strips.py 渲染的 3D 转像素分层长图（art/alley_*、art/road_*）
##   坡地村落            = 3D 村落场景（blender/diaojiao/village.py → strips.py village → art/village_*）
## 世界坐标（像素，34px ≈ 1 米）：寄居巷地面 y=300；村子低街 300、中街 254、上街 220；崖边路 220。
## 层的顺序和视差系数见 LAYERS；碰撞只有一条地面折线 + 两头的挡墙。

const G: float = 300.0                      # 寄居巷地面（主角脚底）
const VIL_X: float = 1112.0                 # 村落长图左边（village.py 的 x=0 在世界 x=1180，图从 x=-2 米开始）
const ROAD_X: float = 2366.0                # 崖边路长图左边
const ROAD_G: float = 220.0                 # 崖边路地面 = 村子上街
const START: Vector2 = Vector2(158, G)      # 翻窗后的落脚点
const WINDOW: Vector2 = Vector2(125, 238)   # 灯芯家亮着的那扇格窗（窗台）
const TITLE_X: float = 2990.0               # 走到这里亮题
const END_X: float = 3466.0                 # 塌方挡路
const CAM_MIN: float = 37.0                 # 镜头最左：正好是开局雨巷那一屏的构图
const CAM_MAX: float = 3054.0

## 地面折线 (x, y)。石阶在画里是一级一级的，碰撞用斜面（误差 3px 以内）。
const GROUND: Array[Vector2] = [
	Vector2(-40, 300), Vector2(1236, 300), Vector2(1316, 254), Vector2(2138, 254), Vector2(2188, 220), Vector2(3800, 220),
]

## [文件, 世界 x, 世界 y, 视差系数, 对齐点 x（镜头中心在这里时和活动层对齐）, 在主角前面?]
const LAYERS: Array[Array] = [
	["alley_back", 0.0, G - 363.0, 0.86, 621.0, false],
	["road_back", ROAD_X, ROAD_G - 303.0, 0.80, ROAD_X + 664.0, false],
	["village_back", VIL_X, G - 403.0, 0.90, VIL_X + 691.0, false],
	["alley_front", 0.0, G - 363.0, 1.0, 0.0, false],
	["village_front", VIL_X, G - 403.0, 1.0, 0.0, false],
	["road_front", ROAD_X, ROAD_G - 303.0, 1.0, 0.0, false],
	["alley_fg", 0.0, G - 363.0, 1.12, 621.0, true],
	["village_over", VIL_X, G - 403.0, 1.0, 0.0, true],
	["village_fg", VIL_X, G - 403.0, 1.10, VIL_X + 700.0, true],
]

var back: Node2D        # 主角身后的层
var front: Node2D       # 主角身前的层（前景压边）
var _sprites: Array[Sprite2D] = []
var _meta: Array[Array] = []


static func load_tex(name: String) -> Texture2D:
	# 运行时直接读 PNG：art/ 下有 .gdignore，不走编辑器导入，命令行和编辑器里都能跑
	var img: Image = Image.load_from_file(ProjectSettings.globalize_path("res://art/" + name + ".png"))
	if img == null:
		push_error("缺图 art/%s.png（先跑 tools/art/godot/opening_greybox/build_art.sh）" % name)
		return null
	return ImageTexture.create_from_image(img)


func _ready() -> void:
	back = Node2D.new()
	add_child(back)
	front = Node2D.new()
	front.z_index = 10
	add_child(front)
	# 所有活动层下面垫一块暗石色，镜头上下挪动时底边不露天
	var fill: ColorRect = ColorRect.new()
	fill.color = Color(0.105, 0.11, 0.125)
	fill.position = Vector2(-400, G + 30)
	fill.size = Vector2(4600, 400)
	for L: Array in LAYERS:
		var s: Sprite2D = Sprite2D.new()
		s.texture = load_tex(str(L[0]))
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if str(L[0]) == "alley_front":
			back.add_child(fill)
		(front if bool(L[5]) else back).add_child(s)
		_sprites.append(s)
		_meta.append(L)
	_build_collision()
	scroll(CAM_MIN + 320.0)


## 按镜头中心 x 摆好各层（视差）。活动层系数 1 = 不动。
func scroll(cam_cx: float) -> void:
	for i: int in range(_sprites.size()):
		var L: Array = _meta[i]
		var f: float = float(L[3])
		_sprites[i].position = Vector2(float(L[1]) + roundf((1.0 - f) * (cam_cx - float(L[4]))), float(L[2]))


func _build_collision() -> void:
	var body: StaticBody2D = StaticBody2D.new()
	body.collision_layer = 1
	add_child(body)
	for i: int in range(GROUND.size() - 1):
		var cp: CollisionPolygon2D = CollisionPolygon2D.new()
		cp.polygon = PackedVector2Array([GROUND[i], GROUND[i + 1], GROUND[i + 1] + Vector2(0, 300), GROUND[i] + Vector2(0, 300)])
		body.add_child(cp)
	for r: Rect2 in [Rect2(48, -200, 20, 500), Rect2(END_X, -200, 60, 500)]:   # 左：灯芯家的山墙；右：塌方
		var s: RectangleShape2D = RectangleShape2D.new()
		s.size = r.size
		var cs: CollisionShape2D = CollisionShape2D.new()
		cs.shape = s
		cs.position = r.get_center()
		body.add_child(cs)
