extends CanvasLayer
## 远景视差：天 → 针塔（连同极远的孤峰和缝山的线）→ 横穿塔腰的云 → 峰林 → 峰丛 → 谷雾 → 近峰丛
## → 对岸梯田 → 谷雾 → 近梯田坡。全部是 paint/paint_far.py 直接画的 2D 层（art/far2_*.png）；
## 12-15 用户定：远山、雾、天可以用 2D。这里的视差系数要和 paint_far.py 的 LAYERS 对上。
## 云带和谷雾是横向无缝的长条，自己慢慢往一边飘（按整像素挪，不糊）。塔顶的火不做任何动画（08 §0）。

const Level: GDScript = preload("res://level.gd")

## [文件, 视差系数]（从远到近）
const FAR: Array[Array] = [
	["far2_tower", 0.0075], ["far2_kfar", 0.020], ["far2_kmid", 0.036], ["far2_knear", 0.062],
	["far2_tfar", 0.100], ["far2_tnear", 0.165],
]
## 会飘的长条：[文件, 视差系数, 画面里的 y, 飘的速度（像素/秒，正 = 往左）, 插在 FAR 第几层后面]
const DRIFT: Array[Array] = [
	["far2_cloud", 0.010, 66.0, 2.2, 0],
	["far2_mist_a", 0.045, 150.0, 3.5, 2],
	["far2_mist_b", 0.130, 196.0, 6.0, 4],
]

@export var drift_scale: float = 1.0      # 雾飘得快慢（0 = 不动）

var _sprites: Array[Sprite2D] = []
var _drift: Array[Sprite2D] = []
var _t: float = 0.0
var _travel: float = 0.0
var _top: float = 0.0


func _ready() -> void:
	layer = -10
	var sky: Sprite2D = Sprite2D.new()
	sky.texture = Level.load_tex("far2_sky")
	sky.centered = false
	add_child(sky)
	for i: int in range(FAR.size()):
		var s: Sprite2D = Sprite2D.new()
		s.texture = Level.load_tex(str(FAR[i][0]))
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(s)
		_sprites.append(s)
		for D: Array in DRIFT:
			if int(D[4]) == i:
				var m: Sprite2D = Sprite2D.new()
				m.texture = Level.load_tex(str(D[0]))
				m.centered = false
				m.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
				m.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
				m.region_enabled = true
				m.region_rect = Rect2(0, 0, 640, m.texture.get_height())
				m.set_meta("spec", D)
				add_child(m)
				_drift.append(m)


func _process(delta: float) -> void:
	_t += delta * drift_scale
	_place()


## cam_left / cam_top = 镜头左上角（世界像素）。起点 cam_left = Level.CAM_MIN、cam_top = 0。
func scroll(cam_left: float, cam_top: float) -> void:
	_travel = cam_left - Level.CAM_MIN
	_top = cam_top
	_place()


func _place() -> void:
	for i: int in range(_sprites.size()):
		var f: float = float(FAR[i][1])
		_sprites[i].position = Vector2(-roundf(_travel * f), -roundf(_top * f))
	for m: Sprite2D in _drift:
		var D: Array = m.get_meta("spec")
		var f2: float = float(D[1])
		m.position = Vector2(0.0, float(D[2]) - roundf(_top * f2))
		m.region_rect.position.x = roundf(_travel * f2 + _t * float(D[3]))
