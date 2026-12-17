extends Node
## 云端量“跟着主角的光”用（要真渲染：xvfb + --fixed-fps 30）：
##   godot --path . --rendering-driver opengl3 --fixed-fps 30 -- --lighttest 目录
## 直接进残亭，把主角放到几个固定位置站好，每处存：
##   <位置>.png             正常画面（带雨）
##   <位置>_量_全.png        关雨（量数用，免得雨丝搅进来）
##   <位置>_量_无人.png      关雨、不画主角，光照旧（量主角背后的明度）
##   <位置>_量_只石面.png    关雨、不画主角、只留石面接光（身后那团加上去的光关掉）
##   <位置>_量_无光.png      关雨、不画主角、关光（应该和加光以前的画面一模一样）
## 正式玩的时候不会加载这个脚本。

const SPOTS: Array = [
	["1_进门黑墙前", -8.6],
	["2_左柱前", -7.4],
	["3_亮雾前", -5.2],
	["4_参考图取景", -2.0],
]

var main: Node = null
var dir: String = ""
var _i: int = -1
var _st: float = 0.0
var _busy: bool = false


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(dir)


func _snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(dir.path_join(name + ".png"))


func _set_vis(oil: Node, hero_on: bool, rain_on: bool, light_on: bool, surf_on: bool = true) -> void:
	for n: CanvasItem in [oil.hero, oil.hero_refl, oil.slash]:
		n.visible = hero_on and (n != oil.slash)
	oil.set_rain(rain_on)
	if "light" in oil and oil.light != null:
		oil.light.visible = light_on
	if "_near_mat" in oil and oil._near_mat != null:
		if _gain < 0.0:
			_gain = float(oil._near_mat.get_shader_parameter("light_gain"))
		oil._near_mat.set_shader_parameter("light_gain", _gain if surf_on else 0.0)


var _gain: float = -1.0                   # 石面接光现在的强度（关之前记下，拍完放回）


func _shoot(oil: Node, name: String) -> void:
	_busy = true
	_gain = -1.0
	await _snap(name)
	oil.process_mode = Node.PROCESS_MODE_DISABLED          # 停住摆位，下面几张只改显隐
	_set_vis(oil, true, false, true)
	await get_tree().process_frame
	await _snap(name + "_量_全")
	_set_vis(oil, false, false, true)
	await get_tree().process_frame
	await _snap(name + "_量_无人")
	_set_vis(oil, false, false, false, false)
	await get_tree().process_frame
	await _snap(name + "_量_无光")             # 先拍这张：雾板跟着时间飘，第几帧拍要和改前那版一样才能逐像素比
	_set_vis(oil, false, false, false, true)
	await get_tree().process_frame
	await _snap(name + "_量_只石面")
	_set_vis(oil, true, true, true, true)
	oil.process_mode = Node.PROCESS_MODE_INHERIT
	var line: String = "%s  主角 x=%.2f 米  推近 %.2f" % [name, oil.hero_x, oil.zoom_t]
	if "bg_v" in oil:
		line += "  背后 V %.2f  提亮 %.2f 档" % [oil.bg_v, oil.light_dv]
	print("[lighttest] ", line)
	_busy = false


func _physics_process(delta: float) -> void:
	if _busy:
		return
	_st += delta
	var p: CharacterBody2D = main.player
	if _i < 0:
		if main.state != "play":
			return
		p.use_ai_axis = true
		p.ai_run = false
		p.ai_axis = 0.0
		main._enter_room("canting")
		_i = 0
		_st = 0.0
		_place(p)
		return
	if _st > 1.2:
		_next_spot()


func _next_spot() -> void:
	_busy = true
	var oil: Node = main.room.oil
	await _shoot(oil, str(SPOTS[_i][0]))
	_busy = true
	_i += 1
	_st = 0.0
	if _i >= SPOTS.size():
		print("[lighttest] 完")
		get_tree().quit(0)
		return
	_place(main.player)
	_busy = false


func _place(p: CharacterBody2D) -> void:
	var x_m: float = float(SPOTS[_i][1])
	p.position = Vector2(4700.0 + (x_m + 9.4) * 34.285714, 329)
	p.velocity = Vector2.ZERO
	p._set_facing(1)
	main._place_camera(true)
