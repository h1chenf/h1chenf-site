extends "res://rooms/room.gd"
## 残石古亭试验房：试“真 3D + 扫描素材 + 黑白电影感，只有火有颜色”这条路走不走得通。单独一间，不连着第一章，别的房间一行不改。
## 要用 Forward+ 才有体积雾、湿地反光和景深，所以得从“残石古亭试验房.bat”进（它只在启动时加 --rendering-method forward_plus，工程设置不动）。
##
## 这个文件管玩法那一半：能站的地、出生的地方、对手，和把人、敌人、墨点换成照得到光的材质。
## 看得见的布景在 set.gd，零件和材质在 kit.gd，渲染开关和量帧在 look.gd，雨在 rain.gd。
## 素材在 assets/，不进仓库（来源和取法见 素材来源.md）；素材不在，这间也搭得起来，只是石头木头是纯色的。

const Stage: GDScript = preload("res://rooms/film/set.gd")
const Look: GDScript = preload("res://rooms/film/look.gd")
const Coat: GDScript = preload("res://rooms/film/skin.gd")
const Figure: GDScript = preload("res://foes/crane/figure.gd")
const SPARK: Array = [Color(1.0, 0.72, 0.36), 9.0, 5.5, 12]     ## 架住那一下的火星：颜色、多亮、照多远（米）、亮几格

var main: Node3D
var stage: Stage
var look: Look
var skin: Coat
var sparks: bool = true              ## 架住的火星照不照亮四周
var _flashes: Array[Array] = []      # [灯, 走了几格]
var _help: bool = true               # 进来以前按键说明亮着没有
var _model: PackedScene = load(Figure.MODEL)     # 鹤的模型一直攥着：不攥的话它倒下、化没了，重来那一下又要从硬盘读一遍


func _init() -> void:
	title = "残石古亭（试验）"
	left = -16.0
	right = 16.0
	spawn = Vector2(-7.9, 0.0)
	far = 2600.0                         # 最远的峰林在一千五百米外
	hint = ["试验房：黑白电影感，只有火有颜色", "0 渲染开关和耗时　5 6 挑　7 开关　8 换档　9 量一遍"]


func build() -> void:
	main = get_parent()
	main.picks.keep = false              # 这间里出的招不混进打鹤那间的记录
	_help = main.hud.help                # 这间是看画面的，进门先不铺那几行字，F2 叫得出来
	main.hud.help = false
	# 能站的：一整块平地，两头各一堵看不见的墙
	solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0))
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0))
	solid(Rect2(right - 0.4, 0.0, 14.4, 24.0))
	stage = Stage.new()
	stage.name = "布景"
	add_child(stage)
	stage.build()
	for g: Node in stage.find_children("*", "GeometryInstance3D", true, false):
		if g.layers == 1:
			g.layers = 3                 # 布景再占第 2 层：雨量檐有多高只看这一层
	skin = Coat.new(main)
	look = Look.new()
	look.name = "渲染开关"
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 2
	add_child(layer)
	layer.add_child(look)
	look.start(main, stage)
	main.hero.parried.connect(_on_parried)


## 布景自己画，这里不画灰模的地。
func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


func populate() -> void:
	put(preload("res://foes/crane/crane.gd").new(), Vector2(1.99, 0.0))


func _physics_process(_delta: float) -> void:
	skin.sweep()
	for q: Array in _flashes:
		q[1] += 1
		var k: float = 1.0 - float(q[1]) / SPARK[3]
		q[0].light_energy = SPARK[1] * k * k
		if q[1] >= SPARK[3]:
			q[0].queue_free()
	_flashes = _flashes.filter(func(q: Array) -> bool: return q[1] < SPARK[3])


## 架住的那一下：刀口上炸一点火星，把两个人和脚下的湿地照亮一瞬。火是这间房里唯一的颜色。
func _on_parried(at: Vector2) -> void:
	if not sparks:
		return
	var l: OmniLight3D = OmniLight3D.new()
	l.light_color = SPARK[0]
	l.light_energy = SPARK[1]
	l.omni_range = SPARK[2]
	l.omni_attenuation = 1.6
	l.shadow_enabled = false
	l.position = Vector3(at.x, at.y, 0.35)
	add_child(l)
	_flashes.append([l, 0])


func _exit_tree() -> void:
	if main == null:
		return
	if main.hero.parried.is_connected(_on_parried):
		main.hero.parried.disconnect(_on_parried)
	skin.restore()
	look.restore()
	main.hud.help = _help
