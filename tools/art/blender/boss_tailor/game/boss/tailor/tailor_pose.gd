extends RefCounted
## 裁缝的姿势：从烘好的数据里取一格（可以取两格之间），把上一段动作剩下的差慢慢消掉，算出全身每根骨头。
## 只算数、不画图，所以打架的脚本、画面、自检都能用。
##
## 接动作带着惯性：换过去那一刻，手脚原来往哪儿甩、甩多快，先接着甩，再被新动作拉回来（像弹簧一样收，不是一格一格匀过去）；
## 裙子和头发收得慢一倍。脚踩实了就钉在地上：进游戏以后她往前走多少由打架的脚本定，和编动作时不一样，不钉脚会打滑，
## 所以用 pin() 按两节腿重新算一遍膝盖，脚一离地再慢慢回到动作里该在的地方。
##
## 存的是每根骨头相对父骨的转动，接动作时胳膊腿不会缩短；裙摆挂在胯上、头发挂在头上。
## 接动作时，胳膊每一节按“相对胸口”、腿每一节按“相对胯”的朝向各走各的近路：要是一节一节相对父骨去转，几节叠起来手会抡一大圈。
## 朝左时整个人左右翻过来画（和游戏里别的角色一样）。转身那一下，用 flip() 把现在的姿势换算到翻过来的那边，
## 画面一点不跳，再从那个姿势拧到新动作。
##
## 坐标是她自己的：x 朝她面前，y 朝上，z 朝镜头，单位米，原点在胯正下方的地面上。

const Data: GDScript = preload("res://boss/tailor/tailor_data.gd")
const RY180: Quaternion = Quaternion(0.0, 1.0, 0.0, 0.0)

var nb: int
var nc: int
var stride: int
var hips: int
var hand: Array[int] = [0, 0]                   # 右手、左手
var foot: Array[int] = [0, 0]                   # 右脚、左脚
var par: PackedInt32Array
var car: PackedInt32Array
var mirror: PackedInt32Array
var rest: PackedVector3Array
var _arm: PackedVector3Array                    # 每根身子骨头离父骨多远（不动时）
var _limb: PackedInt32Array                     # 胳膊腿的骨头：接动作时相对哪根骨头（胸口 / 胯）转；别的 -1
var _raw: Array[Quaternion] = []
var _mix: Array[Quaternion] = []

var q: Array[Quaternion] = []                   # 相对父骨（布骨头：相对挂点）
var p: PackedVector3Array                       # 布骨头相对挂点的位置
var hip: Vector2 = Vector2.ZERO                 # 胯的高、深
var gq: Array[Quaternion] = []                  # 全身坐标
var gp: PackedVector3Array
var blade: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var blade_size: PackedFloat32Array = PackedFloat32Array([1.0, 1.0])
var blade_on: Array[bool] = [true, true]
var blade_held: Array[bool] = [true, true]

var _row: PackedFloat32Array
var _oq: PackedVector3Array                     # 接动作时要慢慢消掉的差（转轴 × 角度）
var _vq: PackedVector3Array                     # 那一刻差得有多快（每格）
var _op: PackedVector3Array
var _vp: PackedVector3Array
var _ohip: Vector2 = Vector2.ZERO
var _vhip: Vector2 = Vector2.ZERO
var _was: Dictionary = {}                       # 上一格画出来的样子，用来算甩得多快
var _pins: Array = [[false, 0.0, Vector2.ZERO, 0.0], [false, 0.0, Vector2.ZERO, 0.0]]      # 右脚、左脚：钉着没有、钉在世界哪儿、挪了多少、正在调步（格）
var _ob: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var _os: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _slot: Array[int] = [-9, -9]                # 两片刃上一格挂在哪只手上（0 = 飞着、吊着；-9 = 不管）
var _last: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]    # 上一格画在哪
var _last_at: float = 0.0
var _jb: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]      # 脱手、接回手里那一下差多少，慢慢收掉
var _jt: Array[float] = [99.0, 99.0]
var _has_off: bool = false
var far: float = 0.0                            # 上一次 hand_over() 量到的：手、刃尖要挪多远


func _init() -> void:
	var j: Dictionary = Data.J
	nb = int(j["nb"])
	nc = int(j["nc"])
	stride = int(j["stride"])
	par = PackedInt32Array(j["par"])
	car = PackedInt32Array(j["car"])
	mirror = PackedInt32Array(j["mirror"])
	var names: Array = j["names"]
	hips = names.find("hips")
	hand = [names.find("hand_R"), names.find("hand_L")]
	foot = [names.find("foot_R"), names.find("foot_L")]
	for a: Array in j["rest"]:
		rest.append(Vector3(a[0], a[1], a[2]))
	_arm.resize(nb)
	for b: int in range(nb):
		_arm[b] = rest[b] - rest[maxi(par[b], 0)]
	_limb.resize(nb)
	_limb.fill(-1)
	for b: int in range(nb):
		for k: String in ["shoulder_", "uarm_", "farm_", "hand_"]:
			if str(names[b]).begins_with(k):
				_limb[b] = names.find("chest")
		for k: String in ["thigh_", "shin_", "foot_", "toe_"]:
			if str(names[b]).begins_with(k):
				_limb[b] = hips
	var n: int = nb + nc
	q.resize(n)
	gq.resize(n)
	_oq.resize(n)
	_vq.resize(n)
	_raw.resize(nb)
	_mix.resize(nb)
	p.resize(nc)
	_op.resize(nc)
	_vp.resize(nc)
	gp.resize(n)
	q.fill(Quaternion.IDENTITY)
	gq.fill(Quaternion.IDENTITY)


func bone(name: String) -> int:
	return (Data.J["names"] as Array).find(name)


## 取某段动作的第 f 格（小数 = 两格之间）。gone 是从这段动作的起点往前走了多少米。
## age 是换到这段动作以后过了几格，all 是打算用几格接过来（负的 age = 不接，直接就是它）。
## aim：手里放出去的剪子往前挪多少米（弹粉线三裁，粉线弹在主角站的地方）；离她越远挪得越足，刚脱手时不跳。
func take(c: Dictionary, f: float, gone: float, age: float = -1.0, all: float = 8.0, aim: float = 0.0) -> void:
	_read_row(c, f)
	if _has_off and age > maxf(all * 2.0, 26.0) * 1.7:
		_has_off = false
	if not _has_off or age < 0.0:
		_solve(c, f, gone, Vector2.ZERO, Vector2.ZERO, aim)
		return
	_solve(c, f, gone, _spring(age, all), _spring(age, maxf(all * 2.0, 26.0)), aim)


## 弹簧收到第 age 格还剩：差的几成、速度带出去几格的路。
static func _spring(age: float, all: float) -> Vector2:
	var w: float = 5.0 / maxf(all, 1.0)
	var e: float = exp(-w * age)
	return Vector2((1.0 + w * age) * e, age * e)


static func _turn(v: Vector3) -> Quaternion:
	var a: float = v.length()
	return Quaternion(v / a, a) if a > 0.00001 else Quaternion.IDENTITY


## 一个转动写成 转轴 × 角度（走近路）。
static func _log(r: Quaternion) -> Vector3:
	var v: Vector3 = Vector3(r.x, r.y, r.z)
	var m: float = v.length()
	if m < 0.000001:
		return Vector3.ZERO
	return v * (2.0 * atan2(m, absf(r.w)) / m * (1.0 if r.w >= 0.0 else -1.0))


func _read_row(c: Dictionary, f: float) -> void:
	var n: int = c["n"]
	var i0: int = clampi(int(f), 0, n - 1)
	var i1: int = i0 + 1
	if i1 >= n:
		i1 = 0 if bool(c["loop"]) else n - 1
	var u: float = clampf(f - float(i0), 0.0, 1.0)
	var a: int = (int(c["at"]) + i0) * stride
	var src: PackedFloat32Array = Data.P
	_row = src.slice(a, a + stride)
	if u > 0.02 and i1 != i0:
		var b: int = (int(c["at"]) + i1) * stride
		var e: int = stride - 18
		for k: int in range(e):
			_row[k] += (src[b + k] - _row[k]) * u
		for s: int in [e, e + 9]:                # 剪刃：两格挂法一样才能取中间
			if src[b + s] == _row[s]:
				for k: int in range(s, s + 9):
					_row[k] += (src[b + k] - _row[k]) * u


## w 管身子和剪刃，z 管裙摆头发；x 是差还留几成，y 是速度带出去几格的路。
func _solve(c: Dictionary, f: float, gone: float, w: Vector2, z: Vector2, aim: float) -> void:
	hip = Vector2(_row[0], _row[1]) + _ohip * w.x + _vhip * w.y
	var on: bool = w.x > 0.002
	var k: int = 2
	for b: int in range(nb):
		var r: Quaternion = Quaternion(_row[k], _row[k + 1], _row[k + 2], _row[k + 3]).normalized()
		if on:
			var a: int = _limb[b]
			var o: Quaternion = _turn(_oq[b] * w.x + _vq[b] * w.y)
			if a < 0:
				r = o * r
			else:
				var top: bool = par[b] == a
				_raw[b] = r if top else _raw[par[b]] * r
				_mix[b] = o * _raw[b]
				r = _mix[b] if top else _mix[par[b]].inverse() * _mix[b]
		q[b] = r
		k += 4
	for i: int in range(nc):
		var r: Quaternion = Quaternion(_row[k + 3], _row[k + 4], _row[k + 5], _row[k + 6]).normalized()
		var at: Vector3 = Vector3(_row[k], _row[k + 1], _row[k + 2])
		if z.x > 0.002:
			r = _turn(_oq[nb + i] * z.x + _vq[nb + i] * z.y) * r
			at += _op[i] * z.x + _vp[i] * z.y
		q[nb + i] = r
		p[i] = at
		k += 7
	_fk()
	var away: float = float(c["root"][clampi(roundi(f), 0, int(c["n"]) - 1)]) if str(c.get("ref", "")) == "root" else gone
	for i: int in range(2):
		var at: int = roundi(_row[k])
		blade_on[i] = at >= 0
		blade_held[i] = at > 0
		var t: Transform3D = Transform3D(Basis(Quaternion(_row[k + 4], _row[k + 5], _row[k + 6], _row[k + 7]).normalized()),
			Vector3(_row[k + 1], _row[k + 2], _row[k + 3]))
		if at > 0:
			var h: int = hand[at - 1]
			t = Transform3D(Basis(gq[h]), gp[h]) * t
		else:
			t.origin.x += drift(t.origin.x - away) * aim - away
		blade_size[i] = _row[k + 8]
		if on:
			t = Transform3D(Basis(Quaternion.IDENTITY.slerp(_ob[i].basis.get_rotation_quaternion(), w.x)) * t.basis, t.origin + _ob[i].origin * w.x)
			blade_size[i] += _os[i] * w.x
		blade[i] = t
		k += 9


func _fk() -> void:
	gq[0] = Quaternion.IDENTITY
	gp[0] = Vector3.ZERO
	for b: int in range(1, nb):
		if b == hips:
			gq[b] = q[b]
			gp[b] = Vector3(0.0, hip.x, hip.y)
			continue
		var a: int = par[b]
		gq[b] = gq[a] * q[b]
		gp[b] = gp[a] + gq[a] * _arm[b]
	for i: int in range(nc):
		var a: int = car[i]
		gq[nb + i] = gq[a] * q[nb + i]
		gp[nb + i] = gp[a] + gq[a] * p[i]


## 系在身上的线头这会儿在哪（见 tailor_data.gd 的 lines()）。
func tied(to: int, spot: Vector3) -> Vector3:
	if to >= 5:
		var t: Transform3D = blade[to - 5]
		return t.origin + Basis(t.basis.get_rotation_quaternion()) * spot * blade_size[to - 5]
	var b: int = hand[to - 1] if to <= 2 else foot[to - 3]
	return gp[b] + gq[b] * spot


## 离她 x 米远的东西跟着 aim 挪几成。
static func drift(x: float) -> float:
	return smoothstep(0.7, 2.2, x)


## 过了一格：把画出来的样子记下来（换动作时要知道手脚甩得多快）。
func keep() -> void:
	_was = {"q": q.duplicate(), "p": p.duplicate(), "hip": hip}


## 胳膊按相对胸口、腿按相对胯，别的照旧。
func _spread(from: Array[Quaternion]) -> Array[Quaternion]:
	var o: Array[Quaternion] = from.duplicate()
	for b: int in range(nb):
		if _limb[b] >= 0 and par[b] != _limb[b]:
			o[b] = o[par[b]] * from[b]
	return o


## 换动作：记下现在这个姿势和新动作第 f 格差多少、差得有多快，之后 take() 像弹簧一样收掉。
func hand_over(c: Dictionary, f: float, gone: float) -> void:
	var q0: Array[Quaternion] = q.duplicate()
	var p0: PackedVector3Array = p.duplicate()
	var h0: Vector2 = hip
	var b0: Array[Transform3D] = blade.duplicate()
	var s0: PackedFloat32Array = blade_size.duplicate()
	var on0: Array[bool] = blade_on.duplicate()
	var was: Dictionary = _was if not _was.is_empty() else {"q": q0, "p": p0, "hip": h0}
	_has_off = false
	take(c, f + 1.0, gone)
	var n1: Array[Quaternion] = _spread(q)
	var np1: PackedVector3Array = p.duplicate()
	var nh1: Vector2 = hip
	take(c, f, gone)
	var p1: PackedVector3Array = gp.duplicate()
	var b1: Array[Transform3D] = blade.duplicate()
	var n0: Array[Quaternion] = _spread(q)
	var d1: Array[Quaternion] = _spread(q0)
	var d0: Array[Quaternion] = _spread(was["q"])
	for b: int in range(nb + nc):
		_oq[b] = _log(d1[b] * n0[b].inverse())
		_vq[b] = (_log(d1[b] * d0[b].inverse()) - _log(n1[b] * n0[b].inverse())).limit_length(0.30)
	for i: int in range(nc):
		_op[i] = p0[i] - p[i]
		_vp[i] = ((p0[i] - (was["p"] as PackedVector3Array)[i]) - (np1[i] - p[i])).limit_length(0.05)
	_ohip = h0 - hip
	_vhip = ((h0 - (was["hip"] as Vector2)) - (nh1 - hip)).limit_length(0.05)
	# 剪刃要等手先摆回原来的位置再比，不然握着的刃会从手里飘出去
	q = q0
	p = p0
	hip = h0
	_fk()
	var k: int = stride - 18
	for i: int in range(2):
		var at: int = roundi(_row[k])
		var t: Transform3D = blade[i]
		if at > 0:
			var h: int = hand[at - 1]
			t = Transform3D(Basis(gq[h]), gp[h]) * Transform3D(Basis(Quaternion(_row[k + 4], _row[k + 5], _row[k + 6], _row[k + 7]).normalized()),
				Vector3(_row[k + 1], _row[k + 2], _row[k + 3]))
		if on0[i] and at >= 0:
			_ob[i] = Transform3D(Basis(b0[i].basis.get_rotation_quaternion() * t.basis.get_rotation_quaternion().inverse()), b0[i].origin - t.origin)
			_os[i] = s0[i] - blade_size[i]
		else:
			_ob[i] = Transform3D.IDENTITY
			_os[i] = 0.0
		k += 9
	# 两头差多远（米）：手和刃尖要走的路，差得远就得多接几格，不然胳膊一抽
	far = 0.0
	for i: int in range(2):
		far = maxf(far, p1[hand[i]].distance_to(gp[hand[i]]) * 1.3)
		if on0[i] and roundi(_row[stride - 18 + 9 * i]) >= 0:
			far = maxf(far, (b1[i] * Vector3(0, 1.1, 0)).distance_to(b0[i] * Vector3(0, 1.1, 0)))
	blade = b0
	_has_off = true
	for pinned: Array in _pins:                  # 钉脚挪的那一段已经算在这个姿势里了，别再挪一遍
		pinned[2] = Vector2.ZERO
		pinned[3] = 0.0
	_slot = [-9, -9]


## 朝向翻过来的那一刻：把现在这个姿势换算成翻过来以后的左右手，画面不变。之后接 hand_over()。
func flip() -> void:
	q = _mirror_q(q)
	p = _mirror_p(p)
	if not _was.is_empty():
		_was["q"] = _mirror_q(_was["q"])
		_was["p"] = _mirror_p(_was["p"])
	_pins = [_pins[1], _pins[0]]
	for k: Array in _pins:
		k[2] = Vector2(-k[2].x, k[2].y)
	var t: Array[Transform3D] = []
	for i: int in range(2):
		var b: Transform3D = blade[i]
		var m: Basis = Basis.from_scale(Vector3(-1, 1, 1)) * b.basis.orthonormalized() * Basis.from_scale(Vector3(1, 1, -1))
		t.append(Transform3D(m, Vector3(-b.origin.x, b.origin.y, b.origin.z)))
	blade = [t[1], t[0]]
	_slot = [-9, -9]
	_jt = [99.0, 99.0]
	blade_on = [blade_on[1], blade_on[0]]
	blade_held = [blade_held[1], blade_held[0]]
	blade_size = PackedFloat32Array([blade_size[1], blade_size[0]])
	_fk()


func _mirror_q(from: Array[Quaternion]) -> Array[Quaternion]:
	var o: Array[Quaternion] = from.duplicate()
	for b: int in range(nb + nc):
		var a: Quaternion = from[b]
		var m: Quaternion = Quaternion(-a.x, -a.y, a.z, a.w)
		o[mirror[b]] = RY180 * m if b == hips else m
	return o


func _mirror_p(from: PackedVector3Array) -> PackedVector3Array:
	var o: PackedVector3Array = from.duplicate()
	for i: int in range(nc):
		o[mirror[nb + i] - nb] = Vector3(from[i].x, from[i].y, -from[i].z)
	return o


# ---------------- 脚钉在地上 ----------------

const DRAG: float = 0.55                        # 脚最多离动作里该在的地方多远（米），再远就让它蹭着地跟过去
const SETTLE: float = 0.13                      # 两脚都踩着、偏了这么多，就抬起来调一小步
const STEP: float = 11.0                        # 调一步用几格

## 踩实的脚钉住。at 是胯在世界哪儿（米），face 是朝向，step 是离上一次画过了几格动作（同一格再画一遍 = 0）。still：站着、踱着的时候，偏多了可以自己调一步。
func pin(c: Dictionary, tick: int, at: float, face: float, step: float, still: bool) -> void:
	var row: Array = c["foot"][tick]
	for i: int in range(2):
		var k: Array = _pins[i]
		var toe: Vector3 = gp[foot[i] + 1]
		var o: Vector2 = k[2]
		if float(k[3]) > 0.0:                    # 正在调步
			var u0: float = 1.0 - float(k[3]) / STEP
			k[3] = maxf(float(k[3]) - step, 0.0)
			var u1: float = 1.0 - float(k[3]) / STEP
			o.x *= (1.0 - smoothstep(0.0, 1.0, u1)) / maxf(1.0 - smoothstep(0.0, 1.0, u0), 0.0001)
			o.y = sin(u1 * PI) * 0.07 + (float(row[i * 2 + 1]) - toe.y)
			k[0] = false
		elif int(row[i * 2]) > 0:
			var x: float = at + face * toe.x
			if not k[0]:
				k[0] = true
				k[1] = x + face * o.x
			o.x = (float(k[1]) - x) * face
			if absf(o.x) > DRAG:
				o.x = clampf(o.x, -DRAG, DRAG)
				k[1] = x + face * o.x
			o.y = lerpf(o.y, float(row[i * 2 + 1]) - toe.y, minf(0.4 * step, 1.0)) if _has_off else float(row[i * 2 + 1]) - toe.y
			if still and absf(o.x) > SETTLE and float(_pins[1 - i][3]) <= 0.0 and bool(_pins[1 - i][0]):
				k[3] = STEP
		else:
			k[0] = false
			if step > 0.0:
				o *= pow(0.80, step)
		k[2] = o
		if o.length_squared() > 0.00001:
			_leg(foot[i], o)


## 把一只脚往前、往上挪 o，膝盖按两节腿重算；脚面朝向不变。
func _leg(f: int, o: Vector2) -> void:
	var s: int = par[f]
	var t: int = par[s]
	var h: Vector3 = gp[t]
	var k: Vector3 = gp[s]
	var a: Vector3 = gp[f]
	var l1: float = h.distance_to(k)
	var l2: float = k.distance_to(a)
	var v: Vector3 = a + Vector3(o.x, o.y, 0.0) - h
	var d: float = clampf(v.length(), absf(l1 - l2) + 0.05, (l1 + l2) * 0.999)
	var n: Vector3 = v.normalized()
	var to: Vector3 = h + n * d
	var u: Vector3 = (a - h).normalized()
	var side: Vector3 = (k - h) - u * (k - h).dot(u)
	if side.length() < 0.02:
		side = gq[f] * Vector3.RIGHT
	side = (side - n * side.dot(n)).normalized()
	var m: float = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
	var knee: Vector3 = h + n * m + side * sqrt(maxf(l1 * l1 - m * m, 0.0))
	gq[t] = (Quaternion((k - h).normalized(), (knee - h).normalized()) * gq[t]).normalized()
	gq[s] = (Quaternion((a - k).normalized(), (to - knee).normalized()) * gq[s]).normalized()
	gp[s] = knee
	gp[f] = to
	gp[f + 1] += to - a
	q[t] = gq[par[t]].inverse() * gq[t]
	q[s] = gq[t].inverse() * gq[s]
	q[f] = gq[s].inverse() * gq[f]


## 刃脱手、接回手里的那一格不许跳：上一格画在哪就从哪接着走，差的那点几格里收掉。at、face、step 同 pin()。
func grip(at: float, face: float, step: float) -> void:
	for i: int in range(2):
		var now: int = roundi(_row[stride - 18 + 9 * i])
		var t: Transform3D = blade[i]
		if _slot[i] >= 0 and now >= 0 and signi(_slot[i]) != signi(now):
			var was: Vector3 = _last[i].origin - Vector3((at - _last_at) * face, 0.0, 0.0)
			_jb[i] = Transform3D(Basis(_last[i].basis.get_rotation_quaternion() * t.basis.get_rotation_quaternion().inverse()), was - t.origin)
			_jt[i] = 0.0
		if _jt[i] < 24.0:
			var w: float = _spring(_jt[i], 9.0).x
			blade[i] = Transform3D(Basis(Quaternion.IDENTITY.slerp(_jb[i].basis.get_rotation_quaternion(), w)) * t.basis, t.origin + _jb[i].origin * w)
			_jt[i] += step
		_slot[i] = now if blade_on[i] else -9
		_last[i] = blade[i]
	_last_at = at


## 在现在的姿势上再加一点别的动作（被架住时晃一下）：c 从第 0 格到第 f 格动了多少，就按 w 成加到身上；裙摆头发不动。
func press(c: Dictionary, f: float, w: float) -> void:
	if w <= 0.0:
		return
	var a0: int = int(c["at"]) * stride + 2
	var a1: int = (int(c["at"]) + clampi(int(f), 0, int(c["n"]) - 1)) * stride + 2
	var src: PackedFloat32Array = Data.P
	var held: Array[Transform3D] = []
	for i: int in range(2):
		var h: int = hand[i]
		held.append(Transform3D(Basis(gq[h]), gp[h]).affine_inverse() * blade[i])
	for b: int in range(1, nb):
		var k: int = b * 4
		var q0: Quaternion = Quaternion(src[a0 + k], src[a0 + k + 1], src[a0 + k + 2], src[a0 + k + 3]).normalized()
		var q1: Quaternion = Quaternion(src[a1 + k], src[a1 + k + 1], src[a1 + k + 2], src[a1 + k + 3]).normalized()
		q[b] = Quaternion.IDENTITY.slerp(q1 * q0.inverse(), w) * q[b]
	_fk()
	for i: int in range(2):
		if blade_held[i]:
			var h: int = hand[i]
			blade[i] = Transform3D(Basis(gq[h]), gp[h]) * held[i]
