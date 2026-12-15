extends CanvasLayer
## 远景视差：天 / 针塔 / 峰林 / 峰丛 / 梯田坡 / 近坡屋顶，全是纯色块剪影。
## 每层只画一次，之后按「相机位移 × 视差系数」整像素平移。
## 明度取自 docs/08 §2.1：雨雾托底 3.5–6.0，远山 1.8–3.5，白塔 7.0–8.2。
## 塔极远：系数 0.02，从修锁铺走到栈道尽头，它在画面上只挪几十个像素。

const Pal: GDScript = preload("res://palette.gd")

const MIST: Color = Color(0.38, 0.42, 0.46)          # V≈4.4（rain_mist_bg）
const MIST_HI: Color = Color(0.43, 0.465, 0.50)      # V≈4.8 谷里坐雾
const SKY_TOP: Color = Color(0.34, 0.375, 0.415)     # V≈3.9 天顶略沉
const FAR: Color = Color(0.325, 0.36, 0.40)          # V≈3.4 峰林孤峰
const MID: Color = Color(0.28, 0.31, 0.345)          # V≈3.0 峰丛
const SLOPE: Color = Color(0.245, 0.27, 0.30)        # V≈2.6 梯田坡
const SLOPE_LINE: Color = Color(0.275, 0.30, 0.335)  # 田埂线，ΔV 很小
const NEAR: Color = Color(0.20, 0.22, 0.245)         # V≈2.2 近坡、坡下屋顶
const VEIL: Color = Color(0.37, 0.405, 0.445)         # 塔前的雾
const WARM_DOT: Color = Color(0.78, 0.62, 0.36)      # 远处零星门灯

## 各层视差系数（可调）
@export var f_tower: float = 0.02
@export var f_far: float = 0.04
@export var f_mid: float = 0.10
@export var f_slope: float = 0.25
@export var f_near: float = 0.50
## 塔前的雾：0 = 全散开，1 = 完全遮住。分 5 档跳变，不做平滑半透明。
var tower_veil: float = 0.5:
	set(v):
		tower_veil = v
		if _veil != null:
			_veil.modulate.a = roundf(clampf(v, 0.0, 1.0) * 5.0) / 5.0

var _layers: Array[Node2D] = []
var _factors: Array[float] = []
var _veil: Node2D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _ready() -> void:
	layer = -10
	_rng.seed = 20261215
	_add(_draw_sky, 0.0)
	_add(_draw_tower.bind(false), f_tower)
	_veil = _add(_draw_tower.bind(true), f_tower)
	tower_veil = tower_veil
	_add(_draw_far, f_far)
	_add(_draw_mid, f_mid)
	_add(_draw_slope, f_slope)
	_add(_draw_near, f_near)


func _add(fn: Callable, factor: float) -> Node2D:
	var n: Node2D = Node2D.new()
	n.draw.connect(fn.bind(n))
	add_child(n)
	_layers.append(n)
	_factors.append(factor)
	return n


## cam = 相机中心（世界像素）；base_y = 起点处的相机中心高度
func scroll(cam: Vector2, base_y: float) -> void:
	for i: int in range(_layers.size()):
		var f: float = _factors[i]
		_layers[i].position = Vector2(-roundf(cam.x * f), -roundf((cam.y - base_y) * f))


func _poly(n: Node2D, pts: PackedVector2Array, c: Color) -> void:
	n.draw_colored_polygon(pts, c)


func _draw_sky(n: Node2D) -> void:
	n.draw_rect(Rect2(-40, -200, 720, 330), SKY_TOP)
	n.draw_rect(Rect2(-40, 96, 720, 500), MIST)
	# 天顶和雨雾之间用几条断开的横带过渡（像素下不做渐变）
	for i: int in range(14):
		n.draw_rect(Rect2(_rng.randi_range(-40, 600), 96 + _rng.randi_range(0, 10), _rng.randi_range(40, 160), 2), SKY_TOP)
	n.draw_rect(Rect2(-40, 236, 720, 400), MIST_HI)


## 针塔：扎进大地的白蜡石巨针，向右微倾；火在针眼里；塔腰一列风廊小洞；线缝向群山。
## veil = true 时把同一个塔画成一片雾色剪影，盖在塔上当“雾”（透明度由 tower_veil 控制）。
func _draw_tower(n: Node2D, veil: bool) -> void:
	var seed_keep: int = _rng.seed
	_rng.seed = 77
	var white: Color = VEIL if veil else Pal.c("white_tower")
	var shade: Color = VEIL if veil else Color(0.66, 0.68, 0.67)          # 背光面 V≈6.8
	var base: Vector2 = Vector2(532, 262)
	var tip: Vector2 = Vector2(562, 44)
	var axis: Vector2 = (tip - base).normalized()
	var side: Vector2 = Vector2(-axis.y, axis.x)
	# 针身：下粗上尖
	var pts: PackedVector2Array = PackedVector2Array()
	var widths: Array[Array] = [[0.0, 8.0], [0.55, 6.0], [0.80, 5.5], [0.93, 3.0], [1.0, 0.5]]
	for w: Array in widths:
		pts.append(base.lerp(tip, float(w[0])) - side * float(w[1]))
	for i: int in range(widths.size() - 1, -1, -1):
		pts.append(base.lerp(tip, float(widths[i][0])) + side * float(widths[i][1]))
	_poly(n, pts, white)
	# 背光一侧压一条暗面，让它是体积不是纸片
	var sh: PackedVector2Array = PackedVector2Array([
		base - side * 8.0, base.lerp(tip, 0.80) - side * 5.5, base.lerp(tip, 0.80) - side * 2.5, base - side * 3.5])
	_poly(n, sh, shade)
	# 针眼（透出天色）+ 眼底一点静火：只有一盏灯大，绝对不动
	var eye_c: Vector2 = base.lerp(tip, 0.86)
	var eye: PackedVector2Array = PackedVector2Array()
	for k: int in range(10):
		var t: float = float(k) / 10.0 * TAU
		eye.append(eye_c + axis * cos(t) * 9.0 + side * sin(t) * 2.4)
	_poly(n, eye, VEIL if veil else SKY_TOP)
	var fire: Vector2 = (eye_c - axis * 6.0).round()
	if not veil:
		# 火不被雾盖：再远再雾，那一点也看得见
		n.draw_rect(Rect2(fire.x - 1, fire.y - 1, 2, 2), Pal.c("peak_flame"))
	# 风廊小洞
	for k: int in range(7):
		var p: Vector2 = base.lerp(tip, 0.30 + 0.05 * float(k)).round()
		n.draw_rect(Rect2(p.x, p.y, 1, 2), VEIL if veil else shade.darkened(0.35))
	# 塔脚往上爬的影痕：低处密高处稀
	for k: int in range(16):
		var t: float = pow(_rng.randf(), 2.0) * 0.5
		var p: Vector2 = (base.lerp(tip, t) + side * _rng.randf_range(-5.0, 5.0)).round()
		n.draw_rect(Rect2(p.x, p.y, 1, _rng.randi_range(2, 4)), VEIL if veil else Color(0.42, 0.44, 0.45))
	# 线：绷紧的发亮，断了的是黑的（04-美术里这条规则仍待拍板，颜色留成变量）
	var taut: Color = VEIL if veil else Color(0.70, 0.72, 0.72)
	var broken: Color = VEIL if veil else Color(0.10, 0.11, 0.13)
	var hook: Vector2 = base.lerp(tip, 0.62)
	_dashed(n, hook, Vector2(330, 214), taut)
	_dashed(n, hook, Vector2(700, 222), taut)
	_dashed(n, base.lerp(tip, 0.48), Vector2(420, 236), taut)
	var loose_a: Vector2 = base.lerp(tip, 0.40)
	_dashed(n, loose_a, loose_a + Vector2(10, 46), broken)
	# 云横穿塔腰
	for k: int in range(5):
		n.draw_rect(Rect2(470 + k * 26 + _rng.randi_range(-20, 20), 170 + (k % 3) * 5, _rng.randi_range(40, 90), 2), MIST)
	_rng.seed = seed_keep


func _dashed(n: Node2D, a: Vector2, b: Vector2, c: Color) -> void:
	var steps: int = int(a.distance_to(b))
	for i: int in range(steps):
		if i % 3 == 2:
			continue
		var p: Vector2 = a.lerp(b, float(i) / float(steps)).floor()
		n.draw_rect(Rect2(p, Vector2.ONE), c)


func _peak(n: Node2D, x: float, base_y: float, w: float, h: float, c: Color, lean: float = 0.0) -> void:
	# 喀斯特石峰：陡壁、圆顶、略歪
	_poly(n, PackedVector2Array([
		Vector2(x - w * 0.5, base_y), Vector2(x - w * 0.36 + lean * 0.5, base_y - h * 0.62),
		Vector2(x - w * 0.14 + lean, base_y - h * 0.95), Vector2(x + w * 0.06 + lean, base_y - h),
		Vector2(x + w * 0.26 + lean, base_y - h * 0.86), Vector2(x + w * 0.40 + lean * 0.5, base_y - h * 0.50),
		Vector2(x + w * 0.5, base_y)]), c)


func _draw_far(n: Node2D) -> void:
	# 峰林：孤峰，竖线为主，谷里坐雾
	var x: float = -20.0
	while x < 860.0:
		var h: float = _rng.randf_range(26.0, 78.0)
		_peak(n, x, 250.0, _rng.randf_range(16.0, 30.0), h, FAR, _rng.randf_range(-4.0, 4.0))
		x += _rng.randf_range(22.0, 70.0)
	n.draw_rect(Rect2(-40, 244, 920, 400), FAR.lerp(MIST_HI, 0.5))
	for i: int in range(18):
		n.draw_rect(Rect2(_rng.randi_range(-40, 800), 236 + _rng.randi_range(0, 10), _rng.randi_range(30, 110), 3), MIST_HI)


func _draw_mid(n: Node2D) -> void:
	# 峰丛：成簇连座
	var x: float = -30.0
	while x < 1100.0:
		var cluster: int = _rng.randi_range(2, 4)
		for k: int in range(cluster):
			_peak(n, x, 276.0, _rng.randf_range(34.0, 60.0), _rng.randf_range(40.0, 92.0), MID, _rng.randf_range(-6.0, 6.0))
			x += _rng.randf_range(20.0, 36.0)
		x += _rng.randf_range(40.0, 120.0)
	n.draw_rect(Rect2(-40, 270, 1200, 400), MID)
	for i: int in range(22):
		n.draw_rect(Rect2(_rng.randi_range(-40, 1060), 266 + _rng.randi_range(0, 8), _rng.randi_range(40, 140), 3), MIST_HI)


func _draw_slope(n: Node2D) -> void:
	# 梯田坡 + 成簇寨子：横线为主
	var w: int = 1700
	var top: PackedVector2Array = PackedVector2Array()
	var x: float = -40.0
	var y: float = 300.0
	while x < float(w):
		top.append(Vector2(x, y))
		x += _rng.randf_range(50.0, 120.0)
		y = clampf(y + _rng.randf_range(-26.0, 26.0), 262.0, 318.0)
	top.append(Vector2(float(w), y))
	var poly: PackedVector2Array = top.duplicate()
	poly.append(Vector2(float(w), 700.0))
	poly.append(Vector2(-40.0, 700.0))
	_poly(n, poly, SLOPE)
	# 田埂：顺着坡顶往下一层层平移
	for step: int in range(1, 16):
		for i: int in range(top.size() - 1):
			if (i + step) % 3 == 0:
				continue
			var a: Vector2 = top[i] + Vector2(0.0, float(step) * 7.0)
			var b: Vector2 = top[i + 1] + Vector2(0.0, float(step) * 7.0)
			n.draw_line(a.round() + Vector2(0.0, 0.5), b.round() + Vector2(0.0, 0.5), SLOPE_LINE, 1.0)
	# 寨子：几簇小坡顶，偶尔一点门灯
	for k: int in range(9):
		var hx: float = _rng.randf_range(0.0, float(w) - 60.0)
		var hy: float = _rng.randf_range(318.0, 360.0)
		for j: int in range(_rng.randi_range(3, 6)):
			var rx: float = hx + float(j) * _rng.randf_range(9.0, 13.0)
			var ry: float = hy + _rng.randf_range(-5.0, 5.0)
			_poly(n, PackedVector2Array([Vector2(rx - 6, ry), Vector2(rx, ry - 4), Vector2(rx + 6, ry)]), NEAR)
			n.draw_rect(Rect2(roundf(rx) - 4, roundf(ry), 8, 4), NEAR.lightened(0.06))
		if k % 3 == 0:
			n.draw_rect(Rect2(roundf(hx) + 8, roundf(hy) + 1, 1, 2), WARM_DOT)


func _draw_near(n: Node2D) -> void:
	# 近坡：山坡往下跌，坡上是下半城的青瓦屋顶
	var w: int = 2700
	var poly: PackedVector2Array = PackedVector2Array([Vector2(-40.0, 700.0)])
	var x: float = -40.0
	var y: float = 330.0
	var roofs: Array[Vector2] = []
	while x < float(w):
		poly.append(Vector2(x, y))
		if _rng.randf() < 0.7:
			roofs.append(Vector2(x + 20.0, y))
		x += _rng.randf_range(60.0, 130.0)
		y = clampf(y + _rng.randf_range(-18.0, 22.0), 306.0, 352.0)
	poly.append(Vector2(float(w), y))
	poly.append(Vector2(float(w), 700.0))
	_poly(n, poly, NEAR)
	for r: Vector2 in roofs:
		var rw: float = _rng.randf_range(34.0, 62.0)
		var ry: float = r.y + 6.0
		_poly(n, PackedVector2Array([
			Vector2(r.x - 4, ry), Vector2(r.x + rw * 0.5, ry - 12), Vector2(r.x + rw + 4, ry),
			Vector2(r.x + rw, ry + 20), Vector2(r.x, ry + 20)]), NEAR.lightened(0.035))
		n.draw_rect(Rect2(roundf(r.x) - 4, roundf(ry), roundf(rw) + 8, 1), NEAR.lightened(0.09))
