extends Control
## 血条（blood.gd）和 BOSS 针脚（stitches.gd）的底子：料子全在一张图上，按名字一块块往屏幕上贴；打起来才出来，打完自己收掉。
## 图是 tools/taper/ui_cloth.py 画的，换颜色、换粗细改那里。

const SHEET: Texture2D = preload("res://ui/data/cloth.png")
const TABLE: String = "res://ui/data/cloth.json"
const IN: int = 10                   ## 出来用几格
const OUT: int = 36                  ## 收掉用几格
const UP: float = 80.0               ## 离屏幕底边多高。镜头一直把脚放在离底边三成的地方，再往下是空的暗地

static var info: Dictionary = {}     ## 每一块在图上哪儿：左、上、宽、高，左上角离这一块的正中往右、往下多远

var main: Node3D
var shown: float = 0.0               ## 露出来几成，0 = 收着
var stay: int = 150                  ## 没事了还留几格
var _stay: int = 0


func _init() -> void:
	if info.is_empty():
		info = JSON.parse_string(FileAccess.get_file_as_string(TABLE))
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	visible = false


## 当场收掉，不慢慢淡。
func away() -> void:
	shown = 0.0
	_stay = 0
	visible = false


## 叫出来露一会儿。
func out() -> void:
	_stay = stay


## 每一格叫一次：busy = 这会儿该露着。
func keep(busy: bool) -> void:
	if busy:
		out()
	else:
		_stay = maxi(_stay - 1, 0)
	shown = move_toward(shown, 1.0 if _stay > 0 else 0.0, 1.0 / (IN if _stay > 0 else OUT))
	visible = shown > 0.0
	modulate.a = shown
	queue_redraw()


## 贴一块：正中放在 at，a 多实，turn 转多少，k 横竖各放大几倍。
func put(id: String, at: Vector2, a: float = 1.0, turn: float = 0.0, k: Vector2 = Vector2.ONE) -> void:
	var p: Array = info["pieces"][id]
	draw_set_transform(at, turn, k)
	draw_texture_rect_region(SHEET, Rect2(p[4], p[5], p[2] / info["px"], p[3] / info["px"]), Rect2(p[0], p[1], p[2], p[3]), Color(1.0, 1.0, 1.0, a))
