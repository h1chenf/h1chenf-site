extends CanvasLayer
## 远景视差：天 + 针塔 / 峰林 / 峰丛 / 缓肩与远梯田 / 对岸梯田 / 近梯田坡，六层都是
## blender/diaojiao/strips.py far 从 3D 场景渲染、strips_px.py 加雾分色出来的（art/far_*.png）。
## 视差系数 = 相机距离 60 米 ÷ 该层距离，是场景里的真实比例：塔在 8000 米外，全程只挪二十几个像素。

const Level: GDScript = preload("res://level.gd")

## [文件, 视差系数]（从远到近）
const FAR: Array[Array] = [
	["far_tower", 0.0075], ["far_kfar", 0.014], ["far_kmid", 0.033], ["far_knear", 0.065], ["far_t620", 0.097], ["far_t400", 0.15],
]
const DESIGN_X: float = 520.0     # 远景图里第 520 列 = 起点那一屏的最左边

var _sprites: Array[Sprite2D] = []


func _ready() -> void:
	layer = -10
	var sky: Sprite2D = Sprite2D.new()
	sky.texture = Level.load_tex("sky")
	sky.centered = false
	add_child(sky)
	for L: Array in FAR:
		var s: Sprite2D = Sprite2D.new()
		s.texture = Level.load_tex(str(L[0]))
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(s)
		_sprites.append(s)


## cam_left / cam_top = 镜头左上角（世界像素）。起点 cam_left = Level.CAM_MIN、cam_top = 0。
func scroll(cam_left: float, cam_top: float) -> void:
	for i: int in range(_sprites.size()):
		var f: float = float(FAR[i][1])
		_sprites[i].position = Vector2(-DESIGN_X - roundf((cam_left - Level.CAM_MIN) * f), -roundf(cam_top * f))
