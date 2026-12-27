extends "res://rooms/room.gd"
## “天光”画法的房间共用的底子：天比地亮，地上的东西全是黑的，颜色都在天上。
## 不会走动的东西（屋、桥、塔楼、幕）画成一张长卷贴回模型上；会动的（主角、敌人、吊着的裙子）没有画，光是现照的。
## 天、远山、云各一张卡，前后隔开。房间在自己的 art/ 里放贴图和网格，用下面几个函数摆。

const Shaders: Dictionary[String, Shader] = {
	"scroll": preload("res://rooms/skylight/scroll.gdshader"), "back": preload("res://rooms/skylight/back.gdshader"), "wet": preload("res://rooms/skylight/wet.gdshader"),
	"sky": preload("res://rooms/skylight/sky.gdshader"), "card": preload("res://rooms/skylight/card.gdshader"), "mist": preload("res://rooms/skylight/mist.gdshader"),
	"glade": preload("res://rooms/skylight/glade.gdshader"), "rain": preload("res://rooms/skylight/rain.gdshader"), "marble": preload("res://rooms/skylight/marble.gdshader"), "gown": preload("res://rooms/skylight/gown.gdshader"),
	"iron": preload("res://rooms/skylight/iron.gdshader"),
}

const Twin: GDScript = preload("res://rooms/skylight/twin.gd")

var art: String = ""                              ## 这间房的贴图、网格放在哪
var skin: Dictionary[String, ShaderMaterial] = {}
var glass: Dictionary = {}                        ## 倒影要的：地的俯视图、照得多清楚，见 twin.gdshader
var _twins: Dictionary = {}


## 样子都是画上去的，实心的地不另画方块。
func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


func tex(n: String) -> Texture2D:
	return load(n if n.begins_with("res://") else art + n + ".webp") as Texture2D


## 一种样子：哪个着色器、第几个画（越小越靠后）、填哪些数。
func wear(id: String, shader: String, order: int, set_: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = paint(Shaders[shader])
	m.render_priority = order
	for k: String in set_:
		m.set_shader_parameter(k, set_[k])
	skin[id] = m
	return m


func put_mesh(n: String, m: ShaderMaterial) -> MeshInstance3D:
	var i: MeshInstance3D = MeshInstance3D.new()
	i.mesh = load(art + n + ".res") as Mesh
	i.material_override = m
	i.extra_cull_margin = 4.0
	add_child(i)
	return i


## 一张立着的卡：左右、上下（米），离人多远。
func card(box: Vector4, z: float, m: ShaderMaterial) -> MeshInstance3D:
	var i: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(box.y - box.x, box.w - box.z)
	i.mesh = q
	i.material_override = m
	i.position = Vector3((box.x + box.y) * 0.5, (box.z + box.w) * 0.5, z)
	i.extra_cull_margin = 200.0
	add_child(i)
	return i


## 地里头照得出人：主角和每个有 figure 的敌人各配一份倒影，敌人换新的，倒影跟着换。
func _process(_delta: float) -> void:
	for n: Node3D in _people():
		if not _twins.has(n):
			var g: Dictionary = glass.duplicate()
			if "shade" in n.figure:
				g["dark"] = n.figure.shade
			_twins[n] = Twin.new(n.figure, -4, g)
			add_child(_twins[n])
		var y: float = floor_under(n.position)
		_twins[n].visible = y > -INF
		if y > -INF:
			_twins[n].follow(y, n.figure.faded if "faded" in n.figure else 0.0)
	for n: Variant in _twins.keys():
		if not is_instance_valid(n) or n not in _people():
			_twins[n].queue_free()
			_twins.erase(n)


func _people() -> Array[Node3D]:
	var out: Array[Node3D] = []
	var c: Node = get_tree().get_first_node_in_group("cam")
	for n: Node in ([c.target] if c != null and c.target != null else []) + get_tree().get_nodes_in_group("foe"):
		if "figure" in n and not n.is_queued_for_deletion():
			out.append(n)
	return out


## 这个人脚下那块平地有多高；台阶上没有平地，照不出来，给 -INF。
func floor_under(p: Vector3) -> float:
	var best: float = -INF
	for r: Rect2 in solids:
		if p.x >= r.position.x and p.x <= r.end.x and r.end.y <= p.y + 0.12:
			best = maxf(best, r.end.y)
	return best
