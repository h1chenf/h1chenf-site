extends Node
## 云端看濡墨鹤在残亭里的样子（要真渲染：xvfb + --fixed-fps 30），不装进用户的工程：
##   放到工程的 oil/crane_test.gd，main.gd 里加 --cranetest 那几行（见 ../README.md），然后
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --rendering-driver opengl3 --fixed-fps 30 -- --cranetest 目录
## 直接进残亭，主角站在鹤前面，鹤设成 passive（自己不出招），按表一段一段放动作，每段按时间存图。

var main: Node = null
var dir: String = ""
var _t: float = 0.0
var _st: float = 0.0
var _i: int = -1
var _n: int = 0
var _shots: Array = []
var _ready_t: float = -1.0

# [段名, 状态, 存图的秒数...]（秒 = 这段开始以后）
const PLAN: Array = [
	["idle", "idle", 0.1],
	["hide", "idle", 0.1],                  # 同一镜头藏掉鹤再拍：和上一张相减量鹤的明度
	["dianmo", "dianmo", 0.78, 1.25],       # 0.78 金芒
	["hide2", "idle", 0.1],
	["hit", "hit", 0.05, 0.2, 0.45],        # 墨珠
	["xuanzhen_up", "up", 0.9, 1.5, 2.0],
	["strike", "strike", 0.12, 0.25, 0.5, 0.75, 1.0, 1.3, 1.7],   # 檐影甩墨 → 落地 → 竖针
	["edge", "idle", 0.4],                  # 鹤退到最右，看右边石台
	["edge_tuobi", "tuobi", 1.4],
	["edge_hang", "hang", 0.5],
	["death", "death", 0.05, 0.15, 0.3, 0.6, 2.5],   # 斩颈刀光、化墨
	["wall", "idle", 3.0],                  # 主角往右走到撞墙
]


func _log(s: String) -> void:
	print("[cranetest] ", s)


func _snap(name: String) -> void:
	_n += 1
	var nm: String = "%02d_%s" % [_n, name]
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(dir.path_join(nm + ".png"))
	var c: Node2D = main.room.oil.crane_target
	_log("%s  鹤 %s 第 %d 帧 x=%.2f 朝 %d  主角 x=%.2f 推近 %.2f" % [nm, c.clip, c.frame, c.oil_x(), c.facing, main.room.oil.hero_x, main.room.oil.zoom_t])


func _physics_process(delta: float) -> void:
	_t += delta
	_st += delta
	var p: CharacterBody2D = main.player
	if main.state != "play":
		return
	if main.room_id != "canting":
		p.use_ai_axis = true
		p.ai_run = false
		main._enter_room("canting")
		p.position = Vector2(4700 + (9.4 - 1.6) * 34.285714, 329)
		p.velocity = Vector2.ZERO
		p.ai_axis = 0.0
		main._place_camera(true)
		main.room.oil.snap_to_player()
		return
	p.hp = 4
	var c: Node2D = main.room.oil.crane_target
	if _ready_t < 0.0:
		c.passive = true
		p._set_facing(1)
		_ready_t = _t
		_st = 0.0
		return
	while not _shots.is_empty() and _st >= float(_shots[0][0]):
		var s: Array = _shots.pop_front()
		_snap(str(s[1]))
	var dur: float = 0.0
	if _i >= 0 and _i < PLAN.size():
		var e: Array = PLAN[_i]
		dur = float(e[e.size() - 1]) + 0.1
	if _i < 0 and _st > 1.5 or (_i >= 0 and _st > dur and _shots.is_empty()):
		_i += 1
		if _i >= PLAN.size():
			_log("完")
			get_tree().quit(0)
			return
		var e2: Array = PLAN[_i]
		var no_crane: bool = str(e2[0]).begins_with("hide")
		main.room.oil.crane_view.visible = not no_crane
		main.room.oil.crane_view.front.visible = not no_crane
		if str(e2[0]) == "death":
			c._execute(1)
		elif no_crane:
			pass                     # 同一镜头把鹤整个藏掉再拍一张：拿来跟有鹤的那张相减，量鹤自己的明度和它背后的底
		elif str(e2[0]) == "wall":
			# 主角一直往右走到撞墙：看墙是不是正好在右边石台前（鹤还在的话先退到最左让开）
			if not c.is_dead():
				c.px = c._m2px(c.arena_min_m)
				c._play("idle", "idle")
			p.ai_axis = 1.0
		elif str(e2[0]).begins_with("edge"):
			# 鹤退到最右（arena_max），主角站在它前面 2 米：看右边石台前站不站得下
			c.px = c._m2px(c.arena_max_m)
			p.position.x = c.px - 2.0 * 34.285714
			main._place_camera(true)
			var nm2: String = str(e2[0]).trim_prefix("edge").trim_prefix("_")
			if nm2 == "":
				nm2 = "idle"
			c._play(nm2, str(e2[1]))
			if nm2 == "hang":
				c._state_t = -99.0
		elif str(e2[0]) == "strike":
			c._aim_px0 = c.px
			c._aim_dx = 0.0
			c._play("strike", "strike")
		elif str(e2[0]) == "hit":
			c._hit_part("neck", 1.0, 1, false)
		else:
			c._play(str(e2[0]), str(e2[1]))
		if str(e2[0]) == "idle_shaky":
			c.stagger = 0.9
		_st = 0.0
		_shots = []
		for k: int in range(2, e2.size()):
			_shots.append([float(e2[k]), "%s_%.2f" % [e2[0], float(e2[k])]])
	if _t > 200.0:
		_log("超时")
		get_tree().quit(1)
