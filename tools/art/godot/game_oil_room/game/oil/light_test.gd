extends Node
## 云端量残烛的烛光用（要真渲染：xvfb + --fixed-fps 30）：
##   godot --path . --rendering-driver opengl3 --fixed-fps 30 -- --lighttest 目录
## 直接进残亭，把主角放到几个固定位置站好，每处存：
##   <位置>.png             正常画面（带雨）
##   <位置>_量_全.png        关雨（量数用，免得雨丝搅进来）
##   <位置>_量_无人.png      关雨、不画主角，残烛照旧（量主角背后的明度）
##   <位置>_量_无烛.png      关雨、不画主角、残烛全关（应该和放蜡烛以前的画面一模一样）
##   <位置>_量_只烛光.png    关雨、不画主角、不画蜡烛和火苗，只留照到石头上的光
## 正式玩的时候不会加载这个脚本。放蜡烛以前的版本也能用同一份脚本跑（没有残烛就五张都一样）。

const SPOTS: Array = [
	["1_刚进门", -9.0],
	["2_墙洞前", -7.9],
	["3_破檐下", -6.9],
	["4_走到亮处前", -5.5],
	["5_参考图取景", -2.0],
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


func _set_vis(oil: Node, hero_on: bool, rain_on: bool, candles: bool, sprites: bool = true) -> void:
	for n: CanvasItem in [oil.hero, oil.hero_refl, oil.slash]:
		n.visible = hero_on and (n != oil.slash)
	oil.set_rain(rain_on)
	if oil.has_method("set_candles"):
		oil.set_candles(candles, sprites)


func _shoot(oil: Node, name: String) -> void:
	_busy = true
	await _snap(name)
	oil.process_mode = Node.PROCESS_MODE_DISABLED          # 停住摆位和烛火的晃动，下面几张只改显隐
	_set_vis(oil, true, false, true)
	await get_tree().process_frame
	await _snap(name + "_量_全")
	_set_vis(oil, false, false, true)
	await get_tree().process_frame
	await _snap(name + "_量_无人")
	_set_vis(oil, false, false, false)
	await get_tree().process_frame
	await _snap(name + "_量_无烛")             # 雾板跟着时间飘，第几帧拍要和放蜡烛以前那版一样才能逐像素比
	_set_vis(oil, false, false, true, false)
	await get_tree().process_frame
	await _snap(name + "_量_只烛光")
	_set_vis(oil, true, true, true)
	oil.process_mode = Node.PROCESS_MODE_INHERIT
	print("[lighttest] %s  主角 x=%.2f 米  推近 %.2f" % [name, oil.hero_x, oil.zoom_t])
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
