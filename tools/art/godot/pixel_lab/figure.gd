extends Node3D
## 几何体占位小人（裸影 · 0 死），只为验证 3D 转像素管线，不是角色设计。
## 朝 +X，脚底在原点，头顶约 FIG_H 米。
## 按 docs/08 第 3.4 / 7.2 节：网格保留完整双臂和胸口，
## 缺失部位只换材质——右小臂“隐藏”，心口用“镂空标记”体在像素空间挖成硬边透明。

const MASK_SHADER: Shader = preload("res://shaders/figure_mask.gdshader")
const FIG_H: float = 1.75

const KIND_BODY: int = 0
const KIND_SWORD: int = 1
const KIND_HOLE: int = 2
const KIND_HIDDEN: int = 3

var j: Dictionary = {}          # 关节名 -> Node3D
var elbow_r: Node3D             # 右肘断处（引线起点）
var hilt: Node3D                # 刀柄（引线终点）
var chest_hole: MeshInstance3D
var mats: Dictionary = {}       # kind -> ShaderMaterial
var near_mats: Dictionary = {}  # 朝镜头一侧（右臂、刀）用的“压在最上层”材质


## 绘制顺序（解决“心口缺口”被近侧手臂挡住/挡住近侧手臂的问题）：
##   1. 身体：正常深度测试
##   2. 心口缺口标记：不做深度测试，永远盖在躯干上（3/4 侧视时缺口才看得见）
##   3. 近侧右臂 + 刀：不做深度测试，再盖回缺口上（手臂挡在胸前时不会被挖掉）
func _init() -> void:
	var overlay: Shader = Shader.new()
	overlay.code = MASK_SHADER.code.replace("render_mode unshaded,", "render_mode unshaded, depth_test_disabled,")
	for k: int in [KIND_BODY, KIND_SWORD, KIND_HOLE, KIND_HIDDEN]:
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = overlay if k == KIND_HOLE else MASK_SHADER
		m.render_priority = 1 if k == KIND_HOLE else 0
		m.set_shader_parameter("kind", k)
		mats[k] = m
		var nm: ShaderMaterial = ShaderMaterial.new()
		nm.shader = overlay
		nm.render_priority = 2
		nm.set_shader_parameter("kind", k)
		near_mats[k] = nm
	_build()


func _joint(name: String, parent: Node3D, pos: Vector3) -> Node3D:
	var n: Node3D = Node3D.new()
	n.name = name
	n.position = pos
	parent.add_child(n)
	j[name] = n
	return n


func _m(kind: int, near: bool) -> ShaderMaterial:
	var d: Dictionary = near_mats if near else mats
	var m: ShaderMaterial = d[kind]
	return m


func _capsule(parent: Node3D, length: float, radius: float, kind: int, near: bool = false) -> MeshInstance3D:
	# 从关节向下（-Y）长出一段胶囊
	var mesh: CapsuleMesh = CapsuleMesh.new()
	mesh.height = length + radius * 2.0
	mesh.radius = radius
	mesh.radial_segments = 10
	mesh.rings = 3
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = Vector3(0.0, -length * 0.5, 0.0)
	mi.material_override = _m(kind, near)
	parent.add_child(mi)
	return mi


func _box(parent: Node3D, size: Vector3, pos: Vector3, kind: int, near: bool = false) -> MeshInstance3D:
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = size
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.material_override = _m(kind, near)
	parent.add_child(mi)
	return mi


func _sphere(parent: Node3D, r: float, pos: Vector3, kind: int, near: bool = false) -> MeshInstance3D:
	var mesh: SphereMesh = SphereMesh.new()
	mesh.radius = r
	mesh.height = r * 2.0
	mesh.radial_segments = 12
	mesh.rings = 6
	var mi: MeshInstance3D = MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.material_override = _m(kind, near)
	parent.add_child(mi)
	return mi


func _build() -> void:
	var hips: Node3D = _joint("hips", self, Vector3(0.0, 0.95, 0.0))
	_box(hips, Vector3(0.20, 0.16, 0.30), Vector3(0.0, 0.0, 0.0), KIND_BODY)
	var spine: Node3D = _joint("spine", hips, Vector3(0.0, 0.06, 0.0))
	# 躯干：略薄（裸影“比生前薄”），上宽下窄
	_box(spine, Vector3(0.20, 0.26, 0.30), Vector3(0.0, 0.13, 0.0), KIND_BODY)
	_box(spine, Vector3(0.24, 0.24, 0.40), Vector3(0.01, 0.37, 0.0), KIND_BODY)
	# 心口缺口：标记体略凸出胸前，像素空间里挖成透明
	chest_hole = _sphere(spine, 0.085, Vector3(0.09, 0.39, 0.10), KIND_HOLE)
	var neck: Node3D = _joint("neck", spine, Vector3(0.0, 0.52, 0.0))
	_box(neck, Vector3(0.08, 0.08, 0.08), Vector3(0.0, 0.03, 0.0), KIND_BODY)
	_sphere(neck, 0.115, Vector3(0.02, 0.16, 0.0), KIND_BODY)

	for side: String in ["l", "r"]:
		var s: float = 1.0 if side == "r" else -1.0   # 右侧 = +Z = 朝镜头
		var near: bool = side == "r"
		var sh: Node3D = _joint("shoulder_" + side, spine, Vector3(0.0, 0.46, 0.22 * s))
		_capsule(sh, 0.28, 0.05, KIND_BODY, near)
		var el: Node3D = _joint("elbow_" + side, sh, Vector3(0.0, -0.28, 0.0))
		var fore_kind: int = KIND_HIDDEN if side == "r" else KIND_BODY
		_capsule(el, 0.26, 0.042, fore_kind, near)
		var hand: Node3D = _joint("hand_" + side, el, Vector3(0.0, -0.26, 0.0))
		_sphere(hand, 0.045, Vector3(0.0, -0.03, 0.0), fore_kind, near)

		var th: Node3D = _joint("thigh_" + side, hips, Vector3(0.0, -0.04, 0.10 * s))
		_capsule(th, 0.42, 0.065, KIND_BODY)
		var kn: Node3D = _joint("knee_" + side, th, Vector3(0.0, -0.42, 0.0))
		_capsule(kn, 0.42, 0.05, KIND_BODY)
		var ft: Node3D = _joint("foot_" + side, kn, Vector3(0.0, -0.44, 0.0))
		_box(ft, Vector3(0.22, 0.06, 0.09), Vector3(0.06, -0.02, 0.0), KIND_BODY)

	elbow_r = j["elbow_r"]
	# 送行刀：刀柄在右手处（小臂不画，刀靠引线拴着）。08 第 4.1 节允许适度强化武器长度。
	var grip: Node3D = _joint("grip", j["hand_r"], Vector3(0.0, -0.03, 0.0))
	hilt = grip
	_box(grip, Vector3(0.035, 0.16, 0.035), Vector3(0.0, 0.0, 0.0), KIND_SWORD, true)          # 柄
	_box(grip, Vector3(0.10, 0.025, 0.06), Vector3(0.0, -0.09, 0.0), KIND_SWORD, true)         # 镡
	_box(grip, Vector3(0.07, 0.80, 0.02), Vector3(0.0, -0.50, 0.0), KIND_SWORD, true)        # 刃


func set_light(dir_world: Vector3, split: float) -> void:
	for d: Dictionary in [mats, near_mats]:
		for k: int in d.keys():
			var m: ShaderMaterial = d[k]
			m.set_shader_parameter("light_world", dir_world)
			m.set_shader_parameter("toon_split", split)


func set_chest_hole_radius(r: float) -> void:
	var mesh: SphereMesh = chest_hole.mesh as SphereMesh
	mesh.radius = r
	mesh.height = r * 2.0


func _rot(name: String, deg: Vector3) -> void:
	var n: Node3D = j[name]
	n.rotation_degrees = deg


## 摆姿势。anim: idle / run / swing；t 为该动画内的姿势序号（0 起）。
## 关节绕 Z 轴转 = 在侧视平面里前后摆（正值 = 往前抬）。
func pose(anim: String, t: int) -> void:
	for k: String in j.keys():
		var n: Node3D = j[k]
		n.rotation = Vector3.ZERO
	var hips: Node3D = j["hips"]
	hips.position = Vector3(0.0, 0.95, 0.0)
	match anim:
		"idle":
			_pose_idle(t)
		"run":
			_pose_run(t)
		"swing":
			_pose_swing(t)


const IDLE_POSES: int = 4
const RUN_POSES: int = 8
## 挥刀：0-2 蓄力，3-4 下劈，5 命中（打击帧，停顿由外部重复播放），6-9 收势
const SWING_POSES: int = 10
const SWING_HIT: int = 5


func _pose_idle(t: int) -> void:
	var b: float = [0.0, 0.01, 0.015, 0.01][t % 4]
	var hips: Node3D = j["hips"]
	hips.position.y = 0.93 - b
	_rot("spine", Vector3(0, 0, -6))
	_rot("neck", Vector3(0, 0, 4))
	_rot("thigh_l", Vector3(0, 0, 14))
	_rot("knee_l", Vector3(0, 0, -16))
	_rot("thigh_r", Vector3(0, 0, -10))
	_rot("knee_r", Vector3(0, 0, -10))
	_rot("foot_r", Vector3(0, 0, 18))
	_rot("shoulder_l", Vector3(-8, 0, -6))
	_rot("elbow_l", Vector3(0, 0, 18))
	# 右臂：刀尖斜指地面
	_rot("shoulder_r", Vector3(10, 0, 10 + b * 100.0))
	_rot("elbow_r", Vector3(0, 0, 15))
	_rot("grip", Vector3(0, 0, 20))


func _pose_run(t: int) -> void:
	var ph: float = float(t % RUN_POSES) / float(RUN_POSES) * TAU
	var hips: Node3D = j["hips"]
	hips.position.y = 0.90 + 0.035 * cos(ph * 2.0)
	_rot("spine", Vector3(0, 0, -16))
	_rot("neck", Vector3(0, 0, 10))
	for side: String in ["l", "r"]:
		var o: float = 0.0 if side == "l" else PI
		var p: float = ph + o
		_rot("thigh_" + side, Vector3(0, 0, 38.0 * sin(p) + 8.0))
		# 膝盖：后摆时弯得多
		_rot("knee_" + side, Vector3(0, 0, -(20.0 + 55.0 * maxf(0.0, -sin(p + 0.6)))))
		_rot("foot_" + side, Vector3(0, 0, 10.0 * sin(p)))
	_rot("shoulder_l", Vector3(-6, 0, -34.0 * sin(ph)))
	_rot("elbow_l", Vector3(0, 0, 70))
	# 右臂拖刀
	_rot("shoulder_r", Vector3(8, 0, -28.0 + 8.0 * sin(ph)))
	_rot("elbow_r", Vector3(0, 0, 15))
	_rot("grip", Vector3(0, 0, -30))


func _pose_swing(t: int) -> void:
	# 关键姿势表：右肩、右肘、刀柄、躯干、前腿/后腿
	# 右肩、右肘、刀柄三者相加 = 刀的朝向（0 = 刀尖朝下，90 = 朝前，180 = 朝上，270 = 朝后）
	var keys: Array[Array] = [
		[10.0, 15.0, 20.0, -6.0],      # 0 起手（≈45° 斜指地面）
		[110.0, 50.0, 40.0, 4.0],      # 1 举
		[160.0, 60.0, 45.0, 10.0],     # 2 蓄力顶点（刀在头后，刀尖朝后）
		[140.0, 20.0, 20.0, -8.0],     # 3 下劈
		[100.0, 10.0, 10.0, -20.0],    # 4
		[55.0, 5.0, 10.0, -28.0],      # 5 命中（打击帧）
		[35.0, 10.0, 10.0, -26.0],     # 6 收势
		[20.0, 15.0, 15.0, -20.0],     # 7
		[12.0, 15.0, 20.0, -12.0],     # 8
		[10.0, 15.0, 20.0, -8.0],      # 9
	]
	var k: Array = keys[clampi(t, 0, SWING_POSES - 1)]
	var lunge: float = clampf(float(t - 2) / 3.0, 0.0, 1.0) if t <= 5 else clampf(1.0 - float(t - 5) / 5.0, 0.0, 1.0)
	var hips: Node3D = j["hips"]
	hips.position.y = 0.92 - 0.10 * lunge
	hips.position.x = 0.08 * lunge
	_rot("spine", Vector3(0, 0, float(k[3])))
	_rot("neck", Vector3(0, 0, -float(k[3]) * 0.5))
	_rot("thigh_r", Vector3(0, 0, 10.0 + 45.0 * lunge))
	_rot("knee_r", Vector3(0, 0, -(10.0 + 50.0 * lunge)))
	_rot("thigh_l", Vector3(0, 0, -12.0 - 25.0 * lunge))
	_rot("knee_l", Vector3(0, 0, -10.0 - 15.0 * lunge))
	_rot("foot_l", Vector3(0, 0, 20.0 * lunge))
	_rot("shoulder_l", Vector3(-10, 0, -20.0 - 20.0 * lunge))
	_rot("elbow_l", Vector3(0, 0, 30))
	_rot("shoulder_r", Vector3(8, 0, float(k[0])))
	_rot("elbow_r", Vector3(0, 0, float(k[1])))
	_rot("grip", Vector3(0, 0, float(k[2])))
