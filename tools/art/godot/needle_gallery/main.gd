extends Node3D
## 装上长廊看一眼。没有显卡也能跑，慢一点：
##   godot --path . -- --shot 图=a.png --shot 侧12=b.png --shot 转0.4=c.png [--fine | --msaa] [--still]
## 镜头：图 = 进门看到的；侧12 = 侧面、对着 12 米处；转0.4 = 转镜头转到四成。--still：没有风，和做细版对照时用。
## 去锯齿二选一：--fine 按两倍大小画再缩回来，没显卡时用；--msaa 用引擎自带的 4×，有显卡才能开，没显卡会卡死。
## 不带 --shot 就开窗口自己看：左右键走，空格从头再转一遍镜头。
## 录一段：godot --path . --resolution 1280x720 --fixed-fps 30 --write-movie a.avi -- --walk（自己从头跑到尾，跑完就关）

const RUN := 7.5        ## 跑多快，一秒几米
const LOOK := 1.0        ## 进门先停几秒，看清图上的角度
const TURN := 2.6        ## 转镜头几秒

var gallery := NeedleGallery.new()
var cam := Camera3D.new()
var x := NeedleGallery.SIDE_FROM
var clock := 0.0
var walk := false


func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var began := Time.get_ticks_msec()
	add_child(gallery)
	gallery.open("res://stage", "针廊_轻量.glb")
	add_child(cam)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.86, 0.88, 0.94)
	world.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	add_child(world)
	gallery.aim(cam)
	print("装载 %d 毫秒" % (Time.get_ticks_msec() - began))
	if a.has("--msaa"):
		get_viewport().msaa_3d = Viewport.MSAA_4X
	if a.has("--still"):
		gallery.wind = 0.0
	walk = a.has("--walk")
	if not a.has("--shot"):
		return
	set_process(false)
	if a.has("--fine"):
		get_window().size *= 2
		get_window().content_scale_size = get_window().size
	for i in a.size():
		if a[i] == "--shot":
			await _shoot(a[i + 1].get_slice("=", 0), a[i + 1].get_slice("=", 1), a.has("--fine"))
	get_tree().quit()


func _shoot(view: String, path: String, fine: bool) -> void:
	gallery.swing = 0.0 if view == "图" else 1.0
	if view.begins_with("转"):
		gallery.swing = float(view.substr(1))
	gallery.aim(cam, float(view.substr(1)) if view.begins_with("侧") else x)
	for i in 3:
		await RenderingServer.frame_post_draw
	var shot := get_viewport().get_texture().get_image()
	if fine:
		shot.shrink_x2()
	shot.save_png(path)
	print("%s：一帧 %d 个三角面，%d 次绘制；贴图 %.0f MB，网格 %.0f MB" % [view,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0])


func _process(dt: float) -> void:
	clock += dt
	if Input.is_action_just_pressed("ui_accept"):
		clock = 0.0
		x = NeedleGallery.SIDE_FROM
	gallery.swing = clampf((clock - LOOK) / TURN, 0.0, 1.0)
	if gallery.swing >= 1.0:
		x = clampf(x + (1.0 if walk else Input.get_axis("ui_left", "ui_right")) * RUN * dt, NeedleGallery.SIDE_FROM, NeedleGallery.SIDE_TO)
		if walk and x >= NeedleGallery.SIDE_TO:
			get_tree().quit()
	gallery.aim(cam, x)
