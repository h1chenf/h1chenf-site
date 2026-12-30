extends MeshInstance3D
## 引线：飞梭牵着刀的那根（每格的形状在招式表的 rope 里），穿针缠住人再拽的那根（这里现算）。
## 松的时候往下垂，拽紧那一下绷直，断了以后落下去、越来越细。画成平时的黑线；拉紧时要不要亮，画风那一轮再定。

const WIDE: float = 0.0214                   ## 线有多粗，米。平时在 1080p 上是两个像素出头

var hero: CharacterBody3D
var _im: ImmediateMesh = ImmediateMesh.new()
var _drawn: int = 0


func _init() -> void:
	mesh = _im
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://look/silhouette.gdshader")
	material_override = m
	custom_aabb = AABB(Vector3(-400, -60, -5), Vector3(800, 160, 10))


func lines() -> int:
	return _drawn


func step() -> void:
	_im.clear_surfaces()
	_drawn = 0
	var m: Dictionary = hero.mv
	if m.is_empty():
		return
	if m.has("rope"):
		var q: Variant = m["rope"][mini(hero.mt, int(m["n"]) - 1)]
		if q != null:
			var line: PackedVector3Array = []
			for k: int in range(0, q.size(), 3):
				line.append(hero.position + Vector3(float(q[k]) * hero.mface, float(q[k + 1]), float(q[k + 2])))
			_ribbon(line, 1.0)
	elif m.has("thread"):
		_sewn(m["thread"])


## 穿针：第二下砍中起，从那人身上牵到刀柄；人落稳以后搭过右肩。
func _sewn(th: Dictionary) -> void:
	var t: float = hero.mt
	var cut: float = th["cut"]
	if hero._seg + 1 < int(th["from"]) or t > cut + 24.0:
		return
	var hilt: Vector3 = hero.position + hero.figure.position + hero.figure.bone_at("hand_R")
	var over: bool = t >= float(th["show"])
	var to: Vector3 = hero.position + hero.figure.position + hero.figure.bone_at("shoulder_R") + Vector3(0.0, 0.09, 0.0) if over else hilt
	var tight: float = smoothstep(float(th["tight"][0]), float(th["tight"][1]), t)
	var gone: float = clampf((t - cut - 10.0) / 14.0, 0.0, 1.0)
	for f: Node3D in hero.marked:
		if not is_instance_valid(f) or not f.hurts().has(hero.marked[f]):
			continue                                # 穿住的那一块藏起来了
		var r: Rect2 = f.hurts()[hero.marked[f]]
		var c: Vector3 = Vector3(r.get_center().x, r.get_center().y, 0.2)
		var sag: float = 0.2 * c.distance_to(to) * (1.0 - tight) if t < cut else 0.4 * gone * gone
		var line: PackedVector3Array = []
		for k: int in 25:
			var u: float = k / 24.0
			var p: Vector3 = c.lerp(to, u)
			p.y = maxf(p.y - 4.0 * u * (1.0 - u) * sag, hero.position.y + 0.015)
			line.append(p)
		if over:
			line.append(hilt)
		_ribbon(line, 1.0 - gone)


func _ribbon(line: PackedVector3Array, thick: float) -> void:
	if line.size() < 2 or thick <= 0.02:
		return
	_drawn += 1
	var half: float = WIDE * thick * 0.5
	_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	for i: int in line.size() - 1:
		var a: Vector3 = line[i]
		var b: Vector3 = line[i + 1]
		var d: Vector3 = Vector3(b.x - a.x, b.y - a.y, 0.0).normalized() * half
		var n: Vector3 = Vector3(-d.y, d.x, 0.0)
		a -= d
		b += d
		for v: Vector3 in [a + n, a - n, b + n, b + n, a - n, b - n]:
			_im.surface_add_vertex(v)
	_im.surface_end()
