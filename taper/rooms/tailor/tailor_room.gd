extends "res://rooms/room.gd"
## 打裁缝的灰模房：她的戏台，只有大形。中间一片空地，两边垂着幕，后头高高低低吊着裙子，顶上吊着八音盒。黑剪影加雾。
## 这间只练她第一幕的一个来回，怎么打写在 foes/tailor/act1.gd。

const TIE: float = 3.1               ## 幕在离地这么高的地方拢成一把

func _init() -> void:
	title = "打裁缝的灰模房"
	left = -11.0
	right = 11.0
	spawn = Vector2(-4.6, 0.0)               # 离她不远，倒下了走两步就能再来
	airs = [[-99.0, "stage"]]
	hint = ["她一轮八秒：刃尖亮金芒的，{parry} 架住", "拿腿扫，跳过去", "整条刃亮红了，迎着她 {dodge} 闪过去，归你打两秒", "她砍不死，每一轮两个人的血都补满"]


func build() -> void:
	solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0), -26.0, 1.6)
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0), -7.0, 1.6)
	solid(Rect2(right - 0.4, 0.0, 14.4, 24.0), -7.0, 1.6)
	var far: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(700.0, 400.0)
	far.mesh = q
	far.position.z = -220.0
	far.material_override = paint(preload("res://look/mist.gdshader"))
	add_child(far)
	for side: float in [-1.0, 1.0]:
		_curtain(side, 12.1, -11.0, 1.15)
		_curtain(side, 15.4, -21.0, 1.35)
	_box(Vector3(1.6, 7.0, -15.0))
	# 裙子：在哪、多大、转多少、摆偏哪边
	for d: Array in [[-6.1, 5.2, -11.0, 1.25, 0.05], [-2.2, 4.3, -17.0, 1.05, -0.04], [2.9, 4.5, -9.0, 1.1, 0.03], [6.4, 4.0, -14.0, 1.1, -0.06],
			[-9.4, 3.0, -21.0, 1.0, 0.04], [0.7, 2.6, -27.0, 1.0, 0.02], [9.9, 2.9, -25.0, 1.0, -0.03], [-4.6, 2.2, -32.0, 1.0, 0.0], [5.0, 2.4, -34.0, 1.0, 0.03]]:
		_dress(Vector3(d[0], d[1], d[2]), d[3], d[4])


func populate() -> void:
	var her: Node3D = preload("res://foes/tailor/act1.gd").new()
	her.edge = Vector2(left + 1.5, right - 1.5)
	put(her, Vector2(0.6, 0.0))


## 一片平的剪影：轮廓顺着一圈，z 是前后。
func _flat(shape: PackedVector2Array, z: float) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in Geometry2D.triangulate_polygon(shape):
		st.add_vertex(Vector3(shape[i].x, shape[i].y, 0.0))
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position.z = z
	m.material_override = paint(preload("res://look/silhouette.gdshader"))
	add_child(m)


## 一边的幕：从顶上垂下来，在腰上头拢成一把，再散开拖到地上。side：-1 左、1 右；x 是幕外沿离正中多远。
## 后头一整片，前头几条褶子近一点、深一点，看着才是布。
func _curtain(side: float, x: float, z: float, big: float) -> void:
	for f: Array in [[-1.0, 1.0, -2.6], [0.04, 0.20, 0.0], [0.31, 0.43, -0.5], [0.55, 0.69, -0.2], [0.83, 0.96, -0.7]]:
		var out: PackedVector2Array = []
		for e: int in 2:
			for k: int in 33:
				var y: float = (k if e == 0 else 32 - k) * 0.5
				var s: float = f[e]
				if s > 0.0 and s < 1.0:
					s += 0.02 * sin(y * 1.1 + s * 9.0)
				out.append(Vector2(side * (x - _wide(y) * s * big), y * big))
		_flat(out, z + f[2])
	var knot: PackedVector2Array = []                              # 拢着它的那条带子
	for p: Vector2 in [Vector2(-1.0, 0.34), Vector2(0.30, 0.10), Vector2(0.78, -0.04), Vector2(0.80, -0.24), Vector2(0.30, -0.16), Vector2(-1.0, 0.02)]:
		knot.append(Vector2(side * (x - p.x * big), (TIE + p.y) * big))
	_flat(knot, z + 0.1)


## 幕在离地 y 米的地方有多宽：带子上头鼓出来压着，往上越来越直；下头散开。
func _wide(y: float) -> float:
	if y > TIE:
		return 0.7 + 4.9 * pow((y - TIE) / (16.0 - TIE), 0.55)
	return 0.7 + 1.3 * pow(1.0 - y / TIE, 1.3)


## 吊着的一件裙子：没有头的半身，底下拖着撕破的裙摆。at 是颈口。
func _dress(at: Vector3, big: float, lean: float) -> void:
	var half: Array[Vector2] = [Vector2(0.05, 0.10), Vector2(0.06, 0.0), Vector2(0.19, -0.05), Vector2(0.21, -0.14), Vector2(0.16, -0.24), Vector2(0.15, -0.36),
		Vector2(0.11, -0.52), Vector2(0.17, -0.70), Vector2(0.27, -1.05), Vector2(0.34, -1.55), Vector2(0.37, -1.95)]
	var hem: Array[Vector2] = [Vector2(0.30, -1.72), Vector2(0.27, -2.25), Vector2(0.19, -1.90), Vector2(0.13, -2.55), Vector2(0.06, -2.05), Vector2(-0.02, -2.70),
		Vector2(-0.09, -2.10), Vector2(-0.18, -2.42), Vector2(-0.24, -1.86), Vector2(-0.31, -2.12)]
	var out: PackedVector2Array = []
	for p: Vector2 in half + hem:
		out.append(p)
	for i: int in range(half.size() - 1, -1, -1):
		out.append(Vector2(-half[i].x, half[i].y))
	for i: int in out.size():
		out[i] = Vector2(at.x, at.y) + (out[i] * big).rotated(lean)
	_flat(out, at.z)
	_flat([Vector2(at.x - 0.012, at.y), Vector2(at.x + 0.012, at.y), Vector2(at.x + 0.012, 26.0), Vector2(at.x - 0.012, 26.0)], at.z)


## 八音盒：歪着吊在顶上的一只匣子，一头是带辐条的轮子，底下挂着蜡。
func _box(at: Vector3) -> void:
	var c: Vector2 = Vector2(at.x, at.y)
	var body: PackedVector2Array = [Vector2(-1.9, -0.55), Vector2(0.9, -0.95), Vector2(1.0, 0.65), Vector2(-1.75, 0.75)]
	for p: float in [-1.5, -0.9, -0.2, 0.5]:                     # 垂下来的蜡
		_flat([c + Vector2(p - 0.07, -0.6), c + Vector2(p + 0.07, -0.6), c + Vector2(p + 0.02, -1.25 - 0.5 * absf(sin(p * 5.0))), c + Vector2(p - 0.02, -1.2 - 0.5 * absf(sin(p * 5.0)))], at.z)
	for i: int in body.size():
		body[i] = c + body[i].rotated(0.14)
	_flat(body, at.z)
	var hub: Vector2 = c + Vector2(1.15, 0.35)
	for i: int in 28:                                             # 轮圈
		var a: float = i * TAU / 28.0
		var b: float = (i + 1) * TAU / 28.0
		_flat([hub + Vector2.from_angle(a) * 0.95, hub + Vector2.from_angle(b) * 0.95, hub + Vector2.from_angle(b) * 1.09, hub + Vector2.from_angle(a) * 1.09], at.z + 0.1)
	for i: int in 5:                                              # 辐条
		var d: Vector2 = Vector2.from_angle(i * PI / 5.0 + 0.2)
		var s: Vector2 = d.orthogonal() * 0.03
		_flat([hub - d - s, hub + d - s, hub + d + s, hub - d + s], at.z + 0.1)
	for x: float in [-1.6, 0.7, 1.15]:
		_flat([c + Vector2(x - 0.02, 0.4), c + Vector2(x + 0.02, 0.4), c + Vector2(x * 0.6 + 0.02, 16.0), c + Vector2(x * 0.6 - 0.02, 16.0)], at.z)
