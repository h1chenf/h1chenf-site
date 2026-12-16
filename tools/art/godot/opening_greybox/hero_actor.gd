extends Node2D
## 主角「无面送行人」v1（tools/art/blender/protagonist/protagonist_v1.glb）的 3D 转像素角色。
## 做法同 pixel_lab/pixel_actor.gd：独立低分辨率 SubViewport + 正交相机，模型原地摆姿势，
## 本节点只取整数像素位置；颜色、边缘光在像素空间按色板上（shaders/pixel_silhouette）。
## 12-15 暂定外形：纯黑无脸、常态不镂空；引线缠成的右小臂与身体同明度，所以这里不单画引线。

const MASK_SHADER: Shader = preload("res://shaders/figure_mask.gdshader")
const SIL_SHADER: Shader = preload("res://shaders/pixel_silhouette.gdshader")

const REFL_SHADER: Shader = preload("res://shaders/wet_reflection.gdshader")

var _masks: Array[ShaderMaterial] = []
var reflection: Sprite2D

const HEIGHT_PX: int = 60           # 08 §8-1 已定
const HEIGHT_M: float = 1.75        # 60px = 1.75 米
const MODEL_H: float = 1.81         # glb 里模型的实际高度
const ANIM_FPS: float = 12.0        # 08 §7.2：12–15 fps 跳帧
const POSES: Dictionary = {"idle": 4, "run": 8, "swing": 10}

@export var yaw_deg: float = 22.0
@export var rim_color: Color = Color(0.80, 0.80, 0.78)

var vp: SubViewport
var sprite: Sprite2D
var sil: ShaderMaterial
var ap: AnimationPlayer
var anim: String = ""
var pose_i: int = 0
var facing: int = 1
var frozen_pose: int = -1           # >=0 时停在这个姿势（跳跃用）
var fps_scale: float = 1.0          # 战斗里挥刀放快（3D 挥刀 10 拍，原速 0.83 秒太慢）
var _accum: float = 0.0
var _idle_slow: int = 0

signal anim_finished(name: String)


func _ready() -> void:
	var vp_h: int = int(ceil(float(HEIGHT_PX) * 1.9))
	var vp_w: int = HEIGHT_PX * 3
	var foot: Vector2i = Vector2i(vp_w / 2, vp_h - 8)

	vp = SubViewport.new()
	vp.size = Vector2i(vp_w, vp_h)
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	vp.use_taa = false
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)

	var model: Node3D = _load_model()
	if model != null:
		var s: float = HEIGHT_M / MODEL_H
		model.scale = Vector3(s, s, s)
		model.rotation_degrees = Vector3(0.0, -yaw_deg, 0.0)
		vp.add_child(model)
		_apply_masks(model)
		var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
		if players.size() > 0:
			ap = players[0] as AnimationPlayer

	var m_per_px: float = HEIGHT_M / float(HEIGHT_PX)
	var cam: Camera3D = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.size = float(vp_h) * m_per_px
	cam.position = Vector3(0.0, (float(foot.y) - float(vp_h) * 0.5) * m_per_px, 10.0)
	cam.near = 0.1
	cam.far = 30.0
	vp.add_child(cam)

	sil = ShaderMaterial.new()
	sil.shader = SIL_SHADER
	sil.set_shader_parameter("rim_color", rim_color)
	# 湿地面上的倒影（画在本体下面）
	var rmat: ShaderMaterial = ShaderMaterial.new()
	rmat.shader = REFL_SHADER
	rmat.set_shader_parameter("foot_v", float(foot.y) / float(vp_h))
	reflection = Sprite2D.new()
	reflection.texture = vp.get_texture()
	reflection.centered = false
	reflection.offset = -Vector2(foot)
	reflection.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	reflection.material = rmat
	reflection.scale = Vector2(1.0, -0.45)
	add_child(reflection)
	sprite = Sprite2D.new()
	sprite.texture = vp.get_texture()
	sprite.centered = false
	sprite.offset = -Vector2(foot)
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.material = sil
	add_child(sprite)
	play("idle")
	set_facing(1)


func _load_model() -> Node3D:
	# 打包给用户的版本把 glb 放在 hero/ 下；仓库里直接读 blender/protagonist，不重复存一份
	var root: String = ProjectSettings.globalize_path("res://")
	var candidates: Array[String] = [
		root.path_join("hero/protagonist_v1.glb"),
		root.path_join("../../blender/protagonist/protagonist_v1.glb"),
	]
	for p: String in candidates:
		if FileAccess.file_exists(p):
			var doc: GLTFDocument = GLTFDocument.new()
			var state: GLTFState = GLTFState.new()
			if doc.append_from_file(p, state) == OK:
				return doc.generate_scene(state) as Node3D
	push_error("找不到主角模型 protagonist_v1.glb")
	return null


func _apply_masks(model: Node3D) -> void:
	for n: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n as MeshInstance3D
		for i: int in range(mi.mesh.get_surface_count()):
			var src: Material = mi.mesh.surface_get_material(i)
			var mname: String = src.resource_name if src != null else ""
			var m: ShaderMaterial = ShaderMaterial.new()
			m.shader = MASK_SHADER
			m.set_shader_parameter("kind", 1 if mname.contains("sword") else 0)
			mi.set_surface_override_material(i, m)
			_masks.append(m)


func set_facing(f: int) -> void:
	facing = f
	sprite.scale.x = float(f)
	reflection.scale.x = float(f)
	# 光始终从画面右上来：贴图翻转后边缘光方向也要跟着翻
	sil.set_shader_parameter("rim_dir", Vector2i(f, -1))
	# 3D 遮罩里的受光方向也跟着翻：模型永远朝右渲染，朝左是贴图镜像出来的
	for m: ShaderMaterial in _masks:
		m.set_shader_parameter("light_world", Vector3(0.70 * float(f), 0.60, -0.40))


func set_rim(c: Color) -> void:
	rim_color = c
	sil.set_shader_parameter("rim_color", c)


func play(name: String, restart: bool = false) -> void:
	if name == anim and not restart:
		return
	anim = name
	pose_i = 0
	_accum = 0.0
	_idle_slow = 0
	_show()


func _show() -> void:
	if ap == null or not ap.has_animation(anim):
		return
	var i: int = frozen_pose if frozen_pose >= 0 else pose_i
	ap.play(anim)
	ap.seek(float(i) / ANIM_FPS, true)
	ap.pause()


func _process(delta: float) -> void:
	_accum += delta
	var step: float = 1.0 / (ANIM_FPS * fps_scale)
	while _accum >= step:
		_accum -= step
		if anim == "idle":
			_idle_slow = (_idle_slow + 1) % 3   # 待机每个姿势占三拍
			if _idle_slow != 0:
				continue
		var n: int = POSES[anim]
		pose_i += 1
		if pose_i >= n:
			pose_i = 0
			if anim == "swing":
				anim_finished.emit(anim)
		_show()
