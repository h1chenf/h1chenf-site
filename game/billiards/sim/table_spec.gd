extends RefCounted
## 球桌和球的尺寸，还有台呢、库边的物理数。单位全是米、千克、秒。
## 球桌坐标：x 是短边（0 到 W），y 是长边（0 到 L），开球那头 y 小。画面上的摆法见 look/，两边只在 to_world 这一处换算。
## 库边、袋角的几何改写自 pooltool（Apache 2.0，见 第三方许可证/）的 objects/table/layout.py。

const W: float = 1.27
const L: float = 2.54
const R: float = 0.028575                     # 球半径，直径 57.15 毫米
const NOSE_H: float = 0.0365760               # 库嘴多高：球径的 64%
const NOSE_R: float = 0.001                   # 库嘴的圆角
const CUSHION: float = 0.0508                 # 库边胶条多宽

# 袋口：口宽取 WPA 标准里偏宽松的一头，切角照标准（底袋 142 度、中袋 104 度）
const CORNER_MOUTH: float = 0.117
const CORNER_CUT: float = 7.0
const CORNER_DEPTH: float = 0.0417
const CORNER_HOLE: float = 0.062
const CORNER_JAW: float = 0.02095
const SIDE_MOUTH: float = 0.130
const SIDE_CUT: float = 14.0
const SIDE_DEPTH: float = 0.0685
const SIDE_HOLE: float = 0.0645
const SIDE_JAW: float = 0.00795

## 论文和 pooltool 里的原数。自检「对数」拿它和标准答案比，别改。
const BOOK: Dictionary = {
	"mass": 0.170097,             # 球重
	"cue_mass": 0.567,            # 杆重
	"slide": 0.2,                 # 台呢滑动摩擦：越大，低杆、高杆越早变成纯滚动
	"roll": 0.01,                 # 滚动阻力：越小台子越快
	"spin": 0.44444444,           # 原地转的衰减（乘上球半径）
	"ball_bounce": 0.95,          # 球碰球的弹性
	"rail_bounce": 0.85,          # 库边的弹性
	"rail_grip": 0.2,             # 库边的摩擦：越大，加塞吃库变线越明显
	"rail_model": 0,              # 0 = Mathavan 2010，1 = Stronge
	"throw": 1.0,                 # 带偏：1 是真实值
	"english": 1.0,               # 加塞（打左打右）能给多少转，1 是真实值
	"follow": 1.0,                # 高杆、低杆能给多少转，1 是真实值
}

## 玩的时候用的数，照会打球的人试玩后的意见调的：台呢换成比赛用的快呢（滚动阻力实测在 0.005 到 0.015 之间，这里取偏快的一头），
## 库边更咬球，侧旋掉得慢，加塞吃库才出得来。满塞横穿一次偏三颗多星，是新台呢上能打出来的上限。
## 调手感面板改的就是这一份。
const DEFAULT: Dictionary = {
	"mass": 0.170097,
	"cue_mass": 0.567,
	"slide": 0.17,
	"roll": 0.0066,
	"spin": 0.34,
	"ball_bounce": 0.96,
	"rail_bounce": 0.86,
	"rail_grip": 0.32,
	"rail_model": 0,
	"throw": 0.6,
	"english": 1.2,
	"follow": 1.0,
}

static var _rails: Array = []
static var _jaws: Array = []
static var _holes: Array = []


## 直的库边一条：[x1, y1, x2, y2, 台面里随便一点的 x, y]。前 6 条是大边，后 12 条是袋口两侧的斜面。
static func rails() -> Array:
	if _rails.is_empty():
		_build()
	return _rails


## 袋角的圆弧：[圆心 x, 圆心 y, 半径]
static func jaws() -> Array:
	if _jaws.is_empty():
		_build()
	return _jaws


## 袋口：[圆心 x, 圆心 y, 半径]。0 到 3 是底袋，4、5 是中袋。
static func holes() -> Array:
	if _holes.is_empty():
		_build()
	return _holes


static func _build() -> void:
	# 先做左下角底袋和左边中袋的下半边，再翻到另外几处
	var ca: float = deg_to_rad(CORNER_CUT + 45.0)
	var sa: float = deg_to_rad(SIDE_CUT)
	var pc: float = CORNER_MOUTH * cos(PI / 4.0)
	var dc: float = CORNER_JAW / tan((PI / 2.0 + ca) / 2.0)
	var ds: float = SIDE_JAW / tan((PI / 2.0 + sa) / 2.0)
	var ym: float = (L - SIDE_MOUTH) / 2.0
	for my: int in 2:
		for mx: int in 2:
			_rail(0.0, pc + dc, 0.0, ym - ds, W * 0.5, L * 0.5, mx, my)
	for my: int in 2:
		_rail(pc + dc, 0.0, W - pc - dc, 0.0, W * 0.5, L * 0.5, 0, my)
	for my: int in 2:
		for mx: int in 2:
			_rail(-CUSHION, ym + CUSHION * sin(sa), -ds * cos(sa), ym + ds * sin(sa), 0.0, L * 0.5, mx, my)
			_rail(pc - CUSHION * tan(ca), -CUSHION, pc - dc * sin(ca), -dc * cos(ca), 0.0, 0.0, mx, my)
			_rail(-CUSHION, pc - CUSHION * tan(ca), -dc * cos(ca), pc - dc * sin(ca), 0.0, 0.0, mx, my)
			_jaws.append(_flip3(-SIDE_JAW, ym - ds, SIDE_JAW, mx, my))
			_jaws.append(_flip3(pc + dc, -CORNER_JAW, CORNER_JAW, mx, my))
			_jaws.append(_flip3(-CORNER_JAW, pc + dc, CORNER_JAW, mx, my))
	var q: float = CORNER_DEPTH / sqrt(2.0)
	for my: int in 2:
		for mx: int in 2:
			_holes.append(_flip3(-q, -q, CORNER_HOLE, mx, my))
	for mx: int in 2:
		_holes.append(_flip3(-SIDE_DEPTH, L / 2.0, SIDE_HOLE, mx, 0))


static func _rail(x1: float, y1: float, x2: float, y2: float, ix: float, iy: float, mx: int, my: int) -> void:
	var a: PackedFloat64Array = _flip3(x1, y1, 0.0, mx, my)
	var b: PackedFloat64Array = _flip3(x2, y2, 0.0, mx, my)
	var c: PackedFloat64Array = _flip3(ix, iy, 0.0, mx, my)
	_rails.append(PackedFloat64Array([a[0], a[1], b[0], b[1], c[0], c[1]]))


static func _flip3(x: float, y: float, r: float, mx: int, my: int) -> PackedFloat64Array:
	return PackedFloat64Array([W - x if mx == 1 else x, L - y if my == 1 else y, r])


## 球桌坐标 → 场景坐标（台面正中是原点，y 朝上）
static func to_world(x: float, y: float, up: float = 0.0) -> Vector3:
	return Vector3(x - W * 0.5, up, L * 0.5 - y)


static func from_world(p: Vector3) -> Vector2:
	return Vector2(p.x + W * 0.5, L * 0.5 - p.z)


## 置球点、开球线
static func foot_spot() -> Vector2:
	return Vector2(W * 0.5, L * 0.75)


static func head_spot() -> Vector2:
	return Vector2(W * 0.5, L * 0.25)
