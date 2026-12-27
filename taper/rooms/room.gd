extends Node3D
## 所有房间的底子。新房间：在 rooms/<名字>/ 里写一个 <名字>_room.gd，extends 这个文件，
## 填 left、right、spawn，在 build() 里用 solid() 摆能站的地方，在 populate() 里用 put() 摆敌人，别的随便加。
## 主角倒下重来的时候房子不动，敌人全换新的，populate() 会再叫一次。
## 人走到哪儿要让他看清场景，就往 sights 里放一块，镜头会慢慢拉远。有必要才放，平时不放。
## 用 `-- --room=<名字>` 直接进那一间。

var title: String = ""
var left: float = -10.0              ## 镜头最左、最右能看到哪
var right: float = 10.0
var floor_min: float = 0.0           ## 最低的一块地有多高，镜头不会再往下
var spawn: Vector2 = Vector2.ZERO
var solids: Array[Rect2] = []        ## 能站的方块：position 是左下角，y 往上
var sights: Array[Rect2] = []        ## 要看景的地方，写法同上：脚在里面，镜头就拉远
var look: int = 0                    ## 有几套画法的房间，现在是第几套


func build() -> void:
	pass


func populate() -> void:
	pass


## 敌人放在脚踩的这一点上。
func put(foe: Node3D, at: Vector2) -> void:
	foe.position = Vector3(at.x, at.y, 0.0)
	foe.ground_y = at.y
	add_child(foe)


## 这会儿镜头要不要为这间房推近、拉远（名字见 camera/follow_cam.gd 的 MOMENTS），平时是空的。
func moment() -> String:
	return ""


## 这间房要是有几套画法，各叫什么；现在是第几套记在 look 里。按 1、2、3 或者在 Esc 那一页换，换的只是样子，人和敌人都不动。没有就空着。
func looks() -> PackedStringArray:
	return []


func relook(_i: int) -> void:
	pass


## 脚在这儿，要不要看景。slack = 往外放宽多少米。
func in_sight(foot: Vector2, slack: float = 0.0) -> bool:
	return sights.any(func(r: Rect2) -> bool: return r.grow(slack).has_point(foot))


## 一块实心的地。返回碰撞体；样子由 dress_solid 管，换画风的房间改那个就行。
func solid(r: Rect2, z_back: float = -5.0, z_front: float = 1.3) -> StaticBody3D:
	solids.append(r)
	var b: StaticBody3D = StaticBody3D.new()
	var s: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(r.size.x, r.size.y, 2.0)
	s.shape = box
	b.add_child(s)
	b.position = Vector3(r.get_center().x, r.get_center().y, 0.0)
	add_child(b)
	dress_solid(b, r, z_back, z_front)
	return b


## 一段往右上走的坡，连着坡顶那块平地（到 to 为止）：从 a 走到 b，再平着走。只管碰撞，样子房间自己画。
## 坡和坡顶是一整块，坡脚还往前一块地里多埋一截。要是坡和两头的平地各是各的、边正好对齐，人走过接头，十回里有一两回会绊住。
func rise(a: Vector2, b: Vector2, to: float) -> StaticBody3D:
	var foot: Vector2 = a - (b - a).normalized() * 0.6
	var down: float = a.y - 6.0
	solids.append(Rect2(b.x, down, to - b.x, b.y - down))
	var pts: PackedVector3Array = PackedVector3Array()
	for z: float in [-1.0, 1.0]:
		for p: Vector2 in [foot, b, Vector2(to, b.y), Vector2(to, down), Vector2(foot.x, down)]:
			pts.append(Vector3(p.x, p.y, z))
	var c: ConvexPolygonShape3D = ConvexPolygonShape3D.new()
	c.points = pts
	var s: CollisionShape3D = CollisionShape3D.new()
	s.shape = c
	var body: StaticBody3D = StaticBody3D.new()
	body.add_child(s)
	add_child(body)
	return body


func dress_solid(b: StaticBody3D, r: Rect2, z_back: float, z_front: float) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(r.size.x, r.size.y, z_front - z_back)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = preload("res://look/ground.gdshader")
	mat.set_shader_parameter("top", r.end.y)
	m.mesh = box
	m.material_override = mat
	m.position.z = (z_front + z_back) * 0.5
	b.add_child(m)


## 远处：几层山，只有大形，全靠雾分前后。人身后那一带留空。
func backdrop() -> void:
	var far: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(700.0, 400.0)
	far.mesh = q
	far.position.z = -220.0
	far.material_override = paint(preload("res://look/mist.gdshader"))
	add_child(far)
	ridge(-24.0, 5.2, 3.4, 9.0, 3)
	ridge(-42.0, 11.0, 7.0, 13.0, 11)
	ridge(-70.0, 19.0, 13.0, 24.0, 29)


## 一层喀斯特的峰：三两座挤成一簇，簇和簇之间空开，坡面有点歪、不光滑。
func ridge(z: float, high: float, vary: float, gap: float, seed_: int) -> void:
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
	m.material_override = paint(preload("res://look/silhouette.gdshader"))
	add_child(m)


func paint(s: Shader) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = s
	return m
