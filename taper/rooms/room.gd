extends Node3D
## 所有房间的底子。新房间：在 rooms/<名字>/ 里写一个 <名字>_room.gd，extends 这个文件，
## 填 left、right、spawn，在 build() 里用 solid() 摆能站的地方，别的随便加。
## 人走到哪儿要让他看清场景，就往 sights 里放一块，镜头会慢慢拉远。有必要才放，平时不放。
## 用 `-- --room=<名字>` 直接进那一间。

var title: String = ""
var left: float = -10.0              ## 镜头最左、最右能看到哪
var right: float = 10.0
var floor_min: float = 0.0           ## 最低的一块地有多高，镜头不会再往下
var spawn: Vector2 = Vector2.ZERO
var solids: Array[Rect2] = []        ## 能站的方块：position 是左下角，y 往上
var sights: Array[Rect2] = []        ## 要看景的地方，写法同上：脚在里面，镜头就拉远


func build() -> void:
	pass


## 脚在这儿，要不要看景。slack = 往外放宽多少米。
func in_sight(foot: Vector2, slack: float = 0.0) -> bool:
	return sights.any(func(r: Rect2) -> bool: return r.grow(slack).has_point(foot))


## 一块实心的地。返回碰撞体；样子由 dress_solid 管，换画风的房间改那个就行。
func solid(r: Rect2, z_back: float = -5.0, z_front: float = 1.3) -> StaticBody3D:
	solids.append(r)
	var b: StaticBody3D = StaticBody3D.new()
	var s: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(r.size.x, r.size.y, 2.0)
	s.shape = box
	b.add_child(s)
	b.position = Vector3(r.get_center().x, r.get_center().y, 0.0)
	add_child(b)
	dress_solid(b, r, z_back, z_front)
	return b


func dress_solid(b: StaticBody3D, r: Rect2, z_back: float, z_front: float) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(r.size.x, r.size.y, z_front - z_back)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = preload("res://look/ground.gdshader")
	mat.set_shader_parameter("top", r.end.y)
	m.mesh = box
	m.material_override = mat
	m.position.z = (z_front + z_back) * 0.5
	b.add_child(m)
