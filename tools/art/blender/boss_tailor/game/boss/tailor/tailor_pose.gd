extends RefCounted
## 裁缝的姿势：从烘好的数据里取一格（可以取两格之间），把上一段动作剩下的差慢慢消掉，算出全身每根骨头。
## 只算数、不画图，所以打架的脚本、画面、自检都能用。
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
var _oq: Array[Quaternion] = []                 # 接动作时要慢慢消掉的差
var _op: PackedVector3Array
var _ohip: Vector2 = Vector2.ZERO
var _ob: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var _os: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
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
	_raw.resize(nb)
	_mix.resize(nb)
	p.resize(nc)
	_op.resize(nc)
	gp.resize(n)
	q.fill(Quaternion.IDENTITY)
	gq.fill(Quaternion.IDENTITY)
	_oq.fill(Quaternion.IDENTITY)


func bone(name: String) -> int:
	return (Data.J["names"] as Array).find(name)


## 取某段动作的第 f 格（小数 = 两格之间）。gone 是从这段动作的起点往前走了多少米。w 是上一段剩下的差还留几成。
## aim：手里放出去的剪子往前挪多少米（弹粉线三裁，粉线弹在主角站的地方）；离她越远挪得越足，刚脱手时不跳。
func take(c: Dictionary, f: float, gone: float, w: float = 0.0, aim: float = 0.0) -> void:
	_read_row(c, f)
	_solve(c, f, gone, w if _has_off else 0.0, aim)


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


func _solve(c: Dictionary, f: float, gone: float, w: float, aim: float) -> void:
	hip = Vector2(_row[0], _row[1]) + _ohip * w
	var k: int = 2
	for b: int in range(nb):
		var r: Quaternion = Quaternion(_row[k], _row[k + 1], _row[k + 2], _row[k + 3]).normalized()
		if w > 0.0:
			var a: int = _limb[b]
			if a < 0:
				r = Quaternion.IDENTITY.slerp(_oq[b], w) * r
			else:
				var top: bool = par[b] == a
				_raw[b] = r if top else _raw[par[b]] * r
				_mix[b] = Quaternion.IDENTITY.slerp(_oq[b], w) * _raw[b]
				r = _mix[b] if top else _mix[par[b]].inverse() * _mix[b]
		q[b] = r
		k += 4
	for i: int in range(nc):
		var r: Quaternion = Quaternion(_row[k + 3], _row[k + 4], _row[k + 5], _row[k + 6]).normalized()
		var at: Vector3 = Vector3(_row[k], _row[k + 1], _row[k + 2])
		if w > 0.0:
			r = Quaternion.IDENTITY.slerp(_oq[nb + i], w) * r
			at += _op[i] * w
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
		if w > 0.0:
			t = Transform3D(Basis(Quaternion.IDENTITY.slerp(_ob[i].basis.get_rotation_quaternion(), w)) * t.basis, t.origin + _ob[i].origin * w)
			blade_size[i] += _os[i] * w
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


## 换动作：记下现在这个姿势和新动作第 f 格差多少，之后 take() 按 w（1 → 0）慢慢消掉。
func hand_over(c: Dictionary, f: float, gone: float) -> void:
	var q0: Array[Quaternion] = q.duplicate()
	var p0: PackedVector3Array = p.duplicate()
	var h0: Vector2 = hip
	var b0: Array[Transform3D] = blade.duplicate()
	var s0: PackedFloat32Array = blade_size.duplicate()
	var on0: Array[bool] = blade_on.duplicate()
	_has_off = false
	take(c, f, gone)
	var p1: PackedVector3Array = gp.duplicate()
	var b1: Array[Transform3D] = blade.duplicate()
	for b: int in range(nb + nc):
		if b < nb and _limb[b] >= 0:
			var top: bool = par[b] == _limb[b]
			_mix[b] = q0[b] if top else _mix[par[b]] * q0[b]
			_raw[b] = q[b] if top else _raw[par[b]] * q[b]
			_oq[b] = _mix[b] * _raw[b].inverse()
		else:
			_oq[b] = q0[b] * q[b].inverse()
	for i: int in range(nc):
		_op[i] = p0[i] - p[i]
	_ohip = h0 - hip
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
	_has_off = true


## 朝向翻过来的那一刻：把现在这个姿势换算成翻过来以后的左右手，画面不变。之后接 hand_over()。
func flip() -> void:
	var q0: Array[Quaternion] = q.duplicate()
	var p0: PackedVector3Array = p.duplicate()
	for b: int in range(nb + nc):
		var a: Quaternion = q0[b]
		var m: Quaternion = Quaternion(-a.x, -a.y, a.z, a.w)
		q[mirror[b]] = RY180 * m if b == hips else m
	for i: int in range(nc):
		var v: Vector3 = p0[i]
		p[mirror[nb + i] - nb] = Vector3(v.x, v.y, -v.z)
	var t: Array[Transform3D] = []
	for i: int in range(2):
		var b: Transform3D = blade[i]
		var m: Basis = Basis.from_scale(Vector3(-1, 1, 1)) * b.basis.orthonormalized() * Basis.from_scale(Vector3(1, 1, -1))
		t.append(Transform3D(m, Vector3(-b.origin.x, b.origin.y, b.origin.z)))
	blade = [t[1], t[0]]
	blade_on = [blade_on[1], blade_on[0]]
	blade_held = [blade_held[1], blade_held[0]]
	blade_size = PackedFloat32Array([blade_size[1], blade_size[0]])
	_fk()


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
