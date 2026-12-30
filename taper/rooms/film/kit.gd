extends RefCounted
## 试验房搭东西用的零件：材质（贴图从 assets/ 取，取不到用纯色）、带磕碰的石块、柱子、石头、远山、灯。
## 自己搭的形状都从大形起就是游戏里跑的面数，不先做高模。

const DIR: String = "res://rooms/film/assets/"
const S_UV: Shader = preload("res://rooms/film/shade/surface_uv.gdshader")
const S_TRI: Shader = preload("res://rooms/film/shade/surface_tri.gdshader")
const S_GROUND: Shader = preload("res://rooms/film/shade/surface_ground.gdshader")
const S_FLAME: Shader = preload("res://rooms/film/shade/flame.gdshader")
## 每套贴图没到货时先顶着的颜色（屏幕上的灰度）和糙度
const STAND_IN: Dictionary[String, Array] = {
	"flagstone": [0.30, 0.55], "pillar": [0.34, 0.8], "rock": [0.27, 0.85], "wood": [0.22, 0.7],
}

var surfaces: Array[ShaderMaterial] = []     ## 所有石头木头地面的材质，一起调“火光带出本色”“淋湿几成”
var missing: PackedStringArray = []          ## 哪几套贴图没取到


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


## 地面：从正上方贴。tile = 一张贴图铺几米（左右、不用、前后）；前后拉长一些，侧着看才认得出石板的形。
func ground(set_: String, tile: Vector3) -> ShaderMaterial:
	var m: ShaderMaterial = _surface(S_GROUND, set_, tile)
	m.set_shader_parameter("wet", 0.85)
	return m


## 自己搭的石头、木头：三面贴，不用展开。
func stone(set_: String, tile: float = 1.6, wet: float = 0.6) -> ShaderMaterial:
	var m: ShaderMaterial = _surface(S_TRI, set_, Vector3.ONE * tile)
	m.set_shader_parameter("wet", wet)
	return m


## 扫描来的模型：assets/models/<名字>.glb 里的第一个网格，配它自己那套贴图。没取到返回 null。
func scan(name_: String, wet: float = 0.6) -> MeshInstance3D:
	var p: String = "%smodels/%s.glb" % [DIR, name_]
	if not ResourceLoader.exists(p):
		if not name_ in missing:
			missing.append(name_)
		return null
	var scene: Node = (load(p) as PackedScene).instantiate()
	var found: Array[Node] = scene.find_children("*", "MeshInstance3D", true, false)
	if found.is_empty():
		scene.free()
		return null
	var out: MeshInstance3D = MeshInstance3D.new()
	out.mesh = (found[0] as MeshInstance3D).mesh
	scene.free()
	var m: ShaderMaterial = _surface(S_UV, name_, Vector3.ONE)
	m.set_shader_parameter("wet", wet)
	out.material_override = m
	return out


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
			for q: Vector3 in [a, c, b, b, c, d]:
				st.add_vertex(q)
	for i: int in seg:                       # 顶
		for q: Vector3 in [Vector3(0.0, h, 0.0), grid[rings * seg + (i + 1) % seg], grid[rings * seg + i]]:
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
				var tri: Array[Vector3] = [a, b, c, b, d2, c]
				if sgn < 0.0:
					tri = [a, c, b, b, c, d2]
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
