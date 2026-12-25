extends "res://rooms/room.gd"
## 打濡墨鹤的灰模房：一段平地，头顶一道檐，大小照旧版残亭能打的那一段。黑剪影加雾。
## 檐是给鹤上去倒挂的：檐口离地 3.7 米，前沿在人前面，鹤一上去身子就藏在它后头，只垂下颈和喙。

const EAVE: float = 3.7
const STONE: float = 2.9             ## 右头石墙从这儿起。鹤的后脚和长绦伸不进墙里


func _init() -> void:
	title = "打鹤的灰模房"
	left = -9.4
	right = 9.4
	spawn = Vector2(-7.9, 0.0)


func build() -> void:
	solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0), -26.0, 1.6)
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0), -7.0, 1.6)
	solid(Rect2(STONE, 0.0, 20.0, 24.0), -5.0, 0.6).get_child(1).visible = false      # 一直挡到顶，样子由下面的石墙和亭子管
	_pavilion()
	backdrop()


func populate() -> void:
	var crane: Node3D = preload("res://foes/crane/crane.gd").new()
	put(crane, Vector2(1.99, 0.0))


func _pavilion() -> void:
	# 石墙：上窄下宽。画得比挡人的地方靠右一点、又薄，人贴着墙站也整个露在雾前面
	var x: float = STONE + 0.2
	_slab([Vector2(x - 0.05, 0.0), Vector2(x, 1.5), Vector2(x + 0.06, 3.0), Vector2(x + 0.04, 3.75), Vector2(16.0, 3.75), Vector2(16.0, 0.0)], -1.2, 0.6)
	# 檐：左头翘起来，脊往右走，断过一截
	var roof: Array[Vector2] = [Vector2(16.0, EAVE), Vector2(-3.5, EAVE)]
	for i: int in 9:                         # 翘角
		var k: float = (i + 1) / 9.0
		roof.append(Vector2(-3.5 - 1.75 * sin(k * PI * 0.42) / sin(PI * 0.42), EAVE + 0.95 * k * k))
	roof.append_array([Vector2(-5.14, 4.72), Vector2(-4.85, 4.48), Vector2(-4.4, 4.40), Vector2(-3.7, 4.52), Vector2(-2.8, 4.84), Vector2(-1.7, 5.34),
		Vector2(-0.6, 5.92), Vector2(0.35, 6.46), Vector2(0.45, 6.80), Vector2(0.72, 6.74), Vector2(0.86, 6.50), Vector2(3.4, 6.42), Vector2(5.9, 6.46),
		Vector2(6.15, 6.20), Vector2(6.4, 6.28), Vector2(6.7, 5.96), Vector2(7.0, 6.12), Vector2(7.5, 6.5), Vector2(16.0, 6.5)])
	_slab(roof, -2.0, 1.5)
	# 后排柱子和栏杆，退在雾里，不和鹤的腿抢
	for post: float in [-4.1, -0.4, 3.3]:
		_slab([Vector2(post - 0.13, 0.0), Vector2(post - 0.11, 4.0), Vector2(post + 0.11, 4.0), Vector2(post + 0.13, 0.0)], -9.3, -9.0)
	for y: float in [0.55, 0.98]:
		_slab([Vector2(-4.1, y), Vector2(-4.1, y + 0.07), Vector2(3.4, y + 0.07), Vector2(3.4, y)], -9.2, -9.1)


## 一块黑剪影：画出正面的轮廓（顺着一圈），往里厚到 z_back。
func _slab(shape: Array[Vector2], z_back: float, z_front: float) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in Geometry2D.triangulate_polygon(PackedVector2Array(shape)):
		st.add_vertex(Vector3(shape[i].x, shape[i].y, z_front))
	for i: int in shape.size():
		var a: Vector2 = shape[i]
		var b: Vector2 = shape[(i + 1) % shape.size()]
		for v: Vector3 in [Vector3(a.x, a.y, z_front), Vector3(b.x, b.y, z_front), Vector3(b.x, b.y, z_back),
				Vector3(a.x, a.y, z_front), Vector3(b.x, b.y, z_back), Vector3(a.x, a.y, z_back)]:
			st.add_vertex(v)
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.material_override = paint(preload("res://look/silhouette.gdshader"))
	add_child(m)
