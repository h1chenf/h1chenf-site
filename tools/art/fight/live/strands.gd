extends MeshInstance3D
## 鹤身上的墨丝：头后、肩、胯上往后飘的几缕，肚子底下往下垂的几滴。一根是一串点，根钉在骨头上。
## 每个点都往“站着不动时该在的那条弧”上靠，越到梢上靠得越慢。所以它往前一扎，梢还留在后头，
## 被拽成一条长线，停下来再慢慢搭回去；快慢是顺着丝匀匀地变的，所以怎么甩都是一条顺的弧，不打卷。

const N: int = 14
## 骨头、顺着骨头往上多少米、几缕、多长、多粗（米）、根上往上翘多少度、到梢上一共弯下来多少度
const BACK: Array[Array] = [
	["head", 0.02, 3, 0.46, 0.0066, 26.0, 46.0], ["neck3", 0.05, 4, 0.56, 0.0074, 24.0, 44.0], ["neck1", 0.02, 4, 0.66, 0.0082, 26.0, 42.0],
	["chest", 0.22, 6, 1.02, 0.0098, 28.0, 40.0], ["spine", 0.10, 4, 0.94, 0.0088, 24.0, 38.0], ["hips", 0.04, 4, 0.74, 0.0078, 20.0, 36.0],
	["shin_B", 0.02, 3, 0.54, 0.0068, 18.0, 34.0], ["shin_F", 0.02, 2, 0.36, 0.0058, 10.0, 30.0], ["foot_B", 0.0, 2, 0.36, 0.0058, 34.0, 60.0], ["foot_F", 0.0, 2, 0.34, 0.0058, 34.0, 60.0]]
## 往下垂的：骨头、顺着骨头多少米、多长
const DOWN: Array[Array] = [["chest", 0.10, 0.46], ["chest", -0.04, 0.26], ["spine", 0.16, 0.60], ["spine", 0.0, 0.32], ["hips", 0.08, 0.24], ["neck1", 0.0, 0.20], ["head", 0.0, 0.30], ["beak1", 0.10, 0.17]]
const INK: Color = Color(0.071, 0.063, 0.067)
const STRETCH: float = 1.45          ## 甩起来最多拉长到几倍，再快就整根跟着走

var f: Node3D                        ## 鹤
var fig: Node3D
var items: Array[Dictionary] = []
var im: ImmediateMesh = ImmediateMesh.new()
var _age: int = 0


func _init(foe: Node3D, rng: RandomNumberGenerator, mat: Material) -> void:
	f = foe
	fig = foe.figure
	mesh = im
	material_override = mat
	custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0)
	for b: Array in BACK:
		for k: int in b[2]:
			_one(b[0], b[1] + rng.randf_range(-0.05, 0.05), float(b[3]) * rng.randf_range(0.45, 1.15), float(b[4]) * rng.randf_range(0.6, 1.25),
				float(b[5]) * rng.randf_range(0.35, 1.5), float(b[6]) * rng.randf_range(0.7, 1.25), false, rng)
	for b: Array in DOWN:
		_one(b[0], b[1], float(b[2]) * rng.randf_range(0.8, 1.15), 0.0072, 0.0, 0.0, true, rng)


func _one(bone: String, up: float, long: float, half: float, lift: float, droop: float, drip: bool, rng: RandomNumberGenerator) -> void:
	items.append({"b": fig._sk.find_bone(bone), "up": up, "long": long, "half": half, "lift": deg_to_rad(lift), "droop": deg_to_rad(droop), "drip": drip,
		"z": rng.randf_range(-0.05, 0.08), "p": PackedVector3Array(), "s": rng.randf() * TAU, "slow": rng.randf_range(0.10, 0.17) * (1.6 if drip else 1.0)})


func _root(q: Dictionary) -> Vector3:
	var t: Transform3D = fig._sk.global_transform * fig._sk.get_bone_global_pose(q["b"])
	return t.origin + t.basis.y.normalized() * float(q["up"]) + Vector3(0.0, 0.0, q["z"])


## 站着不动时，丝上 u 那一处朝哪边。有一点点风，慢慢地晃。
func _aim(q: Dictionary, u: float) -> Vector3:
	var sway: float = 0.10 * u * sin(_age * 0.045 + float(q["s"]) + u * 2.0)
	if q["drip"]:
		return Vector3(sin(sway * 0.6), -cos(sway * 0.6), 0.0)
	var a: float = float(q["lift"]) - float(q["droop"]) * u + sway
	return Vector3(-f.facing * cos(a), sin(a), 0.0)


func step() -> void:
	_age += 1
	im.clear_surfaces()
	if not f.visible:
		return
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for q: Dictionary in items:
		var one: float = float(q["long"]) / (N - 1)
		var goal: Vector3 = _root(q)
		var p: PackedVector3Array = q["p"]
		var fresh: bool = p.is_empty()
		if fresh:
			p.resize(N)
		for k: int in N:
			var u: float = k / (N - 1.0)
			if k > 0:
				goal += _aim(q, u - 0.5 / (N - 1.0)) * one
			p[k] = goal if fresh else p[k].lerp(goal, lerpf(1.0, float(q["slow"]), pow(u, 0.55)))
			p[k].z = goal.z
			if k > 0:
				var d: Vector3 = p[k] - p[k - 1]
				p[k] = p[k - 1] + d.normalized() * clampf(d.length(), one * 0.8, one * STRETCH)
			p[k].y = maxf(p[k].y, f.ground_y + 0.015)
		q["p"] = p
		_draw(q, p)
	im.surface_end()


func _draw(q: Dictionary, p: PackedVector3Array) -> void:
	var last_a: Vector3
	var last_b: Vector3
	for k: int in N:
		var u: float = k / (N - 1.0)
		var d: Vector3 = (p[mini(k + 1, N - 1)] - p[maxi(k - 1, 0)]).normalized()
		var w: float = float(q["half"]) * pow(1.0 - u, 0.85) * (1.0 + 0.25 * sin(float(q["s"]) + u * 8.0)) + 0.0010
		if q["drip"]:
			w = float(q["half"]) * (lerpf(1.0, 0.24, u / 0.8) if u < 0.8 else lerpf(0.24, 0.85, (u - 0.8) / 0.15) if u < 0.95 else 0.35)
		var s: Vector3 = Vector3(-d.y, d.x, 0.0) * w
		var a: Vector3 = p[k] + s
		var b: Vector3 = p[k] - s
		if k > 0:
			for x: Vector3 in [last_a, last_b, a, a, last_b, b]:
				im.surface_set_color(INK)
				im.surface_add_vertex(x)
		last_a = a
		last_b = b
