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
const Walks: GDScript = preload("res://rooms/film/walks.gd")
const SPARK: Array = [Color(1.0, 0.72, 0.36), 9.0, 5.5, 12]     ## 架住那一下的火星：颜色、多亮、照多远（米）、亮几格
## 看景的地方：从左头到灯底下。进门头一眼就是整张画，石崖、树、亭子、灯都在里头；走过了灯，镜头再推回平时。
const SIGHTS: Array[Rect2] = [Rect2(-16.0, -1.0, 17.5, 6.0)]
const ROUGH: float = 0.04            ## 石头比他走的线高出、低下这么多米，脚就得照真的石头摆
const SLANT: float = 0.1             ## 路斜过这么多（往前一米高低差几米），也是
const GAP: float = 0.6               ## 两块石头当中空着不到这么宽，脚落在近的那一块上；再宽的就是没报上来的平地

var main: Node3D
var stage: Stage
var look: Look
var skin: Coat
var sparks: bool = true              ## 架住的火星照不照亮四周
var stops: Array[Array] = [[0, -0.95], [1, 0.4], [2, -0.95], [0, -9.0], [0, 9.0]]        ## 量帧、拍图挨个站的地方：[哪种镜头, 站哪]，见 shoot.gd
var line: PackedVector2Array = []    ## 他走的路，从左到右一串点；空着就是一整块平地。用资产库的件搭的，别自己写，用 lay()
var tops: Array[Vector4] = []        ## 脚底下真的石头，从左到右一截一截：[左边, 右边, 左头多高, 右头多高]。也是 lay() 填的
var way: Slope                       ## 不平的路，碰撞是它算的（引擎在坡上会漏算，见 rooms/outdoors.gd）
var ends: Vector2 = Vector2.ZERO     ## 两头那堵看不见的墙，脸在哪儿；不写就在房间两边往里四十厘米
var _flashes: Array[Array] = []      # [灯, 走了几格]
var _ends: PackedFloat64Array = []   # 各截石头的右边
var _rough: Array[Vector2] = []      # 从哪到哪，脚得照真的石头摆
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


## 路上从左到右摆了资产库里哪几件、原点在哪：[["zc_step_rock", Vector2(-2.0, 0.0)], …]。在 _init() 里报，排在 left、right 后头。
## 他走的线、脚踩的每一级石头都照这个铺，跟看得见的对得上。平的件不用报；当中断开要跳的不能报（walks.json 里写着 jump）。
func lay(row: Array) -> void:
	var at: PackedVector2Array = Walks.join(row)
	line = [Vector2(minf(left, row[0][1].x) - 14.0, row[0][1].y)]
	line.append_array(at)
	line.append(Vector2(maxf(right, row[-1][1].x) + 14.0, line[-1].y))
	tops = Walks.tops(row)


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
		_ends = tops.map(func(t: Vector4) -> float: return t.y)
		for i: int in range(1, line.size()):
			if absf(line[i].y - line[i - 1].y) > SLANT * (line[i].x - line[i - 1].x):
				_rough.append(Vector2(line[i - 1].x, line[i].x))
		for t: Vector4 in tops:
			if absf(t.w - t.z) > SLANT * (t.y - t.x) or absf(t.z - height(t.x)) > ROUGH or absf(t.w - height(t.y)) > ROUGH:
				_rough.append(Vector2(t.x, t.y))
	solid(Rect2(ends.x - 14.0, floor_min - 1.0, 14.0, 25.0))
	solid(Rect2(ends.y, floor_min - 1.0, 14.0, 25.0))


func height(x: float) -> float:
	return way.height(x) if way != null else 0.0


## 脚底下的石头在哪，三样都是 hero/soles.gd 问的。没报石头的地方，缓的照斜面踩，陡的当一级一级一样高的石阶。
func stairs(from: float, to: float) -> bool:
	return _rough.any(func(r: Vector2) -> bool: return r.x < to and r.y > from)


func tread(x: float) -> Vector3:
	if way == null:
		return super(x)
	var i: int = _ends.bsearch(x)
	var l: float = tops[i - 1].y if i > 0 else -INF                     # 左边那一截到哪为止、右边那一截从哪开始
	var r: float = tops[i].x if i < tops.size() else INF
	if r <= x:
		return Vector3(r, tops[i].y, remap(x, r, tops[i].y, tops[i].z, tops[i].w))
	if r - l < GAP:
		return Vector3(tops[i - 1].x, l, tops[i - 1].w) if x - l < r - x else Vector3(r, tops[i].y, tops[i].z)
	var t: Vector3 = way.tread(x)
	return Vector3(maxf(t.x, l), minf(t.y, r), t.z)


func along(x: float, by: float) -> float:
	return way.along(x, by) if way != null else super(x, by)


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
