extends Node2D
## 刀痕的画面（12-17）：制作人要的不是一道白光，是透明的、让空间轻微波动的刀路。
## 主角每出一刀，player.gd 往 player.wakes 里记一条（哪一招的哪一帧、在哪儿、朝哪边、过了多久）；
## 这里照 hero/hero_sprites.json 里那一帧的 wake（刀扫过的那片空间）铺网格，shaders/blade_wake 把网格背后的画面
## 顺着刀路带一下再荡回来。不加任何颜色，所以不占 08 §2.2 的极亮配额。
## 像素房间和残亭各放一个：像素房间整像素地挪（pixel = true），残亭按油画尺寸平滑地挪。
## 手感全在下面几个 @export 上，是暂定值。

const WakeShader: Shader = preload("res://shaders/blade_wake.gdshader")

@export var amp_px: float = 4.0              ## 最多把背后的画面折开多少（像素世界的像素；残亭里按镜头放大，那边另设 1.5）
@export var sweep: float = 0.04             ## 刀从起点扫到终点用多少秒
@export var life: float = 0.34              ## 扫过之后多少秒内荡完
@export var drift: float = 5.0              ## 那几道细脊每秒往外荡几道
@export var ridges: float = 3.0             ## 横向几道细脊
@export var drag: float = 0.5               ## 刀刚过时顺着刀路把画面带走多少（amp 的几倍），很快松回去
@export var sheen: float = 0.09             ## 脊上亮、脊边暗的幅度（乘在背后的画面上，不是加光；残亭那边另设 0.05）；0 = 只折不改明暗
@export var thrust_gain: float = 1.5        ## 刺（穿林）那一条强多少倍：带子窄，同样的强度看不出来
@export var on: bool = true                 ## 关掉 = 不画刀痕

var player: Node = null                     # player.gd（读它的 wakes）
var pixel: bool = true
var place: Callable = Callable()            # 残亭：像素世界的点 → 这一层的屏幕位置（不给 = 就在像素世界里）
var unit: float = 1.0                       # 像素世界 1px 在这一层多大（残亭里跟镜头推拉变）

var _copy: BackBufferCopy
var _live: Dictionary = {}                  # 刀痕编号 → [MeshInstance2D...]
static var _meshes: Dictionary = {}         # "招/帧/第几条" → ArrayMesh（两个房间共用）


func _ready() -> void:
	# 前面已经有别的 shader 读过屏幕（石板路的倒影），这里要重新抄一遍屏幕，刀痕才带得到主角和敌人
	_copy = BackBufferCopy.new()
	_copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT
	_copy.visible = false
	add_child(_copy)


static func mesh_of(key: String, rb: Dictionary) -> ArrayMesh:
	if _meshes.has(key):
		return _meshes[key]
	var pts: Array = rb["pts"]
	var n: int = pts.size()
	var vs: PackedVector2Array = PackedVector2Array()
	var uvs: PackedVector2Array = PackedVector2Array()
	var cols: PackedColorArray = PackedColorArray()
	var idx: PackedInt32Array = PackedInt32Array()
	for i: int in range(n):
		var p: Array = pts[i]
		var a: Array = pts[maxi(i - 1, 0)]
		var b: Array = pts[mini(i + 1, n - 1)]
		# 刀在这一点往哪边走：看外缘（刀尖）那条线；外缘几乎不动的地方看内缘
		var t: Vector2 = Vector2(float(b[0]) - float(a[0]), float(b[1]) - float(a[1]))
		if t.length() < 0.05:
			t = Vector2(float(b[2]) - float(a[2]), float(b[3]) - float(a[3]))
		t = t.normalized() if t.length() > 0.0001 else Vector2.RIGHT
		var c: Color = Color(t.x * 0.5 + 0.5, t.y * 0.5 + 0.5, float(p[4]), 1.0)
		var u: float = float(i) / float(maxi(n - 1, 1))
		vs.append(Vector2(float(p[2]), float(p[3])))
		uvs.append(Vector2(u, 0.0))
		cols.append(c)
		vs.append(Vector2(float(p[0]), float(p[1])))
		uvs.append(Vector2(u, 1.0))
		cols.append(c)
	for i: int in range(n - 1):
		var k: int = i * 2
		idx.append_array(PackedInt32Array([k, k + 1, k + 3, k, k + 3, k + 2]))
	var arr: Array = []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = vs
	arr[Mesh.ARRAY_TEX_UV] = uvs
	arr[Mesh.ARRAY_COLOR] = cols
	arr[Mesh.ARRAY_INDEX] = idx
	var m: ArrayMesh = ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_meshes[key] = m
	return m


func _process(_delta: float) -> void:
	# 像素房间那一层：进了残亭像素主角是藏起来的（油画那边另画），这时不画
	var show: bool = player != null and on and is_visible_in_tree() and (not pixel or player.visible)
	var wakes: Array = player.wakes if show else []
	var seen: Dictionary = {}
	for w: Dictionary in wakes:
		var id: int = int(w["id"])
		seen[id] = true
		if not _live.has(id):
			_live[id] = _build(w)
		var nodes: Array = _live[id]
		var ribbons: Array = w["ribbons"]
		var pos: Vector2 = w["pos"]
		for i: int in range(nodes.size()):
			var mi: MeshInstance2D = nodes[i]
			var rb: Dictionary = ribbons[i]
			mi.position = place.call(pos) if place.is_valid() else pos
			mi.scale = Vector2(unit * float(w["face"]), unit)
			var m: ShaderMaterial = mi.material
			m.set_shader_parameter("age", float(w["age"]) - float(rb.get("t0", 0.0)))
			m.set_shader_parameter("amp", amp_px * unit * float(w["gain"]))
			m.set_shader_parameter("sweep", sweep)
			m.set_shader_parameter("life", life)
			m.set_shader_parameter("drift", drift)
			# 刺和横扫的带子窄，少铺一道脊，不然几道脊挤成细线
			var narrow: bool = int(rb.get("prof", 0)) == 1 or int(rb.get("prof", 0)) == 3
			m.set_shader_parameter("ridges", maxf(ridges - 1.0, 1.0) if narrow else ridges)
			m.set_shader_parameter("gain", thrust_gain if int(rb.get("prof", 0)) == 1 else 1.0)
			m.set_shader_parameter("drag", drag)
			m.set_shader_parameter("sheen", sheen)
			m.set_shader_parameter("unit", unit)
	for id: int in _live.keys():
		if not seen.has(id):
			for mi: MeshInstance2D in _live[id]:
				mi.queue_free()
			_live.erase(id)
	_copy.visible = not _live.is_empty()


## 现在画着几条带子（自检用）
func live() -> int:
	var n: int = 0
	for id: int in _live.keys():
		var nodes: Array = _live[id]
		n += nodes.size()
	return n


func _build(w: Dictionary) -> Array:
	var out: Array = []
	var ribbons: Array = w["ribbons"]
	for i: int in range(ribbons.size()):
		var rb: Dictionary = ribbons[i]
		var mi: MeshInstance2D = MeshInstance2D.new()
		mi.mesh = mesh_of("%s/%d/%d" % [w["move"], int(w["frame"]), i], rb)
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = WakeShader
		m.set_shader_parameter("prof", float(rb.get("prof", 0)))
		m.set_shader_parameter("face", float(w["face"]))
		m.set_shader_parameter("seed", float(int(w["id"]) % 97) * 0.37 + float(i))
		m.set_shader_parameter("pixel", pixel)
		mi.material = m
		add_child(mi)
		out.append(mi)
	return out
