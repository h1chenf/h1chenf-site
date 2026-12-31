extends "res://rooms/room.gd"
## 残石古亭试验房：试“真 3D + 扫描素材 + 黑白电影感，只有火有颜色”这条路走不走得通。单独一间，不连着第一章，别的房间一行不改。
## 要用 Forward+ 才有体积雾、湿地反光和景深，所以得从“残石古亭试验房.bat”进（它只在启动时加 --rendering-method forward_plus，工程设置不动）。
##
## 这间没有怪，只有他一个人：用户 12-30 定的，先把画面、场景、怎么落地弄清楚。没开口要就别往里放。
##
## 这个文件管玩法那一半：能站的地、出生的地方，和把人、敌人、墨点换成照得到光的材质。
## 看得见的布景在 set.gd，零件和材质在 kit.gd，渲染开关和量帧在 look.gd，雨在 rain.gd。
## 素材在 assets/，不进仓库（来源和取法见 素材来源.md）；素材不在，这间也搭得起来，只是石头木头是纯色的。

const Stage: GDScript = preload("res://rooms/film/set.gd")
const Look: GDScript = preload("res://rooms/film/look.gd")
const Coat: GDScript = preload("res://rooms/film/skin.gd")
const Chain: GDScript = preload("res://rooms/film/chain.gd")
const Slope: GDScript = preload("res://rooms/outdoors.gd")
const SPARK: Array = [Color(1.0, 0.72, 0.36), 9.0, 5.5, 12]     ## 架住那一下的火星：颜色、多亮、照多远（米）、亮几格
## 看景的地方：从左头到灯底下。进门头一眼就是整张画，石崖、树、亭子、灯都在里头；走过了灯，镜头再推回平时。
const SIGHTS: Array[Rect2] = [Rect2(-16.0, -1.0, 17.5, 6.0)]

var main: Node3D
var stage: Stage
var look: Look
var skin: Coat
var sparks: bool = true              ## 架住的火星照不照亮四周
var stops: Array[Array] = [[0, -0.95], [1, 0.4], [2, -0.95], [0, -9.0], [0, 9.0]]        ## 量帧、拍图挨个站的地方：[哪种镜头, 站哪]，见 shoot.gd
var line: PackedVector2Array = []    ## 路不平的房间从左到右写一串点；空着就是一整块平地
var way: Slope                       ## 不平的路，碰撞是它算的（引擎在坡上会漏算，见 rooms/outdoors.gd）
var ends: Vector2 = Vector2.ZERO     ## 两头那堵看不见的墙，脸在哪儿；不写就在房间两边往里四十厘米
var _flashes: Array[Array] = []      # [灯, 走了几格]
var _help: bool = true               # 进来以前按键说明亮着没有


func _init() -> void:
	title = "残石古亭（试验）"
	left = -16.0
	right = 16.0
	spawn = Vector2(-9.3, 0.0)           # 碑和枯树中间：再往右一步，黑身子就叠在黑树干上了
	far = 2600.0                         # 最远的峰林在一千五百米外
	sights = SIGHTS.duplicate()
	airs = [[-99.0, "shore"], [-5.2, "shore_eaves"], [3.4, "shore"]]           # 檐口从左头到 3.4，右边那截顶塌了，雨直接落下来
	flames = [-0.6]                      # 檐下那盏灯
	hint = ["试验房：黑白电影感，只有火有颜色", "0 渲染开关和耗时　5 6 挑　7 开关　8 换档　9 量一遍"]


func build() -> void:
	main = get_parent()
	main.picks.keep = false              # 这间里出的招不混进打鹤那间的记录
	_help = main.hud.help                # 这间是看画面的，进门先不铺那几行字，F2 叫得出来
	main.hud.help = false
	if ends == Vector2.ZERO:
		ends = Vector2(left + 0.4, right - 0.4)
	Chain.join(self, main.room_id)
	_floor()
	stage = _new_stage()
	stage.name = "布景"
	add_child(stage)
	stage.build()
	stage.kit.ride(main.hero)            # 吊桥、浮桥要知道他踩在哪儿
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
	look.start(main, stage, main.crossing())
	main.hero.parried.connect(_on_parried)


## 能站的：路，两头各一堵看不见的墙。
func _floor() -> void:
	if line.is_empty():
		solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0))
	else:
		way = Slope.new()
		way.name = "坡"
		add_child(way)
		way.ground(line)
		grade = way.grade
	solid(Rect2(ends.x - 14.0, floor_min - 1.0, 14.0, 25.0))
	solid(Rect2(ends.y, floor_min - 1.0, 14.0, 25.0))


func height(x: float) -> float:
	return way.height(x) if way != null else 0.0


## 看得见的那一半用哪一套。照着这间再做一间的，改这一处（rooms/street/）。
func _new_stage() -> Node3D:
	return Stage.new()


## 布景自己画，这里不画灰模的地。
func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


func _physics_process(_delta: float) -> void:
	Chain.step()
	skin.sweep()
	for q: Array in _flashes:
		q[1] += 1
		var k: float = 1.0 - float(q[1]) / SPARK[3]
		q[0].light_energy = SPARK[1] * k * k
		if q[1] >= SPARK[3]:
			q[0].queue_free()
	_flashes = _flashes.filter(func(q: Array) -> bool: return q[1] < SPARK[3])


## 架住的那一下：刀口上炸一点火星，把人和脚下的湿地照亮一瞬。火是这间房里唯一的颜色。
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
