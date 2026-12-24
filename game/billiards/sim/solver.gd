extends RefCounted
## 台球求解器：直接用公式算出“下一件事什么时候发生”，跳到那一刻处理，再算下一件，一直到全停稳。
## 不按固定的小步子往前挪，所以满力开球也不会穿过球、穿过库边。同样的球、同样的一杆，每次算出来一模一样。
##
## 移植并改写自 pooltool（作者 Evan Kiefl 等，Apache 2.0，许可证在 第三方许可证/）。改过的地方：
##   - Python 换成 GDScript；球全程贴着台面走，没有跳球、飞出台；
##   - 四次方程不求全部根，只找头一个“从外面碰上去”的根；
##   - 加了几个能调的强度：带偏（throw）、加塞（english）、高低杆（follow）；库边两套公式留着，一键换；
##   - 贴在一起的一堆球相碰，照同时受力算（见 _hit_huddle），开球才炸得散；
##   - 让点偏移（squirt）没做。
## 公式出处：球碰球 = Alciatore（Dr. Dave）的摩擦曲线；一堆球同时相碰 = Hertz 接触加 Tsuji 1992 的阻尼；
## 库边 = Mathavan 2010，或 Stronge 的带弹性碰撞。
##
## 用法：set_balls() 摆球 → strike() 出杆 → run() 一次算完 → pose_at() 按时间取每颗球在哪、转多快。
## 结果是两样东西：events（发生过的事，规则和音效读它）和 track（每颗球一段一段的运动，画面读它）。
## 坐标是球桌坐标（见 table_spec.gd），角速度 z 朝上。全用 64 位小数，别换成 Vector2、Vector3（32 位）。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")

const G: float = 9.81
const R: float = Spec.R
const EPS: float = 1e-12
const MAX_EVENTS: int = 6000                   # 满力开球一两百件；到这个数就是哪里不对了，强行停下
const STEPS: int = 60                          # Mathavan 压进去、弹出来各切多少步

const PART: float = 0.001                       # 两颗球碰完至少分开得这么快（米每秒）。贴在一起慢慢滚的球不这样会没完没了地轻碰

# 贴在一起的一堆球同时相碰（见 _hit_huddle）
const HERTZ_Y: float = 3.05e9                   # 酚醛树脂球有多硬：E / (2 (1 − ν²))，E 约 5.4e9 帕，ν 约 0.34
const HUDDLE_SLOW: float = 0.05                 # 撞得比这还慢（米每秒）就不分是不是一堆，照两颗球算
const HUDDLE_NEAR: float = 0.02                 # 一堆球旁边这么近（米）以内的球，这一下也可能被带到，一起算
const HUDDLE_LONG: float = 0.006                # 这一下最多照实算这么久（秒）
const HUDDLE_FINE: float = 0.18                 # 步子多细：一步是最硬那处接触来回一趟的多少分之一（弧度）

enum { STILL, SPIN, SLIDE, ROLL, DOWN }        # 不动、原地转、滑、滚、进袋了
enum { E_BALL, E_RAIL, E_JAW, E_POCKET, E_STATE }   # 球碰球、吃库、磕袋角、进袋、滑变滚这类

const STRIDE: int = 11                         # track 里一段有几个数：起始时刻、状态、x y、vx vy、ax ay、wx wy wz

var par: Dictionary = Spec.DEFAULT.duplicate()
var n: int = 0
var events: Array = []                         # 每件 {t, kind, a, b, speed, x, y}：a 是球，b 是另一颗球、第几条边或第几个袋，speed 撞得多快，x y 是 a 那时在哪
                                               # 一堆球同一下相碰（_hit_huddle），碰过的每一对各记一件，时刻前后差不到千分之二秒
var track: Array[PackedFloat64Array] = []
var end_time: float = 0.0
var gave_up: bool = false                      # 事情多到不正常，强行停的
var state_count: int = 0                       # 滑变滚、停下这类有几次（对标准答案用）
var huddle_size: int = 99                      # 一堆最多几颗球才照同时受力算，再多就当两颗两颗碰（2 就是全照老办法，对比用）

var x: PackedFloat64Array
var y: PackedFloat64Array
var vx: PackedFloat64Array
var vy: PackedFloat64Array
var wx: PackedFloat64Array
var wy: PackedFloat64Array
var wz: PackedFloat64Array
var state: PackedInt32Array

var _t0: PackedFloat64Array                    # 这颗球的数是哪一刻的：各记各的，被碰到才往前推
var _ax: PackedFloat64Array
var _ay: PackedFloat64Array
var _t_state: PackedFloat64Array               # 什么时候换状态
var _t_table: PackedFloat64Array               # 什么时候碰到库边、袋角、袋口
var _table_kind: PackedInt32Array
var _table_id: PackedInt32Array
var _t_pair: PackedFloat64Array                # 两颗球什么时候碰上

var _lines: Array[PackedFloat64Array] = []     # 起点 x y、方向 x y、长、朝台面的法线 x y、球心离它多近算碰上
var _arcs: Array[PackedFloat64Array] = []      # 圆心 x y、球心离圆心多近算碰上
var _pits: Array[PackedFloat64Array] = []      # 圆心 x y、半径

var _us: float
var _ur: float
var _usp: float
var _eb: float
var _ec: float
var _fc: float
var _m: float
var _kh: float                                 # Hertz 接触：压进去 δ 米，每颗球被推开的加速度是 _kh · δ^1.5
var _kd: float                                 # 接触的阻尼：加速度再加 _kd · δ^0.25 · 靠近的速度，配出 ball_bounce 那么大的弹性


func _init() -> void:
	var rise: float = Spec.NOSE_H - R
	var reach: float = sqrt((R + Spec.NOSE_R) * (R + Spec.NOSE_R) - rise * rise)
	for q: PackedFloat64Array in Spec.rails():
		var dx: float = q[2] - q[0]
		var dy: float = q[3] - q[1]
		var l: float = sqrt(dx * dx + dy * dy)
		var nx: float = -dy / l
		var ny: float = dx / l
		if nx * (q[4] - q[0]) + ny * (q[5] - q[1]) < 0.0:
			nx = -nx
			ny = -ny
		_lines.append(PackedFloat64Array([q[0], q[1], dx / l, dy / l, l, nx, ny, reach]))
	for q: PackedFloat64Array in Spec.jaws():
		_arcs.append(PackedFloat64Array([q[0], q[1], q[2] + reach]))
	for q: PackedFloat64Array in Spec.holes():
		_pits.append(q)


## 摆球。at 是每颗球的 [x, y]；空的（size 0）表示这颗不在台上。
func set_balls(at: Array) -> void:
	n = at.size()
	x = PackedFloat64Array()
	x.resize(n)
	x.fill(0.0)
	y = x.duplicate()
	vx = x.duplicate()
	vy = x.duplicate()
	wx = x.duplicate()
	wy = x.duplicate()
	wz = x.duplicate()
	_t0 = x.duplicate()
	_ax = x.duplicate()
	_ay = x.duplicate()
	_t_state = x.duplicate()
	_t_state.fill(INF)
	_t_table = _t_state.duplicate()
	state = PackedInt32Array()
	state.resize(n)
	state.fill(STILL)
	_table_kind = state.duplicate()
	_table_id = state.duplicate()
	_t_pair = PackedFloat64Array()
	_t_pair.resize(n * n)
	_t_pair.fill(INF)
	events = []
	track = []
	end_time = 0.0
	gave_up = false
	state_count = 0
	for i: int in n:
		var p: PackedFloat64Array = at[i]
		if p.size() < 2:
			state[i] = DOWN
		else:
			x[i] = p[0]
			y[i] = p[1]
		track.append(PackedFloat64Array())
		_note(i)
	_us = par.slide
	_ur = par.roll
	_usp = par.spin * R
	_eb = par.ball_bounce
	_ec = par.rail_bounce
	_fc = par.rail_grip
	_m = par.mass
	_kh = 4.0 / 3.0 * HERTZ_Y * sqrt(0.5 * R) / _m
	var soft: float = log(_eb)
	_kd = 1.017 * sqrt(2.5 * _kh) * absf(soft) / sqrt(soft * soft + PI * PI)    # 1.017：球不会互相拉，掐掉那一点以后补回来的


## 出杆。speed 杆头速度（米每秒），aim 方向（弧度，0 朝 +x，逆时针为正），
## side、up 是打点偏离球心多少个半径（side 正是打左边，up 正是高杆），tilt 抬杆尾的角度（弧度）。
func strike(i: int, speed: float, aim: float, side: float = 0.0, up: float = 0.0, tilt: float = 0.0) -> void:
	side *= par.english
	up *= float(par.get("follow", 1.0))
	var ct: float = cos(tilt)
	var st: float = sin(tilt)
	var deep: float = sqrt(maxf(0.0, 1.0 - side * side - up * up))
	var c: float = (ct * deep - st * up) * R
	var b: float = (st * deep + ct * up) * R
	var a: float = side * R
	var inertia: float = 0.4 * R * R
	var v: float = 2.0 * speed / (1.0 + _m / float(par.cue_mass) + (a * a + b * b * ct * ct + c * c * st * st - 2.0 * b * c * ct * st) / inertia)
	vx[i] = v * ct * cos(aim)
	vy[i] = v * ct * sin(aim)
	var k: float = v / inertia
	var p: float = k * (b * ct - c * st)           # 绕横轴：正是往前滚
	var q: float = k * a * st                      # 绕前后轴：抬了杆尾又加塞才有，弧线就是它带出来的
	wx[i] = -p * sin(aim) - q * cos(aim)
	wy[i] = p * cos(aim) - q * sin(aim)
	wz[i] = -k * a * ct
	_classify(i)
	_note(i)


## 直接给一颗球速度（自检用）
func push(i: int, sx: float, sy: float, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> void:
	vx[i] = sx
	vy[i] = sy
	wx[i] = rx
	wy[i] = ry
	wz[i] = rz
	_classify(i)
	_note(i)


## 一直算到全停稳。only 大于 0 时，碰完第 only 次球就停（瞄准的参考线用）；until 是最多算到第几秒，
## most 是最多往后算几件事（参考线用）。
func run(only: int = 0, until: float = INF, most: int = MAX_EVENTS) -> void:
	for i: int in n:
		_find_table(i)
	for i: int in n:
		for j: int in range(i + 1, n):
			_find_pair(i, j)
	var count: int = 0
	var bumps: int = 0
	var t: float = 0.0
	while true:
		var best: float = INF
		var what: int = -1
		var a: int = -1
		var b: int = -1
		for i: int in n:
			if _t_state[i] < best:
				best = _t_state[i]
				what = 0
				a = i
		for i: int in n:
			if _t_table[i] < best:
				best = _t_table[i]
				what = 1
				a = i
		for i: int in n:
			var row: int = i * n
			for j: int in range(i + 1, n):
				if _t_pair[row + j] < best:
					best = _t_pair[row + j]
					what = 2
					a = i
					b = j
		if what < 0:
			break
		if best > until:
			t = until
			break
		if count >= most and most < MAX_EVENTS:
			break
		count += 1
		if count > MAX_EVENTS:
			gave_up = true
			for i: int in n:
				if state[i] != DOWN:
					_advance(i, t)
					state[i] = STILL
					vx[i] = 0.0
					vy[i] = 0.0
					_note(i)
			break
		t = best
		_advance(a, t)
		match what:
			0:
				state_count += 1
				_next_state(a)
				_plan(a)
				_note(a)
				_refresh(a)
				_log(t, E_STATE, a, state[a], 0.0)
			1:
				_meet_table(a, t)
				_note(a)
				_refresh(a)
			2:
				_advance(b, t)
				var who: PackedInt32Array = _huddle(a, b, t)
				if who.is_empty():
					var hit: float = _hit_ball(a, b)
					_classify(a)
					_classify(b)
					_note(a)
					_note(b)
					_refresh(a)
					_refresh(b)
					_log(t, E_BALL, a, b, hit)
				else:
					_hit_huddle(who, t)
				bumps += 1
				if only > 0 and bumps >= only:
					break
	end_time = t


## 第 i 颗球在 t 时刻的样子：[x, y, vx, vy, wx, wy, wz, 状态]
func pose_at(i: int, t: float) -> PackedFloat64Array:
	var q: PackedFloat64Array = track[i]
	var k: int = q.size() - STRIDE
	while k > 0 and q[k] > t:
		k -= STRIDE
	return pose_in(q, k, t)


## 同上，但段号由调用的人记着（画面一帧一帧往后放，不用每次从头找）
static func pose_in(q: PackedFloat64Array, k: int, t: float) -> PackedFloat64Array:
	var d: float = maxf(0.0, t - q[k])
	var s: int = int(q[k + 1])
	var o: PackedFloat64Array = PackedFloat64Array([q[k + 2], q[k + 3], q[k + 4], q[k + 5], q[k + 8], q[k + 9], q[k + 10], s])
	if s == SLIDE or s == ROLL:
		o[0] += q[k + 4] * d + 0.5 * q[k + 6] * d * d
		o[1] += q[k + 5] * d + 0.5 * q[k + 7] * d * d
		o[2] += q[k + 6] * d
		o[3] += q[k + 7] * d
		if s == SLIDE:
			o[4] += 2.5 / R * q[k + 7] * d
			o[5] -= 2.5 / R * q[k + 6] * d
		else:
			o[4] = -o[3] / R
			o[5] = o[2] / R
	return o


# ───────────── 一颗球自己怎么走 ─────────────

func _note(i: int) -> void:
	track[i].append_array(PackedFloat64Array([_t0[i], state[i], x[i], y[i], vx[i], vy[i], _ax[i], _ay[i], wx[i], wy[i], wz[i]]))


func _classify(i: int) -> void:
	var ux: float = vx[i] - wy[i] * R              # 接触点在台呢上滑得多快
	var uy: float = vy[i] + wx[i] * R
	if ux * ux + uy * uy > EPS * EPS:
		state[i] = SLIDE
	elif vx[i] * vx[i] + vy[i] * vy[i] > EPS * EPS:
		state[i] = ROLL
	elif absf(wz[i]) > EPS:
		state[i] = SPIN
	else:
		state[i] = STILL
	_plan(i)


func _plan(i: int) -> void:
	_ax[i] = 0.0
	_ay[i] = 0.0
	_t_state[i] = INF
	match state[i]:
		SLIDE:
			var ux: float = vx[i] - wy[i] * R
			var uy: float = vy[i] + wx[i] * R
			var u: float = sqrt(ux * ux + uy * uy)
			_ax[i] = -_us * G * ux / u
			_ay[i] = -_us * G * uy / u
			_t_state[i] = _t0[i] + 2.0 * u / (7.0 * _us * G)
		ROLL:
			var v: float = sqrt(vx[i] * vx[i] + vy[i] * vy[i])
			_ax[i] = -_ur * G * vx[i] / v
			_ay[i] = -_ur * G * vy[i] / v
			_t_state[i] = _t0[i] + v / (_ur * G)
		SPIN:
			_t_state[i] = _t0[i] + absf(wz[i]) * 2.0 * R / (5.0 * _usp * G)


func _next_state(i: int) -> void:
	match state[i]:
		SLIDE:
			state[i] = ROLL
			wx[i] = -vy[i] / R
			wy[i] = vx[i] / R
		ROLL:
			vx[i] = 0.0
			vy[i] = 0.0
			wx[i] = 0.0
			wy[i] = 0.0
			state[i] = SPIN if absf(wz[i]) > EPS else STILL
		SPIN:
			wz[i] = 0.0
			state[i] = STILL


func _advance(i: int, t: float) -> void:
	var d: float = t - _t0[i]
	_t0[i] = t
	if d <= 0.0 or state[i] == STILL or state[i] == DOWN:
		return
	if state[i] != SPIN:
		x[i] += vx[i] * d + 0.5 * _ax[i] * d * d
		y[i] += vy[i] * d + 0.5 * _ay[i] * d * d
		vx[i] += _ax[i] * d
		vy[i] += _ay[i] * d
		if state[i] == SLIDE:
			wx[i] += 2.5 / R * _ay[i] * d
			wy[i] -= 2.5 / R * _ax[i] * d
		else:
			wx[i] = -vy[i] / R
			wy[i] = vx[i] / R
	var fade: float = 2.5 * _usp * G / R * d
	wz[i] = 0.0 if absf(wz[i]) <= fade else wz[i] - signf(wz[i]) * fade


# ───────────── 下一件事什么时候来 ─────────────

func _refresh(i: int) -> void:
	_find_table(i)
	for j: int in n:
		if j != i:
			_find_pair(i, j)


func _find_table(i: int) -> void:
	_t_table[i] = INF
	if state[i] != SLIDE and state[i] != ROLL:
		return
	var px: float = x[i]
	var py: float = y[i]
	var sx: float = vx[i]
	var sy: float = vy[i]
	var hx: float = 0.5 * _ax[i]
	var hy: float = 0.5 * _ay[i]
	var best: float = _t_state[i] - _t0[i]
	var far: float = sqrt(sx * sx + sy * sy) * best + sqrt(hx * hx + hy * hy) * best * best
	var kind: int = -1
	var who: int = -1
	for k: int in _lines.size():
		var c: PackedFloat64Array = _lines[k]
		var d: float = (px - c[0]) * c[5] + (py - c[1]) * c[6] - c[7]
		if d > far:
			continue
		var vn: float = sx * c[5] + sy * c[6]
		var an: float = hx * c[5] + hy * c[6]
		var t: float = INF
		if d <= EPS and d > -0.02:             # 已经贴着了：往里去就是现在，往外走再被拉回来就等它掉头
			if vn < -EPS:
				t = 0.0
			elif an < 0.0 and vn >= 0.0 and d > -1e-7:
				t = -vn / an                   # 从中袋口里斜着出来的球（球心在边线后头）不算贴着，走下面老老实实求根
		if t == INF:
			for r: float in _quad(an, vn, d, best):
				if vn + 2.0 * an * r < 0.0:
					t = r
					break
		if t < best:
			var s: float = (px + sx * t + hx * t * t - c[0]) * c[2] + (py + sy * t + hy * t * t - c[1]) * c[3]
			if s >= 0.0 and s <= c[4]:
				best = t
				kind = E_RAIL
				who = k
	for k: int in _arcs.size():
		var c: PackedFloat64Array = _arcs[k]
		var t: float = _ring(px - c[0], py - c[1], sx, sy, hx, hy, c[2], best, far)
		if t < best:
			best = t
			kind = E_JAW
			who = k
	for k: int in _pits.size():
		var c: PackedFloat64Array = _pits[k]
		var t: float = _ring(px - c[0], py - c[1], sx, sy, hx, hy, c[2], best, far)
		if t < best:
			best = t
			kind = E_POCKET
			who = k
	if who >= 0:
		_t_table[i] = _t0[i] + best
		_table_kind[i] = kind
		_table_id[i] = who


func _find_pair(i: int, j: int) -> void:
	var t: float = INF
	var mi: bool = state[i] == SLIDE or state[i] == ROLL
	var mj: bool = state[j] == SLIDE or state[j] == ROLL
	if state[i] != DOWN and state[j] != DOWN and (mi or mj):
		var now: float = maxf(_t0[i], _t0[j])
		var a: float = now - _t0[i]
		var b: float = now - _t0[j]
		var span: float = minf(_t_state[i] if mi else INF, _t_state[j] if mj else INF) - now
		if span > 0.0:
			var dx: float = x[j] + vx[j] * b + 0.5 * _ax[j] * b * b - x[i] - vx[i] * a - 0.5 * _ax[i] * a * a
			var dy: float = y[j] + vy[j] * b + 0.5 * _ay[j] * b * b - y[i] - vy[i] * a - 0.5 * _ay[i] * a * a
			var sx: float = vx[j] + _ax[j] * b - vx[i] - _ax[i] * a
			var sy: float = vy[j] + _ay[j] * b - vy[i] - _ay[i] * a
			var hx: float = 0.5 * (_ax[j] - _ax[i])
			var hy: float = 0.5 * (_ay[j] - _ay[i])
			var far: float = sqrt(sx * sx + sy * sy) * span + sqrt(hx * hx + hy * hy) * span * span
			t = now + _ring(dx, dy, sx, sy, hx, hy, 2.0 * R, span, far)
	_t_pair[mini(i, j) * n + maxi(i, j)] = t


## 走着的点什么时候从外面碰到半径 r 的圆；span 之内碰不到就是 INF
func _ring(dx: float, dy: float, sx: float, sy: float, hx: float, hy: float, r: float, span: float, far: float) -> float:
	var q: float = dx * dx + dy * dy
	if q > (r + far) * (r + far):
		return INF
	return _first_down(hx * hx + hy * hy, 2.0 * (hx * sx + hy * sy), sx * sx + sy * sy + 2.0 * (hx * dx + hy * dy), 2.0 * (sx * dx + sy * dy), q - r * r, span)


## 四次式在 (0, span) 里头一次由正变负的地方。先按拐点切成几段单调的，再在变号的那段里逼近。
func _first_down(c4: float, c3: float, c2: float, c1: float, c0: float, span: float) -> float:
	var cuts: PackedFloat64Array = PackedFloat64Array([0.0])
	var bends: PackedFloat64Array = PackedFloat64Array([0.0])
	bends.append_array(_quad(12.0 * c4, 6.0 * c3, 2.0 * c2, span))
	bends.append(span)
	for k: int in bends.size() - 1:
		var a: float = bends[k]
		var b: float = bends[k + 1]
		var fa: float = ((4.0 * c4 * a + 3.0 * c3) * a + 2.0 * c2) * a + c1
		var fb: float = ((4.0 * c4 * b + 3.0 * c3) * b + 2.0 * c2) * b + c1
		if (fa < 0.0) != (fb < 0.0):
			for _i: int in 60:
				var h: float = 0.5 * (a + b)
				var fh: float = ((4.0 * c4 * h + 3.0 * c3) * h + 2.0 * c2) * h + c1
				if (fh < 0.0) == (fa < 0.0):
					a = h
				else:
					b = h
				if b - a < 1e-13:
					break
			cuts.append(0.5 * (a + b))
	cuts.append(span)
	for k: int in cuts.size() - 1:
		var a: float = cuts[k]
		var b: float = cuts[k + 1]
		var fa: float = (((c4 * a + c3) * a + c2) * a + c1) * a + c0
		var fb: float = (((c4 * b + c3) * b + c2) * b + c1) * b + c0
		if k == 0 and fa <= 0.0 and c1 < 0.0:
			return 0.0
		if fa > 0.0 and fb <= 0.0:
			var p: float = a
			for _i: int in 80:
				var f: float = (((c4 * p + c3) * p + c2) * p + c1) * p + c0
				if f > 0.0:
					a = p
				else:
					b = p
				var g: float = ((4.0 * c4 * p + 3.0 * c3) * p + 2.0 * c2) * p + c1
				var q: float = p - f / g if g != 0.0 else 0.5 * (a + b)
				if q <= a or q >= b:
					q = 0.5 * (a + b)
				if absf(q - p) < 1e-15 * (1.0 + p) or b - a < 1e-15:
					break
				p = q
			return p
	return INF


## 二次式在 (0, span) 里的根，从小到大
func _quad(a: float, b: float, c: float, span: float) -> PackedFloat64Array:
	var out: PackedFloat64Array = PackedFloat64Array()
	if absf(a) < 1e-300:
		if b != 0.0 and -c / b > 0.0 and -c / b < span:
			out.append(-c / b)
		return out
	var d: float = b * b - 4.0 * a * c
	if d <= 0.0:
		return out
	var q: float = -0.5 * (b + (sqrt(d) if b >= 0.0 else -sqrt(d)))
	var r1: float = q / a
	var r2: float = c / q if q != 0.0 else 0.0
	if r1 > 0.0 and r1 < span:
		out.append(r1)
	if r2 > 0.0 and r2 < span:
		out.append(r2)
	if out.size() == 2 and out[0] > out[1]:
		out.reverse()
	return out


# ───────────── 碰上了怎么办 ─────────────

func _hit_ball(i: int, j: int) -> float:
	_open_gap(i, j)
	var nx: float = x[j] - x[i]
	var ny: float = y[j] - y[i]
	var l: float = sqrt(nx * nx + ny * ny)
	nx /= l
	ny /= l
	var tx: float = -ny
	var ty: float = nx
	var close: float = (vx[i] - vx[j]) * nx + (vy[i] - vy[j]) * ny
	# 接触点上两颗球横着、竖着蹭得多快
	var side: float = (vx[i] - vx[j]) * tx + (vy[i] - vy[j]) * ty + R * (wz[i] + wz[j])
	var lift: float = -R * (wx[i] * tx + wy[i] * ty + wx[j] * tx + wy[j] * ty)
	var rub: float = sqrt(side * side + lift * lift)
	var push_n: float = 0.5 * (close + maxf(_eb * close, PART))
	var push_t: float = 0.0
	var push_z: float = 0.0
	if rub > EPS:
		var grip: float = (9.951e-3 + 0.108 * exp(-1.088 * rub)) * float(par.throw)
		var f: float = minf(grip * push_n, rub / 7.0)      # 一直在蹭，或者蹭到不蹭为止
		push_t = -f * side / rub
		push_z = -f * lift / rub
	vx[i] += -push_n * nx + push_t * tx
	vy[i] += -push_n * ny + push_t * ty
	vx[j] += push_n * nx - push_t * tx
	vy[j] += push_n * ny - push_t * ty
	var q: float = 2.5 / R
	wz[i] += q * push_t
	wz[j] += q * push_t
	wx[i] -= q * push_z * tx
	wy[i] -= q * push_z * ty
	wx[j] -= q * push_z * tx
	wy[j] -= q * push_z * ty
	return close


## 碰上的两颗球之间留一微米的缝，下一次才算得清。顺着来路退回去一点点；退不出来（擦边、几乎同速）就沿两球连线推开。
func _open_gap(i: int, j: int) -> void:
	const GAP: float = 1e-6
	var want: float = 2.0 * R + GAP
	var dx: float = x[j] - x[i]
	var dy: float = y[j] - y[i]
	var sx: float = vx[j] - vx[i]
	var sy: float = vy[j] - vy[i]
	var a: float = sx * sx + sy * sy
	var b: float = 2.0 * (dx * sx + dy * sy)
	var c: float = dx * dx + dy * dy - want * want
	var d: float = b * b - 4.0 * a * c
	if a > 0.0 and d >= 0.0:
		var q: float = -0.5 * (b + (sqrt(d) if b >= 0.0 else -sqrt(d)))
		var t: float = c / q if q != 0.0 else 0.0      # 离现在最近的那个根
		var fast: float = sqrt(maxf(vx[i] * vx[i] + vy[i] * vy[i], vx[j] * vx[j] + vy[j] * vy[j]))
		if absf(t) * fast <= 5.0 * GAP:
			x[i] += t * vx[i]
			y[i] += t * vy[i]
			x[j] += t * vx[j]
			y[j] += t * vy[j]
			return
	var l: float = sqrt(dx * dx + dy * dy)
	var k: float = 0.5 * (want - l) / l
	x[i] -= k * dx
	y[i] -= k * dy
	x[j] += k * dx
	y[j] += k * dy


# ───────────── 贴在一起的一堆球同时相碰 ─────────────
# 两颗球相碰，接触只有万分之几秒，最多压进去一毫米上下。球堆里球和球贴着，这点工夫、这点距离够把力传给隔壁，
# 所以一堆球是同时受力的：照两颗两颗先后碰来算，力只顺着两三条线传下去，中间的球不动，开球炸不散。
# 这里把这一小段时间照实一步一步算出来：
#   - 压着的两颗球互相推开的力用 Hertz 公式（压进去 δ，力 ∝ δ^1.5），
#     再加一项阻尼（Tsuji 1992），配出来的弹性正好是 ball_bounce，和撞得多快没关系；
#   - 摩擦和两颗球相碰用同一条曲线（Alciatore），蹭到不蹭为止；
#   - 这一下里台呢的摩擦、库边都不管（不到千分之几秒，差不出什么）。
# 算完把这堆球的位置、速度、转速写回去，时刻不动（这一下里球最多挪了几毫米）。
# 只有两颗球的时候它和 _hit_ball 算出来几乎一样（弹性一样，目标球方向差不到 0.2 度），所以两颗球还走又快又是照实测调过的 _hit_ball。

## 从刚碰上的 a、b 出发，把这一下够得着的球都找出来。只有它俩，或者撞得太慢，回空的。
## 头两个是 a、b；后面先是连成一堆的，再是旁边可能被带到的。
func _huddle(a: int, b: int, t: float) -> PackedInt32Array:
	var who: PackedInt32Array = PackedInt32Array()
	if huddle_size < 3:
		return who
	var nx: float = x[b] - x[a]
	var ny: float = y[b] - y[a]
	var close: float = ((vx[a] - vx[b]) * nx + (vy[a] - vy[b]) * ny) / sqrt(nx * nx + ny * ny)
	if close < HUDDLE_SLOW:
		return who
	# a、b 接触的这点工夫里，被推的那颗最多往前挪 1.47 个“压进去的深度”：缝比这小的邻居会跟着一起受力
	var reach: float = 1.5 * pow(0.625 * close * close / _kh, 0.4) + 2e-6
	var lim: float = (2.0 * R + reach) * (2.0 * R + reach)
	var seen: PackedByteArray = PackedByteArray()
	seen.resize(n)
	seen[a] = 1
	seen[b] = 1
	who.append(a)
	who.append(b)
	for j: int in n:                               # 走着的球先推到这一刻，位置才对
		if seen[j] == 0 and state[j] != DOWN:
			_advance(j, t)
	var k: int = 0
	while k < who.size():
		var i: int = who[k]
		k += 1
		for j: int in n:
			if seen[j] != 0 or state[j] == DOWN:
				continue
			var dx: float = x[j] - x[i]
			var dy: float = y[j] - y[i]
			if dx * dx + dy * dy < lim:
				seen[j] = 1
				who.append(j)
	if who.size() < 3 or who.size() > huddle_size:
		return PackedInt32Array()
	lim = (2.0 * R + HUDDLE_NEAR) * (2.0 * R + HUDDLE_NEAR)
	var core: int = who.size()
	for j: int in n:
		if seen[j] != 0 or state[j] == DOWN:
			continue
		for c: int in core:
			var dx: float = x[j] - x[who[c]]
			var dy: float = y[j] - y[who[c]]
			if dx * dx + dy * dy < lim:
				who.append(j)
				break
	return who


## 把 who 这堆球从 t 这一刻起照实算到谁也不压着谁，写回去，记下碰过的每一对。
func _hit_huddle(who: PackedInt32Array, t: float) -> void:
	var m: int = who.size()
	var px: PackedFloat64Array = PackedFloat64Array()
	px.resize(m)
	var py: PackedFloat64Array = px.duplicate()
	var qx: PackedFloat64Array = px.duplicate()    # 速度
	var qy: PackedFloat64Array = px.duplicate()
	var sx: PackedFloat64Array = px.duplicate()    # 转速
	var sy: PackedFloat64Array = px.duplicate()
	var sz: PackedFloat64Array = px.duplicate()
	var ax: PackedFloat64Array = px.duplicate()    # 这一步里速度、转速各变多少
	var ay: PackedFloat64Array = px.duplicate()
	var bx: PackedFloat64Array = px.duplicate()
	var by: PackedFloat64Array = px.duplicate()
	var bz: PackedFloat64Array = px.duplicate()
	var hot: PackedByteArray = PackedByteArray()   # 这颗球这一下里被碰到没有
	hot.resize(m)
	var fast: float = 0.0
	for k: int in m:
		var i: int = who[k]
		_advance(i, t)                             # 停着的球也要把钟拨到这一刻
		px[k] = x[i]
		py[k] = y[i]
		qx[k] = vx[i]
		qy[k] = vy[i]
		sx[k] = wx[i]
		sy[k] = wy[i]
		sz[k] = wz[i]
		fast = maxf(fast, vx[i] * vx[i] + vy[i] * vy[i])
	fast = sqrt(fast)
	var pa: PackedInt32Array = PackedInt32Array()  # 碰得着的每一对（在 who 里排第几）
	var pb: PackedInt32Array = PackedInt32Array()
	var push: PackedFloat64Array = PackedFloat64Array()    # 这一对一共互相推了多少（每千克的冲量）
	var slip: PackedFloat64Array = PackedFloat64Array()    # 这一对蹭得最快的时候有多快
	var born: PackedFloat64Array = PackedFloat64Array()    # 这一对是这一下开始后第几秒压上的
	var known: Dictionary = {}
	var live: PackedInt32Array = PackedInt32Array()        # 现在够得着的那些对
	var d2: float = 4.0 * R * R
	var near2: float = (2.0 * R + HUDDLE_NEAR) * (2.0 * R + HUDDLE_NEAR)
	var kh: float = _kh
	var kd: float = _kd
	var grip: float = float(par.throw)
	var q: float = 2.5 / R
	var clock: float = 0.0
	var roam: float = INF                          # 上回列名单以后，两颗球最多又凑近了多少
	var deep: float = 0.0
	for _step: int in 6000:
		if roam > 0.5 * HUDDLE_NEAR:
			roam = 0.0
			live.clear()
			for i: int in m:
				for j: int in range(i + 1, m):
					var dx: float = px[j] - px[i]
					var dy: float = py[j] - py[i]
					if dx * dx + dy * dy < near2:
						var key: int = i * m + j
						if not known.has(key):
							known[key] = pa.size()
							pa.append(i)
							pb.append(j)
							push.append(0.0)
							slip.append(0.0)
							born.append(0.0)
						live.append(int(known[key]))
		# 步子照最硬的那处接触定：已经压得多深，或者照现在最快的球撞上去会压多深
		var stiff: float = maxf(maxf(deep, pow(0.625 * fast * fast / kh, 0.4)), 1e-7)
		var dt: float = minf(HUDDLE_FINE / sqrt(6.0 * kh * sqrt(stiff)), 4e-5)
		ax.fill(0.0)
		ay.fill(0.0)
		bx.fill(0.0)
		by.fill(0.0)
		bz.fill(0.0)
		deep = 0.0
		var busy: bool = false
		for c: int in live:
			var i: int = pa[c]
			var j: int = pb[c]
			var dx: float = px[j] - px[i]
			var dy: float = py[j] - py[i]
			var l2: float = dx * dx + dy * dy
			if l2 >= d2:
				continue
			busy = true
			var l: float = sqrt(l2)
			var dep: float = 2.0 * R - l
			if dep > deep:
				deep = dep
			var nx: float = dx / l
			var ny: float = dy / l
			var rx: float = qx[i] - qx[j]
			var ry: float = qy[i] - qy[j]
			var root: float = sqrt(dep)
			var dn: float = (kh * dep * root + kd * sqrt(root) * (rx * nx + ry * ny)) * dt
			if dn <= 0.0:                          # 快分开的时候阻尼会算出“拉”的力，球不会互相拉
				continue
			if push[c] == 0.0 and c > 0:           # 引出这一下的那一对（排第 0）就记在这一刻
				born[c] = clock
			push[c] += dn
			hot[i] = 1
			hot[j] = 1
			var side: float = ry * nx - rx * ny + R * (sz[i] + sz[j])
			var lift: float = R * ((sx[i] + sx[j]) * ny - (sy[i] + sy[j]) * nx)
			var rub: float = sqrt(side * side + lift * lift)
			var ft: float = 0.0
			var fz: float = 0.0
			if rub > 1e-9:
				if rub > slip[c]:
					slip[c] = rub
				var f: float = minf((9.951e-3 + 0.108 * exp(-1.088 * slip[c])) * grip * dn, rub / 7.0)
				ft = -f * side / rub
				fz = -f * lift / rub
			var cx: float = dn * nx + ft * ny      # j 这一步速度变多少；i 正好相反
			var cy: float = dn * ny - ft * nx
			ax[i] -= cx
			ay[i] -= cy
			ax[j] += cx
			ay[j] += cy
			bz[i] += q * ft
			bz[j] += q * ft
			bx[i] += q * fz * ny
			by[i] -= q * fz * nx
			bx[j] += q * fz * ny
			by[j] -= q * fz * nx
		var top: float = 0.0
		for k: int in m:
			var ux: float = qx[k] + ax[k]
			var uy: float = qy[k] + ay[k]
			qx[k] = ux
			qy[k] = uy
			sx[k] += bx[k]
			sy[k] += by[k]
			sz[k] += bz[k]
			px[k] += ux * dt
			py[k] += uy * dt
			var u2: float = ux * ux + uy * uy
			if u2 > top:
				top = u2
		fast = sqrt(top)
		clock += dt
		roam += 2.0 * fast * dt
		if clock > HUDDLE_LONG:
			break
		if not busy:
			# 谁也不压着谁了。马上（万分之一秒里）又有哪一对要碰上就接着算，不然到此为止
			var soon: bool = false
			for c: int in live:
				var i: int = pa[c]
				var j: int = pb[c]
				var dx: float = px[j] - px[i]
				var dy: float = py[j] - py[i]
				var l: float = sqrt(dx * dx + dy * dy)
				var gap: float = l - 2.0 * R
				var near: float = ((qx[i] - qx[j]) * dx + (qy[i] - qy[j]) * dy) / l
				if gap <= 0.0 or (near > 0.0 and gap < near * 1e-4):
					soon = true
					break
			if not soon:
				break
	# 还叠着、贴死的两颗沿连线推开到留一微米的缝，后面一件一件的事才算得清
	for _pass: int in 3:
		var moved: bool = false
		for c: int in live:
			var i: int = pa[c]
			var j: int = pb[c]
			var dx: float = px[j] - px[i]
			var dy: float = py[j] - py[i]
			var l: float = sqrt(dx * dx + dy * dy)
			if l < 2.0 * R + 1e-6:
				var k: float = 0.5 * (2.0 * R + 1e-6 - l) / l
				px[i] -= k * dx
				py[i] -= k * dy
				px[j] += k * dx
				py[j] += k * dy
				moved = true
		if not moved:
			break
	for k: int in m:
		if hot[k] == 0:
			continue
		var i: int = who[k]
		x[i] = px[k]
		y[i] = py[k]
		vx[i] = qx[k]
		vy[i] = qy[k]
		wx[i] = sx[k]
		wy[i] = sy[k]
		wz[i] = sz[k]
		_classify(i)
		_note(i)
	var done: PackedByteArray = PackedByteArray()
	done.resize(n)
	for k: int in m:
		if hot[k] == 0:
			continue
		var i: int = who[k]
		_find_table(i)
		for j: int in n:
			if j != i and done[j] == 0:
				_find_pair(i, j)
		done[i] = 1
	# 碰过的每一对各记一件，按谁先压上排：头一件是引出这一下的那一对（规则看“先碰到哪颗”就看它）。
	# 时刻照实记，前后差不到千分之二秒，声音才是一串脆响而不是叠成一声
	var order: Array[int] = []
	for c: int in push.size():
		if push[c] > 0.0:
			order.append(c)
	order.sort_custom(func(c1: int, c2: int) -> bool: return born[c1] < born[c2] or (born[c1] == born[c2] and c1 < c2))
	for c: int in order:
		var i: int = mini(who[pa[c]], who[pb[c]])
		var j: int = maxi(who[pa[c]], who[pb[c]])
		# speed 换成“相当于两颗球以多快相碰”
		events.append({"t": t + born[c], "kind": E_BALL, "a": i, "b": j, "speed": 2.0 * push[c] / (1.0 + _eb), "x": x[i], "y": y[i]})


func _meet_table(i: int, t: float) -> void:
	var kind: int = _table_kind[i]
	var id: int = _table_id[i]
	var speed: float = 0.0
	match kind:
		E_RAIL:
			var c: PackedFloat64Array = _lines[id]
			speed = -(vx[i] * c[5] + vy[i] * c[6])
			_hit_rail(i, c[5], c[6])
			_classify(i)
		E_JAW:
			var dx: float = x[i] - _arcs[id][0]
			var dy: float = y[i] - _arcs[id][1]
			var l: float = sqrt(dx * dx + dy * dy)
			speed = -(vx[i] * dx + vy[i] * dy) / l
			_hit_rail(i, dx / l, dy / l)
			_classify(i)
		E_POCKET:
			speed = sqrt(vx[i] * vx[i] + vy[i] * vy[i])
			state[i] = DOWN                        # 位置和速度留着：画面拿它接着演滚进袋里
			_ax[i] = 0.0
			_ay[i] = 0.0
			_t_state[i] = INF
	_log(t, kind, i, id, speed)


func _log(t: float, kind: int, a: int, b: int, speed: float) -> void:
	events.append({"t": t, "kind": kind, "a": a, "b": b, "speed": speed, "x": x[a], "y": y[a]})


## (nx, ny) 从库边指向台面里。换到库边自己的坐标算：第一个轴顺着库，第二个轴朝库里。
func _hit_rail(i: int, nx: float, ny: float) -> void:
	var ix: float = -nx
	var iy: float = -ny
	var tx: float = iy
	var ty: float = -ix
	var a: float = vx[i] * tx + vy[i] * ty
	var b: float = vx[i] * ix + vy[i] * iy
	var c: float = wx[i] * tx + wy[i] * ty
	var d: float = wx[i] * ix + wy[i] * iy
	var o: PackedFloat64Array = _stronge(a, b, c, d, wz[i]) if int(par.rail_model) == 1 else _mathavan(a, b, c, d, wz[i])
	vx[i] = o[0] * tx + o[1] * ix
	vy[i] = o[0] * ty + o[1] * iy
	wx[i] = o[2] * tx + o[3] * ix
	wy[i] = o[2] * ty + o[3] * iy
	wz[i] = o[4]


## Mathavan 2010：压进去再弹出来，一小步一小步加冲量，库嘴和台呢两处摩擦都算。
## 原来是欧拉法，这里每步先试走半步再走一整步，步数少一大半，误差反而更小。
func _mathavan(a: float, b: float, c: float, d: float, e: float) -> PackedFloat64Array:
	var st: float = (Spec.NOSE_H - R) / R
	var ct: float = sqrt(1.0 - st * st)
	var f: float = 2.5 / (_m * R)
	var work: float = 0.0
	var goal: float = INF
	var back: bool = false
	var step: float = _m * b / STEPS
	var slow_nose: float = 3.5 * _fc / _m * step       # 一小步的摩擦最多能改掉多少“蹭”
	var press: float = _us * st / _m * step
	for _k: int in STEPS * 24:
		var a1: float = a
		var b1: float = b
		var c1: float = c
		var d1: float = d
		var e1: float = e
		var ga: float = 0.0
		var gb: float = 0.0
		var gc: float = 0.0
		var gd: float = 0.0
		var ge: float = 0.0
		for half: int in 2:
			if half == 1:
				var h: float = 0.5 * step
				a1 = a + ga * h
				b1 = b + gb * h
				c1 = c + gc * h
				d1 = d + gd * h
				e1 = e + ge * h
			var bed_x: float = a1 - d1 * R                         # 球在台呢上蹭得多快
			var bed_y: float = b1 + c1 * R
			var s: float = maxf(sqrt(bed_x * bed_x + bed_y * bed_y), 3.5 * press)
			var cb: float = bed_x / s
			var sb: float = bed_y / s
			var nose_x: float = a1 + d1 * R * st - e1 * R * ct     # 球在库嘴上蹭得多快
			var nose_y: float = -b1 * st + c1 * R
			# 先当它不再打滑，算要多大的摩擦才拉得住；拉不住（比 1 大）才是真的在蹭。
			# 不这么算，快停住的时候会在“往左蹭、往右蹭”之间来回跳，步子得切得很细才准。
			var ca: float = (nose_x + (2.5 * st - 1.0) * cb * press) / slow_nose
			var sa: float = (nose_y + st * ct * step / _m + (st - 2.5) * sb * press) / (slow_nose * (2.5 + st * st + (2.5 - st) * ct * _us * sb) / 3.5)
			s = sqrt(ca * ca + sa * sa)
			if s > 1.0:
				var fast: float = sqrt(nose_x * nose_x + nose_y * nose_y)
				ca = nose_x / fast if fast > slow_nose else ca / s
				sa = nose_y / fast if fast > slow_nose else sa / s
			var bed: float = _us * (st + _fc * sa * ct)            # 库嘴把球往下压，台呢跟着多出一份摩擦
			ga = -(_fc * ca + cb * bed) / _m
			gb = -(ct - _fc * st * sa + sb * bed) / _m
			gc = -f * (_fc * sa + sb * bed)
			gd = -f * (_fc * ca * st - cb * bed)
			ge = f * _fc * ca * ct
		var h1: float = step
		var last: bool = false
		if not back and b + gb * step <= 0.0:                      # 压到底了
			h1 = -b / gb
			last = true
		var more: float = h1 * absf(b + 0.5 * gb * h1) * ct
		if back and work + more >= goal:                           # 弹回来的功够数了
			h1 = (sqrt(b * b - 2.0 * gb * (goal - work) / ct) + b) / -gb
			last = true
		a += ga * h1
		b += gb * h1
		c += gc * h1
		d += gd * h1
		e += ge * h1
		work += more
		if last:
			if back:
				break
			back = true
			goal = _ec * _ec * work
			work = 0.0
			b = minf(b, 0.0)
	return PackedFloat64Array([a, b, c, d, e])


## Stronge：库边当成横竖都有弹性的一团，顺塞、反塞分得更开。横竖弹性的频率比 1.8，照 pooltool。
func _stronge(a: float, b: float, c: float, d: float, e: float) -> PackedFloat64Array:
	var nz: float = -(Spec.NOSE_H - R) / (R + Spec.NOSE_R)
	var ny: float = -sqrt(1.0 - nz * nz)
	var px: float = a - R * (d * nz - e * ny)
	var py: float = b + R * c * nz
	var pz: float = -R * c * ny
	var vn: float = py * ny + pz * nz
	if vn >= 0.0:
		return PackedFloat64Array([a, b, c, d, e])
	py -= vn * ny
	pz -= vn * nz
	var vt: float = sqrt(px * px + py * py + pz * pz)
	var tx: float = 0.0
	var ty: float = 0.0
	var tz: float = 0.0
	if vt > 1e-14:
		tx = -px / vt
		ty = -py / vt
		tz = -pz / vt
	var gain: float = (_stronge_slip(-vt, vn) + vt) / 3.5
	var dn: float = -(1.0 + _ec) * vn
	a += gain * tx
	b += dn * ny + gain * ty
	var k: float = 2.5 / R * gain
	c -= k * (ny * tz - nz * ty)
	d -= k * nz * tx
	e += k * ny * tx
	return PackedFloat64Array([a, b, c, d, e])


## 弹完以后接触点还横着滑多快
func _stronge_slip(vt: float, vn: float) -> float:
	const BETA: float = 3.5
	const OMEGA: float = 1.8
	var eta: float = BETA / (OMEGA * OMEGA)
	var r: float = vt / vn
	var tc: float = PI / 2.0
	var tf: float = (1.0 + _ec) * tc
	var shift: float = tc * (1.0 - 1.0 / _ec)
	if r > _fc * ((1.0 + _ec) * BETA - eta / _ec):
		return vt - _fc * vn * BETA * (1.0 + _ec)
	var u0: float = 0.0
	var v0: float = vt
	var ts: float = 0.0
	if r >= _fc * eta:
		if r <= _fc * BETA:
			ts = acos(clampf((r / _fc - BETA) / (eta - BETA), -1.0, 1.0))
		else:
			ts = (acos(clampf((r / _fc - BETA) / (eta / _ec - _ec * BETA), -1.0, 1.0)) - shift) * _ec
		if ts <= tc:
			u0 = -_fc * vn * eta * sin(ts)
			v0 = vt - _fc * BETA * vn * (1.0 - cos(ts))
		else:
			u0 = -_fc * vn * eta * sin(ts / _ec + shift)
			v0 = vt - _fc * BETA * vn * (1.0 - _ec * cos(ts / _ec + shift))
	var lo: float = maxf(tc, ts)
	var hi: float = tf
	for _k: int in 50:
		var t: float = 0.5 * (lo + hi)
		if absf((u0 * cos(OMEGA * (t - ts)) - v0 / OMEGA * sin(OMEGA * (t - ts))) / (_fc * vn)) < eta * sin(t / _ec + shift):
			lo = t
		else:
			hi = t
	var q: float = 0.5 * (lo + hi)
	return OMEGA * u0 * sin(OMEGA * (q - ts)) + v0 * cos(OMEGA * (q - ts)) + BETA * _fc * vn * _ec * (1.0 + cos(q / _ec + shift))
