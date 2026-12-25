extends "res://rooms/room.gd"
## 灰模房：一段平地试招，三级台子试跳和落地，一个木桩。黑剪影加雾，没有别的颜色。
## 最高那级台子是看景的地方：站上去镜头拉远。

const POST_AT: Vector2 = Vector2(3.0, 0.0)
const STEP_RISE: float = 1.2         ## 一级多高。人原地跳能到 1.80 米，一级一级刚好上得去


func _init() -> void:
	title = "灰模房"
	left = -15.0
	right = 27.0
	spawn = Vector2(0.0, 0.0)


func build() -> void:
	solid(Rect2(left - 12.0, -8.0, right - left + 24.0, 8.0), -26.0, 1.6)
	for i: int in 3:
		solid(Rect2(12.0 + i * 3.4, 0.0, 3.4 if i < 2 else 5.2, STEP_RISE * (i + 1)), -4.0)
	# 两头立起实墙，不让人撞上看不见的墙
	solid(Rect2(left - 12.0, 0.0, 12.6, 24.0), -7.0, 1.6)
	solid(Rect2(right - 0.6, 0.0, 12.6, 24.0), -7.0, 1.6)
	sights.append(Rect2(18.8, STEP_RISE * 3 - 0.1, 7.6, 6.0))
	var post: Node3D = preload("res://foes/post.gd").new()
	post.position = Vector3(POST_AT.x, POST_AT.y, 0.0)
	add_child(post)
	_backdrop()


## 远处：几层山，只有大形，全靠雾分前后。人身后那一带留空。
func _backdrop() -> void:
	var far: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(700.0, 400.0)
	far.mesh = q
	far.position.z = -220.0
	far.material_override = _mat(preload("res://look/mist.gdshader"))
	add_child(far)
	_ridge(-24.0, 5.2, 3.4, 9.0, 3)
	_ridge(-42.0, 11.0, 7.0, 13.0, 11)
	_ridge(-70.0, 19.0, 13.0, 24.0, 29)


## 一层喀斯特的峰：三两座挤成一簇，簇和簇之间空开，坡面有点歪、不光滑。
func _ridge(z: float, high: float, vary: float, gap: float, seed_: int) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_
	var rough: FastNoiseLite = FastNoiseLite.new()
	rough.seed = seed_
	rough.frequency = 0.9 / gap
	rough.fractal_octaves = 3
	var peaks: Array[Vector4] = []            # 中心、高、左坡宽、右坡宽
	var x: float = -110.0
	while x < 125.0:
		var top: float = high + rng.randf_range(-vary, vary)
		for k: int in rng.randi_range(1, 3):
			peaks.append(Vector4(x, top * rng.randf_range(0.55, 1.0) if k > 0 else top,
				gap * rng.randf_range(0.22, 0.6), gap * rng.randf_range(0.22, 0.6)))
			x += gap * rng.randf_range(0.25, 0.45)
		x += gap * rng.randf_range(0.5, 1.5)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = 1800
	var prev: Vector2 = Vector2.ZERO
	for i: int in n + 1:
		var px: float = lerpf(-110.0, 125.0, float(i) / n)
		var y: float = high * (0.16 + 0.10 * rough.get_noise_1d(px * 0.6 + 400.0))
		for p: Vector4 in peaks:
			var t: float = absf(px - p.x) / (p.z if px < p.x else p.w)
			y = maxf(y, p.y / (1.0 + pow(t, 3.2)))
		y *= 1.0 + 0.09 * rough.get_noise_1d(px * 3.0)
		var now: Vector2 = Vector2(px, y)
		if i > 0:
			for v: Vector2 in [Vector2(prev.x, -12.0), prev, now, Vector2(prev.x, -12.0), now, Vector2(now.x, -12.0)]:
				st.add_vertex(Vector3(v.x, v.y, 0.0))
		prev = now
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position.z = z
	m.material_override = _mat(preload("res://look/silhouette.gdshader"))
	add_child(m)


func _mat(s: Shader) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = s
	return m
