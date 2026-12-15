extends Node
## 3D 转像素冒烟测试（只验证管线，不是美术产出）。
## 参数（放在 -- 之后）：--glb 路径 --out 目录 [--res 64] [--frames 8] [--src-fps 24]
## res 仅为测试值，不锁死 docs/08 第 8 节 [待定] 参数。

var glb_path: String = ""
var out_dir: String = ""
var res: int = 64
var frames: int = 8
var src_fps: float = 24.0


func _parse_args() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = 0
	while i < a.size() - 1:
		match a[i]:
			"--glb": glb_path = a[i + 1]
			"--out": out_dir = a[i + 1]
			"--res": res = int(a[i + 1])
			"--frames": frames = int(a[i + 1])
			"--src-fps": src_fps = float(a[i + 1])
		i += 1


func _fail(msg: String) -> void:
	printerr("[smoke] FAIL: ", msg)
	get_tree().quit(1)


func _ready() -> void:
	_parse_args()
	if glb_path == "" or out_dir == "":
		_fail("需要 --glb 和 --out")
		return
	DirAccess.make_dir_recursive_absolute(out_dir)

	var doc: GLTFDocument = GLTFDocument.new()
	var state: GLTFState = GLTFState.new()
	if doc.append_from_file(glb_path, state) != OK:
		_fail("读不了 GLB: " + glb_path)
		return
	var model: Node3D = doc.generate_scene(state) as Node3D

	# 低分辨率 SubViewport：真正的“像素画布”
	var vp: SubViewport = SubViewport.new()
	vp.size = Vector2i(res, res)
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_DISABLED
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(vp)
	vp.add_child(model)

	var cam: Camera3D = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 2.0
	cam.position = Vector3(4.0, 0.9, 0.0)  # glTF Y-up：侧视
	cam.rotation_degrees = Vector3(0.0, 90.0, 0.0)
	vp.add_child(cam)
	var sun: DirectionalLight3D = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50.0, 60.0, 0.0)
	vp.add_child(sun)

	# 放大显示时用最近邻（Nearest）
	var view: TextureRect = TextureRect.new()
	view.texture = vp.get_texture()
	view.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	view.stretch_mode = TextureRect.STRETCH_SCALE
	view.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(view)

	var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
	var ap: AnimationPlayer = null
	var anim_name: String = ""
	if players.size() > 0:
		ap = players[0] as AnimationPlayer
		anim_name = ap.get_animation_list()[0]
		ap.play(anim_name)
		ap.pause()
	print("[smoke] godot ", Engine.get_version_info()["string"], " renderer=",
		RenderingServer.get_video_adapter_name(), " anim=", anim_name)

	for f: int in range(frames):
		if ap != null:
			# 按源动画的帧率逐帧取样（Blender 第 1 帧对应 t=0），不插值到中间帧
			ap.seek(float(f) / src_fps, true)
		# 骨骼蒙皮在下一帧才生效：多等几帧再截，避免截到上一个姿势
		for _w: int in range(3):
			await RenderingServer.frame_post_draw
		var img: Image = vp.get_texture().get_image()
		img.save_png(out_dir.path_join("godot_%04d.png" % (f + 1)))
	print("[smoke] OK frames=", frames, " res=", res, " -> ", out_dir)
	get_tree().quit(0)
