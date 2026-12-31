extends Node3D
## 落壁影的灰模样子：黑剪影，每一格照姿势现画。三样东西：墙上那道薄影（连同淌走以后的淡白湿痕）、地上的墨、墨里头那个生前挥手的人。
## 只管现在该长什么样，打到哪一步由 waver.gd 告诉。朝左就是整个镜像。

const Warm: GDScript = preload("res://look/warm.gd")
const PAINT: Shader = preload("res://foes/waver/waver.gdshader")
const INK: Color = Color(0.045, 0.048, 0.060)
## 墙的颜色是 0.26 到 0.30（截图上量的）。这几样都贴在墙面那么深，雾会把它们抬亮一点
const SOFT: Color = Color(0.135, 0.145, 0.160)       ## 薄影晕开的边
const WET: Color = Color(0.315, 0.335, 0.360)        ## 淌走以后的湿痕
const DRY: Color = Color(0.227, 0.248, 0.271)        ## 跟墙一样，看不见

## 一招的姿势，照格数排：[第几格, 大臂, 小臂比大臂, 胳膊抻长几倍, 袖子往哪边飘, 身子往前倾]。角度：0 平伸向前，90 举过头，-90 垂着
const REST: Array[float] = [0.0, -24.0, 24.0, 1.0, -90.0, 0.0]
const SWEEP: Array[Array] = [REST, [7.0, 8.0, 62.0, 1.0, -96.0, -1.0], [13.0, 30.0, 66.0, 1.08, -94.0, -4.0], [21.0, 38.0, 72.0, 1.14, -90.0, -7.0],
	[26.0, 40.0, 75.0, 1.14, -88.0, -8.0], [28.0, 34.0, 44.0, 1.34, 150.0, -1.0], [30.0, 5.0, -2.0, 1.60, 104.0, 6.0], [33.0, -26.0, -4.0, 1.62, 72.0, 8.0],
	[37.0, -56.0, -2.0, 1.46, 40.0, 8.0], [46.0, -66.0, 14.0, 1.12, -134.0, 5.0], [58.0, -44.0, 22.0, 1.0, -108.0, 2.0], [70.0, -24.0, 24.0, 1.0, -90.0, 0.0]]
const PUSH: Array[Array] = [REST, [7.0, -100.0, -14.0, 0.96, -80.0, -4.0], [16.0, -152.0, -22.0, 1.04, -62.0, -9.0], [24.0, -158.0, -20.0, 1.06, -66.0, -10.0],
	[27.0, -84.0, 30.0, 0.9, -120.0, 0.0], [30.0, -7.0, 4.0, 0.88, -104.0, 8.0], [36.0, -9.0, 5.0, 0.86, -92.0, 8.0], [46.0, -34.0, 18.0, 0.96, -86.0, 4.0],
	[63.0, -24.0, 24.0, 1.0, -90.0, 0.0]]
const BYE: Array[Array] = [REST, [14.0, 40.0, 40.0, 1.04, -98.0, -2.0], [27.0, 46.0, 12.0, 1.06, -72.0, 0.0], [42.0, 46.0, 60.0, 1.06, -108.0, -2.0],
	[56.0, 44.0, 14.0, 1.05, -74.0, 0.0], [66.0, 30.0, 30.0, 1.0, -90.0, 1.0]]                ## 送别：跟墙上挥手一个幅度，来回两下
const FLY: Array[Array] = [REST, [3.0, 10.0, 12.0, 1.1, -20.0, 0.0], [12.0, -42.0, 8.0, 1.15, -52.0, 0.0], [23.0, -84.0, -6.0, 1.0, -140.0, 0.0]]       ## 打飞：胳膊拖在后头，落地的时候贴着身子
const TEETH: Array[float] = [0.02, 0.11, 0.0, 0.08, 0.15, 0.03, 0.10, 0.0, 0.12, 0.05, 0.14, 0.02, 0.09]          ## 破袖下边一长一短
const TORSO: Array[Vector2] = [Vector2(-0.50, 0.0), Vector2(-0.41, 0.08), Vector2(-0.34, 0.30), Vector2(-0.34, 0.62), Vector2(-0.33, 0.96), Vector2(-0.27, 1.24),
	Vector2(-0.19, 1.40), Vector2(-0.06, 1.48), Vector2(0.10, 1.49), Vector2(0.21, 1.43), Vector2(0.24, 1.28), Vector2(0.21, 1.02), Vector2(0.20, 0.66),
	Vector2(0.27, 0.32), Vector2(0.37, 0.08), Vector2(0.46, 0.0),
	Vector2(0.30, -0.12), Vector2(0.18, 0.04), Vector2(0.02, -0.20), Vector2(-0.14, 0.03), Vector2(-0.30, -0.13)]       ## 最后几个是墨摆底下的破边，站着的时候埋在地里，飞起来才看得见
const HEM: int = 16                  ## TORSO 里从第几个起是底下的破边
const FAR: float = -3.15             ## 墨从墙根哪儿起往前滑（前后）
const TURN: float = 8.0              ## 掉头用几格。只是画出来的，打到哪边照 waver.gd 的 facing，当场就算

## 画的时候只看这一排数：在哪、离地多高、转多少，胳膊的五个角度，被打得往右歪多少，立起来几成、宽几成、碎掉几成，地上那摊多宽、鼓多高，里头那个人立起来几成、手挥到哪，
## 脸转到哪边（1 朝右，-1 朝左，中间就是正转着身）
enum { X, Y, Z, LIFT, TILT, ARM, FORE, LONG, FLOW, LEAN, SWAY, TALL, WIDE, GONE, POOL, HUMP, MAN, WAVE, SIDE, MANY }

var _wall: Node3D = Node3D.new()
var _soft: ImmediateMesh = ImmediateMesh.new()
var _core: ImmediateMesh = ImmediateMesh.new()
var _wet: ImmediateMesh = ImmediateMesh.new()
var _wet_paint: ShaderMaterial
var _ink: ImmediateMesh = ImmediateMesh.new()
var _ink_paint: ShaderMaterial
var _man: ImmediateMesh = ImmediateMesh.new()
var _man_paint: ShaderMaterial
var _now: PackedFloat32Array = []
var _last: PackedFloat32Array = []
var _side: float = 1.0
var _yaw: float = 0.0                # 身子转到哪了：0 朝右，PI 朝左
var _clock: float = 0.0
var _flow: float = -90.0             # 袖子这会儿飘到哪了，比胳膊慢半拍
var _tip: Vector2 = Vector2.ZERO     # 袖口在世界里哪儿
var _wall_state: String = ""
var _trail: float = NAN
var _was: String = ""                # 上一格在哪个状态
var _from: PackedFloat32Array = []   # 换状态的时候胳膊在哪儿，几格里揉过去
var _mix: float = 1.0
var _aloft: float = 0.0              # 换状态的那一格它还要几格才落地，0 = 在地上


func _init() -> void:
	_now.resize(MANY)
	_wall.top_level = true
	add_child(_wall)
	_sheet(_wall, _wet, WET, -0.012)
	_wet_paint = _wall.get_child(0).material_override
	_sheet(_wall, _soft, SOFT, -0.006)
	_sheet(_wall, _core, INK, 0.0)
	_sheet(self, _ink, INK, 0.0)
	_ink_paint = get_child(-1).material_override
	_sheet(self, _man, INK, 0.02)
	_man_paint = get_child(-1).material_override
	add_child(Warm.new(_man_paint))


func _sheet(to: Node3D, m: ImmediateMesh, c: Color, z: float) -> void:
	var paint: ShaderMaterial = ShaderMaterial.new()
	paint.shader = PAINT
	paint.set_shader_parameter("tint", Vector3(c.r, c.g, c.b))
	var i: MeshInstance3D = MeshInstance3D.new()
	i.mesh = m
	i.material_override = paint
	i.position.z = z
	to.add_child(i)


## 影子贴在墙上哪儿。
func stick(at: Vector3) -> void:
	_wall.position = at + Vector3(0.0, 0.0, 0.02)
	_wall_state = ""


## 袖口这会儿在哪，金芒跟着它。
func cuff() -> Vector2:
	return _tip


# ---------------- 每一格 ----------------

func show_state(state: String, t: float, at: Vector3, face: int, body: RefCounted) -> void:
	_clock += 1.0
	_side = float(face)
	_yaw = move_toward(_yaw, 0.0 if face > 0 else PI, PI / TURN)
	_last = _now.duplicate()
	if state != _was:
		_was = state
		_from = _now.duplicate()
		_mix = 0.0
		_aloft = body.to_ground()
	var p: PackedFloat32Array = []
	p.resize(MANY)
	p[X] = at.x + body.jolt
	p[Y] = at.y
	p[LIFT] = body.lift
	p[TILT] = -body.tilt                # 身子那边往右倒算正，画的时候往左转算正
	p[SIDE] = cos(_yaw)
	p[TALL] = 1.0
	p[WIDE] = 1.0
	p[POOL] = 0.66
	p[HUMP] = 0.13
	_arm(p, REST, REST, 0.0)
	p[ARM] += sin(_clock * 0.05) * 3.0
	_wall_paint(state, t)
	match state:
		"wall", "stop":
			p[TALL] = 0.0
			p[POOL] = 0.0
		"drip":
			p[TALL] = 0.0
			p[Z] = FAR
			p[POOL] = 0.46 * smoothstep(14.0, 60.0, t)
			p[HUMP] = 0.10 * smoothstep(14.0, 60.0, t)
		"slide":
			p[TALL] = 0.0
			p[Z] = FAR * (1.0 - smoothstep(0.0, 16.0, t))
			p[POOL] = 0.62
			p[HUMP] = 0.15
			_leave_trail(at, t > 10.0)
		"rise":
			_grow(p, t / 30.0)
			_trail = NAN
		"bye":
			_keys(p, BYE, t)
		"sink":
			_grow(p, 1.0 - t / 26.0)
		"back":
			var off: float = absf(at.x - _wall.position.x)
			p[TALL] = 0.0
			p[Z] = FAR * minf(1.0 - smoothstep(0.0, 3.0, off), smoothstep(0.0, 16.0, t))       # 快到墙跟前才往墙根拐
			p[POOL] = lerpf(0.9, 0.62, minf(t / 10.0, 1.0))
			p[HUMP] = 0.15
			if off > 3.0:
				_leave_trail(at)
		"climb":
			_trail = NAN
			p[TALL] = 0.0
			p[Z] = FAR
			p[POOL] = 0.62 * (1.0 - smoothstep(4.0, 46.0, t))
			p[HUMP] = 0.15 * (1.0 - smoothstep(4.0, 46.0, t))
		"sweep":
			_keys(p, SWEEP, t)
		"push":
			_keys(p, PUSH, t)
		"parried":
			if t < 11.0:                    # 墨震散，露出里面那个人
				p[TALL] = 0.0
				p[POOL] = 0.8
				p[HUMP] = 0.10
			else:                           # 墨又从地上裹上来
				_grow(p, (t - 11.0) / 8.0)
			p[MAN] = 1.0 if p[TALL] < 0.95 else 0.0
			p[WAVE] = 0.6
		"fly":
			if body.phase == "down":
				var d: float = clampf(body.at / 9.0, 0.0, 1.0)
				p[TILT] = 0.0
				p[TALL] = 0.0
				p[POOL] = lerpf(0.6, 0.92, d)
				p[HUMP] = lerpf(0.42, 0.17, d)
			elif body.phase == "rise":
				p[TILT] = 0.0
				_grow(p, body.k())
			else:
				p[POOL] = 0.0
				p[TALL] = lerpf(_from[TALL], 1.0, clampf(t / 4.0, 0.0, 1.0))
				_keys(p, FLY, body.k() * 23.0)
		"dead":
			_melt(p, t, body)
		"gone":
			p[TALL] = 0.0
			p[POOL] = 0.0
	if state in ["idle", "near", "stun", "sweep", "push"]:
		p[SWAY] = rad_to_deg(body.lean)
	_man_paint.set_shader_parameter("gone", clampf((t - 22.0) / 60.0, 0.0, 1.0) if state == "dead" else 0.0)
	_mix = minf(_mix + 0.2, 1.0)
	for i: int in range(ARM, SWAY + 1):
		p[i] = lerpf(_from[i], p[i], _mix)
	_flow = lerpf(_flow, p[FLOW], 0.45)
	p[FLOW] = _flow
	_now = p
	_paint(p)


## 贴着地滑，一路留下几摊。
func _leave_trail(at: Vector3, wet: bool = true) -> void:
	if is_nan(_trail) or absf(at.x - _trail) > 0.42:
		_trail = at.x
		if wet:
			get_tree().call_group("ink", "stain", at.x, at.y, 0.66, 0.42, 110.0)


func _arm(p: PackedFloat32Array, a: Array, b: Array, k: float) -> void:
	for i: int in 5:
		p[ARM + i] = lerpf(a[i + 1], b[i + 1], k)


## 照格数查姿势，中间按曲线走，不一顿一顿的。
func _keys(p: PackedFloat32Array, list: Array[Array], t: float) -> void:
	var i: int = 0
	while i < list.size() - 2 and t >= list[i + 1][0]:
		i += 1
	var a: Array = list[i]
	var b: Array = list[i + 1]
	var k: float = clampf(inverse_lerp(a[0], b[0], t), 0.0, 1.0)
	var pre: Array = list[maxi(i - 1, 0)]
	var post: Array = list[mini(i + 2, list.size() - 1)]
	for q: int in 5:
		p[ARM + q] = cubic_interpolate_in_time(a[q + 1], b[q + 1], pre[q + 1], post[q + 1], k, b[0] - a[0], minf(pre[0] - a[0], -0.01), maxf(post[0] - a[0], b[0] - a[0] + 0.01))


## 从地上那摊墨里立起来，k 从 0 到 1。
func _grow(p: PackedFloat32Array, k: float) -> void:
	k = clampf(k, 0.0, 1.0)
	p[TALL] = maxf(1.0 - pow(1.0 - k, 2.2), 0.06) + sin(k * PI) * 0.05
	p[WIDE] = lerpf(1.7, 1.0, smoothstep(0.0, 0.8, k))
	p[POOL] = lerpf(0.9, 0.66, k)
	p[ARM] = lerpf(-70.0, p[ARM], k)
	p[FORE] = lerpf(0.0, p[FORE], k)


## 散掉，从挨这一刀以前的样子接着变：立着的往下塌，袖子一边往回缩，不然塌平了地上还横着一条；在半空里的，一路飞一路碎成墨点往下掉，落地正好掉光；
## 本来就是一摊的，只剩那一摊。里头那个人从墨里立起来，挥一下手，淡掉。
func _melt(p: PackedFloat32Array, t: float, body: RefCounted) -> void:
	var loose: bool = _aloft > 0.0 or absf(_from[TILT]) > 0.2
	var land: float = 8.0 if loose else 0.0          # 从第几格起地上才有东西（waver.gd 的 FALL）
	if loose:
		p[TALL] = _from[TALL]
		p[GONE] = 1.0 - body.to_ground() / _aloft if _aloft > 0.0 else minf(t / land, 1.0)
		if body.airborne():
			var flat: float = clampf(absf(p[TILT]) / 1.43, 0.0, 1.0)
			get_tree().call_group("ink", "crumble", Vector2(p[X], p[Y] + p[LIFT] + lerpf(0.875, 0.32, flat)), Vector2(0.6, 1.6).lerp(Vector2(1.6, 0.6), flat),
				Vector2(p[X] - _last[X], p[LIFT] - _last[LIFT]) * 60.0, 3)
	else:
		p[TILT] = 0.0
		p[TALL] = _from[TALL] * (1.0 - smoothstep(0.0, 26.0, t))
		p[WIDE] = _from[WIDE] + t / 52.0
		p[LONG] = _from[LONG] * smoothstep(0.0, 0.6, p[TALL])
	p[POOL] = lerpf(_from[POOL], 1.0, ease(clampf((t - land) / 26.0, 0.0, 1.0), 0.28 if loose else 0.5)) * (1.0 - smoothstep(40.0, 84.0, t))
	p[HUMP] = _from[HUMP] * (1.0 - smoothstep(10.0, 60.0, t))
	var up: float = 1.0 if _from[MAN] > 0.0 else (0.0 if loose else minf(_from[TALL], 1.0))
	p[MAN] = lerpf(up, 1.0, smoothstep(land * 1.5, land * 1.5 + 10.0, t))        # 先有那摊墨，人才从里头立起来
	p[WAVE] = lerpf(_from[WAVE], sin(t * 0.075), minf(t / 8.0, 1.0))


## 慢镜：两格之间。
func between(k: float) -> void:
	if _last.size() != MANY:
		return
	var p: PackedFloat32Array = _now.duplicate()
	for i: int in MANY:
		p[i] = lerpf(_last[i], _now[i], k)
	_paint(p)


# ---------------- 画：地上的 ----------------

func _paint(p: PackedFloat32Array) -> void:
	global_position = Vector3(p[X], p[Y], 0.0)
	rotation.z = 0.0
	_ink.clear_surfaces()
	_man.clear_surfaces()
	var beast: bool = p[TALL] > 0.02 and p[GONE] < 1.0
	_ink_paint.set_shader_parameter("gone", p[GONE] if beast else 0.0)
	_ink_paint.set_shader_parameter("hold", Vector2(p[X], p[Y] + p[LIFT]))
	var any: bool = beast or p[POOL] > 0.02
	if any:
		_ink.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	if p[POOL] > 0.02:
		_puddle(p[POOL], p[HUMP], p[Z])
	if beast:
		_beast(p)
	if any:
		_ink.surface_end()
	if p[MAN] > 0.02:
		_man.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		_person(_man, p[WAVE], _side, 1.0, p[MAN], 0.0)
		_man.surface_end()


## 贴着地的一摊：地上一片扁的，再鼓起来一点，侧着看得见。
func _puddle(w: float, h: float, z: float) -> void:
	var n: int = 18
	for i: int in n:
		var a: float = TAU * i / n
		var b: float = TAU * (i + 1) / n
		for v: Vector3 in [Vector3(0.0, 0.012, z), _rim(a, w, z), _rim(b, w, z)]:
			_ink.surface_add_vertex(v)
	for i: int in n:
		var a: float = PI * i / n
		var b: float = PI * (i + 1) / n
		for v: Vector3 in [Vector3(0.0, 0.0, z), _top(a, w, h, z), _top(b, w, h, z)]:
			_ink.surface_add_vertex(v)


func _rim(a: float, w: float, z: float) -> Vector3:
	return Vector3(cos(a) * w * 1.12, 0.012, z + sin(a) * w * 0.55)


func _top(a: float, w: float, h: float, z: float) -> Vector3:
	return Vector3(cos(a) * w * (1.0 + 0.06 * sin(_clock * 0.31 + a * 4.0)), sin(a) * h * (1.0 + 0.10 * sin(_clock * 0.23 + a * 7.0)), z)


## 身子那一圈轮廓，f = 脸转到哪边。掉头的时候头和胳膊绕着身子转过去，身子有厚薄，不能跟着压成一条线：左边的轮廓慢慢换成翻了面以后左边的那条。
## TORSO 是左右对着排的，反过来数就是翻了面的那一圈。
static func outline(f: float) -> PackedVector2Array:
	var out: PackedVector2Array = []
	for i: int in TORSO.size():
		var over: Vector2 = TORSO[(HEM - 1 - i) if i < HEM else (TORSO.size() - 1 + HEM - i)]
		out.append(Vector2(-over.x, over.y).lerp(TORSO[i], (f + 1.0) * 0.5))
	return out


## 墨兽：下身摊在地上，上身清瘦，一只手藏在墨里，另一只拖着大破袖。
func _beast(p: PackedFloat32Array) -> void:
	var f: float = p[SIDE]
	var lean: float = deg_to_rad(p[LEAN] * f + p[SWAY])
	var spin: Transform2D = Transform2D(p[TILT], Vector2.ZERO)
	var piv: Vector2 = Vector2(0.0, 0.875)
	var low: float = 0.875 - lerpf(0.875, 0.32, clampf(absf(p[TILT]) / 1.43, 0.0, 1.0))
	var put: Callable = func(v: Vector2) -> Vector2:
		var q: Vector2 = Vector2((v.x + lean * maxf(v.y - 0.25, 0.0)) * p[WIDE], v.y * p[TALL])
		if p[TILT] != 0.0:
			q = spin * (q - piv) + piv - Vector2(0.0, low)
		return q + Vector2(0.0, p[LIFT])
	var body: PackedVector2Array = []
	for v: Vector2 in outline(f):
		body.append(put.call(v))
	_fan(_ink, put.call(Vector2(-0.04 * f, 0.8)), body, true)
	var head: PackedVector2Array = []
	for i: int in 16:
		head.append(put.call(Vector2(0.10 * f, 1.71) + Vector2.from_angle(TAU * i / 16.0) * Vector2(0.122, 0.165)))
	_fan(_ink, put.call(Vector2(0.10 * f, 1.71)), head, true)
	_fan(_ink, put.call(Vector2(0.08 * f, 1.52)), PackedVector2Array([put.call(Vector2(0.08 * f - 0.10, 1.42)), put.call(Vector2(0.08 * f + 0.10, 1.42)),
		put.call(Vector2(0.10 * f + 0.06, 1.62)), put.call(Vector2(0.10 * f - 0.06, 1.62))]), true)
	# 胳膊和袖子
	var flat: Vector2 = Vector2(f, 1.0)
	var sh: Vector2 = Vector2(0.17, 1.38)
	var a1: float = deg_to_rad(p[ARM])
	var a2: float = deg_to_rad(p[ARM] + p[FORE])
	var el: Vector2 = sh + Vector2.from_angle(a1) * 0.43 * p[LONG]
	var hd: Vector2 = el + Vector2.from_angle(a2) * 0.45 * p[LONG]
	_limb(_ink, put.call(sh * flat), put.call(el * flat), 0.095, 0.075)
	_limb(_ink, put.call(el * flat), put.call(hd * flat), 0.075, 0.045)
	var n: int = TEETH.size() - 1
	var up: PackedVector2Array = []
	var down: PackedVector2Array = []
	for i: int in n + 1:
		var u: float = float(i) / n
		var on: Vector2 = sh.lerp(el, u * 2.0) if u < 0.5 else el.lerp(hd, u * 2.0 - 1.0)
		var way: float = deg_to_rad(lerpf(-90.0, p[FLOW], smoothstep(0.05, 0.7, u)))
		var drop: float = lerpf(0.20, 0.56, u) + TEETH[i] * (0.4 + u) + 0.02 * sin(_clock * 0.13 + i * 1.9)
		up.append(put.call(on * flat))
		down.append(put.call((on + Vector2.from_angle(way) * drop) * flat))
	for i: int in n:
		for v: Vector2 in [up[i], down[i], up[i + 1], up[i + 1], down[i], down[i + 1]]:
			_ink.surface_add_vertex(Vector3(v.x, v.y, 0.0))
	var tip: Vector2 = put.call(hd * flat)
	_tip = Vector2(p[X], p[Y]) + tip


# ---------------- 画：墙上的 ----------------

func _wall_paint(state: String, t: float) -> void:
	if state == "wall" or state == "stop":
		var wave: float = lerpf(0.2, sin(_clock * 0.045), minf(t / 24.0, 1.0)) if state == "wall" else sin((_clock - t) * 0.045) * maxf(1.0 - t / 8.0, 0.0) + 0.2 * minf(t / 8.0, 1.0)
		_wet.clear_surfaces()
		_on_wall(wave, 0.0, 1.0, 1.0)
	elif state == "drip":
		var k: float = clampf(t / 56.0, 0.0, 1.0)
		if t <= 1.0:
			_wet.clear_surfaces()
			_wet.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
			_person(_wet, 0.2, -1.0, 1.0, 1.0, 0.012)
			_wet.surface_end()
		var c: Color = DRY.lerp(WET, clampf(t / 40.0, 0.0, 1.0))
		_wet_paint.set_shader_parameter("tint", Vector3(c.r, c.g, c.b))
		_seep(k)
	elif state == "climb":                      # 倒着来一遍：从墙根往上洇，湿痕跟着干
		var c: Color = WET.lerp(DRY, clampf(t / 50.0, 0.0, 1.0))
		_wet_paint.set_shader_parameter("tint", Vector3(c.r, c.g, c.b))
		_seep(1.0 - clampf(t / 56.0, 0.0, 1.0))
	elif _wall_state in ["wall", "stop", "drip", "climb"]:
		_soft.clear_surfaces()
		_core.clear_surfaces()
	_wall_state = state


## 墙上的影子淌下来几成了，1 = 全淌到墙根。
func _seep(k: float) -> void:
	_on_wall(lerpf(0.2, 5.0, smoothstep(0.0, 0.7, k)), k, 1.0 + 0.25 * k, maxf(1.0 - pow(k, 1.25), 0.03))


func _on_wall(wave: float, k: float, sx: float, sy: float) -> void:
	for m: ImmediateMesh in [_soft, _core]:
		m.clear_surfaces()
		m.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		var fat: float = 0.026 if m == _soft else 0.0
		_person(m, wave, -1.0, sx, sy, fat)
		if k > 0.0:                             # 顺墙往下淌的几道
			for i: int in 7:
				var x: float = (-0.21 + i * 0.07) * (1.0 + 0.5 * k)
				var top: float = 1.45 * sy + 0.05 * (i % 3)
				var long: float = minf(k * 2.1 - i % 4 * 0.13, top)
				if long > 0.0:
					_limb(m, Vector2(x, top), Vector2(x, top - long), 0.018 + fat, 0.028 + fat)
		m.surface_end()


## 生前的人：清瘦、工整，单抬一只手挥别。f = 挥的那只手在哪边，wave -1 到 1，fat 描粗多少。
func _person(m: ImmediateMesh, wave: float, f: float, sx: float, sy: float, fat: float) -> void:
	var put: Callable = func(v: Vector2) -> Vector2: return Vector2(v.x * f * (sx + (1.0 - sy) * 1.5 * (1.0 - v.y / 1.9)), v.y * sy)
	for leg: float in [-1.0, 1.0]:
		_limb(m, put.call(Vector2(0.065 * leg, 0.46)), put.call(Vector2(0.075 * leg, 0.05)), 0.058 + fat, 0.040 + fat)
		_limb(m, put.call(Vector2(0.075 * leg, 0.035)), put.call(Vector2(0.115 * leg, 0.030)), 0.036 + fat, 0.028 + fat)
	var robe: PackedVector2Array = []
	for v: Vector2 in [Vector2(-0.175, 0.36), Vector2(-0.150, 0.80), Vector2(-0.120, 1.08), Vector2(-0.165, 1.36), Vector2(-0.150, 1.43), Vector2(-0.05, 1.475),
			Vector2(0.05, 1.475), Vector2(0.150, 1.43), Vector2(0.165, 1.36), Vector2(0.120, 1.08), Vector2(0.150, 0.80), Vector2(0.175, 0.36)]:
		robe.append(put.call(v + Vector2(signf(v.x) * fat, signf(v.y - 0.9) * fat)))
	_fan(m, put.call(Vector2(0.0, 0.95)), robe, true)
	_limb(m, put.call(Vector2(0.0, 1.42)), put.call(Vector2(0.0, 1.57)), 0.045 + fat, 0.042 + fat)
	var head: PackedVector2Array = []
	for i: int in 16:
		head.append(put.call(Vector2(0.0, 1.655) + Vector2.from_angle(TAU * i / 16.0) * Vector2(0.092 + fat, 0.128 + fat)))
	_fan(m, put.call(Vector2(0.0, 1.655)), head, true)
	# 垂着的那只手
	_limb(m, put.call(Vector2(-0.160, 1.38)), put.call(Vector2(-0.205, 1.10)), 0.045 + fat, 0.038 + fat)
	_limb(m, put.call(Vector2(-0.205, 1.10)), put.call(Vector2(-0.190, 0.82)), 0.038 + fat, 0.028 + fat)
	# 挥别的那只手
	var el: Vector2 = Vector2(0.395, 1.50)
	var hd: Vector2 = el + Vector2(sin(deg_to_rad(10.0 + 26.0 * wave)), cos(deg_to_rad(10.0 + 26.0 * wave))) * 0.30
	var tip: Vector2 = hd + (hd - el).normalized().rotated(deg_to_rad(-10.0 * wave)) * 0.11
	_limb(m, put.call(Vector2(0.155, 1.37)), put.call(el), 0.048 + fat, 0.040 + fat)
	_limb(m, put.call(el), put.call(hd), 0.038 + fat, 0.026 + fat)
	_limb(m, put.call(hd), put.call(tip), 0.036 + fat, 0.024 + fat)


# ---------------- 画：最小的几样 ----------------

## 一圈点，都连到 mid 上。shut = 头尾接上。
func _fan(m: ImmediateMesh, mid: Vector2, ring: PackedVector2Array, shut: bool) -> void:
	for i: int in ring.size() - int(not shut):
		var b: Vector2 = ring[(i + 1) % ring.size()]
		m.surface_add_vertex(Vector3(mid.x, mid.y, 0.0))
		m.surface_add_vertex(Vector3(ring[i].x, ring[i].y, 0.0))
		m.surface_add_vertex(Vector3(b.x, b.y, 0.0))


## 两头圆的一截，从 a 到 b，粗细从 ra 到 rb。
func _limb(m: ImmediateMesh, a: Vector2, b: Vector2, ra: float, rb: float) -> void:
	var n: Vector2 = (b - a).orthogonal().normalized() if a.distance_to(b) > 0.001 else Vector2.UP
	for v: Vector2 in [a + n * ra, a - n * ra, b + n * rb, b + n * rb, a - n * ra, b - n * rb]:
		m.surface_add_vertex(Vector3(v.x, v.y, 0.0))
	for e: Array in [[a, ra], [b, rb]]:
		for i: int in 10:
			var p: Vector2 = e[0] + Vector2.from_angle(TAU * i / 10.0) * e[1]
			var q: Vector2 = e[0] + Vector2.from_angle(TAU * (i + 1) / 10.0) * e[1]
			for v: Vector2 in [e[0], p, q]:
				m.surface_add_vertex(Vector3(v.x, v.y, 0.0))
