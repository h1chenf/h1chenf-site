extends Node3D
## 影子：灯把人投在地上的黑。身上每块网格照原样再画一份，着色器把它从灯那儿压到脚下那块地上；骨架用同一副，人怎么动它就怎么动。
## 设定里世上的灯都照得出影子（只有塔顶那盏火照不出），所以有灯的地方才摆这个。

const SHADE: Shader = preload("res://rooms/twolook/cast.gdshader")
const SOFT: Array[Vector3] = [Vector3(0.0, 0.0, 0.0), Vector3(0.11, 0.05, 0.03), Vector3(-0.11, -0.04, -0.03)]      ## 火有大小，影子的边是虚的：从三个挨着的点各投一次

var _of: Node3D
var _skins: Array[ShaderMaterial] = []
var _pairs: Array[Array] = []
var _now: float = 0.0                ## 现在显出几成，慢慢来慢慢去


func _init(of: Node3D, order: int, set_: Dictionary) -> void:
	_of = of
	for i: int in SOFT.size():
		var m: ShaderMaterial = ShaderMaterial.new()
		var code: Shader = SHADE.duplicate() as Shader
		code.code = SHADE.code.replace("compare_not_equal, 1;", "compare_not_equal, %d;" % (i + 1))
		m.shader = code
		m.render_priority = order
		for k: String in set_:
			m.set_shader_parameter(k, set_[k])
		if i > 0:
			_skins[-1].next_pass = m
		_skins.append(m)


func _ready() -> void:
	for m: MeshInstance3D in _of.find_children("*", "MeshInstance3D", true, false):
		var c: MeshInstance3D = MeshInstance3D.new()
		c.mesh = m.mesh
		c.skin = m.skin
		c.custom_aabb = m.custom_aabb
		c.extra_cull_margin = 30.0
		c.material_override = _skins[0]
		add_child(c)
		var bones: Node = m.get_node_or_null(m.skeleton)
		if bones is Skeleton3D:
			c.skeleton = c.get_path_to(bones)
		elif _of.has_method("share_bones"):
			_of.share_bones(m, c)
		_pairs.append([m, c])


## 每一帧：灯在哪、脚下的地多高、这会儿该不该有影子。
func follow(lamp: Vector4, ground: float, want: float, delta: float) -> void:
	_now = move_toward(_now, want, delta * 5.0)
	visible = _now > 0.01
	if not visible:
		return
	for p: Array in _pairs:
		p[1].visible = p[0].is_visible_in_tree()
		p[1].global_transform = p[0].global_transform
		for i: int in p[0].get_blend_shape_count():
			p[1].set_blend_shape_value(i, p[0].get_blend_shape_value(i))
	for i: int in _skins.size():
		_skins[i].set_shader_parameter("lamp", Vector3(lamp.x, lamp.y, lamp.z) + SOFT[i])
		_skins[i].set_shader_parameter("lamp_w", lamp.w)
		_skins[i].set_shader_parameter("ground", ground)
		_skins[i].set_shader_parameter("strong", _now * 0.42)
