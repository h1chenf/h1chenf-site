extends Node
## 云端看过场和油画房间用（要真渲染：xvfb + --fixed-fps 30）：
##   godot --path . --fixed-fps 30 -- --oiltest 目录
## 从崖脚右头走出画面 → 雨雾过场 → 残亭（游戏镜头 → 推近）→ 砍三刀、架刀、影穿、跳 → 走回崖脚，沿途按时间存图（文件名带秒数）。
## 不改游戏状态以外的东西；正式玩的时候不会加载这个脚本。

const ArtCache: GDScript = preload("res://art_cache.gd")

var main: Node = null
var dir: String = ""
var _t: float = 0.0
var _step: int = 0
var _st: float = 0.0
var _shots: Array = []          # 还要存的 [秒, 名字]（相对这一步开始）
var _n: int = 0
var _did_combo: bool = false
var quick: bool = false         # 第二个参数写“残亭”：跳过崖脚和过场，直接进残亭（看画面用）


func _log(s: String) -> void:
	print("[oiltest] ", s)


func _snap(name: String) -> void:
	_n += 1
	var nm: String = "%02d_%s" % [_n, name]
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(dir.path_join(nm + ".png"))
	var oil: Node = main.room.oil if main.room != null else null
	_log("%s  房间 %s 状态 %s 遮罩 %.2f 主角 x=%.0f%s" % [nm, main.room_id, main.state, main.black.modulate.a, main.player.position.x,
		("  油画 x=%.2f 推近 %.2f 动作 %s" % [oil.hero_x, oil.zoom_t, oil._anim]) if oil != null else ""])


func _next(shots: Array = []) -> void:
	_step += 1
	_st = 0.0
	_shots = shots.duplicate()


func _physics_process(delta: float) -> void:
	_t += delta
	_st += delta
	var p: CharacterBody2D = main.player
	while not _shots.is_empty() and _st >= float(_shots[0][0]):
		var s: Array = _shots.pop_front()
		_snap(str(s[1]))
	match _step:
		0:
			if main.state == "play" and quick:
				p.use_ai_axis = true
				p.ai_run = false
				main._enter_room("canting")
				p.position = Vector2(4720, 329)
				p.velocity = Vector2.ZERO
				p.ai_axis = 1.0
				main._place_camera(true)
				_step = 3
				_next([[0.3, "油画_进门"], [2.0, "油画_往里走"], [3.3, "油画_推近中"]])
			elif main.state == "play":
				p.use_ai_axis = true
				p.ai_run = true
				p.position = Vector2(3250, 219)
				p.velocity = Vector2.ZERO
				p.ai_axis = 1.0
				_next()
		1:
			if main.room_id == "luobiying" and main.state == "play":
				main.enemy.passive = true
				p.ai_axis = 0.0
				if not ArtCache.busy():      # 走过来要十来秒，残亭的图早在后台解好了；这里是一下子挪过去的，等它解完再走
					p.position = Vector2(4520, 329)
					p.velocity = Vector2.ZERO
					p.ai_run = false
					p.ai_axis = 1.0
					_next([[0.5, "像素_崖脚右头"]])
		2:
			# 走到出口（4702）大约 2.7 秒；过场前后密一点存
			if main.state == "exit" and _shots.is_empty() and _st < 20.0:
				_next([[0.0, "出_遮罩开始"], [0.15, "出_遮罩一半"], [0.3, "出_快全雾"], [0.45, "全雾"]])
		3:
			# 全雾里要把图送上显存，送完才换房间，多久看机器，所以从换过去那一刻重新计时
			if main.room_id == "canting" and _shots.is_empty():
				_next([[0.2, "进_油画从雾里出来"], [0.45, "进_油画一半"], [0.75, "进_快清楚"], [1.25, "油画_进门"], [2.45, "油画_往里走"], [3.95, "油画_推近中"]])
		4:
			if main.room_id == "canting" and _st > (3.4 if quick else 4.05) and p.position.x > float(main.room.def.get("cap_x", main.room.def["x1"] - 12.0)):
				p.ai_axis = 0.0
				_next([[1.5, "油画_推到参考图取景"]])
		5:
			if _st > 1.6:
				p._set_facing(1)
				p.do_attack()
				_next([[0.12, "出刀_劈"]])
		6:
			if _st > 0.25 and _st < 1.6:
				p.do_attack()
			if _st > 0.3 and not _did_combo:
				_did_combo = true
				_shots = [[0.45, "出刀_撩"], [0.95, "出刀_力劈"]]
			if _st > 2.2:
				p.do_parry()
				_next([[0.06, "架刀"]])
		7:
			if _st > 0.8:
				p.ai_axis = -1.0
				p.do_dodge()
				_next([[0.08, "影穿"]])
		8:
			if _st > 0.6:
				p.ai_axis = 0.0
				p.do_jump()
				_next([[0.28, "跳"]])
		9:
			if _st > 1.2:
				p.ai_axis = -1.0
				p.ai_run = true
				_next([[0.6, "往回跑_拉开"]])
		10:
			if main.state == "exit" and _shots.is_empty() and _st < 20.0:
				_next([[0.0, "回_遮罩开始"], [0.25, "回_遮罩一半"], [0.5, "回_全雾"], [0.75, "回_像素从雾里出来"], [1.0, "回_像素"], [1.6, "回_崖脚"]])
		11:
			if _st > 2.0:
				_log("完")
				get_tree().quit(0)
	if _t > 90.0:
		_log("超时，卡在第 %d 步" % _step)
		get_tree().quit(1)
