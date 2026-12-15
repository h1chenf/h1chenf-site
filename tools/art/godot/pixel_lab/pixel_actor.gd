extends Node2D
## 一个 3D 转像素角色：独立的低分辨率 SubViewport（无抗锯齿）+ 正交相机 +
## 像素空间上色 shader + 1px 活扣引线。
## 本节点的位置 = 脚底像素，只取整数，所以角色在 640×360 画布上移动不会亚像素抖动；
## 小人在 SubViewport 里永远不动（只摆姿势），相机不跟随，杜绝 3D 侧的像素爬行。

const Figure: GDScript = preload("res://figure.gd")
const SIL_SHADER: Shader = preload("res://shaders/pixel_silhouette.gdshader")

var height_px: int = 60                     # 08 §8-1：用户 2026-12-14 定 60px
var yaw_deg: float = 22.0                   # 朝镜头转多少度（0 = 纯侧面）
var thread_enabled: bool = true
var thread_color: Color = Color(0.0, 0.0, 0.0)   # 08 §8-2：用户 2026-12-14 定黑色
var thread_sag_px: float = 2.0              # 引线下垂（像素）
var thread_flash_color: Color = Color(0.93, 0.91, 0.85)  # 拉紧瞬间闪亮（08 §2.2 第 4 类极亮配额）
var thread_flash: bool = false

var vp: SubViewport
var cam: Camera3D
var fig: Node3D
var sprite: Sprite2D
var sil: ShaderMaterial
var foot_px: Vector2i
var _thread_layer: Node2D


func _init(p_height_px: int = 60) -> void:
	height_px = p_height_px


func _ready() -> void:
	var vp_h: int = int(ceil(float(height_px) * 1.9))
	var vp_w: int = height_px * 3
	foot_px = Vector2i(vp_w / 2, vp_h - int(ceil(float(height_px) * 0.12)))

	vp = SubViewport.new()
	vp.size = Vector2i(vp_w, vp_h)
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	vp.use_taa = false
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)

	fig = Figure.new()
	fig.rotation_degrees = Vector3(0.0, -yaw_deg, 0.0)
	vp.add_child(fig)

	# 正交相机：1 像素 = FIG_H / height_px 米。相机中心对准画布中心，脚底落在 foot_px。
	var m_per_px: float = Figure.FIG_H / float(height_px)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.size = float(vp_h) * m_per_px
	var cx: float = (float(vp_w) * 0.5 - float(foot_px.x)) * m_per_px
	var cy: float = (float(vp_h) * 0.5 - float(foot_px.y)) * -m_per_px
	cam.position = Vector3(cx, cy, 10.0)
	cam.near = 0.1
	cam.far = 30.0
	vp.add_child(cam)

	sil = ShaderMaterial.new()
	sil.shader = SIL_SHADER
	sprite = Sprite2D.new()
	sprite.texture = vp.get_texture()
	sprite.centered = false
	sprite.position = -Vector2(foot_px)
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite.material = sil
	add_child(sprite)

	_thread_layer = Node2D.new()
	_thread_layer.draw.connect(_draw_thread)
	add_child(_thread_layer)


func set_shader(param: String, value: Variant) -> void:
	sil.set_shader_parameter(param, value)


func pose(anim: String, t: int) -> void:
	fig.pose(anim, t)
	_thread_layer.queue_redraw()


## 3D 点 → 本节点坐标系里的整数像素
func _to_px(p: Vector3) -> Vector2i:
	var v: Vector2 = cam.unproject_position(p)
	return Vector2i(int(floor(v.x)), int(floor(v.y))) - foot_px


func _draw_thread() -> void:
	if not thread_enabled:
		return
	# 引线：右肘断处 → 刀柄。自己做 Bresenham 光栅化，保证严格 1px、无抗锯齿。
	var a: Vector2i = _to_px(fig.elbow_r.global_position)
	var b: Vector2i = _to_px(fig.hilt.global_position + fig.hilt.global_transform.basis.y * 0.07)
	# 拉紧时不下垂，绷成直线
	var sag: float = 0.0 if thread_flash else thread_sag_px
	var mid: Vector2 = (Vector2(a) + Vector2(b)) * 0.5 + Vector2(0.0, sag)
	var pts: Array[Vector2i] = []
	var steps: int = 6
	for i: int in range(steps + 1):
		var t: float = float(i) / float(steps)
		var q: Vector2 = Vector2(a).lerp(mid, t).lerp(mid.lerp(Vector2(b), t), t)
		pts.append(Vector2i(int(round(q.x)), int(round(q.y))))
	var seen: Dictionary = {}
	for i: int in range(pts.size() - 1):
		for p: Vector2i in _bresenham(pts[i], pts[i + 1]):
			if not seen.has(p):
				seen[p] = true
				_thread_layer.draw_rect(Rect2(Vector2(p), Vector2.ONE), thread_flash_color if thread_flash else thread_color)


static func _bresenham(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var dx: int = absi(b.x - a.x)
	var dy: int = -absi(b.y - a.y)
	var sx: int = 1 if a.x < b.x else -1
	var sy: int = 1 if a.y < b.y else -1
	var err: int = dx + dy
	var p: Vector2i = a
	while true:
		out.append(p)
		if p == b:
			break
		var e2: int = err * 2
		if e2 >= dy:
			err += dy
			p.x += sx
		if e2 <= dx:
			err += dx
			p.y += sy
	return out
