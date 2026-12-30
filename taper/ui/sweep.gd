extends Control
## 换房间的另一种样子：不是整屏黑一下，是近处一块黑石头迎着他横着扫过去。旧的画面让它盖住，扫完露出来的就是下一幅。
## 他往右走，近处的东西本来就往左退；石头一扫，镜头也跟着往前挪一点（pull()），看着是镜头从一块石头后头经过，不是剪了一刀。
## 黑泽明常用的横着推过去的转场，照意思搬过来的。口子上写了 "sweep" 的才用它（见 rooms/room.gd 的 ways），别的口子照旧黑一下，两样一样长。
## 有怪的地方别用：石头先盖住他、最后才露出他，这半秒里玩的人看不见自己。

## 石头的前后两边，从屏幕顶到底一串点：[离最外头那一点多远, 离屏幕顶多远]，一屏高算 1。
## 不是画的，是资产库里塌石那一堆（zc_fall_a，转过 45 度）从侧面看，左边、右边两条外形量下来、抽稀的。
const FRONT: PackedVector2Array = [Vector2(0.450, 0.0), Vector2(0.414, 0.102), Vector2(0.293, 0.202), Vector2(0.263, 0.322), Vector2(0.185, 0.352), Vector2(0.128, 0.538),
	Vector2(0.112, 0.563), Vector2(0.061, 0.710), Vector2(0.042, 0.731), Vector2(0.029, 0.826), Vector2(0.0, 0.891), Vector2(0.020, 0.958), Vector2(0.074, 1.0)]
const BACK: PackedVector2Array = [Vector2(0.450, 0.0), Vector2(0.373, 0.062), Vector2(0.247, 0.160), Vector2(0.262, 0.205), Vector2(0.128, 0.264), Vector2(0.095, 0.341),
	Vector2(0.038, 0.516), Vector2(0.031, 0.693), Vector2(0.074, 0.786), Vector2(0.084, 0.930), Vector2(0.0, 1.0)]
const DEEP: float = 0.45             ## 上面两串点最里头有多深
const EDGE: float = 0.02             ## 停着不动的时候边上也糊开这么宽：离镜头这么近，本来就对不上焦
const BODY: float = 3.2              ## 石头身子多宽，最宽的屏幕也盖得住
const PULL: float = 0.11             ## 石头盖过来那一段，镜头跟着往前挪一屏高的几成。石头走一屏多，后头的景只走这一点，就觉得石头贴着镜头
const INK: Color = Color(0.012, 0.012, 0.012)
const TICKS: PackedInt32Array = [16, 3, 16]      ## 盖过来、全黑着、让开，各几格。加上等画面重新动起来那一格，跟黑一下一样长

var dir: int = 1                     ## 他往哪边走，石头就迎着哪边来
var gone: float = -1.0               ## 扫到哪了：0 还在画外，到 1 全盖住，过了 1 是后头那边，2 又出了画；小于 0 = 没在扫


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


## 扫到 k 了，way = 他往哪边走。给个负的就收起来。
func to(k: float, way: int = dir) -> void:
	gone = k
	dir = way
	visible = k >= 0.0
	queue_redraw()


## 起头慢、中间快、收尾慢，跟画框之间横着移一个走法。返回 [走了几成, 这一格走几成]。
func _pace() -> Vector2:
	if gone <= 1.0:
		return Vector2(gone * gone, 2.0 * gone / TICKS[0])
	var left: float = 2.0 - gone
	return Vector2(1.0 - left * left, 2.0 * left / TICKS[2])


## 镜头这会儿该多挪一屏高的几成：石头盖过来，往前越挪越快；换过去从后头接着挪，越挪越慢，石头走完正好停住。
func pull() -> float:
	if gone < 0.0:
		return 0.0
	var k: float = _pace().x
	return dir * PULL * (k if gone <= 1.0 else k - 1.0)


## 石头这会儿在哪，照他往右走算，一屏高算 1：x 最外头那一点，y 边上糊开多宽。
## 糊开这一格走过去的一半，跟真拿机器拍的一样；边是硬的，一格一跳看着闪。两头各多走一点点，盖住的时候严，走了的时候干净。
func where() -> Vector2:
	var wide: float = size.x / maxf(size.y, 1.0)
	var k: Vector2 = _pace()
	var far: float = wide + DEEP + EDGE * 2.0
	return Vector2((wide if gone <= 1.0 else wide + DEEP) + EDGE - far * k.x, maxf(EDGE, far * k.y * 0.5))


## 他往右走：前头那边从右边画外一直走到左边画外，盖住整屏；后头那边再照样走一趟。往左走全反过来。
func _draw() -> void:
	if gone < 0.0:
		return
	var line: PackedVector2Array = FRONT if gone <= 1.0 else BACK
	var now: Vector2 = where()
	var side: float = 1.0 if gone <= 1.0 else -1.0               # 前头那边身子往右长，后头那边往左长
	var at: PackedVector2Array = []
	var ink: PackedColorArray = []
	var tri: PackedInt32Array = []
	for i: int in line.size():
		var p: Vector2 = line[i]
		for x: float in [p.x - now.y, p.x, DEEP + BODY]:
			var sx: float = (now.x + side * x) * size.y
			at.append(Vector2(sx if dir > 0 else size.x - sx, p.y * size.y))
		ink.append_array([Color(INK, 0.0), INK, INK])
		if i > 0:
			var n: int = i * 3
			tri.append_array([n - 3, n - 2, n, n - 2, n + 1, n, n - 2, n - 1, n + 1, n - 1, n + 2, n + 1])
	RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), tri, at, ink)
