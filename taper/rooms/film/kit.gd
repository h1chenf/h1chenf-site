extends RefCounted
## 试验房搭东西用的零件：材质（贴图从 assets/ 取，取不到用纯色）、带磕碰的石块、柱子、石头、远山、灯。
## 自己搭的形状都从大形起就是游戏里跑的面数，不先做高模。

const DIR: String = "res://rooms/film/assets/"
const SHADE: String = "res://rooms/film/shade/"
const S_UV: Shader = preload("res://rooms/film/shade/surface_uv.gdshader")
const S_TRI: Shader = preload("res://rooms/film/shade/surface_tri.gdshader")
const S_FAR: Shader = preload("res://rooms/film/shade/surface_far.gdshader")
const S_GROUND: Shader = preload("res://rooms/film/shade/surface_ground.gdshader")
const S_LEAF: Shader = preload("res://rooms/film/shade/surface_leaf.gdshader")
const S_GRIME: Shader = preload("res://rooms/film/shade/surface_lime.gdshader")
const S_WADE: Shader = preload("res://rooms/film/shade/surface_wade.gdshader")
const S_PLANT: Shader = preload("res://rooms/film/shade/surface_plant.gdshader")
const S_MOSS: Shader = preload("res://rooms/film/shade/surface_moss.gdshader")
const S_ROPE: Shader = preload("res://rooms/film/shade/surface_rope.gdshader")
const Sway: GDScript = preload("res://rooms/film/sway.gd")
const Drop: GDScript = preload("res://rooms/film/drop.gd")
const Dress: GDScript = preload("res://rooms/film/dress.gd")
const S_GLASS: Shader = preload("res://rooms/film/shade/glass.gdshader")
const Mirror: GDScript = preload("res://rooms/film/mirror.gd")
const S_FLAME: Shader = preload("res://rooms/film/shade/flame.gdshader")
## 每套贴图没到货时先顶着的颜色（屏幕上的灰度）和糙度。套名就是它在 Poly Haven 上的原名，清单见 素材来源.md
const STAND_IN: Dictionary[String, Array] = {
	"monastery_stone_floor": [0.30, 0.6], "large_grey_tiles": [0.34, 0.6], "lichen_rock": [0.34, 0.85], "mossy_rock": [0.27, 0.85],
	"rough_wood": [0.22, 0.75], "marble_cliff_05": [0.33, 0.9], "chinese_cedar_bark": [0.20, 0.9], "brown_mud_03": [0.20, 0.8],
	"worn_mossy_plasterwall": [0.45, 0.85],
}

static var _brewed: Array[Shader] = []       # shade/ 里的着色器，全编好了攥着，见 _init()
static var _smooth: Dictionary[String, ArrayMesh] = {}        # 抹平过的模型，见 soften()

var surfaces: Array[ShaderMaterial] = []     ## 所有石头木头地面的材质，一起调“火光带出本色”“淋湿几成”
var missing: PackedStringArray = []          ## 哪几套贴图没取到
var greens: Array[ShaderMaterial] = []       ## 屋里跟着风动的材质：草木、青苔、绳头，一起调风和雨；settle() 收进来的
var sways: Array[Node] = []                  ## 带骨架、跟着风晃的：吊桥、浮桥、绳梯。也是 settle() 收进来的
var rider: Node3D                            ## 谁会走上桥来（主角）。要改叫 ride()
var wind: float = 1.0                        ## 草木、绳子吃多大的风，草木淋多大的雨：1 = 残石古亭现在这么大，0 = 停，最大 2。要改叫 weather()
var rain: float = 1.0
var falling: bool = true                     ## 雨丝这会儿开没开；关了，草叶上也不该再有雨点砸。look.gd 的开关管它


## 着色器头一回有人用，引擎才编，编的时候整个画面停着。头一间房开门以前画面还黑着，就在那会儿一口气全编好，后头换房间不用再停。
func _init() -> void:
	if not _brewed.is_empty():
		return
	for f: String in ResourceLoader.list_directory(SHADE):
		if f.ends_with(".gdshader"):
			var s: Shader = load(SHADE + f)
			s.get_rid()                      # 一问它的编号，引擎就编
			_brewed.append(s)


## 取一张贴图：assets/tex/<套>_<哪张>.(png|jpg|webp)。没有就是 null，着色器里有默认的顶着。
func tex(set_: String, which: String) -> Texture2D:
	for ext: String in ["png", "jpg", "webp"]:
		var p: String = "%stex/%s_%s.%s" % [DIR, set_, which, ext]
		if ResourceLoader.exists(p):
			return load(p) as Texture2D
	return null


func _surface(shader: Shader, set_: String, tile: Vector3) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("tile", tile)
	var alb: Texture2D = tex(set_, "alb")
	if alb != null:
		m.set_shader_parameter("albedo_tex", alb)
		m.set_shader_parameter("normal_tex", tex(set_, "nor"))
		m.set_shader_parameter("arm_tex", tex(set_, "arm"))
		if shader == S_GROUND:
			m.set_shader_parameter("height_tex", tex(set_, "hgt"))
		m.set_shader_parameter("base", Color.WHITE)
	else:
		var q: Array = STAND_IN.get(set_, [0.3, 0.7])
		m.set_shader_parameter("base", Color(q[0], q[0], q[0]))
		m.set_shader_parameter("rough_mul", q[1])
		if not set_ in missing:
			missing.append(set_)
	surfaces.append(m)
	return m


## 地面：从正上方贴。tile = 一张贴图铺几米（左右、不用、前后）；镜头几乎贴着地看，前后要拉长两三倍，才认得出石板的形。
## wet = 湿几成，puddle = 积水占几成。凹凸给得比原图平：贴着看时原图的细碎凹凸会闪成一片，像柏油。
func ground(set_: String, tile: Vector3, wet: float = 0.85, puddle: float = 0.45, bump: float = 0.45) -> ShaderMaterial:
	var m: ShaderMaterial = _surface(S_GROUND, set_, tile)
	m.set_shader_parameter("wet", wet)
	m.set_shader_parameter("puddle", puddle)
	m.set_shader_parameter("bump", bump)
	return m


## 自己搭的石头、木头：三面贴，不用展开。
func stone(set_: String, tile: float = 1.6, wet: float = 0.6) -> ShaderMaterial:
	var m: ShaderMaterial = _surface(S_TRI, set_, Vector3.ONE * tile)
	m.set_shader_parameter("wet", wet)
	return m


## 模型一面一个法线，远看一块一块切开。同一个位置上、朝向差不到 deg 度的几个法线并成一个：硬边没了，真的大棱还在。
## 抹一回十几毫秒，所以一个模型只抹一回，下回进来拿现成的。
static func soften(src: Mesh, deg: float) -> ArrayMesh:
	var key: String = "%s %s" % [src.resource_path, deg]
	if src.resource_path != "" and _smooth.has(key):
		return _smooth[key]
	var a: Array = src.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var at: Dictionary[Vector3i, PackedInt32Array] = {}
	for i: int in v.size():
		var k: Vector3i = Vector3i((v[i] * 200.0).round())
		var l: PackedInt32Array = at.get(k, PackedInt32Array())
		l.append(i)
		at[k] = l
	var out: PackedVector3Array = n.duplicate()
	var lim: float = cos(deg_to_rad(deg))
	for l: PackedInt32Array in at.values():
		for i: int in l:
			var sum: Vector3 = Vector3.ZERO
			for j: int in l:
				if n[i].dot(n[j]) >= lim:
					sum += n[j]
			out[i] = sum.normalized()
	a[Mesh.ARRAY_NORMAL] = out
	a[Mesh.ARRAY_TANGENT] = null
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	if src.resource_path != "":
		_smooth[key] = mesh
	return mesh


## 已经展开、贴图坐标按米铺的模型（主美的亭子）：tile = 一张贴图铺几米。
func metric(set_: String, tile: float, wet: float = 0.6) -> ShaderMaterial:
	var m: ShaderMaterial = _surface(S_UV, set_, Vector3.ONE * tile)
	m.set_shader_parameter("wet", wet)
	return m


## 扫描来的模型：assets/models/<名字>.glb。一套里有几块的，piece 写哪一块（“rock03”“_e”，照 素材来源.md 里写的），不写就是头一块。
## 材质照模型里的材质名配它自己那套贴图；同一个材质只做一份，摆一百块石头也只有一份。没取到返回 null。
## 资产库的件（zc_ 开头）自己照 dress.gd 穿，跟看样台一样，草木、青苔、小件不投影子也管了。wet 不写就照那张表（扫描来的 0.6）；
## more 是这一处要改的，名字照着色器里的：{"lift": 0.35}、{"haze": 0.45, "haze_foot": 0.5, "haze_from": -3.2, "key_gain": 0.3}。
func scan(name_: String, piece: String = "", wet: float = -1.0, more: Dictionary = {}) -> MeshInstance3D:
	var mesh: Mesh = _scan_mesh(name_, piece)
	if mesh == null:
		return null
	if name_ in _bony:
		push_warning("%s 是带骨架、会晃的，scan 拿来的是僵的；用 kit.whole()" % name_)
	elif name_.begins_with("zc_") and piece == "" and _scans[name_].size() > 1:
		push_warning("%s 一套有 %d 块，这里只拿了头一块；要整件用 kit.whole()" % [name_, _scans[name_].size()])
	var out: MeshInstance3D = MeshInstance3D.new()
	out.name = name_ + piece
	out.mesh = mesh
	_wear(out, name_, _how(name_, wet, more))
	return out


func _how(name_: String, wet: float, more: Dictionary) -> Dictionary:
	var how: Dictionary = Dress.of(name_) if name_.begins_with("zc_") else {"wet": 0.6}
	if wet >= 0.0:
		how["wet"] = wet
	how.merge(more, true)
	return how


func _wear(x: MeshInstance3D, name_: String, how: Dictionary) -> void:
	if not how.get("shadow", true):
		x.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for i: int in x.mesh.get_surface_count():
		var had: Material = x.mesh.surface_get_material(i)
		x.set_surface_override_material(i, _scan_skin(had.resource_name if had != null and had.resource_name != "" else name_, how))


## 一件东西分成几块网格的（船身和篙、码头的面和桩），整个拿来，几块照原来的样子对着。石头那种一套里几块各是一件的，还是用 scan 一块一块拿。
## 带骨架的（吊桥、浮桥、绳梯、断桥）连骨架一起拿，跟着风晃，只动样子：走路的碰撞另摆，照没晃的时候摆。
## 踢下来的梯子收着拿出来，底下带一个 drop：get_node("drop").kick() 就掉，见 drop.gd。
func whole(name_: String, wet: float = -1.0, more: Dictionary = {}) -> Node3D:
	var all: PackedStringArray = pieces(name_)
	if all.is_empty():
		return null
	var out: Node3D
	if name_ in _bony:
		out = (load("%smodels/%s.glb" % [DIR, name_]) as PackedScene).instantiate()
		for x: MeshInstance3D in out.find_children("*", "MeshInstance3D", true, false):
			_wear(x, name_, _how(name_, wet, more))
		hang(out, Dress.of(name_).get("much", 1.0))
	else:
		out = Node3D.new()
		for p: String in all:
			out.add_child(scan(name_, p, wet, more))
	var fall: String = "%smodels/%s_怎么掉.json" % [DIR, name_]
	if ResourceLoader.exists(fall):
		var d: Node = Drop.new((load(fall) as JSON).data)
		d.name = "drop"
		out.add_child(d)
	out.name = name_
	return out


## 给底下的每副骨架挂上风。much = 这一件多爱动：木板桥 1，藤网桥 1.5。
func hang(n: Node, much: float = 1.0) -> void:
	for sk: Skeleton3D in n.find_children("*", "Skeleton3D", true, false):
		var s: Node = Sway.new()
		s.name = "sway"
		s.much = much
		s.wind = wind
		n.add_child(s, true)                 # 挂在整件底下，别挂在骨架底下：它一进场就要往骨架上添东西，那会儿骨架自己还没进完
		s.take(sk)


## 布景全摆好以后收个尾，set.gd 的 build() 最后自己叫一次；后来又添了资产库的件，添完再叫一次。top = 水面多高，没有水就不写。
## 插在水里的（底下比水面低），水底下那截不许进倒影：倒影是从水底下往上拍的，不剪掉会黑压压地挡在前头。草木、青苔、绳头记进 greens，会晃的骨架记进 sways。
func settle(root: Node3D, top: float = -1000.0) -> void:
	greens.clear()
	sways.assign(root.find_children("sway*", "Node", true, false).filter(func(n: Node) -> bool: return n.get_script() == Sway))
	for g: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		var skins: Array = [g.material_override]
		if g.material_override == null and g is MeshInstance3D:
			skins = range(g.get_surface_override_material_count()).map(func(i: int) -> Material: return g.get_surface_override_material(i))
		for m: Variant in skins:
			if not m is ShaderMaterial:
				continue
			if m.shader in [S_PLANT, S_MOSS, S_ROPE]:
				m.set_shader_parameter("water_top", top)
				if not m in greens:
					greens.append(m)
			elif m.shader == S_UV and m.get_shader_parameter("damp_map") == 1.0 and (g.global_transform * g.get_aabb()).position.y < top:
				m.shader = S_WADE
			if m.shader == S_WADE:
				m.set_shader_parameter("water_top", top)
	weather(wind, rain)
	ride(rider)


## 谁会走上桥来，film_room.gd 进门时说一次。他踩在浮桥上，脚下那一只往下沉，他的样子跟着板高低挪；碰撞不动。
func ride(who: Node3D) -> void:
	rider = who
	for s: Node in sways:
		s.meet(who)


## 草木、绳子吃多大的风，草木淋多大的雨。
func weather(wind_: float, rain_: float) -> void:
	wind = wind_
	rain = rain_
	for m: ShaderMaterial in greens:
		m.set_shader_parameter("wind", wind)
		m.set_shader_parameter("rain", rain if falling else 0.0)
	for s: Node in sways:
		if is_instance_valid(s):
			s.wind = wind


## 一套里有哪几块（名字去掉前头那截模型名）。
func pieces(name_: String) -> PackedStringArray:
	_scan_mesh(name_, "")
	return PackedStringArray(_scans.get(name_, {}).keys())


var _scans: Dictionary[String, Dictionary] = {}              # 模型名 → {哪一块: 网格}
var _bony: PackedStringArray = []                            # 哪几件带骨架
var _skins: Dictionary[String, ShaderMaterial] = {}          # 材质名 → 材质


func _scan_mesh(name_: String, piece: String) -> Mesh:
	if not _scans.has(name_):
		var got: Dictionary = {}
		var p: String = "%smodels/%s.glb" % [DIR, name_]
		if ResourceLoader.exists(p):
			var scene: Node = (load(p) as PackedScene).instantiate()
			for x: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
				got[str(x.name).trim_prefix(name_).trim_suffix("_LOD0")] = x.mesh
			if not scene.find_children("*", "Skeleton3D", true, false).is_empty():
				_bony.append(name_)
			scene.free()
		elif not name_ in missing:
			missing.append(name_)
		_scans[name_] = got
	var all: Dictionary = _scans[name_]
	if all.is_empty():
		return null
	return all.get(piece, all.get("_" + piece, all.values()[0] if piece == "" else null))


func _scan_skin(mat: String, how: Dictionary) -> ShaderMaterial:
	var key: String = "%s|%s" % [mat, how]
	if not _skins.has(key):
		var m: ShaderMaterial
		if mat.ends_with("_glass"):
			m = ShaderMaterial.new()
			m.shader = S_GLASS
		else:
			var alb: Texture2D = tex(mat, "alb")
			# 要镂空的草叶，取素材的脚本把颜色图存成 .png（别的都是 .jpg）。压缩过的贴图问 has_alpha() 永远说没有，不能靠它
			var as_: String = how.get("as", "leaf" if alb != null and alb.resource_path.ends_with(".png") else "")
			m = _surface({"leaf": S_LEAF, "plant": S_PLANT, "moss": S_MOSS, "grime": S_GRIME, "rope": S_ROPE}.get(as_, S_UV), mat, Vector3.ONE)
			for k: String in how:
				if not k in ["as", "shadow", "much"]:
					m.set_shader_parameter(k, how[k])
			if mat.begins_with("zc_"):           # 自家资产库的贴图，蓝的那路记的是湿痕，不是金属
				m.set_shader_parameter("damp_map", 1.0)
			if how.has("grain_bump"):
				var fine: Texture2D = tex("zc_grain", "dark_rock_02")
				m.set_shader_parameter("grain_tex", fine)
				if fine == null:
					m.set_shader_parameter("grain_bump", 0.0)
					m.set_shader_parameter("grain_tone", 0.0)
					if not "zc_grain" in missing:
						missing.append("zc_grain")
		_skins[key] = m
	return _skins[key]


# ---------------- 形状 ----------------

## 一块带磕碰的石块：棱是倒过的，面不平，角有缺。size 是长宽高，worn = 磕掉多少（米）。
func block(at: Vector3, size: Vector3, mat: Material, seed_: int, worn: float = 0.06) -> MeshInstance3D:
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = _lump(size, minf(worn * 1.2 + 0.02, size[size.min_axis_index()] * 0.3), worn, seed_, 0.28)
	m.position = at
	m.material_override = mat
	return m


## 一块石头：圆的底子上起伏。立在地上，底下埋一截。
func rock(at: Vector3, big: float, mat: Material, seed_: int) -> MeshInstance3D:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_
	var size: Vector3 = Vector3(big * rng.randf_range(1.0, 1.7), big * rng.randf_range(0.7, 1.1), big * rng.randf_range(0.9, 1.4))
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = _lump(size, size[size.min_axis_index()] * 0.46, big * 0.22, seed_, big * 0.6)
	m.position = at + Vector3(0.0, size.y * 0.32, 0.0)
	m.rotation = Vector3(rng.randf_range(-0.15, 0.15), rng.randf_range(0.0, TAU), rng.randf_range(-0.15, 0.15))
	m.material_override = mat
	return m


## 一根石柱：往上略收，身上有坑，立得不太直。
func column(at: Vector3, r: float, h: float, mat: Material, seed_: int) -> MeshInstance3D:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = seed_
	noise.frequency = 1.6
	noise.fractal_octaves = 3
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var seg: int = 14
	var rings: int = 16
	var grid: Array[Vector3] = []
	for j: int in rings + 1:
		var v: float = float(j) / rings
		for i: int in seg:
			var a: float = TAU * i / seg
			var p: Vector3 = Vector3(cos(a), 0.0, sin(a))
			var rr: float = r * lerpf(1.08, 0.9, v) * (1.0 + 0.07 * noise.get_noise_3d(p.x * 2.0, v * h * 1.3, p.z * 2.0))
			rr *= 1.0 - 0.22 * maxf(noise.get_noise_3d(p.x * 5.0 + 9.0, v * h * 3.0, p.z * 5.0) - 0.25, 0.0)       # 坑
			grid.append(Vector3(p.x * rr, v * h, p.z * rr))
	for j: int in rings:
		for i: int in seg:
			var a: Vector3 = grid[j * seg + i]
			var b: Vector3 = grid[j * seg + (i + 1) % seg]
			var c: Vector3 = grid[(j + 1) * seg + i]
			var d: Vector3 = grid[(j + 1) * seg + (i + 1) % seg]
			for q: Vector3 in [a, b, c, b, d, c]:
				st.add_vertex(q)
	for i: int in seg:                       # 顶
		for q: Vector3 in [Vector3(0.0, h, 0.0), grid[rings * seg + i], grid[rings * seg + (i + 1) % seg]]:
			st.add_vertex(q)
	st.index()
	st.generate_normals()
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position = at
	m.rotation = Vector3(rng.randf_range(-0.018, 0.018), rng.randf_range(0.0, TAU), rng.randf_range(-0.018, 0.018))
	m.material_override = mat
	return m


## 倒了棱的方块，面上按噪声推出去、凹进来。bevel = 棱倒多大，amp = 起伏多少，grain = 起伏一个来回几米。
func _lump(size: Vector3, bevel: float, amp: float, seed_: int, grain: float) -> ArrayMesh:
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = seed_
	noise.frequency = 1.0 / maxf(grain, 0.01)
	noise.fractal_octaves = 4
	noise.fractal_gain = 0.55
	var half: Vector3 = size * 0.5
	var inner: Vector3 = (half - Vector3.ONE * bevel).max(Vector3.ZERO)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for face: int in 6:
		var ax: int = face / 2
		var sgn: float = 1.0 if face % 2 == 0 else -1.0
		var u: int = (ax + 1) % 3
		var v: int = (ax + 2) % 3
		var nu: int = clampi(int(size[u] / 0.22), 2, 26)
		var nv: int = clampi(int(size[v] / 0.22), 2, 26)
		var pts: Array[Vector3] = []
		for j: int in nv + 1:
			for i: int in nu + 1:
				var p: Vector3 = Vector3.ZERO
				p[ax] = sgn * half[ax]
				p[u] = lerpf(-half[u], half[u], float(i) / nu)
				p[v] = lerpf(-half[v], half[v], float(j) / nv)
				var q: Vector3 = p.clamp(-inner, inner)
				var n: Vector3 = (p - q).normalized()
				var o: Vector3 = q + n * bevel
				var d: float = noise.get_noise_3dv(o + Vector3.ONE * 40.0)
				var chip: float = maxf(noise.get_noise_3dv(o * 2.3 + Vector3.ONE * 90.0) - 0.18, 0.0) * 2.2      # 缺角缺边
				pts.append(o + n * amp * (d * 0.7 - chip))
		for j: int in nv:
			for i: int in nu:
				var a: Vector3 = pts[j * (nu + 1) + i]
				var b: Vector3 = pts[j * (nu + 1) + i + 1]
				var c: Vector3 = pts[(j + 1) * (nu + 1) + i]
				var d2: Vector3 = pts[(j + 1) * (nu + 1) + i + 1]
				var tri: Array[Vector3] = [a, c, b, b, c, d2]        # 引擎认顺着钟走的那一面是外头
				if sgn < 0.0:
					tri = [a, b, c, b, d2, c]
				for w: Vector3 in tri:
					st.add_vertex(w)
	st.index()
	st.generate_normals()
	return st.commit()


## 一层远山：只是一片黑影，深浅靠雾。
func ridge(z: float, high: float, seed_: int, mat: Material) -> MeshInstance3D:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_
	var rough: FastNoiseLite = FastNoiseLite.new()
	rough.seed = seed_
	rough.frequency = 0.05
	rough.fractal_octaves = 4
	var gap: float = high * 1.3
	var peaks: Array[Vector4] = []
	var x: float = -150.0
	while x < 150.0:
		var top: float = high * rng.randf_range(0.55, 1.25)
		for k: int in rng.randi_range(1, 3):
			peaks.append(Vector4(x, top * rng.randf_range(0.55, 1.0) if k > 0 else top, gap * rng.randf_range(0.22, 0.6), gap * rng.randf_range(0.22, 0.6)))
			x += gap * rng.randf_range(0.25, 0.45)
		x += gap * rng.randf_range(0.5, 1.5)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = 900
	var prev: Vector2 = Vector2.ZERO
	for i: int in n + 1:
		var px: float = lerpf(-150.0, 150.0, float(i) / n)
		var y: float = high * (0.16 + 0.10 * rough.get_noise_1d(px * 0.6 + 400.0))
		for p: Vector4 in peaks:
			var t: float = absf(px - p.x) / (p.z if px < p.x else p.w)
			y = maxf(y, p.y / (1.0 + pow(t, 3.2)))
		y *= 1.0 + 0.09 * rough.get_noise_1d(px * 3.0)
		var now: Vector2 = Vector2(px, y)
		if i > 0:
			for v: Vector2 in [Vector2(prev.x, -12.0), prev, now, Vector2(prev.x, -12.0), now, Vector2(now.x, -12.0)]:
				st.set_normal(Vector3.BACK)
				st.add_vertex(Vector3(v.x, v.y, 0.0))
		prev = now
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position.z = z
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m


## 水面：平的一块水，映出后头的东西。top = 水面多高，从 z = from 铺到 z = to；air 给布景的空气（Environment）。
## 布景里存成 var water，开关表靠这个名字找它。倒影怎么来的、多贵，写在 mirror.gd 开头。
func water(top: float, from: float, to: float, air: Environment) -> Mirror:
	var w: Mirror = Mirror.new(top, from, to)
	w.use_air(air)
	return w


## 天幕：最后头立一大块暗的板，像摄影棚里那块。看上去和天一样（雾把它盖住了），但它是个实在的面，
## 湿地的屏幕反射才映得出身后那片亮雾：引擎的屏幕反射只认有远近的东西，射到天上的一律不算。每个布景都要有一块。
func backdrop(z: float = -320.0) -> MeshInstance3D:
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = "天幕"
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(1600.0, 520.0)
	m.mesh = q
	m.position = Vector3(0.0, 200.0, z)
	var dark: StandardMaterial3D = StandardMaterial3D.new()
	dark.albedo_color = Color(0.012, 0.012, 0.013)
	dark.roughness = 1.0
	dark.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.material_override = dark
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m


## 灯：先用一个木框纸罩顶着，火苗自己会动。扫描来的灯笼到货就换它的壳。
func lantern(at: Vector3) -> Node3D:
	var root: Node3D = Node3D.new()
	root.name = "灯笼"
	root.position = at
	var frame: StandardMaterial3D = StandardMaterial3D.new()
	frame.albedo_color = Color(0.02, 0.02, 0.02)
	frame.roughness = 0.7
	for q: Array in [[Vector3(0, 0.19, 0), Vector3(0.26, 0.03, 0.26)], [Vector3(0, -0.19, 0), Vector3(0.26, 0.03, 0.26)], [Vector3(0, 0.26, 0), Vector3(0.12, 0.12, 0.12)]]:
		var b: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = q[1]
		b.mesh = bm
		b.position = q[0]
		b.material_override = frame
		b.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # 灯自己的壳不挡自己的光，不然四周全黑
		root.add_child(b)
	for i: int in 4:
		var post: MeshInstance3D = MeshInstance3D.new()
		var pm: BoxMesh = BoxMesh.new()
		pm.size = Vector3(0.022, 0.36, 0.022)
		post.mesh = pm
		post.position = Vector3(0.115 * (1 if i % 2 == 0 else -1), 0.0, 0.115 * (1 if i < 2 else -1))
		post.material_override = frame
		post.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(post)
	var shade: MeshInstance3D = MeshInstance3D.new()          # 纸罩：自己透着光
	var sm: BoxMesh = BoxMesh.new()
	sm.size = Vector3(0.21, 0.35, 0.21)
	shade.mesh = sm
	var paper: StandardMaterial3D = StandardMaterial3D.new()
	paper.albedo_color = Color(0.25, 0.2, 0.14)
	paper.emission_enabled = true
	paper.emission = Color(1.0, 0.56, 0.2)
	paper.emission_energy_multiplier = 2.6
	paper.roughness = 0.9
	shade.material_override = paper
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(shade)
	var flame: MeshInstance3D = MeshInstance3D.new()
	flame.name = "火苗"
	var q2: QuadMesh = QuadMesh.new()
	q2.size = Vector2(0.09, 0.2)
	flame.mesh = q2
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = S_FLAME
	flame.material_override = fm
	flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flame.position = Vector3(0.0, -0.02, 0.12)
	root.add_child(flame)
	var hang: MeshInstance3D = MeshInstance3D.new()           # 吊着它的那根链
	var hm: BoxMesh = BoxMesh.new()
	hm.size = Vector3(0.012, 1.2, 0.012)
	hang.mesh = hm
	hang.position = Vector3(0.0, 0.92, 0.0)
	hang.material_override = frame
	hang.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(hang)
	return root
