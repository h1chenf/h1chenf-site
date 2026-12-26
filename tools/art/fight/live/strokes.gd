extends MultiMeshInstance3D
## 一批笔触。每一笔放在哪、朝哪、多长多宽、压多重、什么颜色，每格都能改；压到 0 就是没了。
const PX: float = 206.0              ## 打架那个面上，一米是 4K 画上多少像素

var n: int


func _init(count: int, mat: ShaderMaterial) -> void:
	n = count
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2.ONE
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	multimesh.mesh = q
	multimesh.instance_count = count
	material_override = mat
	custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	for i: int in count:
		off(i)


func off(i: int) -> void:
	multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
	multimesh.set_instance_custom_data(i, Color(0, 0, 0, 0))


## at 这一笔中间在哪，to 朝哪边（长度 1），long 多长，half 半宽，press 压多重。
func put(i: int, at: Vector3, to: Vector2, long: float, half: float, press: float, seed_: float, tone: Color) -> void:
	multimesh.set_instance_transform(i, Transform3D(Basis(Vector3(to.x, to.y, 0.0) * long, Vector3(-to.y, to.x, 0.0) * half * 2.0, Vector3.BACK), at))
	multimesh.set_instance_custom_data(i, Color(press, seed_, long * PX, half * PX))
	multimesh.set_instance_color(i, tone)
