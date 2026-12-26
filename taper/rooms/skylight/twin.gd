extends Node3D
## 倒影：把一个人身上的每块网格照着地面翻过来，再画一遍，画在地里头。骨架用的是同一副，人怎么动它就怎么动。
## 哪儿照得清楚、哪儿照不见，着色器看地的俯视图（多湿、磨得多亮）。

const SOLE: float = 0.024            ## 鞋底离地还差一点，倒影往上提这么多，脚底下才不露一道亮缝
const GLASS: Shader = preload("res://rooms/skylight/twin.gdshader")

var skin: ShaderMaterial = ShaderMaterial.new()
var _of: Node3D
var _strong: float
var _pairs: Array[Array] = []        # [原来那块, 翻过来那块]


## of：他身上那堆网格的根。order：第几个画，要排在地的后面。
func _init(of: Node3D, order: int, set_: Dictionary) -> void:
	_of = of
	_strong = set_["strong"]
	skin.shader = GLASS
	skin.render_priority = order
	for k: String in set_:
		skin.set_shader_parameter(k, set_[k])


func _ready() -> void:
	for m: MeshInstance3D in _of.find_children("*", "MeshInstance3D", true, false):
		var c: MeshInstance3D = MeshInstance3D.new()
		c.mesh = m.mesh
		c.skin = m.skin
		c.custom_aabb = m.custom_aabb
		c.material_override = skin
		add_child(c)
		var bones: Node = m.get_node_or_null(m.skeleton)
		if bones is Skeleton3D:
			c.skeleton = c.get_path_to(bones)
		elif _of.has_method("share_bones"):
			_of.share_bones(m, c)
		_pairs.append([m, c])


## 每一帧：照着脚下的地翻过来。ground 有多高；faint 淡掉几成。
func follow(ground: float, faint: float = 0.0) -> void:
	var over: Transform3D = Transform3D(Basis.from_scale(Vector3(1.0, -1.0, 1.0)), Vector3(0.0, 2.0 * ground + SOLE, 0.0))
	for p: Array in _pairs:
		p[1].visible = p[0].is_visible_in_tree()
		p[1].global_transform = over * p[0].global_transform
		for i: int in p[0].get_blend_shape_count():
			p[1].set_blend_shape_value(i, p[0].get_blend_shape_value(i))
	skin.set_shader_parameter("ground", ground)
	skin.set_shader_parameter("strong", _strong * (1.0 - faint))
