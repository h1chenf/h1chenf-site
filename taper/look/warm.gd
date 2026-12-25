extends MeshInstance3D
## 显卡头一回画一种材质，要现编着色器，那一格会卡一下。打到一半才用得上的材质，开头就拿它画一个小得看不见的点，先编好。
## 点一直留着：金芒是现用现扔的，没人在用了引擎会把着色器也扔掉，下回又得现编。


func _init(mat: Material) -> void:
	var dot: QuadMesh = QuadMesh.new()
	dot.size = Vector2.ONE * 0.0001
	mesh = dot
	material_override = mat
	custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)       # 人走到哪都算在镜头里，不会被略过
