extends Node3D
## 台上吊着的一件裙子：只管它现在长什么样。飞去哪、什么时候砸人在 tailor_show.gd。
##   put(x, 往里多深, 颈口离地)   yaw 转到多少度、fwd 往 +x 歪多少度、side 往里歪、flare 裙摆撑开几成
##   settle(delta)                 每帧叫一次：照它这一下走了多远，底下的布落在后头再荡回来
## 网格由仓库 tools/art/blender/boss_tailor/stage/pack_gowns.py 打包，十四件共用一份文件，只解一次。

const DIR: String = "res://boss/tailor/stage/art/"
const THREAD: Color = Color(0.60, 0.62, 0.66)

static var _head: Dictionary = {}
static var _meshes: Dictionary = {}

var nm: String = "C"
var body: MeshInstance3D
var thread: MeshInstance3D                    # 吊它的那根线（画在她小画布里的那两件不要）
var mat: ShaderMaterial
var at: Vector3 = Vector3.ZERO                # x、往里多深、颈口离地
var yaw: float = 0.0
var fwd: float = 0.0
var side: float = 0.0
var flare: float = 0.0
var size: float = 1.0
var glow: float = 0.0
var far: float = 1.0                          # 雾按它真在的地方的几倍远算（慢慢变过去）；1 = 就在这儿
var strung: bool = true
var wave: float = 0.0

var _was: Vector3 = Vector3.INF
var _far: float = 1.0
var _lag: Vector3 = Vector3.ZERO
var _lag_v: Vector3 = Vector3.ZERO


static func load_all() -> void:
	if not _head.is_empty():
		return
	_head = JSON.parse_string(FileAccess.get_file_as_string(DIR + "gowns.json"))
	var b: PackedByteArray = FileAccess.get_file_as_bytes(DIR + "gowns.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)
	var p: Dictionary = _head["parts"]
	var cut: Callable = func(k: String, from: int, n: int, step: int) -> PackedByteArray:
		var o: int = int(p[k][0]) + from * step
		return b.slice(o, o + n * step)
	for k: String in _head["gowns"]:
		var g: Array = _head["gowns"][k]
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = (cut.call("pos", int(g[0]), int(g[1]), 12) as PackedByteArray).to_vector3_array()
		a[Mesh.ARRAY_NORMAL] = (cut.call("nor", int(g[0]), int(g[1]), 12) as PackedByteArray).to_vector3_array()
		var c: PackedByteArray = cut.call("col", int(g[0]), int(g[1]), 4)
		var col: PackedColorArray = PackedColorArray()
		col.resize(int(g[1]))
		for i: int in range(int(g[1])):
			col[i] = Color8(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
		a[Mesh.ARRAY_COLOR] = col
		a[Mesh.ARRAY_INDEX] = (cut.call("idx", int(g[2]), int(g[3]), 12) as PackedByteArray).to_int32_array()
		a[Mesh.ARRAY_TEX_UV] = (cut.call("back", int(g[0]), int(g[1]), 8) as PackedByteArray).to_vector2_array()
		var m: ArrayMesh = ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		_meshes[k] = m


func setup(n: String, with_thread: bool = true) -> void:
	load_all()
	nm = n
	strung = with_thread
	mat = ShaderMaterial.new()
	mat.shader = load("res://boss/tailor/stage/gown.gdshader")
	mat.render_priority = -30                 # 比台上哪张画层都先画，谁挡谁照远近算
	mat.set_shader_parameter("seed", float(n.unicode_at(0)))
	body = MeshInstance3D.new()
	body.mesh = _meshes[n]
	body.material_override = mat
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.extra_cull_margin = 6.0
	add_child(body)
	if with_thread:
		thread = MeshInstance3D.new()
		var q: QuadMesh = QuadMesh.new()
		q.size = Vector2(0.016, 1.0)
		thread.mesh = q
		var tm: ShaderMaterial = ShaderMaterial.new()
		tm.shader = load("res://boss/tailor/stage/thread.gdshader")
		thread.material_override = tm
		thread.extra_cull_margin = 20.0
		add_child(thread)


## 换一件（借来的那两件，跳双人舞和踩着上去用的不是同一号）。
func wear(n: String) -> void:
	nm = n
	body.mesh = _meshes[n]
	mat.set_shader_parameter("seed", float(n.unicode_at(0)))


func put(x: float, deep: float, z: float) -> void:
	at = Vector3(x, deep, z)


func mats() -> Array:
	return [mat] + ([thread.material_override] if thread != null else [])


func settle(delta: float) -> void:
	if not visible:
		_was = Vector3.INF
		return
	var fresh: bool = _was == Vector3.INF
	if fresh:
		_was = at
	var d: float = maxf(delta, 0.001)
	var v: Vector3 = (at - _was) / d
	_was = at
	v = v.limit_length(16.0)
	var want: Vector3 = Vector3(-v.x, 0.0, v.y) * 0.075        # 飞得越快，裙摆落得越后
	var n: int = maxi(int(ceil(d / 0.0085)), 1)
	for i: int in range(mini(n, 8)):
		var h: float = d / float(n)
		_lag_v += ((want - _lag) * 70.0 - _lag_v * 7.5) * h
		_lag += _lag_v * h
	wave += delta * (1.3 + 2.2 * absf(flare))
	body.transform = Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-fwd)) * Basis(Vector3(1, 0, 0), deg_to_rad(side)) * Basis(Vector3(0, 1, 0), deg_to_rad(yaw)).scaled(Vector3.ONE * size), Vector3(at.x, at.z, -at.y))
	mat.set_shader_parameter("flare", flare)
	mat.set_shader_parameter("lag", _lag)
	mat.set_shader_parameter("wave", wave)
	mat.set_shader_parameter("glow", glow)
	_far = far if fresh else lerpf(_far, far, 1.0 - exp(-delta * 2.2))
	mat.set_shader_parameter("farther", _far)
	if thread != null:
		var top: float = 17.0
		var from: float = at.z + 0.26 * size
		thread.transform = Transform3D(Basis.from_scale(Vector3(1.0, maxf(top - from, 0.01), 1.0)), Vector3(at.x, (top + from) * 0.5, -at.y))
