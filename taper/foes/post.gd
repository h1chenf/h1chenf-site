extends "res://foes/foe.gd"
## 练功的木桩：黑剪影。打不死，挨了刀会晃。按 E 它抡一下横杆（轻攻击，架得住，挨了不掉血），好试架刀、回针、闪过去回马。

const WIND: int = 34                 ## 抡之前往后收几格
const OPEN: int = 4                  ## 打得到人的几格
const REST: int = 30
const REACH: float = 1.35
const HALF: float = 0.17
const TALL: float = 1.72

var act: int = -1                    ## 抡到第几格，-1 = 站着
var freeze: int = 0
var hits: int = 0
var _side: int = -1                  # 往哪边抡
var _sway: float = 0.0
var _sway_v: float = 0.0
var _spin: float = 0.0
var _count: int = 0
var _pole: Node3D
var _arm: Node3D


func _init() -> void:
	super()
	var ink: ShaderMaterial = ShaderMaterial.new()
	ink.shader = preload("res://look/silhouette.gdshader")
	_pole = Node3D.new()
	add_child(_pole)
	_wood(_pole, Vector3(0, 0.80, 0), 0.105, 0.125, 1.6, Vector3.ZERO, ink)
	_wood(_pole, Vector3(0, 1.60, 0), 0.13, 0.13, 0.24, Vector3.ZERO, ink)             # 桩头
	for y: float in [0.62, 0.70, 1.02, 1.10]:                                          # 缠的绳
		_wood(_pole, Vector3(0, y, 0), 0.15, 0.15, 0.05, Vector3(0, 0, 0.06), ink)
	_wood(self, Vector3(-0.22, 0.16, 0), 0.05, 0.06, 0.52, Vector3(0, 0, -0.85), ink)  # 斜撑，落在地上
	_wood(self, Vector3(0.22, 0.16, 0), 0.05, 0.06, 0.52, Vector3(0, 0, 0.85), ink)
	_wood(self, Vector3(0, 0.04, 0), 0.34, 0.40, 0.09, Vector3.ZERO, ink)
	_arm = Node3D.new()
	_arm.position.y = 1.28
	_pole.add_child(_arm)
	_wood(_arm, Vector3(-0.36, 0, 0), 0.038, 0.05, 0.92, Vector3(0, 0, PI * 0.5), ink)
	_wood(_arm, Vector3(-0.82, 0, 0), 0.075, 0.075, 0.16, Vector3(0, 0, PI * 0.5), ink)
	_pose()


func _wood(to: Node3D, at: Vector3, r_top: float, r_low: float, tall: float, turn: Vector3, mat: Material) -> void:
	var c: CylinderMesh = CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_low
	c.height = tall
	c.radial_segments = 14
	c.rings = 1
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = c
	m.material_override = mat
	m.position = at
	m.rotation = turn
	to.add_child(m)


func hurts() -> Dictionary[String, Rect2]:
	return {"木桩": Rect2(position.x - HALF, position.y, HALF * 2.0, TALL)}


func poke(hero_x: float) -> void:
	if act < 0:
		act = 0
		_count += 1
		_side = 1 if hero_x > position.x else -1


func attacks() -> Array[Dictionary]:
	if act < WIND or act >= WIND + OPEN:
		return []
	var r: Rect2 = Rect2(position.x if _side > 0 else position.x - REACH, position.y + 0.7, REACH, 0.8)
	return [{"id": str(_count), "rect": r, "dmg": 0, "heavy": false, "from_x": position.x}]


func wounded(hit: Dictionary) -> void:
	hits += 1
	freeze = 4
	_sway_v = float(hit["dir"]) * (0.085 if hit["heavy"] else 0.045)


func on_parried() -> void:
	act = WIND + OPEN
	freeze = 5
	_sway_v = float(-_side) * 0.05


func step() -> void:
	if freeze > 0:
		freeze -= 1
		_pole.position.x = 0.02 * (1 if freeze % 2 else -1) if freeze > 0 else 0.0
		return
	if act >= 0:
		act += 1
		if act >= WIND + OPEN + REST:
			act = -1
	_sway_v += -_sway * 0.11 - _sway_v * 0.13
	_sway += _sway_v
	_pose()


func bar() -> Dictionary:
	if act < 0:
		return {}
	return {"name": "木桩抡一下", "total": WIND + OPEN + REST, "at": act, "hits": [[WIND, OPEN, false]]}


func _pose() -> void:
	# 横杆平时朝左垂着；要抡了先往身后收（转到镜头里头），再一下甩到身前
	var a: float = 0.0
	if act >= 0:
		var back: float = -2.3
		if act < WIND - 5:
			a = lerpf(0.0, back, smoothstep(0.0, 1.0, float(act) / (WIND - 5)))
		elif act < WIND + OPEN:
			a = lerpf(back, 0.25, float(act - WIND + 5) / (OPEN + 5))
		else:
			a = lerpf(0.25, 0.0, smoothstep(0.0, 1.0, float(act - WIND - OPEN) / REST))
	_arm.rotation = Vector3(0.0, a, 0.10 - 0.25 * smoothstep(0.0, 1.0, float(maxi(act, 0)) / WIND))
	_pole.rotation.z = -_sway
	_pole.scale.x = 1.0 if act < 0 or _side < 0 else -1.0
