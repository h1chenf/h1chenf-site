extends Node3D
## 身后那片真的地，从出城门洞一直到烛塔。第一章的几间房共用这一份：站在哪儿看见的都是同一片，没有一处是另画的，以后的关都长在它上头。
##
## 地图上怎么量：x = 离修锁铺左墙多少米，y = 比村街高多少米，z = 朝着看的人；水面在 y = -28。
## 房间把自己的原点放在地图上哪儿，写在房间的 origin 里，这里反着挪过去。
## 网格是 tools/taper/world/ 里的脚本出的，别手改。近处从 z = 1.6 那儿切开，切面由房间的路自己补。

const Lamps: GDScript = preload("res://world/lamps.gd")
const Lamp: GDScript = preload("res://world/lamp.gd")
const LAND: PackedScene = preload("res://world/chapter1.scn")
const UPPER: float = -25.0           ## 晒坪、风雨廊桥那条路，比主路靠里这么多米
const FAR: float = 1000.0            ## 要看得见烛塔，镜头得看这么远
const TOWER: Vector3 = Vector3(215, 2, -700)                     ## 第一章里塔脚画在哪儿，比地图上的真位置远一倍，为什么见 pack.py 的 STAND
const TIP: Vector3 = TOWER + Vector3(58.5, 577.5, 19.0)          ## 塔尖

## 街上垫多浓的一层薄雾：[地图的左右, 多浓]，中间匀着过渡。屋子一排挨一排的地方要垫，一排才比一排淡；崖边、桥上空着，不用。
const THIN: Array[Vector2] = [Vector2(85, 0.16), Vector2(93, 0.02), Vector2(113, 0.02), Vector2(118, 0.08), Vector2(152, 0.08), Vector2(180, 0.12)]
const THIN_UP: Array[Vector2] = [Vector2(40, 0.10), Vector2(48, 0.03)]

var ink: ShaderMaterial              ## 剪影的料子，房间自己搭的东西也用它：点上的颜色要先开方
var lamps: PackedVector3Array = []   ## 这间房里点着光晕的灯，地图上的位置
var _all: Array[ShaderMaterial] = []


## origin = 房间的原点在地图上哪儿，站在上头那条路上的，挡在前面的街就不画了。ends = 画面左右到哪儿为止（地图的 x）：
## 灯刚好在画面外头一点的，光晕会切剩一条边，像一块脏，这间就不点它。
func lay(origin: Vector3, ends: Vector2) -> void:
	position = -origin
	var upper: bool = origin.z < -1.0
	var mist: ImageTexture = _thin(THIN_UP if upper else THIN)
	ink = _paint(preload("res://world/world.gdshader"), mist, origin.z)
	var land: Node3D = LAND.instantiate()
	add_child(land)
	var mine: Dictionary[String, Array] = {}                  # 能点的：[在哪, 这间画不画光晕]
	for n: Node3D in land.get_children():
		if n is Marker3D:
			var off: float = maxf(ends.x - n.position.x, n.position.x - ends.y)
			var shown: bool = n.position.z < -10.0 or off < 0.0 or off > 3.0
			if shown:
				lamps.append(n.position)
			var id: String = _lamp_at(n.position)
			if id != "":
				mine[id] = [n.position, shown]
			n.free()
		elif upper and n.name.begins_with("near"):
			n.free()
		else:
			(n as MeshInstance3D).material_override = ink
	_sheet([Vector3(-2000, -500, -900), Vector3(2300, -500, -900), Vector3(2300, 1100, -900), Vector3(-2000, 1100, -900)], _paint(preload("res://world/sky.gdshader"), mist, origin.z))
	_sheet([Vector3(-2000, -28, -18), Vector3(2300, -28, -18), Vector3(2300, -28, -880), Vector3(-2000, -28, -880)], _paint(preload("res://world/water.gdshader"), mist, origin.z))
	_tower(land, mist, origin.z)
	var always: PackedVector3Array = []
	for p: Vector3 in lamps:
		if _lamp_at(p) == "":
			always.append(p)
	_glows(always, _paint(preload("res://world/glow.gdshader"), mist, origin.z))
	for id: String in mine:
		_lamp(id, mine[id][0], mine[id][1], land, _paint(preload("res://world/glow.gdshader"), mist, origin.z))


## 这儿是能点的哪盏灯，不是就空着。
func _lamp_at(p: Vector3) -> String:
	for id: String in Lamps.ALL:
		if p.z > -10.0 and absf(p.x - float(Lamps.ALL[id]["x"])) < 0.1:
			return id
	return ""


## 一盏能点的灯。灯笼在哪几块网格里，哪几块就单用一份料子，暗着亮着只动它自己。
func _lamp(id: String, at: Vector3, shown: bool, land: Node3D, glow: ShaderMaterial) -> void:
	var own: ShaderMaterial = ink.duplicate()
	own.set_shader_parameter("lamp", at)
	for n: Node in land.get_children():
		var m: MeshInstance3D = n as MeshInstance3D
		if m != null and m.name.begins_with("near") and m.mesh.get_aabb().grow(0.35).has_point(at):
			m.material_override = own
	var l: Lamp = Lamp.new()
	if shown:
		_glows([at], glow, l)
	else:
		add_child(l)
	l.setup(id, at, own, glow if shown else null)


## 烛塔：塔身、风廊那一列小洞、塔顶的火和火外头一圈亮、腰上横过去的云。
func _tower(land: Node3D, mist: Texture2D, line_z: float) -> void:
	var fire: MeshInstance3D = land.get_node("fire")
	(land.get_node("tower") as MeshInstance3D).material_override = _paint(preload("res://world/tower.gdshader"), mist, line_z)
	(land.get_node("holes") as MeshInstance3D).material_override = _flat(Color(0.16, 0.18, 0.21))
	fire.material_override = _flat(Color(1.0, 0.94, 0.76))
	var glow: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(40.0, 40.0)
	glow.mesh = q
	glow.position = fire.mesh.get_aabb().get_center() + Vector3(-1.5, 0.0, 14.0)
	var halo: ShaderMaterial = ShaderMaterial.new()
	halo.shader = preload("res://world/fire.gdshader")
	glow.material_override = halo
	add_child(glow)
	var mid: Vector3 = TOWER + Vector3(26.6, 262.0, 70.0)
	var belt: ShaderMaterial = _paint(preload("res://world/belt.gdshader"), mist, line_z)
	belt.set_shader_parameter("mid", mid)
	_sheet([mid + Vector3(-520, -50, 0), mid + Vector3(520, -50, 0), mid + Vector3(520, 50, 0), mid + Vector3(-520, 50, 0)], belt)


func _flat(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = c
	return m


func _paint(s: Shader, mist: Texture2D, line_z: float) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = s
	m.set_shader_parameter("thin", mist)
	m.set_shader_parameter("line_z", line_z)
	return m


## 一米一格的一条，从 x = -40 到 200。
func _thin(at: Array[Vector2]) -> ImageTexture:
	var row: PackedFloat32Array = []
	for i: int in 240:
		var x: float = i - 39.5
		var v: float = at[0].y
		for k: int in range(1, at.size()):
			if x > at[k - 1].x:
				v = lerpf(at[k - 1].y, at[k].y, smoothstep(at[k - 1].x, at[k].x, x))
		row.append(v)
	return ImageTexture.create_from_image(Image.create_from_data(240, 1, false, Image.FORMAT_RF, row.to_byte_array()))


func _sheet(c: PackedVector3Array, m: ShaderMaterial) -> void:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = c
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	_mesh(a, m)


func _glows(at: PackedVector3Array, m: ShaderMaterial, on: MeshInstance3D = null) -> void:
	var pos: PackedVector3Array = []
	var uv: PackedVector2Array = []
	for p: Vector3 in at:
		for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			pos.append(p)
			uv.append(c)
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = pos
	a[Mesh.ARRAY_TEX_UV] = uv
	_mesh(a, m, on).custom_aabb = AABB(Vector3(-900, -500, -900), Vector3(2100, 1000, 950))


func _mesh(a: Array, m: ShaderMaterial, on: MeshInstance3D = null) -> MeshInstance3D:
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var i: MeshInstance3D = on if on != null else MeshInstance3D.new()
	i.mesh = mesh
	i.material_override = m
	add_child(i)
	return i
