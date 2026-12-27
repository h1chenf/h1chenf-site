extends Node3D
## 倒影：一个人身上的每块网格照着地面翻过来再画一遍。骨架用的是同一副，人怎么动它就怎么动。

const GLASS: Shader = preload("res://rooms/street/mirror.gdshader")

var skin: ShaderMaterial = ShaderMaterial.new()
var strong: float = 1.0
var sole: float = 0.024               ## 鞋底离地还差一点，倒影往上提这么多，脚底下才不露一道亮缝
var _of: Node3D
var _shine: ShaderMaterial = ShaderMaterial.new()        # 自己会亮的那一块（倾担的灯笼），倒影也是亮的
var _pairs: Array[Array] = []        # [原来那块, 翻过来那块]


## of：他身上那堆网格的根。order：第几个画，要排在地的后面。
func _init(of: Node3D, order: int, set_: Dictionary) -> void:
	_of = of
	if "sole" in of:
		sole = of.sole
	skin.shader = GLASS
	skin.render_priority = order
	_shine.shader = GLASS
	_shine.render_priority = order + 1
	for k: String in set_:
		for m: ShaderMaterial in [skin, _shine]:
			m.set_shader_parameter(k, set_[k])


func _ready() -> void:
	for m: MeshInstance3D in _of.find_children("*", "MeshInstance3D", true, false):
		if m.has_meta("no_mirror"):
			continue
		var c: MeshInstance3D = MeshInstance3D.new()
		c.mesh = m.mesh
		c.skin = m.skin
		c.custom_aabb = AABB(Vector3(-8, -8, -8), Vector3(16, 16, 16))
		for i: int in m.mesh.get_surface_count():
			c.set_surface_override_material(i, _shine if i == int(m.get_meta("shine", -1)) else skin)
		add_child(c)
		var bones: Node = m.get_node_or_null(m.skeleton)
		if bones is Skeleton3D:
			c.skeleton = c.get_path_to(bones)
		_pairs.append([m, c])


## 换画法：dark 影子多黑，shine 灯笼在水里什么颜色，strong 照得多清楚。
func wear(d: Dictionary) -> void:
	strong = d["strong"]
	for m: ShaderMaterial in [skin, _shine]:
		m.set_shader_parameter("dark", d["dark"])
		m.set_shader_parameter("shine", d["shine"])


## 每一帧：照着脚下的地翻过来。ground 有多高；faint 淡掉几成。
func follow(ground: float, faint: float = 0.0) -> void:
	var over: Transform3D = Transform3D(Basis.from_scale(Vector3(1.0, -1.0, 1.0)), Vector3(0.0, 2.0 * ground + sole, 0.0))
	for p: Array in _pairs:
		p[1].visible = p[0].is_visible_in_tree()
		p[1].global_transform = over * p[0].global_transform
		for i: int in p[0].get_blend_shape_count():
			p[1].set_blend_shape_value(i, p[0].get_blend_shape_value(i))
	for m: ShaderMaterial in [skin, _shine]:
		m.set_shader_parameter("ground", ground)
		m.set_shader_parameter("strong", strong * (1.0 - faint))
	if "lit" in _of:
		_shine.set_shader_parameter("lit", _of.lit)
