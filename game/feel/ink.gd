extends RefCounted
## 甩出去的墨（12-22 新手感）：砍中的那一格，墨从敌人身上顺着刀走的方向甩成几根丝，0.2 秒里越拉越长、断成墨点落地。
## 是敌人身上的墨，不是刀光：刀本身什么都不加。油画的敌人（foe_view / crane_view）和像素的落壁影共用，单位都是米。

const N: int = 7                                # 一根丝几个点
const COUNT: Array = [0, 1, 3, 5]               # 几根：轻刀、重刀、砍死
const DOTS: Array = [0, 7, 14, 22]              # 另外散开几粒
const SPEED: Array = [0.0, 5.0, 8.0, 9.5]       # 丝头飞多快（米/秒），丝尾只有它的四分之一，所以会拉长
const WIDTH: Array = [0.0, 0.013, 0.022, 0.028] # 最粗的地方多粗（米）
const FAN: Array = [0.0, 0.0, 0.30, 0.55]       # 几根丝之间张开多少（弧度）

var threads: Array = []
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


## at：砍在哪（米，高朝上），v：刀往哪边走，power：1 轻刀、2 重刀、3 砍死。返回一开始就散开的墨点 [位置, 速度, 半径, 活多久]。
func throw(at: Vector2, v: Vector2, power: int) -> Array:
	var dir: Vector2 = v.normalized()
	var many: int = COUNT[power]
	for i: int in range(many):
		var a: float = 0.0 if many == 1 else (float(i) / float(many - 1) - 0.5) * FAN[power]
		a += _rng.randf_range(-0.08, 0.08)
		var fast: float = SPEED[power] * _rng.randf_range(0.7, 1.0) * (1.0 - absf(a) * 0.5)
		var bow: float = _rng.randf_range(-0.35, 0.35)          # 丝自己带一点弯
		var p: Array = []
		var s: Array = []
		for k: int in range(N):
			var u: float = float(k) / float(N - 1)
			p.append(at + dir * (0.10 * u - 0.05))
			s.append(dir.rotated(a + bow * (u - 0.5)) * fast * lerpf(0.25, 1.0, u) + Vector2(0.0, 0.4))
		threads.append({"p": p, "v": s, "w": float(WIDTH[power]) * _rng.randf_range(0.65, 1.0), "age": 0.0, "life": _rng.randf_range(0.13, 0.22)})
	var out: Array = []
	for i: int in range(int(DOTS[power])):
		var w: Vector2 = dir.rotated(_rng.randf_range(-0.9, 0.9)) * SPEED[power] * _rng.randf_range(0.12, 0.55)
		out.append([at + Vector2(_rng.randf_range(-0.08, 0.08), _rng.randf_range(-0.08, 0.08)), w + Vector2(0.0, 0.6),
			_rng.randf_range(0.006, 0.010 + float(WIDTH[power]) * 0.45), _rng.randf_range(0.5, 1.1)])
	return out


## 过一帧。返回这一帧断开的丝变成的墨点（同上）。
func tick(delta: float) -> Array:
	var out: Array = []
	for t: Dictionary in threads:
		t["age"] += delta
		var p: Array = t["p"]
		var v: Array = t["v"]
		for k: int in range(N):
			v[k] += Vector2(0.0, -9.8 * delta)
			p[k] += v[k] * delta
			if p[k].y < 0.0:
				t["age"] = t["life"]
		if float(t["age"]) >= float(t["life"]):
			for k: int in range(N):
				if k % 2 == 1 or k == N - 1:
					out.append([p[k], v[k] * _rng.randf_range(0.75, 1.0), float(t["w"]) * _rng.randf_range(0.35, 0.8), _rng.randf_range(0.5, 1.0)])
	threads = threads.filter(func(t: Dictionary) -> bool: return float(t["age"]) < float(t["life"]))
	return out


## 画一根丝：两头尖、中间粗，越拉越细。to_px 把米换成画布上的位置，ppm 是一米多少像素。
func draw(on: CanvasItem, to_px: Callable, ppm: float, col: Color, min_w: float = 0.8) -> void:
	for t: Dictionary in threads:
		var u1: float = clampf(float(t["age"]) / float(t["life"]), 0.0, 1.0)
		var pts: Array = []
		for q: Vector2 in t["p"]:
			pts.append(to_px.call(q))
		for k: int in range(N - 1):
			var a: Vector2 = pts[k]
			var b: Vector2 = pts[k + 1]
			if a.distance_to(b) < 0.05:
				continue
			var n: Vector2 = (b - a).normalized().orthogonal()
			var wa: float = maxf(_w(t, k, u1) * ppm, min_w * 0.5)
			var wb: float = maxf(_w(t, k + 1, u1) * ppm, min_w * 0.5)
			on.draw_primitive(PackedVector2Array([a + n * wa, b + n * wb, b - n * wb, a - n * wa]), PackedColorArray([col, col, col, col]), PackedVector2Array())


func _w(t: Dictionary, k: int, u1: float) -> float:
	var u: float = float(k) / float(N - 1)
	return float(t["w"]) * sin(PI * clampf(0.06 + pow(u, 1.5) * 0.9, 0.0, 1.0)) * lerpf(1.0, 0.55, u1)
