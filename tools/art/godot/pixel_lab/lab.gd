extends Node2D
## 《烛城》3D 转像素测试场（第 0 阶段）。
## 所有标 [待定] 的参数都对应 docs/08 第 8 节，这里只是可调变量，不代表已拍板。
##
## 交互（窗口里）：
##   1 = 高度对照（三人不同像素高度）  2 = 引线颜色对照（三人不同引线色）
##   S = 切换场景（雨巷 / 修锁铺）     A = 切换动作（待机 / 跑 / 挥刀）
##   R = 边缘光开关  O = 外描边开关  T = 引线开关  M = 跑动时整体平移（测抖动）
##   空格 = 暂停
## 截图（命令行，云端/CI 用）：godot --path . -- --capture 输出目录

const PixelActor: GDScript = preload("res://pixel_actor.gd")
const Backdrop: GDScript = preload("res://backdrop.gd")
const Pal: GDScript = preload("res://palette.gd")
const Figure: GDScript = preload("res://figure.gd")

@export_group("角色像素高度（08 §8-1，用户 2026-12-14 定 60px；三档只用于对照）")
@export var compare_heights: Array[int] = [56, 60, 64]
@export var thread_test_height: int = 60

@export_group("活扣引线（08 §8-2，用户 2026-12-14 定黑色；其余仅对照）")
@export var thread_default: String = "黑"
@export var thread_names: Array[String] = ["黑", "暗红", "素麻"]
@export var thread_sag_px: float = 2.0
## 平时黑色，挥刀拉紧的瞬间闪亮（用户 2026-12-14 定）。哪几个挥刀姿势算“拉紧”、闪几拍都可调。
@export var thread_flash_color: Color = Color(0.93, 0.91, 0.85)   # V≈9.1，只占几个像素
@export var thread_flash_poses: Array[int] = [4, 5]               # 下劈后段 + 命中帧
@export var thread_flash_max_beats: int = 3                      # 命中停顿里最多闪几拍（之后回黑）

@export_group("边缘光 / 描边（像素空间按轮廓生成）")
@export var rim_enabled: bool = true
@export var rim_dir: Vector2i = Vector2i(1, -1)
@export var rim_diagonal: bool = false
@export var rim_on_sword: bool = false
@export var rim_color_alley: Color = Color(0.80, 0.80, 0.78)   # V≈8（08: 7.5–8.8）
@export var rim_color_shop: Color = Color(0.86, 0.77, 0.62)    # 暖灰，V≈7.9
@export var outline_enabled: bool = false
@export var outline_color: Color = Color(0.0, 0.0, 0.0)

@export_group("身体明度（08 §2.1 裸影主体 V 0.2–0.8）")
@export var ink_shadow: Color = Color(0.030, 0.032, 0.040)
@export var ink_lit: Color = Color(0.070, 0.074, 0.090)
@export var sword_color: Color = Color(0.14, 0.145, 0.16)
@export var toon_split: float = 0.25
@export var light_world: Vector3 = Vector3(0.55, 0.75, 0.35)

@export_group("动画")
@export var anim_fps: float = 12.0        # 08 §7.2：12–15 fps 跳帧
@export var hit_stop_frames: int = 3      # 打击帧额外停顿的姿势数
@export var yaw_deg: float = 22.0
@export var chest_hole_radius: float = 0.085
@export var run_move_px: int = 0          # 每个姿势平移多少像素（M 键切 0/4）

var layout: String = "heights"
var scene_name: String = "alley"
var anim: String = "run"
var paused: bool = false

var backdrop: Node2D
var actors: Array[Node2D] = []
var _seq: Array[int] = []
var _seq_i: int = 0
var _accum: float = 0.0
var _base_x: Array[int] = []


func _ready() -> void:
	RenderingServer.set_default_clear_color(Color.BLACK)
	backdrop = Backdrop.new()
	add_child(backdrop)
	_build_layout()
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var ti: int = args.find("--threads")
	if ti >= 0 and ti + 1 < args.size():
		thread_names.assign(args[ti + 1].split(","))
	var ci: int = args.find("--capture")
	if ci >= 0 and ci + 1 < args.size():
		_capture(args[ci + 1])


func _build_layout() -> void:
	for a: Node2D in actors:
		a.queue_free()
	actors.clear()
	_base_x.clear()
	var xs: Array[int] = [170, 320, 470]
	for i: int in range(3):
		var h: int = compare_heights[i] if layout == "heights" else thread_test_height
		var a: Node2D = PixelActor.new(h)
		a.yaw_deg = yaw_deg
		a.thread_sag_px = thread_sag_px
		a.thread_flash_color = thread_flash_color
		var tn: String = thread_names[i] if layout == "threads" else thread_default
		var tc: Color = Pal.THREAD_CANDIDATES[tn]
		a.thread_color = tc
		a.position = Vector2(xs[i], Backdrop.GROUND_Y)
		add_child(a)
		actors.append(a)
		_base_x.append(xs[i])
	_apply_style()
	_set_anim(anim)


func _apply_style() -> void:
	backdrop.set_scene(scene_name)
	var rim: Color = rim_color_shop if scene_name == "shop" else rim_color_alley
	for a: Node2D in actors:
		a.set_shader("rim_enabled", rim_enabled)
		a.set_shader("rim_dir", rim_dir)
		a.set_shader("rim_diagonal", rim_diagonal)
		a.set_shader("rim_on_sword", rim_on_sword)
		a.set_shader("rim_color", rim)
		a.set_shader("outline_enabled", outline_enabled)
		a.set_shader("outline_color", outline_color)
		a.set_shader("ink_shadow", ink_shadow)
		a.set_shader("ink_lit", ink_lit)
		a.set_shader("sword_color", sword_color)
		a.fig.set_light(light_world, toon_split)
		a.fig.set_chest_hole_radius(chest_hole_radius)


## 把动画展开成逐姿势序列（含打击帧停顿）
func _sequence(name: String) -> Array[int]:
	var s: Array[int] = []
	match name:
		"idle":
			for t: int in range(Figure.IDLE_POSES):
				s.append(t)
				s.append(t)   # 待机更慢：每个姿势占两拍
		"run":
			for t: int in range(Figure.RUN_POSES):
				s.append(t)
		"swing":
			for t: int in range(Figure.SWING_POSES):
				s.append(t)
				if t == Figure.SWING_HIT:
					for _k: int in range(hit_stop_frames):
						s.append(t)
	return s


func _set_anim(name: String) -> void:
	anim = name
	_seq = _sequence(name)
	_seq_i = 0
	_show(_seq[0])


func _flash_at(seq_i: int) -> bool:
	if anim != "swing" or _seq.is_empty():
		return false
	var i: int = seq_i % _seq.size()
	if not thread_flash_poses.has(_seq[i]):
		return false
	# 往前数连续“拉紧”了几拍，超过上限就回黑（避免命中停顿时一直亮）
	var beats: int = 0
	while i >= 0 and thread_flash_poses.has(_seq[i]):
		beats += 1
		i -= 1
	return beats <= thread_flash_max_beats


func _show(t: int) -> void:
	var flash: bool = _flash_at(_seq_i)
	for i: int in range(actors.size()):
		var a: Node2D = actors[i]
		a.thread_flash = flash
		a.pose(anim, t)
		if anim == "run" and run_move_px != 0:
			var x: int = _base_x[i] + ((_seq_i * run_move_px) % 120) - 60
			a.position = Vector2(x, Backdrop.GROUND_Y)
		else:
			a.position = Vector2(_base_x[i], Backdrop.GROUND_Y)


func _process(delta: float) -> void:
	if paused or _seq.is_empty():
		return
	_accum += delta
	var step: float = 1.0 / anim_fps
	while _accum >= step:
		_accum -= step
		_seq_i = (_seq_i + 1) % _seq.size()
		_show(_seq[_seq_i])


func _unhandled_input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	if k == null or not k.pressed or k.echo:
		return
	match k.keycode:
		KEY_1:
			layout = "heights"
			_build_layout()
		KEY_2:
			layout = "threads"
			_build_layout()
		KEY_S:
			scene_name = "shop" if scene_name == "alley" else "alley"
			_apply_style()
		KEY_A:
			var names: Array[String] = ["idle", "run", "swing"]
			_set_anim(names[(names.find(anim) + 1) % names.size()])
		KEY_R:
			rim_enabled = not rim_enabled
			_apply_style()
		KEY_O:
			outline_enabled = not outline_enabled
			_apply_style()
		KEY_T:
			for a: Node2D in actors:
				a.thread_enabled = not a.thread_enabled
				a.pose(anim, _seq[_seq_i])
		KEY_M:
			run_move_px = 4 if run_move_px == 0 else 0
		KEY_SPACE:
			paused = not paused


# ---------------- 截图模式 ----------------

func _snap(path: String) -> void:
	for _w: int in range(3):
		await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(path)


func _capture(out: String) -> void:
	paused = true
	DirAccess.make_dir_recursive_absolute(out)
	print("[lab] godot ", Engine.get_version_info()["string"], " -> ", out)
	var stills: Array[Array] = [["idle", 0], ["run", 1], ["run", 5], ["swing", 2], ["swing", Figure.SWING_HIT]]
	for lay: String in ["heights", "threads"]:
		layout = lay
		for sc: String in ["alley", "shop"]:
			scene_name = sc
			_build_layout()
			await get_tree().process_frame
			for st: Array in stills:
				anim = str(st[0])
				_seq = _sequence(anim)
				_seq_i = _seq.find(int(st[1]))
				_show(int(st[1]))
				await _snap(out.path_join("%s_%s_%s%d.png" % [lay, sc, anim, int(st[1])]))
			# 动图序列：跑（整体平移，测抖动）+ 挥刀（含打击停顿）
			var n: int = 0
			for an: String in ["run", "swing"]:
				anim = an
				_seq = _sequence(an)
				run_move_px = 4
				var reps: int = 2 if an == "run" else 1
				for r: int in range(reps):
					for i: int in range(_seq.size()):
						_seq_i = i + r * _seq.size()
						_show(_seq[i])
						await _snap(out.path_join("seq_%s_%s_%03d.png" % [lay, sc, n]))
						n += 1
			run_move_px = 0
	print("[lab] OK")
	get_tree().quit(0)
