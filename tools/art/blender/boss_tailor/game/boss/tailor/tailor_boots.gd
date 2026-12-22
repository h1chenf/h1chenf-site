extends RefCounted
## 硬筒细高跟靴：小腿和靴子之间最多弯多少，弯到头了脚自己提跟、立到鞋尖，或者踩着前脚掌拧过去，绝不折过去。
## 离线排动作时已经照这个收过一遍（规矩和理由写在工具那边的 boots.py，度数和鞋底的轮廓也从那边导来）。
## 进了游戏，接动作、被架住晃一下、踩实的脚钉在地上，都会让小腿和靴子再错开，所以画之前每一格再收一遍。
##
## 只算数。坐标同 tailor_pose.gd；i 是哪只脚（0 右、1 左）；角度是弧度，从不动时的样子量起。

const OUT: Array[float] = [1.0, -1.0]            # 往外是 z 的哪一头（右脚靠镜头）
const EASE: float = 0.05                         # 离弯到头还剩这么多（约 3 度）就开始发紧，不是一下子卡住

var most: PackedFloat32Array                     # 往前压、往后绷、往两边歪、拧，各最多多少
var ball: float                                  # 提跟先在前脚掌上折，折到这么多再往鞋尖上立
var _up: Array[Vector3] = []                     # 不动时小腿从脚踝往上指着哪
var _lean: Array[Vector2] = []                   # 不动时小腿往前、往外斜着多少
var _u: Array[Vector3] = []                      # 量拧了多少用的两根轴
var _v: Array[Vector3] = []
var _sole: Array[PackedVector3Array] = []        # 细跟和脚掌的轮廓，相对脚踝
var _tip: Array[PackedVector3Array] = []         # 鞋头的轮廓，相对脚趾那个关节


## j 是 tailor.json 里的 boots；up 是不动时右、左小腿从脚踝指到膝盖的方向。
func _init(j: Dictionary, up: Array[Vector3]) -> void:
	for a: float in j["most"]:
		most.append(deg_to_rad(a))
	ball = deg_to_rad(float(j["ball"]))
	for i: int in range(2):
		var a: Vector3 = up[i]
		_up.append(a)
		_lean.append(Vector2(atan2(a.x, a.y), atan2(OUT[i] * a.z, Vector2(a.x, a.y).length())))
		_u.append((Vector3.RIGHT - a * a.x).normalized())
		_v.append(a.cross(_u[i]))
		_sole.append(_points(j["sole"][i]))
		_tip.append(_points(j["tip"][i]))


static func _points(a: Array) -> PackedVector3Array:
	var o: PackedVector3Array = PackedVector3Array()
	for p: Array in a:
		o.append(Vector3(p[0], p[1], p[2]))
	return o


## 现在弯了多少：x 往前压（负的 = 往后绷），y 往外歪，z 拧。
func split(i: int, shin: Quaternion, boot: Quaternion) -> Vector3:
	var r: Quaternion = boot.inverse() * shin
	var s: Vector3 = r * _up[i]
	var v: Vector3 = Quaternion(_up[i], s).inverse() * (r * _u[i])
	return Vector3(
		wrapf(atan2(s.x, s.y) - _lean[i].x, -PI, PI),
		atan2(OUT[i] * s.z, Vector2(s.x, s.y).length()) - _lean[i].y,
		atan2(v.dot(_v[i]), v.dot(_u[i])))


## 小腿朝这样、弯这么多，靴子该朝哪。
func join(i: int, shin: Quaternion, a: Vector3) -> Quaternion:
	var x: float = a.x + _lean[i].x
	var y: float = a.y + _lean[i].y
	var s: Vector3 = Vector3(cos(y) * sin(x), cos(y) * cos(x), OUT[i] * sin(y))
	return (shin * (Quaternion(_up[i], s) * Quaternion(_up[i], a.z)).inverse()).normalized()


## 靴子想朝 want，照小腿现在的朝向收回到弯得到的范围里。
func hold(i: int, shin: Quaternion, want: Quaternion) -> Quaternion:
	var a: Vector3 = split(i, shin, want)
	return join(i, shin, Vector3(_soft(a.x, most[0] if a.x > 0.0 else most[1]), _soft(a.y, most[2]), _soft(a.z, most[3])))


static func _soft(v: float, top: float) -> float:
	var free: float = top - EASE
	return v if absf(v) <= free else signf(v) * (free + EASE * tanh((absf(v) - free) / EASE))


## 踩着地时鞋头朝哪：跟提起来，鞋头还平贴着地；提得比 ball 还多，就跟着往鞋尖上立。
func tread(boot: Quaternion) -> Quaternion:
	var f: Vector3 = boot * Vector3.RIGHT
	var down: float = asin(clampf(-f.y, -1.0, 1.0))
	var flat: Vector3 = Vector3(f.x, 0.0, f.z)
	if down <= 0.0 or flat.length_squared() < 0.0001:
		return boot
	return Quaternion(Vector3.UP.cross(flat.normalized()), -minf(down, ball)) * boot


## 鞋底最低的那一点有多高。ankle、toe 是脚踝和脚趾关节在哪，boot、tread_at 是它们的朝向。
func lowest(i: int, ankle: Vector3, boot: Quaternion, toe: Vector3, tread_at: Quaternion) -> float:
	var low: float = INF
	var b: Basis = Basis(boot)
	for p: Vector3 in _sole[i]:
		low = minf(low, ankle.y + (b * p).y)
	b = Basis(tread_at)
	for p: Vector3 in _tip[i]:
		low = minf(low, toe.y + (b * p).y)
	return low
