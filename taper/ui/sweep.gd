extends Control
## 换房间的另一种样子：不是整屏黑一下，是近处一块黑石头迎着他横着扫过去。旧的画面让它盖住，扫完露出来的就是下一幅。
## 他往右走，近处的东西本来就往左退；石头一扫，镜头也跟着往前挪一点（pull()），看着是镜头从一块石头后头经过，不是剪了一刀。
## 黑泽明常用的横着推过去的转场，照意思搬过来的。口子上写了 "sweep" 的才用它（见 rooms/room.gd 的 ways），别的口子照旧黑一下，两样一样长。
## 样子是主美定的：全黑，不带纹，不带亮边；边要斜、要参差，糊开一点，离镜头这么近本来就对不上焦；一个口子一块石头，来回是同一块，别老是同一个影子。
## 有怪的地方别用：石头先盖住他、最后才露出他，这半秒里玩的人看不见自己。

## 几块石头，口子上写它的名字。每块两串点，从屏幕顶到底：[离最外头那一点多远, 离屏幕顶多远]，一屏高算 1。
## 头一串是石头左边，他往右走的时候迎面来的是它；后一串是右边，往左走先来的是它。
## 不是画的，就是那个口子跟前摆着的石头，从侧面量下来的。每行写着量的是哪件：tools/taper/film/outline.py <模型> <转几度> <从多高起> <到多高>，添一块照着量。
## 挑的时候留心：边别是一条竖线，也别是一条直斜线；涂黑了别像人脸、像人站着。
const ROCKS: Dictionary[String, Array] = {
	# 崖边路，只在往回上台阶的时候用，上头往外探，像崖檐：左边 zc_brow_b 55 0.15 4.4，右边 zc_brow_a 330 0.15 4.4
	"edge": [[Vector2(0.39, 0.00), Vector2(0.36, 0.01), Vector2(0.39, 0.04), Vector2(0.34, 0.20), Vector2(0.26, 0.20), Vector2(0.25, 0.22), Vector2(0.22, 0.23), Vector2(0.14, 0.40), Vector2(0.13, 0.69),
			Vector2(0.00, 0.99), Vector2(0.03, 1.00)],
		[Vector2(0.02, 0.00), Vector2(0.04, 0.01), Vector2(0.01, 0.03), Vector2(0.00, 0.07), Vector2(0.11, 0.25), Vector2(0.28, 0.26), Vector2(0.33, 0.31), Vector2(0.33, 0.33), Vector2(0.32, 0.33),
			Vector2(0.37, 0.46), Vector2(0.33, 0.54), Vector2(0.38, 0.58), Vector2(0.33, 0.63), Vector2(0.40, 0.71), Vector2(0.53, 1.00), Vector2(0.55, 1.00)]],
	# 崖脚前一间：左边是右头斜压着的大石头 zc_lean_a 45 0.3 7.2，右边是水边那块 zc_toe_a 165 0.15 2.9
	"shore": [[Vector2(0.97, 0.00), Vector2(0.88, 0.02), Vector2(0.69, 0.14), Vector2(0.69, 0.20), Vector2(0.63, 0.27), Vector2(0.53, 0.31), Vector2(0.55, 0.35), Vector2(0.46, 0.43), Vector2(0.39, 0.45),
			Vector2(0.37, 0.47), Vector2(0.37, 0.49), Vector2(0.16, 0.60), Vector2(0.10, 0.77), Vector2(0.05, 0.79), Vector2(0.07, 0.89), Vector2(0.01, 0.91), Vector2(0.00, 0.94), Vector2(0.03, 1.00)],
		[Vector2(0.46, 0.00), Vector2(0.39, 0.04), Vector2(0.38, 0.07), Vector2(0.41, 0.09), Vector2(0.35, 0.10), Vector2(0.31, 0.22), Vector2(0.37, 0.24), Vector2(0.36, 0.27), Vector2(0.31, 0.29),
			Vector2(0.23, 0.42), Vector2(0.21, 0.58), Vector2(0.09, 0.62), Vector2(0.03, 0.80), Vector2(0.12, 0.85), Vector2(0.06, 0.97), Vector2(0.00, 1.00)]],
	# 断墙那间右头水边的黑石头：左边 zc_rock_ramp 120 0.04 1.22，右边 zc_rock_ramp 70 0.04 1.2
	"foot": [[Vector2(0.75, 0.00), Vector2(0.62, 0.12), Vector2(0.55, 0.15), Vector2(0.53, 0.18), Vector2(0.43, 0.24), Vector2(0.42, 0.31), Vector2(0.48, 0.34), Vector2(0.48, 0.39), Vector2(0.12, 0.45),
			Vector2(0.12, 0.50), Vector2(0.14, 0.57), Vector2(0.06, 0.59), Vector2(0.08, 0.67), Vector2(0.03, 0.69), Vector2(0.02, 0.74), Vector2(0.00, 0.89), Vector2(0.03, 0.96), Vector2(0.02, 1.00)],
		[Vector2(0.76, 0.00), Vector2(0.66, 0.07), Vector2(0.50, 0.12), Vector2(0.50, 0.18), Vector2(0.46, 0.20), Vector2(0.40, 0.31), Vector2(0.44, 0.36), Vector2(0.44, 0.43), Vector2(0.41, 0.43),
			Vector2(0.38, 0.49), Vector2(0.25, 0.51), Vector2(0.21, 0.54), Vector2(0.24, 0.66), Vector2(0.12, 0.66), Vector2(0.10, 0.70), Vector2(0.03, 0.72), Vector2(0.02, 0.81), Vector2(0.05, 0.95),
			Vector2(0.01, 0.96), Vector2(0.00, 1.00)]],
	# 塌石那一堆：左边 zc_fall_a 45 0.9 8.2，右边 zc_fall_a 90 0.6 6.7
	"fall": [[Vector2(0.73, 0.00), Vector2(0.67, 0.10), Vector2(0.48, 0.20), Vector2(0.43, 0.32), Vector2(0.30, 0.35), Vector2(0.21, 0.54), Vector2(0.07, 0.73), Vector2(0.05, 0.83), Vector2(0.00, 0.89),
			Vector2(0.03, 0.96), Vector2(0.12, 1.00)],
		[Vector2(0.54, 0.00), Vector2(0.51, 0.06), Vector2(0.48, 0.07), Vector2(0.49, 0.17), Vector2(0.29, 0.19), Vector2(0.27, 0.23), Vector2(0.28, 0.27), Vector2(0.23, 0.27), Vector2(0.22, 0.35),
			Vector2(0.18, 0.40), Vector2(0.09, 0.41), Vector2(0.07, 0.48), Vector2(0.11, 0.64), Vector2(0.09, 0.65), Vector2(0.13, 0.73), Vector2(0.11, 0.86), Vector2(0.09, 0.92), Vector2(0.02, 0.96),
			Vector2(0.00, 1.00)]],
}
const EDGE: float = 0.02             ## 停着不动的时候边上也糊开这么宽
const BODY: float = 3.6              ## 石头身子多宽，21 比 9 的屏幕也盖得住
const PULL: float = 0.11             ## 石头盖过来那一段，镜头跟着往前挪一屏高的几成。石头走两屏多，后头的景只走这一点，就觉得石头贴着镜头
const INK: Color = Color(0.012, 0.012, 0.012)
const TICKS: PackedInt32Array = [16, 3, 16]      ## 盖过来、全黑着、让开，各几格。加上等画面重新动起来那一格，跟黑一下一样长。再快石头就一跳一跳的

var dir: int = 1                     ## 他往哪边走，石头就迎着哪边来
var rock: Array = ROCKS["fall"]      ## 这回扫的是哪块
var gone: float = -1.0               ## 扫到哪了：0 还在画外，到 1 全盖住，过了 1 是后头那边，2 又出了画；小于 0 = 没在扫


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


## 扫到 k 了，way = 他往哪边走，which = 哪块石头。k 给个负的就收起来。
func to(k: float, way: int = dir, which: String = "") -> void:
	gone = k
	dir = way
	if which != "":
		rock = ROCKS[which]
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
	return dir * PULL * (_pace().x if gone <= 1.0 else _pace().x - 1.0)


## 这会儿从画面里过的是哪条边：盖过来的时候是迎面那条，让开的时候是后头那条。往左走，石头还是那块，先来的换成它右边。
func line() -> Array:
	return rock[0] if (gone <= 1.0) == (dir > 0) else rock[1]


## 石头这会儿在哪，照他往右走算，一屏高算 1：x 那条边最外头那一点，y 边上糊开多宽。
## 糊开这一格走过去的一半，跟真拿机器拍的一样；边是硬的，一格一跳看着闪。两头各多走一点点，盖住的时候严，走了的时候干净。
func where() -> Vector2:
	var wide: float = size.x / maxf(size.y, 1.0)
	var deep: float = line().reduce(func(m: float, p: Vector2) -> float: return maxf(m, p.x), 0.0)
	var k: Vector2 = _pace()
	var far: float = wide + deep + EDGE * 2.0
	return Vector2((wide if gone <= 1.0 else wide + deep) + EDGE - far * k.x, maxf(EDGE, far * k.y * 0.5))


## 他往右走：迎面那条边从右边画外一直走到左边画外，盖住整屏；后头那条再照样走一趟。往左走全反过来。
func _draw() -> void:
	if gone < 0.0:
		return
	var now: Vector2 = where()
	var body: float = 1.0 if gone <= 1.0 else -1.0               # 迎面那条边身子往右长，后头那条往左长
	var at: PackedVector2Array = []
	var ink: PackedColorArray = []
	var tri: PackedInt32Array = []
	for p: Vector2 in line():
		for q: float in [p.x - now.y, p.x, BODY]:
			var x: float = (now.x + body * q) * size.y
			at.append(Vector2(x if dir > 0 else size.x - x, p.y * size.y))
		ink.append_array([Color(INK, 0.0), INK, INK])
		var n: int = at.size() - 3
		if n > 0:
			tri.append_array([n - 3, n - 2, n, n - 2, n + 1, n, n - 2, n - 1, n + 1, n - 1, n + 2, n + 1])
	RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), tri, at, ink)
