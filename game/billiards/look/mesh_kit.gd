extends RefCounted
## 用代码拼网格的小工具：四边形、挤出来的多边形、车出来的圆。只管把三角面攒起来，朝向按给的法线自动摆正。

var _v: PackedVector3Array = PackedVector3Array()
var _n: PackedVector3Array = PackedVector3Array()
var _c: PackedColorArray = PackedColorArray()
var _u: PackedVector2Array = PackedVector2Array()
var paint: Color = Color(0, 0, 0)              # 后面加的面都带这个顶点颜色（着色器拿它认料子）


func count() -> int:
	return _v.size() / 3


func tri(a: Vector3, b: Vector3, c: Vector3, na: Vector3, nb: Vector3, nc: Vector3, ua: Vector2 = Vector2.ZERO, ub: Vector2 = Vector2.ZERO, uc: Vector2 = Vector2.ZERO) -> void:
	var cross: Vector3 = (b - a).cross(c - a)
	if cross.length_squared() < 1e-16:
		return
	if cross.dot(na + nb + nc) > 0.0:              # 引擎认顺时针是正面
		_v.append_array([a, c, b])
		_n.append_array([na, nc, nb])
		_u.append_array([ua, uc, ub])
	else:
		_v.append_array([a, b, c])
		_n.append_array([na, nb, nc])
		_u.append_array([ua, ub, uc])
	_c.append_array([paint, paint, paint])


func quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, nc: Vector3, nd: Vector3) -> void:
	tri(a, b, c, na, nb, nc)
	tri(a, c, d, na, nc, nd)


## 平的盖子。poly 的 x、y 是场景里的 x、z
func cap(poly: PackedVector2Array, y: float, up: bool = true) -> void:
	var n: Vector3 = Vector3.UP if up else Vector3.DOWN
	var idx: PackedInt32Array = Geometry2D.triangulate_polygon(poly)
	for k: int in range(0, idx.size(), 3):
		var a: Vector2 = poly[idx[k]]
		var b: Vector2 = poly[idx[k + 1]]
		var c: Vector2 = poly[idx[k + 2]]
		tri(Vector3(a.x, y, a.y), Vector3(b.x, y, b.y), Vector3(c.x, y, c.y), n, n, n)


## 沿一圈多边形立起来的边。steps 是从上到下的 [往里缩多少, 高度]，转角小于 38 度的地方磨圆
func skirt(poly: PackedVector2Array, steps: Array[Vector2], only: Callable = Callable()) -> void:
	var n: int = poly.size()
	var sign: float = -1.0 if Geometry2D.is_polygon_clockwise(poly) else 1.0
	var out: PackedVector2Array = PackedVector2Array()      # 每条边朝外的方向
	for i: int in n:
		var d: Vector2 = (poly[(i + 1) % n] - poly[i]).normalized()
		out.append(Vector2(d.y, -d.x) * sign)
	var mitre: PackedVector2Array = PackedVector2Array()
	for i: int in n:
		var a: Vector2 = out[(i + n - 1) % n]
		var b: Vector2 = out[i]
		var m: Vector2 = (a + b).normalized()
		mitre.append(m / maxf(m.dot(b), 0.35))
	for i: int in n:
		var j: int = (i + 1) % n
		if only.is_valid() and not only.call((poly[i] + poly[j]) * 0.5):
			continue
		var before: Vector2 = out[(i + n - 1) % n]
		var after: Vector2 = out[j]
		var ni: Vector2 = (before + out[i]).normalized() if before.dot(out[i]) > 0.788 else out[i]
		var nj: Vector2 = (after + out[i]).normalized() if after.dot(out[i]) > 0.788 else out[i]
		for k: int in steps.size() - 1:
			var s: Vector2 = steps[k]
			var t: Vector2 = steps[k + 1]
			var slope: Vector2 = Vector2(s.y - t.y, s.x - t.x).normalized()      # x 朝外、y 朝上
			var pa: Vector2 = poly[i] - mitre[i] * s.x
			var pb: Vector2 = poly[j] - mitre[j] * s.x
			var pc: Vector2 = poly[j] - mitre[j] * t.x
			var pd: Vector2 = poly[i] - mitre[i] * t.x
			var na: Vector3 = Vector3(ni.x * slope.x, slope.y, ni.y * slope.x)
			var nb: Vector3 = Vector3(nj.x * slope.x, slope.y, nj.y * slope.x)
			quad(Vector3(pa.x, s.y, pa.y), Vector3(pb.x, s.y, pb.y), Vector3(pc.x, t.y, pc.y), Vector3(pd.x, t.y, pd.y), na, nb, nb, na)


## 往里缩一圈（跟 skirt 用同一种斜接，缩完正好对得上）
static func shrink(poly: PackedVector2Array, by: float) -> PackedVector2Array:
	var n: int = poly.size()
	var sign: float = -1.0 if Geometry2D.is_polygon_clockwise(poly) else 1.0
	var o: PackedVector2Array = PackedVector2Array()
	for i: int in n:
		var d0: Vector2 = (poly[i] - poly[(i + n - 1) % n]).normalized()
		var d1: Vector2 = (poly[(i + 1) % n] - poly[i]).normalized()
		var a: Vector2 = Vector2(d0.y, -d0.x) * sign
		var b: Vector2 = Vector2(d1.y, -d1.x) * sign
		var m: Vector2 = (a + b).normalized()
		o.append(poly[i] - m / maxf(m.dot(b), 0.35) * by)
	return o


## 车一个：profile 从上到下，每点 [半径, 高度]。inside 是从里头看
func lathe(at: Vector3, profile: Array[Vector2], sides: int, inside: bool = false) -> void:
	for k: int in profile.size() - 1:
		var s: Vector2 = profile[k]
		var t: Vector2 = profile[k + 1]
		var n0: Vector2 = _lathe_n(profile, k)
		var n1: Vector2 = _lathe_n(profile, k + 1)
		var flip: float = -1.0 if inside else 1.0
		for i: int in sides:
			var a: float = TAU * i / sides
			var b: float = TAU * (i + 1) / sides
			var ua: Vector2 = Vector2(cos(a), sin(a))
			var ub: Vector2 = Vector2(cos(b), sin(b))
			quad(at + Vector3(ua.x * s.x, s.y, ua.y * s.x), at + Vector3(ub.x * s.x, s.y, ub.y * s.x),
				at + Vector3(ub.x * t.x, t.y, ub.y * t.x), at + Vector3(ua.x * t.x, t.y, ua.y * t.x),
				Vector3(ua.x * n0.x, n0.y, ua.y * n0.x) * flip, Vector3(ub.x * n0.x, n0.y, ub.y * n0.x) * flip,
				Vector3(ub.x * n1.x, n1.y, ub.y * n1.x) * flip, Vector3(ua.x * n1.x, n1.y, ua.y * n1.x) * flip)


static func _lathe_n(p: Array[Vector2], k: int) -> Vector2:
	var a: Vector2 = p[maxi(k - 1, 0)]
	var b: Vector2 = p[mini(k + 1, p.size() - 1)]
	return Vector2(a.y - b.y, b.x - a.x).normalized()


static func circle(at: Vector2, r: float, sides: int) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for i: int in sides:
		var a: float = TAU * (i + 0.5) / sides
		o.append(at + Vector2(cos(a), sin(a)) * r)
	return o


## 挨得太近的点并掉，免得多边形裁完留下一堆零碎
static func tidy(poly: PackedVector2Array, gap: float = 0.0006) -> PackedVector2Array:
	var o: PackedVector2Array = PackedVector2Array()
	for p: Vector2 in poly:
		if o.is_empty() or o[o.size() - 1].distance_to(p) > gap:
			o.append(p)
	while o.size() > 1 and o[0].distance_to(o[o.size() - 1]) <= gap:
		o.remove_at(o.size() - 1)
	return o


func mesh() -> ArrayMesh:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _v
	arrays[Mesh.ARRAY_NORMAL] = _n
	arrays[Mesh.ARRAY_COLOR] = _c
	arrays[Mesh.ARRAY_TEX_UV] = _u
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m
