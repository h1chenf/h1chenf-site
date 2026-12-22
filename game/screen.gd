extends Node
## 12-17 画面外框：游戏（main.tscn）画在一块原尺寸的画布上，这里再把画布按比例铺满窗口。
##   像素房间：画布 640×360，锐利放大（像素格里面是实色，只在格子交界处 1 个屏幕像素内过渡），
##             所以窗口不是整数倍时也不会有的格子宽、有的格子窄；窗口正好是整数倍（1280×720、1920×1080、2560×1440）
##             时和最近点整数倍放大逐像素一样。
##   残亭（油画）：画布 1920×1080，平滑缩放（窗口比 1080 小时按面积平均缩小，不再“隔几个像素取一个”）。
##   两种房间用同一个框，一样大；只有窗口不是 16:9 时，上下或左右留同样的黑边。
## 以前是 project.godot 的 viewport + integer 让窗口直接整数倍放大 640×360：窗口不是整数倍时（比如编辑器里的 721×406）
## 只能放 1 倍、四周剩黑边，而残亭按比例铺满，两种房间不一样大。
## 画布尺寸由 main._set_oil_mode 切（它在画布里，get_viewport() 就是这块画布）；这里每帧照画布尺寸换缩放方式。
## project.godot 的主场景是这个；从 main.tscn 起的时候（F6 单独跑它、或编辑器里还记着旧主场景）main 一开始就换成这个场景（main._ready）。

const FitShader: Shader = preload("res://shaders/screen_fit.gdshader")
const MainScene: PackedScene = preload("res://main.tscn")
const PIXEL_W: int = 640                # 像素画布宽；比这宽的画布（残亭 1920）按油画平滑缩放

var canvas: SubViewport                 # 游戏画在这里
var view: TextureRect                   # 把画布贴到窗口上
var _mat: ShaderMaterial
var _last: Array = []                   # 上次排版时的 [窗口尺寸, 画布尺寸]，变了才重排


func _enter_tree() -> void:
	# 窗口本身不再缩放内容：根视口 = 窗口实际像素，缩放全在这里做
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS     # 游戏暂停时也照样转发按键、排版
	var root: Window = get_tree().root

	var bg: ColorRect = ColorRect.new()          # 窗口不是 16:9 时露出来的边：黑（和以前一样）
	bg.color = Color.BLACK
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)

	canvas = SubViewport.new()
	canvas.name = "Canvas"
	canvas.size = Vector2i(PIXEL_W, 360)
	canvas.process_mode = Node.PROCESS_MODE_PAUSABLE   # 游戏照原来的规矩暂停
	canvas.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	# 根视口的这些设置来自 project.godot（最近点取样等），子画布默认值不同，照抄过来，画面才和以前逐像素一样
	canvas.canvas_item_default_texture_filter = root.canvas_item_default_texture_filter
	canvas.canvas_item_default_texture_repeat = root.canvas_item_default_texture_repeat
	canvas.snap_2d_transforms_to_pixel = root.snap_2d_transforms_to_pixel
	canvas.snap_2d_vertices_to_pixel = root.snap_2d_vertices_to_pixel
	canvas.msaa_2d = root.msaa_2d
	canvas.msaa_3d = root.msaa_3d
	canvas.screen_space_aa = root.screen_space_aa
	canvas.use_debanding = root.use_debanding
	canvas.use_hdr_2d = root.use_hdr_2d
	canvas.anisotropic_filtering_level = root.anisotropic_filtering_level
	canvas.mesh_lod_threshold = root.mesh_lod_threshold
	add_child(canvas)

	view = TextureRect.new()
	view.name = "View"
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	view.texture = canvas.get_texture()
	view.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR      # 锐利放大和平滑缩放都靠线性取样，见 screen_fit.gdshader
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_SCALE
	_mat = ShaderMaterial.new()
	_mat.shader = FitShader
	view.material = _mat
	add_child(view)

	canvas.add_child(MainScene.instantiate())
	_layout()


func _process(_delta: float) -> void:
	_layout()


## 窗口里放画面的框：按比例、居中、整像素。像素和油画两种画布都是 16:9，所以框一样大。
func fit_rect() -> Rect2i:
	var win: Vector2 = Vector2(get_tree().root.size)
	var src: Vector2 = Vector2(canvas.size)
	var s: float = minf(win.x / src.x, win.y / src.y)
	var sz: Vector2i = Vector2i((src * s).round()).clamp(Vector2i.ONE, Vector2i(win))
	var pos: Vector2i = (Vector2i(win) - sz) / 2
	return Rect2i(pos, sz)


func _layout() -> void:
	var key: Array = [get_tree().root.size, canvas.size]
	if key == _last:
		return
	_last = key
	var r: Rect2i = fit_rect()
	view.position = Vector2(r.position)
	view.size = Vector2(r.size)
	_mat.set_shader_parameter("src_size", Vector2(canvas.size))
	_mat.set_shader_parameter("dst_size", Vector2(r.size))
	_mat.set_shader_parameter("pixel_art", canvas.size.x <= PIXEL_W)


## 按键等交给画布里的游戏（SubViewport 不在容器里，不会自己收输入）。
## 动作键（Input.is_action_pressed）本来就是全局的，不经过这里。
func _input(e: InputEvent) -> void:
	if canvas != null:
		canvas.push_input(e)
