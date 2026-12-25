extends MultiMeshInstance3D
## 砍中时顺着刀甩出去的墨点。灰模里只有黑的一种，没有别的特效，也没有刀光。

const MOST: int = 96

var _p: PackedVector3Array = []
var _v: PackedVector3Array = []
var _s: PackedFloat32Array = []
var _life: PackedInt32Array = []
var _next: int = 0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _init() -> void:
	_p.resize(MOST)
	_v.resize(MOST)
	_s.resize(MOST)
	_life.resize(MOST)
	var q: SphereMesh = SphereMesh.new()
	q.radius = 0.5
	q.height = 1.0
	q.radial_segments = 8
	q.rings = 4
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = q
	multimesh.instance_count = MOST
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://look/silhouette.gdshader")
	material_override = m
	custom_aabb = AABB(Vector3(-500, -50, -5), Vector3(1000, 100, 10))
	for i: int in MOST:
		multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))


func burst(at: Vector2, dir: int, heavy: bool) -> void:
	for i: int in 16 if heavy else 9:
		var j: int = _next
		_next = (_next + 1) % MOST
		var a: float = _rng.randf_range(-0.35, 0.75)
		_p[j] = Vector3(at.x, at.y, 0.25)
		_v[j] = Vector3(cos(a) * dir, sin(a), 0.0) * _rng.randf_range(2.0, 7.5 if heavy else 5.5)
		_s[j] = _rng.randf_range(0.02, 0.075 if heavy else 0.055)
		_life[j] = _rng.randi_range(14, 30)


func step() -> void:
	for i: int in MOST:
		if _life[i] <= 0:
			continue
		_life[i] -= 1
		_v[i].y -= 20.0 / 60.0
		_v[i] *= 0.965
		_p[i] += _v[i] / 60.0
		var k: float = _s[i] * minf(float(_life[i]) / 8.0, 1.0)
		var long: float = 1.0 + _v[i].length() * 0.35       # 飞得快的拉长一点
		var b: Basis = Basis(Vector3.BACK, atan2(_v[i].y, _v[i].x)).scaled_local(Vector3(k * long, k, k))
		multimesh.set_instance_transform(i, Transform3D(b, _p[i]))
