extends RefCounted
## 裁缝的姿势：从烘好的数据里取一格（可以取两格之间），把上一段动作剩下的差慢慢消掉，算出全身每根骨头。
## 只算数、不画图，所以打架的脚本、画面、自检都能用。
##
## 接动作带着惯性：换过去那一刻，手脚原来往哪儿甩、甩多快，先接着甩，再被新动作拉回来（像弹簧一样收，不是一格一格匀过去）；
## 裙子和头发收得慢一倍。脚踩实了就钉在地上：进游戏以后她往前走多少由打架的脚本定，和编动作时不一样，不钉脚会打滑，
## 所以用 pin() 按两节腿重新算一遍膝盖和脚踝，脚一离地再慢慢回到动作里该在的地方。
##
## 存的是每根骨头相对父骨的转动，接动作时胳膊腿不会缩短；裙摆挂在胯上、头发挂在头上。
## 接动作时，胳膊每一节按“相对胸口”、腿每一节按“相对胯”的朝向各走各的近路：要是一节一节相对父骨去转，几节叠起来手会抡一大圈。
## 朝左时整个人左右翻过来画（和游戏里别的角色一样）。转身那一下，用 flip() 把现在的姿势换算到翻过来的那边，
## 画面一点不跳，再从那个姿势拧到新动作。
##
## 坐标是她自己的：x 朝她面前，y 朝上，z 朝镜头，单位米，原点在胯正下方的地面上。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const Boots = preload("res://foes/tailor/boots.gd")
const RY180: Quaternion = Quaternion(0.0, 1.0, 0.0, 0.0)

var nb: int
var nc: int
var stride: int
var hips: int
var chest: int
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
var _f: float = 0.0                             # 上一次取的是第几格
var _oq: PackedVector3Array                     # 接动作时要慢慢消掉的差（转轴 × 角度）
var _vq: PackedVector3Array                     # 那一刻差得有多快（每格）
var _op: PackedVector3Array
var _vp: PackedVector3Array
var _ohip: Vector2 = Vector2.ZERO
var _vhip: Vector2 = Vector2.ZERO
var _was: Dictionary = {}                       # 上一格画出来的样子，用来算甩得多快
var _feet: Array[Foot] = [Foot.new(), Foot.new()]       # 右脚、左脚
var boots: Boots
var _hinge: Array[Vector3] = []                 # 不动时右、左膝盖那根合页轴朝哪
var _unleg: Array[Basis] = []                   # 不动时右大腿、右小腿、左大腿、左小腿的三个轴（反过来的）
var _ob: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]
var _os: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _slot: Array[int] = [-9, -9]                # 两片刃上一格挂在哪只手上（0 = 飞着、吊着；-9 = 不管）
var _last: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]    # 上一格画在哪
var _last_at: float = 0.0
var _jb: Array[Transform3D] = [Transform3D.IDENTITY, Transform3D.IDENTITY]      # 脱手、接回手里那一下差多少，慢慢收掉
var _jt: Array[float] = [99.0, 99.0]
var _gap: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]                         # 刃尖和动作里差多少
var _shoved: Array[float] = [0.0, 0.0]          # 挨刀、被架住那一缩把两只前脚掌带偏了几米（贴着地滑的脚不跟着缩，不然一格蹿出去）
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
	chest = names.find("chest")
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
				_limb[b] = chest
		for k: String in ["thigh_", "shin_", "foot_", "toe_"]:
			if str(names[b]).begins_with(k):
				_limb[b] = hips
	var up: Array[Vector3] = []
	for f: int in foot:
		var s: int = par[f]
		var h: Vector3 = _arm[s].cross(Vector3.RIGHT).normalized()
		_hinge.append(h)
		_unleg.append(_frame(_arm[s], h).transposed())
		_unleg.append(_frame(_arm[f], h).transposed())
		up.append(-_arm[f].normalized())
	boots = Boots.new(j["boots"], up)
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
	_f = f
	_shoved = [0.0, 0.0]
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


## 系在身上的线头这会儿在哪（见 data.gd 的 lines()）。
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
	for i: int in range(2):
		var one: Foot = _feet[i]
		var up: bool = one.on < 0.5
		one.ankle = Vector3.ZERO                 # 钉脚挪的那一段已经算在这个姿势里了，别再挪一遍
		one.ball = Vector3.ZERO
		one.was = INF
		one.hop = 0.0
		# 新动作里这只脚踩在别处，或者现在还抬着：跟着姿势迈过去，别钉在原地再被拖着走
		if int(c["foot"][int(f)][i * 2]) > 0 and (up or absf(p1[foot[i] + 1].x - gp[foot[i] + 1].x) > STRIDE):
			one.hop = STEP
			one.lift = 0.0 if up else 0.07
	_slot = [-9, -9]


## 朝向翻过来的那一刻：把现在这个姿势换算成翻过来以后的左右手，画面不变。之后接 hand_over()。
func flip() -> void:
	q = _mirror_q(q)
	p = _mirror_p(p)
	if not _was.is_empty():
		_was["q"] = _mirror_q(_was["q"])
		_was["p"] = _mirror_p(_was["p"])
	_feet = [_feet[1], _feet[0]]
	for k: Foot in _feet:
		k.ankle.x = -k.ankle.x
		k.ball.x = -k.ball.x
		k.was = -k.was if k.was != INF else INF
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


# ---------------- 脚 ----------------

const SETTLE: float = 0.13                      # 站着的时候，两脚都踩着、偏了这么多（米），就抬起来调一小步
const STRETCH: float = 0.40                     # 出招的时候偏了这么多才调（往前冲被人挡住，后脚就得自己倒一步）
const TUG: float = 0.04                         # 腿不够长，踩着的脚一共被拖出去这么多（米），就抬起来倒一步，不贴着地滑
const STRIDE: float = 0.25                      # 换动作时，脚要去的地方离现在这么远，就迈过去
const STEP: float = 11.0                        # 迈一步用几格


## 一只脚现在怎么放着。
class Foot:
	var pinned: bool = false                    # 踩在地上没有
	var x: float = 0.0                          # 前脚掌踩在世界哪儿
	var was: float = INF                        # 上一格动作里前脚掌在她面前几米
	var ankle: Vector3 = Vector3.ZERO           # 画出来的脚踝比动作里的偏了多少
	var ball: Vector3 = Vector3.ZERO            # 前脚掌偏了多少
	var loose: float = 0.0                      # 离地多久了（格）：偏的那点先慢后快地还回去，不会一松开就弹走
	var hop: float = 0.0                        # 正在抬起来迈一小步，还剩几格
	var lift: float = 0.07                      # 这一步抬多高（米）
	var tugged: float = 0.0                     # 踩下来以后一共被拖了多远
	var on: float = 0.0                         # 踩实了几成：鞋底和脚趾是几格里贴到地上的


## 把两只脚放好：踩实的钉在地上，离了地的慢慢回到动作里该在的地方，脚踝弯到头了就提跟、立鞋尖（见 boots.gd）。
## at 是胯在世界哪儿（米），face 是朝向，step 是离上一次画过了几格动作（同一格再画一遍 = 0）。
## still：站着、踱着的时候，偏一点就自己调一步。
func pin(c: Dictionary, tick: int, at: float, face: float, step: float, still: bool) -> void:
	var row: Array = c["foot"][tick]
	var gone: float = _walked(c, step)
	for i: int in range(2):
		var k: Foot = _feet[i]
		var other: Foot = _feet[1 - i]
		var how: int = int(row[i * 2])           # 动作里这只脚：0 抬着，1 踩实，2 贴着地自己滑，3 跟着胯一起滑
		var sole: float = float(row[i * 2 + 1])  # 鞋底离地多高（踩在线上时不是 0）
		var ball: Vector3 = gp[foot[i] + 1]
		k.loose = 0.0 if k.pinned else k.loose + step
		var left: float = pow(1.0 - 0.2 * minf(k.loose / 5.0, 1.0), step)
		if k.hop > 0.0:
			var u0: float = 1.0 - k.hop / STEP
			k.hop = maxf(k.hop - step, 0.0)
			var u1: float = 1.0 - k.hop / STEP
			left = (1.0 - smoothstep(0.0, 1.0, u1)) / maxf(1.0 - smoothstep(0.0, 1.0, u0), 0.0001)
			k.ankle = Vector3(k.ankle.x * left, sin(u1 * PI) * k.lift, k.ankle.z * left)
			left = 1.0
			how = 0
		k.on = move_toward(k.on, minf(float(how), 1.0), 0.3 * step)
		if how == 1 or how == 2:
			if not k.pinned:
				k.x = at + face * (ball.x + k.ball.x)
			elif how == 2 and k.was != INF:       # 在地上滑多快照动作里的；胯被人挡住走不动，脚也不倒着溜
				k.x += face * (gone + ball.x - _shoved[i] - k.was)
			var there: float = (k.x - at) * face - ball.x
			var off: float = there * pow(0.95, step) if how == 2 else there
			var tug: float = _stand(i, Vector3(ball.x + off, ball.y + k.ball.y, ball.z), sole, step)
			off += tug
			if absf(off - there) > 0.001:
				k.x = at + face * (ball.x + off)
			if how == 1:
				k.tugged += absf(tug)
			if absf(off) > STRETCH or k.tugged > TUG or (still and absf(off) > SETTLE and other.hop <= 0.0 and other.pinned):
				k.hop = STEP
				k.lift = 0.07
				k.tugged = 0.0
		elif how == 3:
			_stand(i, ball + Vector3(k.ball.x * left, k.ball.y, k.ball.z * left), sole, step)
		else:
			_swing(i, gp[foot[i]] + k.ankle * left)
		k.pinned = how == 1 or how == 2
		if not k.pinned:
			k.tugged = 0.0
		k.was = ball.x - _shoved[i]


## 动作里，刚过去的 step 格胯往前走了多少（米）。
func _walked(c: Dictionary, step: float) -> float:
	if step <= 0.0:
		return 0.0
	if bool(c["loop"]):
		return float(c["pace"]) / float(c["n"]) * step
	var root: Array = c["root"]
	var at: Array[float] = [_f, maxf(_f - step, 0.0)]
	for n: int in range(2):
		var i: int = mini(int(at[n]), root.size() - 1)
		at[n] = lerpf(float(root[i]), float(root[mini(i + 1, root.size() - 1)]), at[n] - int(at[n]))
	return at[0] - at[1]


## 踩着地：前脚掌放在 to，鞋底离地 sole 高。脚踝弯过头，跟就自己提起来；腿不够长，就贴着地拖过去，返回拖了多远。
func _stand(i: int, to: Vector3, sole: float, step: float) -> float:
	var f: int = foot[i]
	var want: Quaternion = gq[f]
	var hinge: Vector3 = gq[par[par[f]]] * _hinge[i]
	var quick: float = minf(0.4 * step, 1.0) if _has_off else 1.0
	var boot: Quaternion = want
	var at: Vector3 = to
	var ankle: Vector3
	var go: float = 0.75
	var last: float = INF
	for n: int in range(12):                     # 脚一动小腿跟着动，来回凑几遍
		at.y = to.y
		var up: float = sole - boots.lowest(i, at - boot * _arm[f + 1], boot, at, _toe(i, boot))
		at.y += maxf(up * quick, up - sole)
		var from: Vector3 = at - boot * _arm[f + 1]
		ankle = _bend(i, hinge, from)
		at.x += ankle.x - from.x
		at.z += ankle.z - from.z
		var next: Quaternion = boots.hold(i, gq[par[f]], want)
		var gap: float = next.angle_to(boot)
		if gap < 0.004 and ankle.distance_to(from) < 0.002:
			break
		if gap > last * 0.8:
			go = maxf(go * 0.6, 0.08)
		last = gap
		boot = boot.slerp(next, go)
	_put(i, ankle, boots.hold(i, gq[par[f]], want))
	return at.x - to.x


## 抬着：脚踝放在 to，鞋底别扎进地里。
func _swing(i: int, to: Vector3) -> void:
	var f: int = foot[i]
	var want: Quaternion = gq[f]
	var hinge: Vector3 = gq[par[par[f]]] * _hinge[i]
	var ankle: Vector3
	var boot: Quaternion
	for n: int in range(3):
		ankle = _bend(i, hinge, to)
		boot = boots.hold(i, gq[par[f]], want)
		var low: float = boots.lowest(i, ankle, boot, ankle + boot * _arm[f + 1], _toe(i, boot))
		if low > -0.002:
			break
		to.y -= low
	_put(i, ankle, boot)


## 靴子朝 boot 时鞋头朝哪：踩实了平贴着地，抬着就照动作里的。
func _toe(i: int, boot: Quaternion) -> Quaternion:
	var free: Quaternion = boot * q[foot[i] + 1]
	return free.slerp(boots.tread(boot), _feet[i].on) if _feet[i].on > 0.0 else free


## 两节腿够到脚踝 to，膝盖还朝原来那边（hinge 是膝盖那根合页轴）。写好大腿和小腿，返回真够得着的地方。
func _bend(i: int, hinge: Vector3, to: Vector3) -> Vector3:
	var s: int = par[foot[i]]
	var t: int = par[s]
	var l1: float = _arm[s].length()
	var l2: float = _arm[foot[i]].length()
	var v: Vector3 = to - gp[t]
	var d: float = clampf(v.length(), absf(l1 - l2) + 0.05, (l1 + l2) * 0.9985)
	var n: Vector3 = v.normalized()
	var fore: Vector3 = hinge.cross(n)
	if fore.length() < 0.05:
		fore = gq[foot[i]] * Vector3.RIGHT
		fore -= n * fore.dot(n)
	fore = fore.normalized()
	var m: float = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
	var knee: Vector3 = gp[t] + n * m + fore * sqrt(maxf(l1 * l1 - m * m, 0.0))
	var ankle: Vector3 = gp[t] + n * d
	var axis: Vector3 = n.cross(fore)
	gq[t] = Quaternion(_frame(knee - gp[t], axis) * _unleg[i * 2]).normalized()
	gq[s] = Quaternion(_frame(ankle - knee, axis) * _unleg[i * 2 + 1]).normalized()
	gp[s] = knee
	return ankle


## 一节骨头沿 a、合页轴朝 h 时的三个轴。
static func _frame(a: Vector3, h: Vector3) -> Basis:
	a = a.normalized()
	h = (h - a * h.dot(a)).normalized()
	return Basis(a, h, a.cross(h))


## 腿和脚都定了：写回去，记下比动作里的偏了多少。
func _put(i: int, ankle: Vector3, boot: Quaternion) -> void:
	var f: int = foot[i]
	var s: int = par[f]
	var t: int = par[s]
	var k: Foot = _feet[i]
	var toe: Quaternion = _toe(i, boot)
	var ball: Vector3 = ankle + boot * _arm[f + 1]
	k.ankle = ankle - gp[f]
	k.ball = ball - gp[f + 1]
	gq[f] = boot
	gp[f] = ankle
	gq[f + 1] = toe
	gp[f + 1] = ball
	q[t] = gq[par[t]].inverse() * gq[t]
	q[s] = gq[t].inverse() * gq[s]
	q[f] = gq[s].inverse() * boot
	q[f + 1] = boot.inverse() * toe


## 刃脱手、接回手里的那一格不许跳：上一格画在哪就从哪接着走，差的那点几格里收掉。at、face、step 同 pin()。
func grip(at: float, face: float, step: float, c: Dictionary) -> void:
	for i: int in range(2):
		var now: int = roundi(_row[stride - 18 + 9 * i])
		var t: Transform3D = blade[i]
		var tip: Vector3 = t.origin + t.basis.y.normalized() * 1.1 * blade_size[i]
		var a: Array = c["tip"][mini(int(_f), int(c["n"]) - 1)][i]
		var b: Array = c["tip"][mini(int(_f) + 1, int(c["n"]) - 1)][i]
		var mine: Vector2 = Vector2(a[0], a[1]).lerp(Vector2(b[0], b[1]), _f - int(_f)) - Vector2(tip.x, tip.y)
		var soon: int = roundi(Data.P[(int(c["at"]) + mini(int(_f) + 3, int(c["n"]) - 1)) * stride + stride - 18 + 9 * i])
		var slid: bool = _has_off and _slot[i] > 0 and soon == 0 and mine.distance_to(_gap[i]) > SLID        # 马上要脱手，刃已经在往外滑，手却还没跟上动作里的手
		_gap[i] = mine
		if _slot[i] >= 0 and now >= 0 and (signi(_slot[i]) != signi(now) or slid):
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


const SLID: float = 0.40                        # 刃尖一格里和动作差出这么多米，就接着刚才画的位置慢慢收，不让它一跳


## 在现在的姿势上再加一点别的动作（被架住、挨刀时晃一下）：c 从第 0 格到第 f 格动了多少，就按 w 成加到身上；裙摆头发不动。
## arms = false：胳膊不跟着甩，只有身子和头晃。她撑着插在地里的刃跪着、或者刀正抡到一半，挨一下不该把刃甩出去两米。
func press(c: Dictionary, f: float, w: float, arms: bool = true) -> void:
	if w <= 0.0:
		return
	var a0: int = int(c["at"]) * stride + 2
	var a1: int = (int(c["at"]) + clampi(int(f), 0, int(c["n"]) - 1)) * stride + 2
	var src: PackedFloat32Array = Data.P
	var held: Array[Transform3D] = []
	for i: int in range(2):
		var h: int = hand[i]
		held.append(Transform3D(Basis(gq[h]), gp[h]).affine_inverse() * blade[i])
		_shoved[i] -= gp[foot[i] + 1].x
	for b: int in range(1, nb):
		if not arms and _limb[b] == chest:
			continue
		var k: int = b * 4
		var q0: Quaternion = Quaternion(src[a0 + k], src[a0 + k + 1], src[a0 + k + 2], src[a0 + k + 3]).normalized()
		var q1: Quaternion = Quaternion(src[a1 + k], src[a1 + k + 1], src[a1 + k + 2], src[a1 + k + 3]).normalized()
		q[b] = Quaternion.IDENTITY.slerp(q1 * q0.inverse(), w) * q[b]
	_fk()
	for i: int in range(2):
		_shoved[i] += gp[foot[i] + 1].x
		if blade_held[i]:
			var h: int = hand[i]
			blade[i] = Transform3D(Basis(gq[h]), gp[h]) * held[i]
