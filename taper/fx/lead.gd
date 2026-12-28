extends MeshInstance3D
## 技能好没好，看他身后那根引线。线从右胳膊肘往后牵出去，另一头连着灯芯，远了就化进雾里。
## 用过技能就松了，黑的，拖在地上；砍中、架住、擦着刀躲开，那头就往回收一截；收满了绷直，一点亮从那头跑到他手上，能用了。
## 收了几格在 hero.lead，几格算满、怎么收在 hero/nums.gd，这里只管画。打起来才牵出来，不打就收回胳膊上。

const Warm: GDScript = preload("res://look/warm.gd")
const INK: Color = Color(0.045, 0.048, 0.060)
const LIT: Color = Color(0.83, 0.85, 0.84)       ## 亮着的时候。不超过 8.8，最亮的那一档留给金芒和灯火
const SPARK: Color = Color(0.97, 0.97, 0.95)     ## 绷直那一下跑过来的一点亮
const DUD: Color = Color(0.60, 0.62, 0.62)       ## 没收紧就按技能：从手上亮起一小截，没亮过去就灭了
const RUN: int = 9                   ## 那点亮跑几格
const DUD_T: int = 14
const FAR: float = 2.7               ## 看得见的那一截，往后多远
const HIGH: float = 1.35             ## 绷直以后，那头比胳膊肘高多少
const SAG: float = 1.05              ## 松到底，线肚子往下垂多少
const LAST_SAG: float = 0.13         ## 绷直了也还坠这么一点：一点不弯就像背了根矛
const WIDE: float = 0.021
const N: int = 36
const OUT: int = 14                  ## 牵出来用几格
const IN: int = 26                   ## 收回去用几格
const STAY: int = 150                ## 不打了还留几格，和血条一起收
const HOLD: int = 5                  ## 转过身这么多格，线才跟着甩过去：来回晃的时候不乱甩

var hero: CharacterBody3D
var shown: float = 0.0               ## 牵出来几成，0 = 收在胳膊上
var lit: float = 0.0                 ## 亮了几成
var _got: float = 1.0                # 画出来收了几成，慢半拍跟上
var _got_v: float = 0.0
var _full: bool = true
var _spark: int = -1                 # 那点亮跑到第几格，-1 = 没在跑
var _dud: int = 0                    # 没亮起来的那一小截还剩几格
var _hum: float = 0.0                # 绷直以后的颤
var _turn: float = -1.0              # 线在哪一边：-1 左，1 右，转身的时候从头顶甩过去
var _hold: int = 0
var _stay: int = 0
var _t: int = 0
var _far: Vector2                    # 那头在哪、多快
var _far_v: Vector2
var _low: Vector2                    # 线肚子垂在哪、多快
var _low_v: Vector2
var _im: ImmediateMesh = ImmediateMesh.new()
var _v: PackedVector3Array = []
var _c: PackedColorArray = []


func _init() -> void:
	mesh = _im
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://look/lead.gdshader")
	material_override = m
	custom_aabb = AABB(Vector3(-100, -20, -5), Vector3(200, 60, 10))
	add_child(Warm.new(m))


## 重来：线是绷好的，先收在胳膊上。
func reset() -> void:
	shown = 0.0
	_stay = 0
	_turn = -float(hero.facing)
	_got = _want()
	_got_v = 0.0
	_full = _got >= 1.0
	lit = float(_full)
	_spark = -1
	_dud = 0
	_hum = 0.0
	_far = _goal(_elbow())
	_far_v = Vector2.ZERO
	_low = _belly(_elbow())
	_low_v = Vector2.ZERO
	step(false)


## 线没收紧就按了技能：手上一拽，线跳一下又落回去，亮起一小截就灭了。
func twitch() -> void:
	_dud = DUD_T
	_low_v.y += 0.14
	_far_v.y += 0.05


## 每个物理帧走一格，慢镜里照原速走。busy = 正打着。
func step(busy: bool) -> void:
	_t += 1
	_stay = STAY if busy else maxi(_stay - 1, 0)
	var on: bool = _stay > 0 and hero.lead_on and not hero.dead
	shown = move_toward(shown, 1.0 if on else 0.0, 1.0 / (OUT if on else IN))
	_reel()
	_im.clear_surfaces()
	_v.clear()
	_c.clear()
	if shown > 0.0 and not hero.dead:
		_line()
		_coil()
	if _v.is_empty():
		return
	_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in _v.size():
		_im.surface_set_color(_c[i])
		_im.surface_add_vertex(_v[i])
	_im.surface_end()


func _want() -> float:
	return float(hero.lead) / hero.Nums.LEAD


## 收了几成，跟着 hero.lead 走；满的那一格啪地绷直。
func _reel() -> void:
	var full: bool = _want() >= 1.0
	if full and not _full:
		_spark = 0
		_hum = 1.0
	_full = full
	_dud = maxi(_dud - 1, 0)
	if _spark >= 0:
		_spark = _spark + 1 if _spark < RUN + 5 else -1
	_hum *= 0.92
	_got_v = (_got_v + (_want() - _got) * (0.24 if full else 0.085)) * (0.62 if full else 0.72)
	_got += _got_v
	lit = move_toward(lit, float(full), 1.0 / 8.0)


# ---------------- 线在哪 ----------------

func _bone(nm: String) -> Transform3D:
	return hero.figure.bone(nm)


func _elbow() -> Vector2:
	var e: Vector3 = _bone("farm_R").origin
	return Vector2(e.x, e.y)


## 那头该在哪：松着拖在地上，绷直了斜着往上；转身的时候，绷着的从头顶甩过去，松着的贴着地拖过去。
func _goal(from: Vector2) -> Vector2:
	var k: float = clampf(_got * 1.1, 0.0, 1.0)
	var y: float = lerpf(hero.position.y - 0.5 - from.y, HIGH, smoothstep(0.0, 1.0, k))
	return from + Vector2(_turn * FAR, y + (1.0 - absf(_turn)) * 1.2 * k)


func _belly(from: Vector2) -> Vector2:
	return (from + _far) * 0.5 - Vector2(0.0, lerpf(LAST_SAG, SAG, pow(clampf(1.0 - _got, 0.0, 1.0), 0.75)))


func _line() -> void:
	var from: Vector2 = _elbow()
	var back: float = -float(hero._drawn_face())
	_hold = _hold + 1 if signf(_turn) != back else 0
	if _hold == 0 or _hold > HOLD:
		_turn = move_toward(_turn, back, 0.12)
	var tight: float = clampf(_got, 0.0, 1.0)
	_far_v = (_far_v + (_goal(from) - _far) * 0.10) * 0.72
	_far += _far_v
	_low_v = (_low_v + (_belly(from) - _low) * lerpf(0.05, 0.30, tight)) * lerpf(0.86, 0.62, tight)
	_low += _low_v
	var to: Vector2 = from.lerp(_far, shown)
	var bend: Vector2 = from.lerp(_low, shown) * 2.0 - (from + to) * 0.5
	var z: float = _bone("farm_R").origin.z
	var ground: float = hero.position.y + 0.014
	var along: Vector2 = (to - from).normalized()
	var across: Vector2 = Vector2(-along.y, along.x)
	var at: PackedVector3Array = []
	var wide: PackedFloat32Array = []
	var tint: PackedColorArray = []
	for i: int in N:
		var u: float = i / float(N - 1)
		var p: Vector2 = from * (1.0 - u) * (1.0 - u) + bend * 2.0 * u * (1.0 - u) + to * u * u
		p += across * (sin(u * PI * 3.0 + _t) * 0.030 * _hum * sin(u * PI) + sin(u * 7.0 - _t * 0.035) * 0.012 * u)
		var d: float = p.y - ground                  # 碰到地就躺下，躺着的那截在地上弯弯曲曲
		var lying: float = 1.0 - smoothstep(-0.02, 0.14, d)
		p.y = ground + 0.5 * (d + sqrt(d * d + 0.0064))
		at.append(Vector3(p.x, p.y, lerpf(z, -0.16, minf(u * 4.0, 1.0)) + lying * (0.55 * sin(u * 11.0 + 0.6) + 0.35 * sin(u * 23.0))))
		var off: float = smoothstep(0.30, 1.0, u)
		wide.append(_px(WIDE, 2.1) * lerpf(1.0, 0.7, off))
		tint.append(Color(_tint(u), 1.0 - off * off))
	if lit > 0.0:                                    # 亮着的时候衬一道墨边，背后再亮也认得出
		var rim: PackedFloat32Array = []
		var ink: PackedColorArray = []
		for i: int in N:
			rim.append(wide[i] + _px(0.0, 1.8) * lit)
			ink.append(Color(INK, tint[i].a * lit * 0.85))
		_ribbon(at, rim, ink, -0.02)
	_ribbon(at, wide, tint)


func _tint(u: float) -> Color:
	if _dud > 0 and not _full:
		return INK.lerp(DUD, sin(PI * _dud / DUD_T) * (1.0 - smoothstep(0.05, 0.40, u)))
	if _spark < 0:
		return INK.lerp(LIT, lit)
	var head: float = 1.0 - float(_spark) / RUN
	return (LIT if u >= head else INK).lerp(SPARK, clampf(1.0 - absf(u - head) / 0.22, 0.0, 1.0))


## 缠在小臂上的那几圈，和线一起亮。
func _coil() -> void:
	if lit <= 0.0:
		return
	var arm: Transform3D = _bone("farm_R")
	var along: Vector3 = (arm.basis.y * Vector3(1.0, 1.0, 0.0)).normalized()
	var side: Vector3 = Vector3(-along.y, along.x, 0.0) * 0.043
	var c: Color = Color(SPARK if _spark >= RUN - 1 else LIT, lit * shown)
	for i: int in 5:
		var o: Vector3 = arm * Vector3(0.0, 0.225 - 0.047 * i, 0.0) + Vector3(0.0, 0.0, 0.10 + 0.02 * i)
		var w: float = _px(0.017, 1.3)
		_ribbon([o - side + along * 0.013, o, o + side - along * 0.013], [w * 0.6, w, w * 0.6], [c, c, c])


# ---------------- 画 ----------------

## 粗 m 米，在屏幕上至少 px 个像素：窗口拖小了也看得见。
func _px(m: float, px: float) -> float:
	return maxf(m, px * float(get_viewport().get_camera_3d().view) / float(get_window().size.y))


func _ribbon(at: PackedVector3Array, wide: PackedFloat32Array, tint: PackedColorArray, z: float = 0.0) -> void:
	var n: int = at.size()
	var half: PackedVector3Array = []
	for i: int in n:
		var d: Vector3 = at[mini(i + 1, n - 1)] - at[maxi(i - 1, 0)]
		half.append(Vector3(-d.y, d.x, 0.0).normalized() * wide[i] * 0.5)
	for i: int in n - 1:
		for k: int in [i, -i - 1, i + 1, i + 1, -i - 1, -i - 2]:      # 正的是线的这一边，负的是那一边
			var j: int = k if k >= 0 else -k - 1
			_v.append(at[j] + (half[j] if k >= 0 else -half[j]) + Vector3(0.0, 0.0, z))
			_c.append(tint[j])
