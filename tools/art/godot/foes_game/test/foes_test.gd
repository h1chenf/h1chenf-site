extends Node
## 云端看新怪和接出来的两屏用（要真渲染：xvfb + --fixed-fps 30），不进用户工程：
##   main.gd 里加三行（见 README）后  godot --path . --fixed-fps 30 -- --foestest 目录 [模式]
## 模式：
##   walk          从鹤身后一路走到第二屏尽头，沿途存图（看镜头卷、接缝、画面）
##   fight 怪名    把主角放到这只怪面前，让怪打几轮（主角不动 / 偶尔架刀），按时间存图
##   all           每只怪各站一张，全在开打状态
##   show          一只一只轮流叫醒（别的怪不动），主角站它左边 3 米不还手、血一直补满，每只存 4 张（挑出手那张做总览）

var main: Node = null
var dir: String = ""
var mode: String = "walk"
var arg2: String = ""
var _t: float = 0.0
var _step: int = 0
var _st: float = 0.0
var _shots: Array = []
var _n: int = 0
var _marks: Array = []


func _log(s: String) -> void:
	print("[foestest] ", s)


func _m2px(m: float) -> float:
	return 4700.0 + (m + 9.4) * 34.285714


func _snap(name: String) -> void:
	_n += 1
	var nm: String = "%02d_%s" % [_n, name]
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(dir.path_join(nm + ".png"))
	var oil: Node = main.room.oil if main.room != null else null
	var s: String = "%s 主角 x=%.2f 镜头 x=%.2f 推近 %.2f" % [nm, oil.hero_x, oil.cam_x, oil.zoom_t] if oil != null else nm
	for f: Node2D in oil.foes:
		s += "  %s:%s/%s hp=%.1f x=%.2f" % [f.foe_name, f.state, f.clip, f.hp, f.oil_x()]
	s += "  主角血 %s" % str(main.player.get("hp"))
	_log(s)


func _next(shots: Array = []) -> void:
	_step += 1
	_st = 0.0
	_shots = shots.duplicate()


func _place(m: float) -> void:
	var p: CharacterBody2D = main.player
	p.position = Vector2(_m2px(m), 329)
	p.velocity = Vector2.ZERO
	main.room.oil.snap_to_player()


func _physics_process(delta: float) -> void:
	_t += delta
	_st += delta
	var p: CharacterBody2D = main.player
	while not _shots.is_empty() and _st >= float(_shots[0][0]):
		var s: Array = _shots.pop_front()
		_snap(str(s[1]))
	if _step == 0:
		if main.state != "play":
			return
		p.use_ai_axis = true
		p.ai_run = false
		p.ai_axis = 0.0
		main._enter_room("canting")
		p.position = Vector2(4720, 329)
		p.velocity = Vector2.ZERO
		main._place_camera(true)
		main.enemy.passive = true
		_step = 1
		_st = 0.0
		return
	if _step == 1:
		if _st < 1.4:
			return
		match mode:
			"walk":
				for f: Node2D in main.room.foes:
					f.passive = true
				_place(2.4)
				p.ai_axis = 1.0
				p.ai_run = true
				var shots: Array = []
				for k: int in 16:
					shots.append([0.15 + k * 0.42, "走_%02d" % k])
				_next(shots)
			"fight":
				var tgt: Node2D = null
				for f: Node2D in main.room.foes:
					if f.foe_name == arg2:
						tgt = f
					else:
						f.passive = true
				if tgt == null:
					_log("没有这只怪：" + arg2)
					get_tree().quit(1)
					return
				_place(tgt.oil_x() - 3.2)
				p.ai_axis = 0.0
				var shots: Array = []
				for k: int in 40:
					shots.append([0.4 + k * 0.25, "%s_%02d" % [arg2, k]])
				_next(shots)
			"all":
				var shots: Array = []
				var k: int = 0
				for f: Node2D in main.room.foes:
					shots.append([0.6 + k * 1.2, "站_%s" % f.foe_name])
					_marks.append(f)
					k += 1
				_next(shots)
			"show":
				var shots: Array = []
				var k: int = 0
				for f: Node2D in main.room.foes:
					f.passive = true
					for j: int in 4:
						shots.append([0.9 + k * 3.0 + j * 0.5, "秀_%s_%d" % [f.foe_name, j]])
					_marks.append(f)
					k += 1
				_next(shots)
		return
	if mode == "show" and _step == 2:
		p.set("hp", 3)
		var i: int = int(_st / 3.0)
		if i >= 0 and i < _marks.size():
			var f: Node2D = _marks[i]
			if f.passive:
				for g: Node2D in _marks:
					g.passive = true
				f.passive = false
				_place(f.oil_x() - 3.0)
	if mode == "all" and _step == 2:
		var i: int = int((_st - 0.1) / 1.2)
		if i >= 0 and i < _marks.size():
			var f: Node2D = _marks[i]
			if absf(main.room.oil.hero_x - (f.oil_x() - 3.0)) > 0.1:
				_place(f.oil_x() - 3.0)
	if mode == "walk" and _step == 2 and main.room.oil.hero_x > 26.5:
		p.ai_axis = 0.0
	if _step == 2 and _shots.is_empty():
		_log("完")
		get_tree().quit(0)
