extends "res://rooms/film/set.gd"
## 打光样间看得见的那一半。料子、天、雾、人的材质都用残石古亭的，这里只搭一间最素的屋子，和打在里头的光。
## 米；x 0 是屋子正中，y 0 是地，z 0 是他走的那条线，从 z = FRONT 剖开，剖面是黑的。
##
## 守的几条（和残石古亭一样）：颜色只有火；不照着人打光；不铺灰雾，雾只让光柱、烟显出形来，都在人身后；人看得清靠身后那面墙亮。
## 屋里没有天光兜底，光弹到墙上那一下是手摆的（“弹光”，只照墙那一层，照不到人）。每一块该多亮、灯都摆在哪，见 说明.md。

const HALF: float = 4.4
const BACK: float = -4.0
const FRONT: float = 1.6
const THICK: float = 0.5             ## 墙多厚
const SILL: float = 0.70             ## 右头那扇窗的窗台、窗顶
const TOP: float = 2.42
const STREET: float = -0.5
const HIGH: float = 4.3              ## 顶在剖面那儿多高，往后墙斜下去。第一章现在是平顶 2.9 米，太矮，光没地方走
const LOW: float = 3.05              ## 顶在后墙那儿多高
const OVER: float = 0.12             ## 墙、地、顶在角上互相插进去多少，不留缝漏光
const LAMP: Vector3 = Vector3(-0.30, 1.03, -2.30)
const TREE: Vector2 = Vector2(4.6, -17.0)               ## 窗外那棵枯树：x、z
const TALL: float = 2.9              ## 底子那间的顶：平的，跟第一章修锁铺屋里一样高。顶直接黑掉，用不着抬
const DOOR: Rect2 = Rect2(1.85, 0.0, 1.8, 2.15)         ## 底子：前墙上通后屋的方口，x、y、宽、高。只开一个，开在该去的那头
const REAR: float = -8.4             ## 底子：后屋的后墙在哪
const L_WALL: int = 1024             ## 墙：弹光只照这一层。顶不吃弹光，让它黑着
const L_REAR: int = 2048             ## 后屋的墙：前墙的补灰不照它
const L_OUT: int = 4096              ## 底子：窗外的东西。外头那道光只照它们和雨，不进屋：终年下雨没有太阳，屋里地上不能落一块切边的亮
const HOLE: Rect2 = Rect2(0.75, -3.3, 2.2, 1.9)        ## 屋顶的破洞：x、z、宽、深
const WINDOWS: Array[Rect2] = [Rect2(-3.45, 1.15, 2.3, 1.4), Rect2(0.65, 0.35, 3.2, 2.2)]      ## 后墙的大窗洞：x、y、宽、高

## 几种光。sky = 外头多亮，key = 天光往哪边照，key_power = 多强，ambient = 暗处垫多少，mist = 外头的雾多白（逆光调强了它得调低，不然外头一片死白），lamp = 油灯多亮，haze = 屋里潮气 [多浓, 多白]
## 0 是用户 12-30 定的底子“三样合起来”：后头一间亮的，前墙补一道灰光，再点一盏灯。平时的屋子都照它；1 到 3 是定以前试的，留着看房间需要。
const LIGHTS: Dictionary[int, Dictionary] = {
	0: {"rear": true, "sky": 0.50, "key": Vector3(-0.45, -0.55, 0.70), "key_power": 0.8, "mist": 0.46, "ambient": 0.05, "lamp": 6.0, "haze": [0.014, 0.9]},
	1: {"windows": true, "sky": 1.1, "key": Vector3(-0.42, -0.50, 0.78), "key_power": 4.2, "mist": 0.27, "ambient": 0.12, "lamp": 0.45, "haze": [0.055, 0.9]},
	2: {"hole": true, "sky": 0.55, "key": Vector3(-0.35, -0.90, 0.25), "key_power": 0.6, "mist": 0.55, "ambient": 0.09, "lamp": 1.1, "haze": [0.034, 0.9]},
	3: {"stove": true, "sky": 0.16, "key": Vector3(-0.45, -0.55, 0.70), "key_power": 0.25, "mist": 0.16, "ambient": 0.05, "lamp": 6.5, "haze": [0.014, 0.9]},
}

var pick: int = 0
var high: float = HIGH               ## 这一间的顶：剖面那儿、后墙那儿各多高
var low: float = LOW
var how: Dictionary
var _foot: Vector3
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _bumps: FastNoiseLite = FastNoiseLite.new()


func build() -> void:
	how = LIGHTS[pick]
	if how.has("rear"):
		high = TALL
		low = TALL
	key = how["key"]
	_rng.seed = 5
	_bumps.seed = 3
	_bumps.frequency = 0.55
	_bumps.fractal_octaves = 3
	kit = Kit.new()
	_air()
	env.ambient_light_energy = how["ambient"]
	env.background_energy_multiplier = how["sky"]
	env.fog_light_energy *= how["sky"]
	if how.has("rear"):
		_alley()
	else:
		_outside()
	_house()
	_things()
	_cut()
	_lights()
	_mist()


# ---------------- 屋子 ----------------

func _house() -> void:
	var wall: ShaderMaterial = _plaster()
	var wood: ShaderMaterial = _mat(["tri", "rough_wood", 1.3, 0.0, 0.75, 0.2, 0.8], false)
	var holes: Array[Rect2] = []
	if how.has("windows"):
		for w: Rect2 in WINDOWS:
			holes.append(Rect2(w.position + Vector2(HALF + OVER, OVER), w.size))
	elif how.has("rear"):
		holes.append(Rect2(DOOR.position.x + HALF + OVER, 0.0, DOOR.size.x, DOOR.size.y + OVER))
	_sheet("后墙", Vector3(-HALF - OVER, -OVER, BACK), Vector3.RIGHT, Vector3.UP, Vector3.BACK, Vector2((HALF + OVER) * 2.0, low + OVER * 2.0), holes, wall)
	# 两头的墙：左头是闩着的门，右头是他翻出去的窗
	var deep: float = FRONT - BACK
	_sheet("左墙", Vector3(-HALF, -OVER, FRONT), Vector3.FORWARD, Vector3.UP, Vector3.RIGHT, Vector2(deep + OVER, high + OVER), [], wall)
	_sheet("右墙", Vector3(HALF, -OVER, BACK - OVER), Vector3.BACK, Vector3.UP, Vector3.LEFT, Vector2(deep + OVER, high + OVER), [Rect2(deep + OVER - 2.22, SILL + OVER, 2.23, TOP - SILL)] as Array[Rect2], wall)
	# 墙的外皮：只用来挡光。里皮薄，逆光会从墙角漏进来一道白线
	var skin: MeshInstance3D = get_node("后墙").duplicate()
	skin.position = Vector3(0.0, 0.0 if how.has("rear") else 0.2, -0.42)
	var both: StandardMaterial3D = StandardMaterial3D.new()
	both.cull_mode = BaseMaterial3D.CULL_DISABLED        # 光从背面来，单面的挡不住
	skin.material_override = both
	skin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	add_child(skin)
	# 右墙也要一层外皮：窗台以下一整条，窗后头那截到顶。不然墙根漏进来一道白线
	for q: Array in [[SILL - 0.04, FRONT, BACK - 0.5], [high + 0.1, -0.66, BACK - 0.5]]:
		var slab: MeshInstance3D = MeshInstance3D.new()
		var b: BoxMesh = BoxMesh.new()
		b.size = Vector3(THICK - 0.08, float(q[0]) + 0.4, float(q[1]) - float(q[2]))
		slab.mesh = b
		slab.position = Vector3(HALF + THICK * 0.5 + 0.03, (float(q[0]) - 0.4) * 0.5, (float(q[1]) + float(q[2])) * 0.5)
		slab.material_override = both
		slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		add_child(slab)
	# 顶：从剖面往后墙斜下去，抹了泥、熏黑了，底下一根根糙木头
	var run: Vector3 = Vector3(0.0, high - low, deep)
	var gone: Array[Rect2] = []
	if how.has("hole"):
		gone.append(Rect2(HOLE.position.x + HALF + THICK, (HOLE.position.y - BACK) / deep * run.length(), HOLE.size.x, HOLE.size.y / deep * run.length()))
	_sheet("顶", Vector3(-HALF - THICK, low, BACK), Vector3.RIGHT, run.normalized(), Vector3(0.0, -run.z, run.y).normalized(), Vector2(HALF * 2.0 + THICK * 2.0, run.length()), gone, _mat(["tri", "worn_mossy_plasterwall", 2.6, 0.0, 0.42, 0.2, 0.95], false), 0.28)
	var tiles: MeshInstance3D = get_node("顶").duplicate()        # 屋面，在顶上头半米：雨量到这儿就停，水点不会从顶底下冒出来
	tiles.position.y = 0.5
	tiles.layers = 2
	add_child(tiles)
	var logs: Array[float] = [-3.7, -2.45, -1.2, 0.15, 1.05, 2.4, 3.7]
	if how.has("rear"):                          # 平顶：一根根方檩子，衬在亮墙前头是黑的
		logs = []
		for k: int in 8:
			add_child(_block(Vector3(-3.85 + 1.1 * k, TALL - 0.10, (BACK + FRONT) * 0.5), Vector3(0.15, 0.20, deep - 0.3), wood, 60 + k, 0.006))
	for x: float in logs:
		if how.has("hole") and x > HOLE.position.x and x < HOLE.end.x:
			var snap_: float = 0.55 if x < 0.5 else 1.2            # 破洞那儿的断了，剩两截茬子
			_log(_up(x, BACK - 0.1), _up(x, HOLE.position.y + snap_ * 0.45), 0.085, wood)
			_log(_up(x, HOLE.end.y - snap_ * 0.35), _up(x, FRONT), 0.085, wood)
		else:
			_log(_up(x, BACK - 0.1), _up(x, FRONT), 0.085, wood)
	# 地：大石板
	var floor_: ShaderMaterial = _floor()
	_sheet("地", Vector3(-HALF - 0.1, 0.0, FRONT), Vector3.RIGHT, Vector3.FORWARD, Vector3.UP, Vector2(HALF * 2.0 + 0.2, deep + OVER), [], floor_, 0.0, 0.006)
	if how.has("rear"):
		_rear(wall, floor_)


## 后头再开的那一间：从方口里只看得见后墙两米以下、一截地、一两样东西，别的都不用做，只要把光关住。
func _rear(wall: Material, floor_: Material) -> void:
	const WIDE: float = 6.1
	var deep: float = BACK - REAR
	_sheet("后屋的墙", Vector3(-WIDE, -OVER, REAR), Vector3.RIGHT, Vector3.UP, Vector3.BACK, Vector2(WIDE * 2.0, TALL + OVER * 2.0), [], wall, 0.0)
	_sheet("后屋的地", Vector3(-WIDE, 0.0, BACK - 0.02), Vector3.RIGHT, Vector3.FORWARD, Vector3.UP, Vector2(WIDE * 2.0, deep + OVER), [], floor_, 0.0, 0.006)
	# 顶、两头，还有比前屋宽出来的那两截前脸：漏掉前脸，后屋的光会从右头绕出去，再从窗口钻回来，在地上落一片麻点。
	# 右边这两块从街上看得见，是屋子后半截的外墙，边要对齐
	var ahead: float = BACK - 0.25
	var far_: float = REAR - 0.2
	var shell: Array[Array] = [[Vector3(0.0, TALL + 0.1, (ahead + far_) * 0.5), Vector3(WIDE * 2.0 + 0.4, 0.2, ahead - far_)]]
	for side: float in [-1.0, 1.0]:
		shell.append([Vector3(side * (WIDE - 0.75), 1.4, ahead - 0.1), Vector3(1.9, 3.2, 0.2)])
		shell.append([Vector3(side * (WIDE + 0.1), 1.4, (ahead + far_) * 0.5), Vector3(0.2, 3.2, ahead - far_)])
	for q: Array in shell:
		var m: MeshInstance3D = MeshInstance3D.new()
		var b: BoxMesh = BoxMesh.new()
		b.size = q[1]
		m.mesh = b
		m.position = q[0]
		m.material_override = wall
		add_child(m)


## 最素的白灰墙：凹凸照扫描的，深浅只留一部分（keep），不然一块块霉斑先把人的眼睛抢走。
func _plaster() -> ShaderMaterial:
	var m: ShaderMaterial = _mat(["tri", "worn_mossy_plasterwall", 3.2, 0.0, 1.0, 0.45, 0.9], false)
	var t: Texture2D = kit.tex("worn_mossy_plasterwall", "alb")
	var keep: float = 0.50 if how.has("rear") else 0.28          # 底子那种墙压得暗，留一半才不像一张白纸
	if t != null:
		var img: Image = t.get_image()
		if img.is_compressed():
			img.decompress()
		img.convert(Image.FORMAT_RGB8)
		var flat: Image = Image.create(img.get_width(), img.get_height(), false, Image.FORMAT_RGB8)
		flat.fill(Color(0.72, 0.72, 0.72))
		for y: int in img.get_height():
			for x: int in img.get_width():
				flat.set_pixel(x, y, flat.get_pixel(x, y).lerp(img.get_pixel(x, y), keep))
		flat.generate_mipmaps()
		m.set_shader_parameter("albedo_tex", ImageTexture.create_from_image(flat))
	return m


## 顶底下 (x, z) 那一点，往下让出半根木头。
func _up(x: float, z: float) -> Vector3:
	return Vector3(x, lerpf(low, high, (z - BACK) / (FRONT - BACK)) - 0.10, z)


func _log(a: Vector3, b: Vector3, r: float, mat: Material) -> void:
	add_child(_stick(a, b, r, mat))


func _stick(a: Vector3, b: Vector3, r: float, mat: Material) -> MeshInstance3D:
	var m: MeshInstance3D = MeshInstance3D.new()
	var c: CylinderMesh = CylinderMesh.new()
	c.height = a.distance_to(b)
	c.top_radius = r * _rng.randf_range(0.85, 1.0)
	c.bottom_radius = r * _rng.randf_range(1.0, 1.2)
	c.radial_segments = 10
	c.rings = 1
	m.mesh = c
	var y: Vector3 = (b - a).normalized()
	var x: Vector3 = y.cross(Vector3.RIGHT if absf(y.x) < 0.9 else Vector3.UP).normalized()
	m.transform = Transform3D(Basis(x, y, x.cross(y)), (a + b) * 0.5)
	m.material_override = mat
	return m


## 一面手抹的墙：at 是一个角，u、v 两条边的方向，n 朝屋里，size 多长多高，holes 开几个洞（照 u、v 量），洞口的棱是圆的，侧面往里 deep 米。
func _sheet(name_: String, at: Vector3, u: Vector3, v: Vector3, n: Vector3, size: Vector2, holes: Array[Rect2], mat: Material, deep: float = THICK, rough: float = 0.03) -> void:
	var us: Array[float] = _marks(size.x, holes, true)
	var vs: Array[float] = _marks(size.y, holes, false)
	var push: Callable = func(a: float, b: float) -> Vector3:
		var p: Vector3 = at + u * a + v * b
		var d: float = _bumps.get_noise_3dv(p) * rough
		for h: Rect2 in holes:                          # 洞口的棱磨圆了
			var q: Vector2 = Vector2(maxf(maxf(h.position.x - a, a - h.end.x), 0.0), maxf(maxf(h.position.y - b, b - h.end.y), 0.0))
			d -= 0.07 * pow(1.0 - clampf(q.length() / 0.12, 0.0, 1.0), 2.0)
		return p + n * d
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var quad: Callable = func(a: Vector3, b: Vector3, c: Vector3, d: Vector3, face: Vector3) -> void:
		var tri: Array[Vector3] = [a, b, c, a, c, d]
		if (b - a).cross(c - a).dot(face) > 0.0:         # 引擎认顺时针是正面
			tri = [a, c, b, a, d, c]
		for q: Vector3 in tri:
			st.add_vertex(q)
	for i: int in us.size() - 1:
		for j: int in vs.size() - 1:
			var mid: Vector2 = Vector2((us[i] + us[i + 1]) * 0.5, (vs[j] + vs[j + 1]) * 0.5)
			if holes.any(func(h: Rect2) -> bool: return h.has_point(mid)):
				continue
			quad.call(push.call(us[i], vs[j]), push.call(us[i + 1], vs[j]), push.call(us[i + 1], vs[j + 1]), push.call(us[i], vs[j + 1]), n)
	if deep > 0.0:
		for h: Rect2 in holes:
			for k: int in 4:
				var row: Array[Vector2] = []
				for s: float in (us if k < 2 else vs):
					var lo: float = h.position.x if k < 2 else h.position.y
					var hi: float = h.end.x if k < 2 else h.end.y
					if s >= lo - 0.001 and s <= hi + 0.001:
						row.append([Vector2(s, h.position.y), Vector2(s, h.end.y), Vector2(h.position.x, s), Vector2(h.end.x, s)][k])
				var face: Vector3 = [v, -v, u, -u][k]
				for i: int in row.size() - 1:
					var a: Vector3 = push.call(row[i].x, row[i].y)
					var b: Vector3 = push.call(row[i + 1].x, row[i + 1].y)
					quad.call(a, b, b - n * deep, a - n * deep, face)
	st.index()
	st.generate_normals()
	var m: MeshInstance3D = MeshInstance3D.new()
	m.name = name_
	m.mesh = st.commit()
	m.material_override = mat
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	m.layers = 1 | 2 | ({"地": L_STEP, "顶": 0, "后屋的墙": L_REAR, "后屋的地": L_REAR}.get(name_, L_WALL) as int)
	add_child(m)


func _marks(size: float, holes: Array[Rect2], across: bool) -> Array[float]:
	var out: Array[float] = []
	var stops: Array[float] = [0.0, size]
	for h: Rect2 in holes:
		for q: float in ([h.position.x, h.end.x] if across else [h.position.y, h.end.y]):
			for near: float in [-0.12, -0.06, -0.03, 0.0, 0.03, 0.06, 0.12]:
				stops.append(clampf(q + near, 0.0, size))
	stops.sort()
	for i: int in stops.size() - 1:
		var many: int = maxi(1, int(ceilf((stops[i + 1] - stops[i]) / 0.14)))
		if stops[i + 1] - stops[i] < 0.001:
			continue
		for k: int in many:
			out.append(lerpf(stops[i], stops[i + 1], float(k) / many))
	out.append(size)
	return out


## 地上只有破洞底下那一片是湿的、积着水，别处干。残石古亭的地面着色器只会整片积水，这里在它上头添一句。
func _floor() -> ShaderMaterial:
	var m: ShaderMaterial = _mat(["ground", "large_grey_tiles", 2.6, 0.12, 0.95, 0.33, 0.5], true)
	if not how.has("hole"):
		m.set_shader_parameter("puddle", 0.0)
		m.set_shader_parameter("rough_mul", 0.75)
		if how.has("rear"):                      # 潮的：灯和方口都要在地上接住一片
			m.set_shader_parameter("wet", 0.55)
			m.set_shader_parameter("rough_mul", 0.62)
		return m
	var code: String = "shader_type spatial;\n#define GROUND\nuniform vec4 pool = vec4(1.55, -1.45, 1.5, 1.25);\n" + FileAccess.get_file_as_string("res://rooms/film/shade/surface.gdshaderinc")
	code = code.replace("float level = lay +", "float dry = smoothstep(0.35, 1.25, length((w_pos.xz - pool.xy) / pool.zw) + (lay - 0.5) * 0.5);\n\tfloat level = lay + dry +")
	code = code.replace("float soak = max(wet, water);", "float soak = max(wet, water);\n#ifdef GROUND\n\tsoak = max(soak, 0.85 * (1.0 - smoothstep(0.7, 1.5, length((w_pos.xz - pool.xy) / pool.zw))));\n#endif")
	code = code.replace("mix(r0, r0 * 0.42, wet)", "mix(r0, r0 * 0.42, soak)")
	m.shader = _shader(code)
	m.set_shader_parameter("puddle", 0.62)
	m.set_shader_parameter("ripple", 0.7)
	return m


# ---------------- 家具：最素的，只为了有东西挡光 ----------------

func _things() -> void:
	var wood: ShaderMaterial = _mat(["tri", "rough_wood", 0.9, 0.0, 1.0, 0.22, 0.75], false)
	var clay: ShaderMaterial = _mat(["tri", "worn_mossy_plasterwall", 2.0, 0.0, 0.5 if pick == 1 else 0.85, 0.3, 0.9], false)
	var iron: StandardMaterial3D = StandardMaterial3D.new()
	iron.albedo_color = Color(0.09, 0.09, 0.09)
	iron.roughness = 0.45
	# 工作台、凳子、台子底下的箱子
	var top: float = 0.75
	add_child(_block(Vector3(-0.03, top - 0.045, -2.45), Vector3(2.5, 0.09, 0.94), wood, 1, 0.008))
	for q: Vector2 in [Vector2(-1.17, -2.08), Vector2(1.11, -2.08), Vector2(-1.17, -2.82), Vector2(1.11, -2.82)]:
		add_child(_block(Vector3(q.x, 0.33, q.y), Vector3(0.10, 0.68, 0.10), wood, int(q.x * 9.0 + q.y * 5.0), 0.006))
	add_child(_block(Vector3(-1.75, 0.41, -2.35), Vector3(0.40, 0.05, 0.36), wood, 9, 0.006))
	for q: Vector2 in [Vector2(-1.89, -2.23), Vector2(-1.61, -2.23), Vector2(-1.89, -2.47), Vector2(-1.61, -2.47)]:
		add_child(_block(Vector3(q.x, 0.19, q.y), Vector3(0.05, 0.40, 0.05), wood, 12, 0.004))
	for q: Array in [[-0.62, 0.52, 0.30], [0.35, 0.60, 0.36]]:
		add_child(_block(Vector3(q[0], q[2] * 0.5, -2.55), Vector3(q[1], q[2], 0.42), wood, 15, 0.01))
	if how.has("rear"):
		_back_things(wood, clay)
		_locksmith(wood, iron)
	else:
		_stove(clay, iron)
	# 台上几只素罐子、右头墙根的缸和筐
	_pot(Vector3(0.52, 0.75, -2.62), 0.10, 0.24, clay)
	_pot(Vector3(0.80, 0.75, -2.55), 0.075, 0.15, clay)
	if not how.has("rear"):
		_pot(Vector3(-0.92, 0.75, -2.60), 0.085, 0.13, clay)
	_pot(Vector3(-3.62, 0.0, -3.42) if how.has("rear") else Vector3(3.55, 0.0, -3.45), 0.27, 0.50, clay)
	var pail: MeshInstance3D = kit.scan("wooden_bucket_01", "", 0.0)
	if pail != null:
		pail.position = Vector3(-2.75, 0.0, -3.45) if how.has("rear") else Vector3(-2.15, 0.0, -3.35)
		add_child(pail)
	# 左头闩着的门：一块厚板、一根闩
	var door: ShaderMaterial = wood
	if how.has("rear"):                          # 旧门板发白一点：人走到左头，身后就是它
		door = wood.duplicate()
		door.set_shader_parameter("lift", 1.8)
	_soft(_block(Vector3(-HALF + 0.08, 1.12, -1.23), Vector3(0.10, 2.24, 1.85), door, 30, 0.006))
	add_child(_block(Vector3(-HALF + 0.18, 1.12, -1.23), Vector3(0.10, 0.13, 2.1), wood, 40, 0.008))
	# 油灯：一只陶盏，一截灯芯，一点火
	_pot(Vector3(LAMP.x, 0.75, LAMP.z), 0.045, 0.16, clay)
	_pot(Vector3(LAMP.x, 0.90, LAMP.z), 0.10, 0.045, clay)
	var flame: MeshInstance3D = MeshInstance3D.new()
	flame.name = "火苗"
	var q2: QuadMesh = QuadMesh.new()
	q2.size = Vector2(0.10, 0.21)
	flame.mesh = q2
	var fm: ShaderMaterial = ShaderMaterial.new()
	fm.shader = Kit.S_FLAME
	flame.material_override = fm
	flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flame.position = LAMP + Vector3(0.0, 0.0, 0.05)
	add_child(flame)


## 后屋里就一口盖着的缸，衬着亮墙是个剪影。离方口的边远一点，挡住了边就认不出那是个门。
func _back_things(wood: Material, clay: Material) -> void:
	var dark: ShaderMaterial = clay.duplicate()
	dark.set_shader_parameter("lift", 0.22)
	_pot(Vector3(3.42, 0.0, -7.2), 0.36, 0.86, dark)
	var lid: MeshInstance3D = _block(Vector3(3.42, 0.89, -7.2), Vector3(0.62, 0.05, 0.62), wood, 70, 0.008)
	lid.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF        # 贴得太近，影子在缸口底下是一串麻点
	add_child(lid)


## 让人一眼认出是修锁铺的几样（docs/02、docs/08）：墙上的钥匙挂板、台上拆了一半的锁、梁上吊着的几把锁。一次画完。
func _locksmith(wood: Material, iron: Material) -> void:
	var made: Array[SurfaceTool] = [SurfaceTool.new(), SurfaceTool.new()]        # 钥匙、锁
	for s: SurfaceTool in made:
		s.begin(Mesh.PRIMITIVE_TRIANGLES)
	var on: Array[int] = [0]                     # 这会儿往哪一份里加
	var bar: Callable = func(at: Vector3, size: Vector3) -> void:
		var b: BoxMesh = BoxMesh.new()
		b.size = size
		made[on[0]].append_from(b, 0, Transform3D(Basis.IDENTITY, at))
	var ring: Callable = func(at: Vector3, r: float, thick: float) -> void:
		var t: TorusMesh = TorusMesh.new()
		t.inner_radius = r - thick
		t.outer_radius = r + thick
		t.rings = 14
		t.ring_segments = 6
		made[on[0]].append_from(t, 0, Transform3D(Basis(Vector3.RIGHT, PI * 0.5), at))
	var lock: Callable = func(at: Vector3, big: float) -> void:       # at = 锁梁的顶
		ring.call(at + Vector3(0.0, -0.045, 0.0) * big, 0.036 * big, 0.008 * big)
		bar.call(at + Vector3(0.0, -0.105, 0.0) * big, Vector3(0.115, 0.10, 0.035) * big)
	# 挂板：两排钥匙，缺一把
	var board: Vector3 = Vector3(0.98, 2.06, BACK + 0.05)
	var plank: ShaderMaterial = wood.duplicate()
	plank.set_shader_parameter("lift", 0.35)
	add_child(_block(board, Vector3(0.86, 0.56, 0.05), plank, 80, 0.006))
	for i: int in 12:
		if i == 9:
			continue
		var at: Vector3 = board + Vector3(-0.34 + 0.135 * (i % 6), 0.17 - 0.25 * (i / 6), 0.045)
		var long: float = 0.10 + 0.02 * (i % 3)
		ring.call(at, 0.022, 0.006)
		bar.call(at + Vector3(0.0, -0.022 - long * 0.5, 0.0), Vector3(0.012, long, 0.012))
		bar.call(at + Vector3(0.018, -0.014 - long, 0.0), Vector3(0.030, 0.018, 0.010))
	on[0] = 1
	# 台上那把：锁梁拔出来了，搁在边上
	bar.call(Vector3(-0.92, 0.80, -2.18), Vector3(0.16, 0.10, 0.06))
	ring.call(Vector3(-0.73, 0.79, -2.16), 0.045, 0.010)
	# 梁上吊着的，靠两头，不挡他走的地方
	for q: Array in [[-3.62, 0.36, 1.25], [-3.36, 0.20, 1.0], [-3.10, 0.46, 1.1], [3.95, 0.24, 1.15]]:
		var top: Vector3 = Vector3(q[0], TALL - 0.18, 0.75)
		bar.call(top + Vector3(0.0, 0.09 - float(q[1]) * 0.5, 0.0), Vector3(0.010, float(q[1]) + 0.18, 0.010))        # 绳子接到顶上，不然吊在半空
		lock.call(top + Vector3(0.0, -float(q[1]), 0.0), q[2])
	var worn: StandardMaterial3D = iron.duplicate()              # 天天摸的，磨亮了
	worn.albedo_color = Color(0.55, 0.55, 0.55)
	worn.roughness = 0.35
	for k: int in 2:
		var m: MeshInstance3D = MeshInstance3D.new()
		m.name = ["钥匙", "锁"][k]
		m.mesh = made[k].commit()
		m.material_override = [worn, iron][k]
		add_child(m)


## 土灶和上头的锅。
func _stove(clay: Material, iron: Material) -> void:
	_soft(_block(Vector3(-3.25, 0.36, -3.30), Vector3(1.35, 0.76, 0.95), clay, 21, 0.03))
	var mouth: MeshInstance3D = MeshInstance3D.new()
	var bm: QuadMesh = QuadMesh.new()
	bm.size = Vector2(0.44, 0.40)
	mouth.mesh = bm
	mouth.position = Vector3(-3.30, 0.21, -2.80)
	var ember: ShaderMaterial = ShaderMaterial.new()
	ember.shader = _shader("""
shader_type spatial;
render_mode unshaded, shadows_disabled;
// 灶口：一个拱，里头黑，底下一堆红火，边上暗下去
uniform float hot = 0.0;
float dice(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float wob(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1.0, 0.0)), f.x), mix(dice(i + vec2(0.0, 1.0)), dice(i + vec2(1.0, 1.0)), f.x), f.y);
}
void fragment() {
	vec2 q = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float arch = q.y < 0.5 ? abs(q.x) : length(vec2(q.x, (q.y - 0.5) * 2.0));
	if (arch > 0.97) discard;
	float bed = 0.20 + 0.09 * wob(q * vec2(3.0, 0.0) + 3.0);
	float coal = wob(q * vec2(7.0, 9.0)) * 0.65 + wob(q * vec2(17.0, 21.0)) * 0.35;
	float in_bed = smoothstep(bed + 0.05, bed - 0.05, q.y);
	float glow = exp(-max(q.y - bed, 0.0) * 6.0) * 0.16 + in_bed * smoothstep(0.35, 0.85, coal);
	glow *= smoothstep(1.0, 0.55, arch) * (0.92 + 0.08 * sin(TIME * 5.0));
	ALBEDO = vec3(0.003) + vec3(1.0, 0.40, 0.10) * glow * hot;
}
""")
	ember.set_shader_parameter("hot", 2.6 if how.has("stove") else 0.0)
	mouth.material_override = ember
	mouth.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mouth)
	_pot(Vector3(-3.25, 0.74, -3.30), 0.34, 0.24, iron)


## 一块方料。残亭那份 kit.gd 的 block 面是朝里的（那边早不用它了，没人看出来），直接用会看见箱子的里头，这里翻过来。
func _block(at: Vector3, size: Vector3, mat: Material, seed_: int, worn: float) -> MeshInstance3D:
	var m: MeshInstance3D = kit.block(at, size, mat, seed_, worn)
	var a: Array = m.mesh.surface_get_arrays(0)
	var turn: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	for i: int in range(0, turn.size(), 3):
		var q: int = turn[i + 1]
		turn[i + 1] = turn[i + 2]
		turn[i + 2] = q
	var face: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	for i: int in face.size():
		face[i] = -face[i]
	a[Mesh.ARRAY_INDEX] = turn
	a[Mesh.ARRAY_NORMAL] = face
	var out: ArrayMesh = ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	m.mesh = out
	return m


## 贴着墙的大件跟墙一样吃弹光：人走到它前头，腿才看得见。
func _soft(m: MeshInstance3D) -> void:
	m.layers = 1 | 2 | L_WALL
	add_child(m)


## 一只罐子：底收、肚鼓、口收。
func _pot(at: Vector3, r: float, h: float, mat: Material) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var side: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.62, 0.0), Vector2(0.82, 0.18), Vector2(1.0, 0.52), Vector2(0.95, 0.75), Vector2(0.72, 0.92), Vector2(0.78, 1.0), Vector2(0.66, 1.0), Vector2(0.60, 0.88), Vector2(0.0, 0.86)]
	var ring: int = 20
	for i: int in side.size() - 1:
		for k: int in ring:
			var c: Array[Vector3] = []
			for q: Vector2i in [Vector2i(i, k), Vector2i(i, k + 1), Vector2i(i + 1, k + 1), Vector2i(i + 1, k)]:
				var a: float = TAU * (q.y % ring) / ring
				c.append(Vector3(cos(a) * side[q.x].x * r, side[q.x].y * h, sin(a) * side[q.x].x * r))
			for q: Vector3 in [c[0], c[1], c[2], c[0], c[2], c[3]]:
				st.add_vertex(q)
	st.index()
	st.generate_normals()
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position = at
	m.material_override = mat
	m.layers = 1 | 2 | (L_WALL if r > 0.2 else 0)
	add_child(m)


# ---------------- 剖面：黑的，把亮的那一格框起来 ----------------

func _cut() -> void:
	var black: StandardMaterial3D = StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color(0.0012, 0.0012, 0.0012)
	black.disable_fog = true
	const LIP: float = 0.03                      # 压住墙边一点，墙抹得不平，不压住会露出一线亮
	var out: float = HALF + THICK
	for r: Rect2 in [Rect2(-20, -9, 20 - HALF + LIP, 30), Rect2(-HALF - 0.01, -9, out + HALF + 0.01, 9), Rect2(out - 0.01, -9, 20, 9 + STREET), Rect2(-HALF - 0.01, high - LIP, out + HALF + 0.01, 18),
			Rect2(HALF - LIP, TOP - LIP, THICK + LIP, 6), Rect2(HALF - LIP, -0.1, THICK + LIP, SILL + 0.1 - LIP)]:
		var m: MeshInstance3D = MeshInstance3D.new()
		var q: QuadMesh = QuadMesh.new()
		q.size = r.size
		m.mesh = q
		m.position = Vector3(r.get_center().x, r.get_center().y, FRONT + 0.02)
		m.material_override = black
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = L_TWIG
		add_child(m)


# ---------------- 屋外 ----------------

## 底子那种光的窗外：一条湿的石板街、雨、雾，窗下垫脚的箱子，撑开半扇的窗板。照第一章屋里现成的摆法。
func _alley() -> void:
	_blocks([["外头的街", Vector3(0, STREET - 0.5, -28.4), Vector3(90, 1.0, 60.0)]])
	var road: ShaderMaterial = _mat(NEAR["road"], false)
	road.set_shader_parameter("puddle", 0.30)        # 残石古亭那么大的水洼，在这一小条里看着像一道黑杠
	road.set_shader_parameter("puddle_size", 1.3)
	(get_node("外头的街") as MeshInstance3D).material_override = road
	(get_node("外头的街") as MeshInstance3D).layers |= L_OUT | 2           # 2：雨打在它身上要溅起来
	var wood: ShaderMaterial = _mat(["tri", "rough_wood", 0.9, 0.5, 0.5, 0.1, 0.75], false)
	var out: float = HALF + THICK
	var leaf: MeshInstance3D = _block(Vector3(out + 0.40, TOP - 0.21, -0.1), Vector3(0.88, 0.045, 1.5), wood, 91, 0.004)
	leaf.rotation.z = -0.56
	for m: MeshInstance3D in [leaf, _block(Vector3(out + 0.55, STREET + 0.28, -0.05), Vector3(0.62, 0.60, 1.0), wood, 90, 0.012),
			_stick(Vector3(out + 0.02, SILL + 0.04, 0.55), Vector3(out + 0.70, TOP - 0.42, 0.55), 0.016, wood)]:
		m.layers |= L_OUT | 2
		add_child(m)


func _outside() -> void:
	_far(["tower", "cliff"])
	_blocks([["外头的地", Vector3(0, STREET - 0.5, -6.45), Vector3(60, 1.0, 16.0)]])
	(get_node("外头的地") as MeshInstance3D).material_override = _mat(["ground", "brown_mud_03", 3.0, 0.45, 0.8, 0.21, 0.85], false)
	var set_: Node3D = _load_glb(Kit.DIR + "set.glb")
	if set_ != null:                             # 残亭那棵枯树挪到窗外
		for m: MeshInstance3D in set_.find_children("*", "MeshInstance3D", true, false):
			if m.name == "tree":
				_foot = m.mesh.get_aabb().get_center()
		for m: MeshInstance3D in set_.find_children("*", "MeshInstance3D", true, false):
			if str(m.name) in ["tree", "twigs"]:
				var t: MeshInstance3D = MeshInstance3D.new()
				t.mesh = m.mesh
				t.position = Vector3(TREE.x, STREET, TREE.y) - Vector3(_foot.x, 0.0, _foot.z)
				t.material_override = _mat(NEAR["tree"], false)
				t.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				t.layers = L_TWIG if m.name == "twigs" else 1
				add_child(t)
		set_.free()
	var mesh: Dictionary[String, Mesh] = _meshes("plants.glb")
	var reed: Array[Array] = [[], [], [], [], []]
	for i: int in 190:
		var x: float = _rng.randf_range(-14.0, 16.0)
		reed[_rng.randi_range(0, 4)].append(_plant_at(_rng, x, STREET - 0.1, _rng.randf_range(-14.0, -8.8), _rng.randf_range(0.55, 1.0)))
	for k: int in 5:
		_scatter("芦苇", mesh.get("reed_%d" % (k + 1)), reed[k], _plant_mat(_shader(PLANT), 0.10, 0.75, 1.0), L_BACK)


# ---------------- 光 ----------------

func _lights() -> void:
	_key_light(1.0)
	sun.light_energy = how["key_power"]
	sun.light_cull_mask = (L_OUT | 4) if how.has("rear") else 0xFFFFF & ~L_TWIG        # 4 = 雨
	sun.light_angular_distance = 0.0 if how.has("rear") else 4.0
	if pick == 1:
		sun.light_volumetric_fog_energy = 2.6
	# 油灯：三种里都点着（设定里这间屋的灯不灭），只是谁当家不一样
	var lamp: OmniLight3D = _omni("灯", LAMP + Vector3(0.0, 0.30, 0.0), Color(1.0, 0.66, 0.30), how["lamp"], {0: 3.6, 3: 6.4}.get(pick, 2.5), {0: 1.7, 3: 2.2}.get(pick, 1.5))
	lamp.light_volumetric_fog_energy = 3.2 if pick in [0, 3] else 0.8
	lamp.light_size = 0.04
	lamp.shadow_enabled = true
	lamp.shadow_bias = 0.03
	lamp.shadow_blur = 1.4
	lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	lamps.append(lamp)
	casts.append(lamp)
	var cold: Color = Color(1, 1, 1)
	match pick:
		0:
			# 灯分两盏：上头那盏暖的管颜色，只照近处；这盏灰的管亮度，照得远，整间才不发黄
			_bounce(LAMP + Vector3(0.0, 0.32, 0.15), cold, 0.85, 5.0, L_WALL | L_STEP)
			# 前墙补灰：放低、贴着墙，照得到人身后那一条，墙顶自己黑下去
			for q: Array in [[-3.3, 1.15], [0.4, 0.26], [3.0, 1.06]]:
				_bounce(Vector3(q[0], 0.4, -1.3), cold, q[1], 4.4)
			for q: Array in [[-2.9, 1.0], [2.9, 0.85]]:            # 两头的地：小腿是衬着地看的
				_bounce(Vector3(q[0], 2.4, -0.4), cold, q[1], 4.6, L_STEP)
			# 灯前头那片地：台子把灯挡住了一大半，另给一盏只照地的，潮地才接得住这一片暖
			var pool: OmniLight3D = _omni("地上的灯光", LAMP + Vector3(0.0, 0.25, 1.35), Color(1.0, 0.66, 0.30), 3.0, 3.4, 1.1)
			pool.light_cull_mask = L_STEP
			pool.light_volumetric_fog_energy = 0.0
			lamps.append(pool)
			# 后屋：从右头斜着打，一头亮一头暗；穿过方口落到前屋地上一片
			var rear: OmniLight3D = _omni("后屋的光", Vector3(5.3, 1.9, -6.1), cold, 7.0, 11.0, 1.0)
			rear.light_size = 0.35
			rear.shadow_enabled = true
			rear.shadow_bias = 0.04
			rear.shadow_blur = 1.6
			rear.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
			rear.light_volumetric_fog_energy = 0.8
			casts.append(rear)
			_bounce(Vector3(2.6, 2.3, -6.3), cold, 0.30, 5.0, L_REAR)
			halo = _omni("灯晕", LAMP + Vector3(0.0, 0.18, -0.7), Color(1.0, 0.66, 0.30), 1.0, 2.0, 1.0)
			halo.light_cull_mask = 0
			halo.light_volumetric_fog_energy = 16.0
		1:
			for w: Rect2 in WINDOWS:              # 每个窗洞是一大块亮天，光从那儿软软地漫进来
				var a: AreaLight3D = _pane("窗光", Vector3(w.get_center().x, w.get_center().y, BACK + 0.04), Vector3(0.0, -0.25, 1.0), w.size, 1.0, 7.0)
				a.light_volumetric_fog_energy = 0.5
			_bounce(Vector3(0.6, 0.4, 0.4), cold, 0.75, 7.0)
		2:
			var c: Vector2 = HOLE.get_center()
			var s: SpotLight3D = SpotLight3D.new()
			s.name = "破洞的光"
			s.position = Vector3(c.x + 1.3, 11.0, c.y - 1.6)
			add_child(s)
			s.look_at(Vector3(c.x - 0.35, 0.0, c.y + 0.75))
			s.light_energy = 62.0
			s.light_size = 0.5
			s.spot_range = 16.0
			s.spot_angle = 14.0
			s.spot_attenuation = 0.4
			s.light_volumetric_fog_energy = 3.0
			s.shadow_enabled = true
			s.shadow_blur = 1.5
			casts.append(s)
			_bounce(Vector3(1.5, 0.25, -1.6), cold, 0.85, 7.5)
			_bounce(Vector3(-3.0, 1.7, -0.6), cold, 1.68, 4.6, L_WALL | L_STEP)
			_bounce(Vector3(3.7, 1.3, -0.8), cold, 0.45, 3.0)
		3:
			var fire: OmniLight3D = _omni("灶火", Vector3(-3.30, 0.30, -2.55), Color(1.0, 0.50, 0.18), 0.9, 2.6, 1.4)
			fire.light_volumetric_fog_energy = 0.4
			lamps.append(fire)
			# 只照烟、不照东西的一盏（残石古亭灯晕的办法）：烟后头的墙本来就亮，不单给它一点光就看不出来
			halo = _omni("烟里的光", Vector3(-2.3, 1.9, -2.7), Color(1.0, 0.70, 0.36), 1.0, 4.2, 0.7)
			halo.light_cull_mask = 0
			halo.light_volumetric_fog_energy = 7.0
			# 灯只够左右各三米。再远不加灯，墙自己垫一层看不出来处的灰：暖色只留在灯边，两头退成灰，人还看得见
			_bounce(Vector3(-3.2, 1.6, -0.6), cold, 0.70, 4.6, L_WALL | L_STEP)
			_bounce(Vector3(3.1, 1.6, -0.6), cold, 1.42, 4.6, L_WALL | L_STEP)
	if pick == 0:                                # 窗口进来的那点光也不用面光：1060 上一盏面光，满屏都要多算一遍
		_bounce(Vector3(HALF - 1.3, 1.7, 0.5), cold, 0.55, 3.6, L_WALL | L_STEP)
		_bounce(Vector3(HALF + 1.3, 1.9, -0.1), cold, 1.3, 2.8)      # 窗框侧面让外头照亮的那一条
		return
	var win: AreaLight3D = _pane("右头窗光", Vector3(HALF - 0.04, 1.55, 0.3), Vector3(-1.0, -0.35, -0.25), Vector2(2.0, 1.7), 1.6 * float(how["sky"]), 5.0)
	win.light_cull_mask = 0xFFFFF & ~1 | L_WALL | L_STEP


func _omni(n: String, at: Vector3, c: Color, power: float, reach: float, fall: float) -> OmniLight3D:
	var l: OmniLight3D = OmniLight3D.new()
	l.name = n
	l.position = at
	l.light_color = c
	l.light_energy = power
	l.omni_range = reach
	l.omni_attenuation = fall
	add_child(l)
	return l


## 光落到地上、墙上再弹回来的那一下。只照墙（on 里加上 L_STEP 就连地一起），不照人、不照家具、不照雾。
func _bounce(at: Vector3, c: Color, power: float, reach: float, on: int = L_WALL) -> void:
	bounce = _omni("弹光", at, c, power, reach, 0.8)
	bounce.light_specular = 0.0
	bounce.light_volumetric_fog_energy = 0.0
	bounce.light_cull_mask = on


## 一块会发光的面：窗洞外头那片天。摆在墙里皮上，不能摆在墙外：它不投影子，摆外头会隔着墙把墙角照出白线。
func _pane(n: String, at: Vector3, to: Vector3, size: Vector2, power: float, reach: float) -> AreaLight3D:
	var a: AreaLight3D = AreaLight3D.new()
	a.name = n
	a.position = at
	add_child(a)
	a.look_at(at + to)
	a.area_size = size
	a.area_range = reach
	a.light_energy = power
	a.light_volumetric_fog_energy = 0.0
	return a


func _fogs() -> Array[Array]:
	var h: Array = how["haze"]
	if how.has("rear"):
		return [
			["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.66 * how["mist"], 9.0, 0.35, 1000.0],
			["地气", Vector3(0, 0.0, -12.5), Vector3(120, 3.0, 7.0), 0.075, 0.9 * how["mist"], 1.4, 0.55, 1000.0],
			["屋里的潮气", Vector3(0.0, 1.45, -2.3), Vector3(HALF * 2.0, 2.8, 3.0), h[0], h[1], 0.4, 0.35, 1000.0],
			["后屋的潮气", Vector3(0.0, 1.45, (BACK + REAR) * 0.5 - 0.2), Vector3(11.6, 2.8, BACK - REAR - 0.8), 0.030, 0.9, 0.5, 0.35, 1000.0],
		]
	return [
		["后雾", Vector3(0, 6.0, -52.0), Vector3(260, 40, 70), 0.0080, 0.66 * how["mist"], 9.0, 0.35, 1000.0],
		["地气", Vector3(0, 0.0, -12.5), Vector3(120, 3.0, 11.0), 0.075, 0.9 * how["mist"], 1.4, 0.55, 1000.0],
		["屋里的潮气", Vector3(0.0, 2.0, -2.35), Vector3(HALF * 2.0, 4.6, 3.3), h[0], h[1], 0.5, 0.35, 1000.0],
	]


func _mist() -> void:
	super()
	if not how.has("stove"):
		return
	# 灶烟：从锅边往上一股，到了顶底下摊开，顺着顶往右走。灯照着才看得见
	for q: Array in [[Vector3(-3.1, 1.75, -3.2), Vector3(0.95, 2.4, 0.9), 4.0, Vector3(0.8, 0.6, 0.8), Vector3(0.03, 0.42, 0.0)],
			[Vector3(-1.2, 2.95, -2.9), Vector3(6.6, 1.3, 2.0), 0.55, Vector3(3.2, 0.7, 1.4), Vector3(0.22, 0.02, 0.0)]]:
		var v: FogVolume = FogVolume.new()
		v.name = "灶烟"
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		v.position = q[0]
		v.size = q[1]
		var m: ShaderMaterial = (get_node("屋里的潮气") as FogVolume).material.duplicate()
		m.set_shader_parameter("density", q[2])
		m.set_shader_parameter("bright", 0.9)
		m.set_shader_parameter("soft", 0.35)
		m.set_shader_parameter("clump", 1.0)
		m.set_shader_parameter("grain", q[3] * 2.0)
		m.set_shader_parameter("wind", q[4])
		v.material = m
		add_child(v)
