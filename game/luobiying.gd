extends Node2D
## 首遇洇影「落壁影」灰盒（12-16）。设定见 docs/03-角色「洇影」；招式和数值是 05 待讨论 J-6 的提议，都在下面可调。
##   贴墙：残墙上一道清瘦薄影，一遍遍单抬右手挥别（像无声的旧默片）
##   主角走过墙的中线 → 停手 → 像墨落湿纸一样顺墙淌下（墙上留一道淡白湿痕）→ 墨从地上滑到主角前面 → 立起来
##   开打：辞行横挥（起手和墙上挥手一样，金芒 0.55 秒）/ 回身推袖（贴脸或绕到身后，金芒 0.45 秒），都是轻击
##   被架开：墨震散一瞬，露出里面清瘦工整的、生前挥手的人形
## 画面是 _draw 的像素多边形占位（之后换 3D 转像素）。明度按 08 §2.1：洇影主体 V 0.4–1.4、晕边 1.8–2.8。
## 原点 = 脚底中心。

signal risen       # 立起来、要开打了
signal defeated

const Palette: GDScript = preload("res://palette.gd")
const Feel = preload("res://feel/feel.gd")       # 12-22 新手感：开关和分级表
const Body: GDScript = preload("res://feel/body.gd")       # 12-22 挨打的身体（僵直、击飞、倒地）
const PX_PER_M: float = 34.285714

enum S { WALL, STOP, DRIP, SLIDE, RISE, IDLE, APPROACH, SWEEP_WIND, SWEEP, PUSH_WIND, PUSH, RECOVER, HURT, STAGGER, DEAD, GONE, FLY }
const COMBAT: Array[int] = [S.IDLE, S.APPROACH, S.SWEEP_WIND, S.SWEEP, S.PUSH_WIND, S.PUSH, S.RECOVER, S.HURT, S.STAGGER, S.FLY]

@export var wall_x: float = 4050.0          # 墙上影子站的位置（墙中线）
@export var ground_y: float = 330.0
@export var min_x: float = 3500.0           # 只在崖脚这段平地上活动
@export var max_x: float = 4680.0
@export var max_hp: float = 5.0
@export var glide_speed: float = 46.0       # 下身是贴地滑的墨团
@export var sweep_wind: float = 0.55        # 辞行横挥前摇（金芒）
@export var sweep_active: float = 0.12
@export var sweep_recover: float = 0.55
@export var sweep_range: float = 60.0
@export var push_wind: float = 0.45         # 回身推袖前摇
@export var push_active: float = 0.10
@export var push_recover: float = 0.45
@export var push_range: float = 34.0
@export var stagger_by_stage: Array[float] = [0.25, 0.30]   # 被架开后的硬直：0 死 / 缝腕（都不给多少先手）
@export var reveal_time: float = 0.25       # 架开时露出生前人形的时长

const WAKE_PAST: float = 200.0                       # 过了墙这么远以内会惊动它
const WALL_LIFT: float = 5.0                         # 墙根比路面上的脚底线高几像素
const C_SHADOW: Color = Color(0.20, 0.205, 0.215)   # 墙上的薄影 V≈2.2
const C_WETMARK: Color = Color(0.43, 0.44, 0.45)    # 淌走后墙上的淡白湿痕
const C_INK: Color = Color(0.068, 0.074, 0.090)     # 落壁态主体 V≈0.9
const C_EDGE: Color = Color(0.20, 0.21, 0.235)      # 晕边 V≈2.35
const C_CORE: Color = Color(0.03, 0.03, 0.036)      # 墨散开时露出的生前人形 V≈0.3，干净无毛边
const C_FLASH: Color = Color(0.42, 0.44, 0.48)

var player: Node2D = null
var passive: bool = false           # 截图用：只贴在墙上挥手，不下来
var fx: Node = null
var state: int = S.WALL
var hp: float = 5.0
var facing: int = -1
var px: float = 4050.0

var _t: float = 0.0
var _anim: float = 0.0
var _attack_id: int = 0
var _idle_time: float = 0.3
var _recover: float = 0.5
var _stagger: float = 0.25
var _reveal: float = 0.0
var _flash: float = 0.0
var _slide_dir: float = 1.0
var _wet: float = 0.0               # 墙上湿痕的浓淡
var _parts: Array = []              # 墨点：{p 本地, v, life, max, s}
var _wall_layer: Node2D
var _float: bool = false
var ink: RefCounted = preload("res://feel/ink.gd").new()       # 12-22 新手感：顺着刀甩出去的墨丝
var body: RefCounted = Body.new(Feel.tier_of("luobiying"))     # 12-22 新手感：小怪


func _ready() -> void:
	add_to_group("enemy")
	body.spin = deg_to_rad(82.0)
	body.up_time = 0.36
	body.lean_max = deg_to_rad(8.0)
	_wall_layer = Node2D.new()
	_wall_layer.z_index = -2          # 贴在墙上：在主角和地上的墨后面
	add_child(_wall_layer)
	_wall_layer.draw.connect(_draw_wall)
	reset()


func reset() -> void:
	state = S.WALL
	_t = 0.0
	hp = max_hp
	px = wall_x
	facing = -1
	_wet = 0.0
	_reveal = 0.0
	_flash = 0.0
	_parts.clear()
	body.reset()
	visible = true
	_sync()


func _sync() -> void:
	position = Vector2(roundf(px), ground_y)


func _go(s: int) -> void:
	state = s
	_t = 0.0


func is_combat() -> bool:
	return state in COMBAT


func is_hittable() -> bool:
	return is_combat()


func is_dead() -> bool:
	return state == S.DEAD or state == S.GONE


func hurt_rect() -> Rect2:
	if state == S.FLY:                  # 12-22 飞着、躺着：框跟着放倒
		var k: float = clampf(absf(body.tilt) / 1.43, 0.0, 1.0)
		var w: float = lerpf(20.0, 60.0, k)
		var h: float = lerpf(60.0, 22.0, k)
		return Rect2(px - w * 0.5, ground_y - h - float(body.lift) * PX_PER_M, w, h)
	return Rect2(px - 10.0, ground_y - 60.0, 20.0, 60.0)


func feel_body() -> RefCounted:
	return body


## 只有出手那一下有判定；都是轻击（0 死架得住）
func active_attacks() -> Array:
	var f: float = float(facing)
	if state == S.SWEEP and _t <= sweep_active:
		var w: float = sweep_range - 2.0
		var x: float = px + 4.0 if facing > 0 else px - 4.0 - w
		return [{"id": "lby:%d" % _attack_id, "rect": Rect2(x, ground_y - 52.0, w, 44.0), "dmg": 1, "heavy": false, "from_x": px}]     # 12-22 from_x：贴着它站也算正面
	if state == S.PUSH and _t <= push_active:
		var x2: float = px + 2.0 if facing > 0 else px - 2.0 - push_range
		return [{"id": "lby:%d" % _attack_id, "rect": Rect2(x2, ground_y - 42.0, push_range, 30.0), "dmg": 1, "heavy": false, "from_x": px}]
	if f == 0.0:
		return []
	return []


func take_hit(dmg: float, dir: int, crit: bool) -> void:
	if not is_hittable():
		return
	if Feel.on:
		_struck(dmg, dir)
		return
	hp -= dmg
	_flash = 0.08
	_spatter(Vector2(0, -34), float(dir), 10 if crit else 6)
	if hp <= 0.0:
		_go(S.DEAD)
		_spatter(Vector2(0, -30), float(dir), 18)
		return
	if state in [S.IDLE, S.APPROACH, S.RECOVER]:
		_go(S.HURT)
		px = clampf(px + float(dir) * 6.0, min_x, max_x)


## 12-22 新手感：轻刀僵直、断招、退一小步；重刀飞出去、摊在地上、再从墨里立起来；死的那一刀只有墨飞出去，人留在原地挥手。
func _struck(dmg: float, dir: int) -> void:
	hp -= dmg * float(body.toughness(max_hp))
	_flash = 0.034                          # 只亮两格
	if hp < 0.01:
		hp = 0.0
		body.reset()
		_go(S.DEAD)
		return
	match int(body.struck(dir, false)):
		Body.STAGGER:
			_go(S.HURT)
		Body.LAUNCH:
			_go(S.FLY)


## 12-22 墨顺着刀走的方向甩（feel/impact.gd 调）。at 是像素世界里砍中的地方，power：1 轻刀、2 重刀、3 砍死。
func slice(at: Vector2, v: Vector2, power: int) -> void:
	_dots(ink.throw(Vector2(at.x, ground_y - at.y) / PX_PER_M, v, power))


## ink.gd 里的墨点（米，高朝上）换成这里的（像素，相对脚底）。
func _dots(list: Array) -> void:
	for q: Array in list:
		_parts.append({"p": Vector2(q[0].x * PX_PER_M - px, -q[0].y * PX_PER_M), "v": Vector2(q[1].x, -q[1].y) * PX_PER_M, "life": q[3], "max": q[3],
			"s": 2.0 if float(q[2]) > 0.012 else 1.0})


## 12-22 停顿、僵直、飞、倒地的时候由 body 推着走。返回 true = 这一帧到此为止。
func _feel_step(delta: float) -> bool:
	var slow: bool = body.tick(delta)
	if not slow and body.phase == "" and not body.airborne() and state != S.FLY and state != S.HURT and state != S.STAGGER:
		return false
	var x0: float = px
	px = clampf(px + float(body.move(delta * Body.crawl() if slow else delta)) * PX_PER_M, min_x, max_x)
	for d: Dictionary in _parts:
		d["p"].x -= px - x0                 # 墨点甩出去以后不跟着它走
	_update_parts(delta)
	_dots(ink.tick(delta))
	_flash = maxf(_flash - delta, 0.0)
	if not slow:
		_anim += delta
		_t += delta
		_reveal = maxf(_reveal - delta, 0.0)
		match str(body.step(delta)):
			"land":
				_spatter(Vector2(0, -3), 0.0, 10)
				if fx != null and fx.get("feel") != null:
					fx.feel.thud(self)
			"end":
				_idle_time = 0.15 if state == S.HURT else 0.25
				_go(S.IDLE)
		if body.phase == "" and (state == S.HURT or state == S.STAGGER or state == S.FLY):
			_go(S.IDLE)
	_sync()
	queue_redraw()
	_wall_layer.queue_redraw()
	return true


func on_parried(by: Node) -> void:
	if state != S.SWEEP and state != S.PUSH:
		return
	if Feel.on:
		_reveal = reveal_time
		_spatter(Vector2(float(facing) * 10.0, -36), float(-facing), 12)
		body.parried(by, -facing)
		_go(S.STAGGER)
		return
	var st: int = int(by.get("stage")) if by != null else 0
	_stagger = stagger_by_stage[clampi(st, 0, stagger_by_stage.size() - 1)]
	_reveal = reveal_time
	_spatter(Vector2(float(facing) * 10.0, -36), float(-facing), 12)
	_go(S.STAGGER)


func on_perfect_dodged() -> void:
	pass


# ---------------- 行为 ----------------

func _physics_process(delta: float) -> void:
	if Feel.on and _feel_step(delta):
		return
	_dots(ink.tick(delta))
	_anim += delta
	_t += delta
	_flash = maxf(_flash - delta, 0.0)
	_reveal = maxf(_reveal - delta, 0.0)
	_update_parts(delta)
	var p: Node2D = player
	var pdead: bool = p == null or bool(p.call("is_dead"))
	match state:
		S.WALL:
			# 走过墙根才惊动。从右边来的（崖脚那盏灯旁、残亭出来）离得远就不管，走近了才下来
			if p != null and not pdead and not passive and p.position.x >= wall_x and p.position.x < wall_x + WAKE_PAST:
				_go(S.STOP)
		S.STOP:
			if _t >= 0.3:
				_go(S.DRIP)
		S.DRIP:
			_wet = minf(_t / 0.6, 1.0)
			if _t >= 1.0:
				_slide_dir = 1.0 if p == null or p.position.x >= wall_x else -1.0
				_go(S.SLIDE)
		S.SLIDE:
			var target: float = wall_x + 120.0 * _slide_dir
			if p != null:
				target = p.position.x + 80.0 * _slide_dir
			target = clampf(target, min_x, max_x)
			px = move_toward(px, target, 220.0 * delta)
			if absf(px - target) < 1.0 or _t > 1.2:
				if p != null:
					facing = -1 if p.position.x < px else 1
				_go(S.RISE)
		S.RISE:
			if _t >= 0.5:
				risen.emit()
				_go(S.SWEEP_WIND)       # 第一下：和墙上挥手同一个起手
		S.IDLE:
			if not pdead and _t >= _idle_time:
				_decide()
		S.APPROACH:
			if pdead:
				_go(S.IDLE)
			else:
				var dx: float = p.position.x - px
				facing = 1 if dx > 0.0 else -1
				if p.position.x < min_x - 10.0 and px <= min_x + 1.0:
					_go(S.IDLE)         # 主角退回台阶上了：在台阶下等着
					_idle_time = 0.4
				elif absf(dx) <= sweep_range - 10.0 or _t > 2.5:
					_decide()
				else:
					px += float(facing) * glide_speed * delta
		S.SWEEP_WIND:
			if _t >= sweep_wind:
				_attack_id += 1
				_go(S.SWEEP)
		S.SWEEP:
			px += float(facing) * 40.0 * delta
			if _t >= sweep_active:
				_recover = sweep_recover
				_go(S.RECOVER)
		S.PUSH_WIND:
			if _t >= push_wind:
				_attack_id += 1
				_go(S.PUSH)
		S.PUSH:
			px += float(facing) * 60.0 * delta
			if _t >= push_active:
				_recover = push_recover
				_go(S.RECOVER)
		S.RECOVER:
			if _t >= _recover:
				_idle_time = 0.3
				_go(S.IDLE)
		S.HURT:
			if _t >= 0.18:
				_idle_time = 0.15
				_go(S.IDLE)
		S.STAGGER:
			if _t >= _stagger:
				_idle_time = 0.2
				_go(S.IDLE)
		S.DEAD:
			if _t >= 1.4:
				_go(S.GONE)
				defeated.emit()
		S.GONE:
			visible = false
	px = clampf(px, min_x, max_x)
	_sync()
	queue_redraw()
	_wall_layer.queue_redraw()


func _decide() -> void:
	var dx: float = player.position.x - px
	var ad: float = absf(dx)
	var behind: bool = dx != 0.0 and (1 if dx > 0.0 else -1) != facing
	if player.position.x < min_x - 10.0:
		_go(S.APPROACH)
		return
	if ad < 22.0 or (behind and ad < 46.0):
		facing = 1 if dx > 0.0 else -1     # 回身
		_go(S.PUSH_WIND)
	elif ad <= sweep_range - 6.0:
		facing = 1 if dx > 0.0 else -1
		_go(S.SWEEP_WIND)
	else:
		_go(S.APPROACH)


# ---------------- 墨点 ----------------

func _spatter(at: Vector2, dir: float, n: int) -> void:
	for i: int in range(n):
		_parts.append({"p": at + Vector2(randf_range(-6, 6), randf_range(-12, 12)),
			"v": Vector2(dir * randf_range(20, 110) + randf_range(-30, 30), randf_range(-120, -10)),
			"life": randf_range(0.3, 0.7), "max": 0.7, "s": 1.0 if randf() < 0.6 else 2.0})


func _update_parts(delta: float) -> void:
	for d: Dictionary in _parts:
		d["life"] -= delta
		d["v"].y += 420.0 * delta
		d["p"] += d["v"] * delta
		if d["p"].y > 0.0:
			d["p"].y = 0.0
			d["v"] = Vector2.ZERO
	_parts = _parts.filter(func(d: Dictionary) -> bool: return float(d["life"]) > 0.0)


# ---------------- 画 ----------------

func _q(t: float, fps: float = 10.0) -> float:
	return floorf(t * fps) / fps      # 动作按 10 fps 跳帧，像素画不糊


## 生前的人形：清瘦、工整。wave ∈ [-1, 1] 是前臂挥动的位置。sx / sy 用来做"往下淌"。
func _person(ci: CanvasItem, base: Vector2, f: int, wave: float, col: Color, sx: float = 1.0, sy: float = 1.0) -> void:
	var ff: float = float(f)
	var tp: Callable = func(v: Vector2) -> Vector2: return (base + Vector2(v.x * sx, v.y * sy)).round()
	# 腿
	_safe_poly(PackedVector2Array([tp.call(Vector2(-4, -29)), tp.call(Vector2(-1, -29)), tp.call(Vector2(-2, 0)), tp.call(Vector2(-5, 0))]), col, ci)
	_safe_poly(PackedVector2Array([tp.call(Vector2(1, -29)), tp.call(Vector2(4, -29)), tp.call(Vector2(5, 0)), tp.call(Vector2(2, 0))]), col, ci)
	# 身子
	_safe_poly(PackedVector2Array([tp.call(Vector2(-5, -30)), tp.call(Vector2(5, -30)), tp.call(Vector2(6, -48)), tp.call(Vector2(-6, -48))]), col, ci)
	_safe_poly(PackedVector2Array([tp.call(Vector2(-1.5, -52)), tp.call(Vector2(1.5, -52)), tp.call(Vector2(1.5, -47)), tp.call(Vector2(-1.5, -47))]), col, ci)
	var head: PackedVector2Array = PackedVector2Array()
	for i: int in range(10):
		var a: float = TAU * float(i) / 10.0
		head.append(tp.call(Vector2(cos(a) * 4.5, -56.5 + sin(a) * 5.0)))
	_safe_poly(head, col, ci)
	# 垂着的那只手
	var bs: Vector2 = tp.call(Vector2(-ff * 6.0, -47))
	ci.draw_line(bs, tp.call(Vector2(-ff * 7.0, -36)), col, 2.0)
	ci.draw_line(tp.call(Vector2(-ff * 7.0, -36)), tp.call(Vector2(-ff * 6.0, -26)), col, 2.0)
	# 挥别的那只手：上臂斜向上，前臂立起来来回摆
	var sh: Vector2 = Vector2(ff * 6.0, -47)
	var el: Vector2 = sh + Vector2(ff * 9.0, -6.0)
	var ang: float = deg_to_rad(12.0 + 22.0 * wave)
	var hd: Vector2 = el + Vector2(ff * sin(ang), -cos(ang)) * 11.0
	ci.draw_line(tp.call(sh), tp.call(el), col, 2.0)
	ci.draw_line(tp.call(el), tp.call(hd), col, 2.0)
	ci.draw_rect(Rect2(tp.call(hd) - Vector2(1, 2), Vector2(3, 3)), col)


## 墙上那一层：贴墙的薄影、往下淌、留下的湿痕。
func _draw_wall() -> void:
	# 残墙立在路的后沿：墙根在画面上比主角脚底高 WALL_LIFT 像素（3D 图层 descent.py，墙面 y=1.3 米）
	var base: Vector2 = Vector2(wall_x - position.x, -WALL_LIFT)
	if _wet > 0.0:
		var wm: Color = C_WETMARK
		wm.a = 0.55 * _wet
		_person(_wall_layer, base, -1, 0.2, wm)
	match state:
		S.WALL:
			_person(_wall_layer, base, -1, sin(_q(_anim, 8.0) * 2.4), C_SHADOW)
		S.STOP:
			_person(_wall_layer, base, -1, 0.2, C_SHADOW)
		S.DRIP:
			var k: float = clampf(_t / 1.0, 0.0, 1.0)
			var kq: float = _q(k, 12.0)
			var col: Color = C_SHADOW.lerp(C_INK, kq)
			_person(_wall_layer, base, -1, 0.2, col, 1.0 + 0.7 * kq, maxf(1.0 - pow(kq, 1.2), 0.06))
			# 顺墙往下淌的几道墨
			for i: int in range(5):
				var dx: float = -8.0 + float(i) * 4.0 + (1.0 if i % 2 == 0 else 0.0)
				var top: float = -50.0 * (1.0 - kq) + float(i % 3) * 4.0
				var len: float = clampf(kq * 70.0 - float(i) * 6.0, 0.0, -top + WALL_LIFT)   # 一直淌到路面上的水洼
				if len > 0.0:
					_wall_layer.draw_rect(Rect2((base + Vector2(dx, top)).round(), Vector2(1, len)), C_INK)


func _draw() -> void:
	if state == S.GONE:
		return
	match state:
		S.WALL, S.STOP:
			pass
		S.DRIP:
			# 墙根积起来的墨洼
			var k: float = clampf((_t - 0.2) / 0.8, 0.0, 1.0)
			if k > 0.0:
				_pool(Vector2.ZERO, 8.0 + 22.0 * k, 2.0 + 2.0 * k)
		S.SLIDE:
			_pool(Vector2.ZERO, 30.0, 4.0)
		S.RISE:
			var k2: float = _q(clampf(_t / 0.5, 0.0, 1.0), 12.0)
			_ink_body(lerpf(60.0, 15.0, k2), lerpf(0.0, -40.0, k2), maxf(k2, 0.1), 0.0)
		S.DEAD:
			var kd: float = clampf(_t / 0.6, 0.0, 1.0)
			if kd < 1.0:
				_ink_body(20.0, -30.0, 1.0 - _q(kd, 12.0), 0.0, 1.0 - kd * 0.5)
			# 生前的人形最后挥一下手，慢慢淡掉
			var ka: float = clampf((_t - 0.2) / 1.2, 0.0, 1.0)
			if _t > 0.2:
				var c: Color = C_CORE
				c.a = 1.0 - ka
				_person(self, Vector2.ZERO, facing, sin(_q(_t, 8.0) * 3.0), c)
		S.FLY:
			_fly_pose()
		_:
			if Feel.on and (body.jolt != 0.0 or body.lean != 0.0):      # 12-22 停顿里左右颤、被打歪
				draw_set_transform(Vector2(roundf(float(body.jolt) * PX_PER_M), 0.0), float(body.lean))
			_combat_pose()
			draw_set_transform(Vector2.ZERO, 0.0)
	ink.draw(self, func(q: Vector2) -> Vector2: return Vector2(q.x * PX_PER_M - px, -q.y * PX_PER_M), PX_PER_M, C_INK, 1.0)
	for d: Dictionary in _parts:
		var c2: Color = C_INK
		c2.a = clampf(float(d["life"]) / float(d["max"]) * 1.4, 0.0, 1.0)
		var v2: Vector2 = d["v"]
		if Feel.on and v2.length() > 110.0:                          # 12-22 飞得快的拖成一小截墨线
			draw_line(Vector2(d["p"]).round(), (Vector2(d["p"]) - v2 * 0.022).round(), c2, float(d["s"]))
		else:
			draw_rect(Rect2(Vector2(d["p"]).round(), Vector2(d["s"], d["s"])), c2)


## 12-22 被重刀打飞：整个往后仰着离地，落地摊成一摊墨，再从墨里立起来。
func _fly_pose() -> void:
	var off: Vector2 = Vector2(roundf(float(body.jolt) * PX_PER_M), 0.0)
	if body.phase == "down":
		var k: float = _q(clampf(body.pt / 0.16, 0.0, 1.0), 12.0)      # 落地：摊开，高度一格格塌下去
		_pool(off, lerpf(34.0, 56.0, k), lerpf(13.0, 5.0, k))
		_pool(off + Vector2(float(facing) * -10.0, 0.0), lerpf(24.0, 22.0, k), lerpf(16.0, 8.0, k))
		return
	if body.phase == "rise":
		var u: float = _q(clampf(body.pt / body.up_time, 0.0, 1.0), 12.0)
		_pool(Vector2.ZERO, lerpf(56.0, 46.0, u), 5.0)
		_ink_body(lerpf(60.0, 20.0, u), lerpf(0.0, -35.0, u), maxf(u, 0.12), 0.0)
		return
	var piv: Vector2 = Vector2(0.0, -30.0)
	var a: float = float(body.tilt)
	var low: float = 30.0 - lerpf(30.0, 11.0, clampf(absf(a) / 1.43, 0.0, 1.0))      # 放倒以后身子最低处还贴着原来的高度
	draw_set_transform(off + piv + Vector2(0.0, low - float(body.lift) * PX_PER_M).round() - piv.rotated(a), a)
	_float = true
	_ink_body(-20.0, 20.0, 1.0, 0.0)
	_float = false
	draw_set_transform(Vector2.ZERO, 0.0)


func _combat_pose() -> void:
	var arm: float = 20.0           # 上臂角度：0 = 平伸向前，-90 = 举过头，90 = 垂下
	var fore: float = -35.0         # 前臂相对上臂
	var glint: float = 0.0
	var alpha: float = 1.0
	var breathe: float = sin(_anim * 3.0)
	match state:
		S.IDLE, S.APPROACH, S.RECOVER, S.HURT:
			arm = 20.0 + breathe * 3.0
		S.SWEEP_WIND:
			var k: float = clampf(_t / sweep_wind, 0.0, 1.0)
			arm = lerpf(20.0, -78.0, ease(k, 0.5))
			fore = lerpf(-35.0, -10.0, k)
			glint = k
		S.SWEEP:
			var k3: float = clampf(_t / sweep_active, 0.0, 1.0)
			arm = lerpf(-78.0, 40.0, k3)
			fore = -6.0
		S.PUSH_WIND:
			var k4: float = clampf(_t / push_wind, 0.0, 1.0)
			arm = lerpf(20.0, 150.0, ease(k4, 0.5))     # 往后收
			fore = 20.0
			glint = k4
		S.PUSH:
			arm = 0.0
			fore = 0.0
		S.STAGGER:
			arm = 60.0
			fore = 10.0
	if state == S.STAGGER and _reveal > 0.0:
		alpha = 0.35
	_ink_body(arm, fore, 1.0, glint, alpha)
	if state == S.SWEEP or (state == S.RECOVER and _t < 0.1 and _recover == sweep_recover):
		_slash()
	if state == S.PUSH:
		var f: float = float(facing)
		var c: Color = C_INK
		_safe_poly(PackedVector2Array([Vector2(f * 16, -46), Vector2(f * (push_range + 2.0), -42), Vector2(f * (push_range + 4.0), -28), Vector2(f * 16, -22)]), c)
		draw_line(Vector2(f * (push_range + 2.0), -42), Vector2(f * (push_range + 4.0), -28), Palette.c("vfx_blade_edge"), 1.0)
	if state == S.STAGGER and _reveal > 0.0:
		# 墨震散的一瞬：里面是一个干净的、生前挥手的人形
		_person(self, Vector2.ZERO, facing, 0.6, C_CORE)


## 辞行横挥的墨弧：从举过头扫到身前偏下，外沿一线刀光
func _slash() -> void:
	var f: float = float(facing)
	var k: float = clampf(_t / sweep_active, 0.0, 1.0) if state == S.SWEEP else 1.0
	var a0: float = deg_to_rad(-78.0)
	var a1: float = deg_to_rad(lerpf(-78.0, 40.0, k))
	var c: Vector2 = Vector2(f * 7.0, -47.0)
	var pts: PackedVector2Array = PackedVector2Array()
	var n: int = 9
	for i: int in range(n + 1):
		var a: float = lerpf(a0, a1, float(i) / float(n))
		pts.append((c + Vector2(f * cos(a), sin(a)) * (sweep_range - 8.0)).round())
	var outer: PackedVector2Array = pts.duplicate()
	for i: int in range(n, -1, -1):
		var a: float = lerpf(a0, a1, float(i) / float(n))
		pts.append((c + Vector2(f * cos(a), sin(a)) * 24.0).round())
	if pts.size() >= 3 and a1 - a0 > 0.05:
		var ink: Color = C_INK
		ink.a = 0.85 if state == S.SWEEP else 0.4
		_safe_poly(pts, ink)
		draw_polyline(outer, Palette.c("vfx_blade_edge"), 1.0)


func _pool(at: Vector2, w: float, h: float) -> void:
	var pts: PackedVector2Array = PackedVector2Array()
	for i: int in range(13):
		var a: float = PI + PI * float(i) / 12.0
		var wob: float = 1.0 + 0.08 * sin(_q(_anim, 10.0) * 5.0 + float(i))
		pts.append((at + Vector2(cos(a) * w * 0.5 * wob, sin(a) * h)).round())
	pts.append((at + Vector2(w * 0.5, 1.0)).round())
	pts.append((at + Vector2(-w * 0.5, 1.0)).round())
	_safe_poly(pts, C_INK)


## 落壁态：下身是贴地的扁墨团，上身清瘦，只留一只拖着大破袖的手。
## arm / fore：上臂角度和前臂相对角度（度）；rise：从墨洼里立起来的程度；glint：袖缘金芒 0–1。
func _ink_body(arm: float, fore: float, rise: float, glint: float, alpha: float = 1.0) -> void:
	var f: float = float(facing)
	var ry: float = clampf(rise, 0.05, 1.0)
	var tp: Callable = func(v: Vector2) -> Vector2: return Vector2(v.x, v.y * ry).round()
	var body: Color = C_FLASH if _flash > 0.0 else C_INK
	body.a = alpha
	var edge: Color = C_EDGE
	edge.a = alpha
	var wob: float = sin(_q(_anim, 10.0) * 4.0)
	var lean: float = f * 2.0
	# 上身 + 墨摆
	var torso: PackedVector2Array = PackedVector2Array([
		tp.call(Vector2(-13, -3)), tp.call(Vector2(13, -3)), tp.call(Vector2(9 + lean * 0.3, -20)),
		tp.call(Vector2(7 + lean * 0.6, -38)), tp.call(Vector2(8 + lean, -50)), tp.call(Vector2(-7 + lean, -50)),
		tp.call(Vector2(-8 + lean * 0.6, -38)), tp.call(Vector2(-10 + lean * 0.3, -20))])
	var head: PackedVector2Array = PackedVector2Array()
	for i: int in range(10):
		var a: float = TAU * float(i) / 10.0
		head.append(tp.call(Vector2(lean + f * 1.0 + cos(a) * 5.0, -59.0 + sin(a) * 6.5)))
	var neck: PackedVector2Array = PackedVector2Array([tp.call(Vector2(lean - 2, -54)), tp.call(Vector2(lean + 2, -54)),
		tp.call(Vector2(lean + 3, -49)), tp.call(Vector2(lean - 3, -49))])
	# 藏在墨摆里的那只手：只鼓出一点
	var back_arm: PackedVector2Array = PackedVector2Array([tp.call(Vector2(-f * 6 + lean, -48)), tp.call(Vector2(-f * 12, -30)),
		tp.call(Vector2(-f * 11, -12)), tp.call(Vector2(-f * 6, -14)), tp.call(Vector2(-f * 5 + lean * 0.6, -36))])
	# 拖墨的那只手和破袖
	var sh: Vector2 = Vector2(f * 7.0 + lean, -47.0)
	var a1: float = deg_to_rad(arm)
	var a2: float = deg_to_rad(arm + fore)
	var el: Vector2 = sh + Vector2(f * cos(a1), sin(a1)) * 15.0
	var hd: Vector2 = el + Vector2(f * cos(a2), sin(a2)) * 15.0
	var drop: float = 18.0
	# 破袖：顺着手臂挂下来的一道墨帘。用一列列竖条画（手臂举到竖直时多边形会自相交，竖条不会）
	# hem[0] 在手那头，往肩膀走；袖子越靠手垂得越长，下缘一长一短做成破口
	var arm_pts: Array[Vector2] = []
	var hem: Array[Vector2] = []
	for i: int in range(13):
		var u: float = float(i) / 12.0
		var on_arm: Vector2 = hd.lerp(el, u * 2.0) if u < 0.5 else el.lerp(sh, (u - 0.5) * 2.0)
		var tooth: float = 4.0 if i % 2 == 0 else 0.0
		arm_pts.append(on_arm)
		hem.append(on_arm + Vector2(0.0, drop * (1.0 - 0.6 * u) + tooth + wob * (1.0 if i % 3 == 0 else 0.0)))
	var shapes: Array[PackedVector2Array] = [torso, head, neck, back_arm]
	# 1px 晕边：先往四个方向各挪一格画一遍边色，再盖上主体
	for off: Vector2 in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		for sp: PackedVector2Array in shapes:
			_safe_poly(_shift(sp, off), edge)
		draw_line(tp.call(sh) + off, tp.call(el) + off, edge, 4.0)
		draw_line(tp.call(el) + off, tp.call(hd) + off, edge, 3.0)
	for i: int in range(arm_pts.size()):
		var top: Vector2 = tp.call(arm_pts[i])
		var bot: Vector2 = tp.call(hem[i])
		draw_rect(Rect2(top.x - 2.0, top.y - 1.0, 5.0, maxf(bot.y - top.y, 1.0) + 2.0), edge)
	for sp2: PackedVector2Array in shapes:
		_safe_poly(sp2, body)
	for i: int in range(arm_pts.size()):
		var top2: Vector2 = tp.call(arm_pts[i])
		var bot2: Vector2 = tp.call(hem[i])
		draw_rect(Rect2(top2.x - 1.0, top2.y, 3.0, maxf(bot2.y - top2.y, 1.0)), body)
	draw_line(tp.call(sh), tp.call(el), body, 4.0)
	draw_line(tp.call(el), tp.call(hd), body, 3.0)
	# 墨摆下缘和贴地的墨团
	if not _float:                          # 12-22 飞着的时候脚下没有
		_pool(Vector2.ZERO, 46.0, 5.0 * ry)
	# 袖口往下滴墨
	for i: int in range(3):
		var tt: float = fmod(_anim * 0.9 + float(i) * 0.33, 1.0)
		var at: Vector2 = tp.call(hem[i * 2]) + Vector2(0, 2.0 + roundf(tt * 9.0))
		var dc: Color = C_INK
		dc.a = alpha * (1.0 - tt)
		draw_rect(Rect2(at, Vector2(1, 2)), dc)
	# 金芒：袖缘亮起来（攻击预警，08 §2.2：极亮只留给预警）
	if glint > 0.0:
		var g: Color = Palette.c("vfx_parry_gold")
		var hp2: Vector2 = tp.call(hd)
		var s: float = roundf(1.0 + glint * 3.0)
		draw_rect(Rect2(hp2 - Vector2(s, 0), Vector2(s * 2.0 + 1.0, 1)), g)
		draw_rect(Rect2(hp2 - Vector2(0, s), Vector2(1, s * 2.0 + 1.0)), g)
		if glint > 0.55:
			var gl: Color = g
			gl.a = (glint - 0.55) / 0.45
			for i: int in range(3):
				draw_line(tp.call(hem[i]), tp.call(hem[i + 1]), gl, 1.0)


## 画多边形前先去掉重复点；压扁到三角化不了（刚从墨洼里立起来那几帧）就退成凸包，再不行就不画
func _safe_poly(pts: PackedVector2Array, col: Color, ci: CanvasItem = null) -> void:
	var c: PackedVector2Array = PackedVector2Array()
	for v: Vector2 in pts:
		if c.is_empty() or not c[c.size() - 1].is_equal_approx(v):
			c.append(v)
	if c.size() > 1 and c[0].is_equal_approx(c[c.size() - 1]):
		c.remove_at(c.size() - 1)
	if c.size() < 3:
		return
	if Geometry2D.triangulate_polygon(c).is_empty():
		c = Geometry2D.convex_hull(c)
		if c.size() > 1:
			c.remove_at(c.size() - 1)
		if c.size() < 3 or Geometry2D.triangulate_polygon(c).is_empty():
			return
	(ci if ci != null else self).draw_colored_polygon(c, col)


func _shift(p: PackedVector2Array, off: Vector2) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for v: Vector2 in p:
		o.append(v + off)
	return o
