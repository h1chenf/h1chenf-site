extends "res://oil/foes/foe.gd"
## 悬帷（d004 方案 B · 杂兵 · 空中骚扰 / 落点封锁）：浮空斜竹竿垂着一长一短两片湿靛布，竿离地 2.3 米、布尾到主角腰。
##   · 湿角斜抽（主角在前方 0.9–2.3 米，轻击亮金芒）：整片往下沉，长布角拧紧、布尖亮金芒，斜下鞭抽一道长弧。
##     被架住（设计稿待拍板，这里按它的建议做了）：震落到竿离地不到 1 米、布堆在地上，1.3 秒后才浮回去，方便反打。
##   · 覆水沉压（主角在它正下方，重击不亮）：升到 2.6 米、竿打平、两片布展开，布下沿先落一排墨雨标出落区，
##     然后整片拍到地上（2.0 米宽 × 2.2 米高的柱区），贴地 0.75 秒慢慢浮回去——这时候最好打。
##   · 平时浮着往主角那边滑：要么滑到他头顶压，要么停在他前面抽。3 血，挨刀就晃。
## 高度烘在图里（根上下走），倒影按地面镜像正好对；节点一直在地面上。

const WHIP_MIN: float = 0.9
const WHIP_MAX: float = 2.3
const OVER: float = 0.35

var pool_w: float = 1.1                      # 死后地上那摊墨的半宽
var view_edge_eat: float = 1.2               # 布边、墨丝细，干笔吃边少吃一点

var _cd: Dictionary = {"choushi": 0.0, "fushui": 0.0}
var _plan: String = ""
var _last: String = ""
var _quick: bool = false                     # 自检：醒来第一下直接斜抽（亮金芒），不先滑过去
var _rain_t: float = -1.0
var _rain_next: float = 0.0
var _rain_new: Array = []


func _init() -> void:
	max_hp = 3.0
	wake_dist = 5.0
	arena_min_m = 15.0
	arena_max_m = 21.0
	flinch_cd_time = 0.6
	poise = 0.0
	walk_speed_m = 0.62


func selftest_prep() -> void:
	_cd = {"choushi": 0.0, "fushui": 0.0}
	_last = ""
	_quick = true


func selftest_gap() -> float:
	return 0.8


## 非循环段根位移画在图里：被打断时先把画到的位置记进 px
func _commit_partial() -> void:
	var c: Dictionary = _clip()
	if c.is_empty():
		return
	if bool(c["loop"]):
		super._commit_partial()
		return
	var fr: Dictionary = frame_data()
	if fr.has("kp") and (fr["kp"] as Dictionary).has("base"):
		_commit(float(fr["kp"]["base"][0]))


## 量距离按画出来的位置（循环段走到一半、非循环段烘进图里的根位移都算上）；
## 底子 foe.gd 的 _front() / _dx_m() 用的是只在循环末尾才记账的 px，走路中途判距离会差将近一整步。
func _here_px() -> float:
	var c: Dictionary = _clip()
	if not c.is_empty() and not bool(c["loop"]):
		var fr: Dictionary = frame_data()
		if fr.has("kp") and (fr["kp"] as Dictionary).has("base"):
			return px + float(fr["kp"]["base"][0]) * _sx() * PX_PER_M
		return px
	return draw_px()


func _front() -> float:
	if player == null:
		return 99.0
	return (player.position.x - _here_px()) * float(facing) / PX_PER_M


func _dx_m() -> float:
	if player == null:
		return 99.0
	return (player.position.x - _here_px()) / PX_PER_M


func _on_parried() -> void:
	if state == "choushi" and has_clip("knock"):
		_commit_partial()
		_play("knock", "knock")
		_flinch_cd = 1.0


## 12-22 新手感：被架住照旧震落在地（设计稿），落地、躺着、浮回去和被重刀打落用同一套
func _feel_parried(by: Node) -> void:
	var dir: int = 1 if by == null or px >= (by as Node2D).position.x else -1
	var z: float = _hang_now()
	body.parried(by, dir)
	body._launch(dir, 0.3, 0.9, body.air_time, 0.0)
	_fall_from(z)


## 12-22 新手感：死法从竿子和现在差不多高的那一张接着放（都已经断开了），已经掉在地上的不会先弹回半空
func _die(dir: int) -> void:
	var z: float = _hang_now()
	super._die(dir)
	_hang = 0.0
	if Feel.on and state == "death":
		for i: int in range(3, 10):
			if absf(_mid(["death", i]) - z) < absf(_mid(["death", frame]) - z):
				frame = i
		t = (float(frame) + 0.5) / float(_clip()["fps"])
		_hang = z - _mid(["death", frame])


func _on_event(n: String, _at: String) -> void:
	if n == "rain":
		_rain_t = 0.0
		_rain_next = 0.0


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	for k: String in _cd:
		_cd[k] = maxf(float(_cd[k]) - delta, 0.0)
	# 覆水沉压的预警：布下沿往下落一排密墨雨（0.45 秒），落在 2 米宽的落区里
	if _rain_t >= 0.0:
		if state != "fushui":
			_rain_t = -1.0
		else:
			_rain_t += delta
			while _rain_t >= _rain_next and _rain_next <= 0.45:
				for i: int in range(4):
					var x: float = oil_x() + _rng.randf_range(-1.0, 1.0)
					_rain_new.append({"x": x, "z": _rng.randf_range(1.0, 1.25), "vx": 0.0, "vz": -_rng.randf_range(0.2, 0.8),
						"life": 1.2, "r": _rng.randf_range(0.010, 0.017), "ink": true})
				_rain_next += 0.05
			if _rain_t > 0.5:
				_rain_t = -1.0


func draw_extra(view: Node2D) -> void:
	if _rain_new.is_empty():
		return
	var parts: Array = view.get("_parts")
	parts.append_array(_rain_new)
	_rain_new.clear()


# ---------------- 想法 ----------------

func _on_wake() -> void:
	_idle(0.35)


func _think(delta: float) -> void:
	match state:
		"idle":
			_wait_t -= delta
			if _wait_t <= 0.0:
				_decide()
		"walk":
			var dx: float = _dx_m()
			var d: float = _front()
			if d < -0.4:
				_commit_partial()
				_idle(0.05)
				return
			if _plan == "over" and absf(dx) <= OVER * 0.8:
				_commit_partial()
				if float(_cd["fushui"]) <= 0.0:
					_cd["fushui"] = 2.6
					_last = "fushui"
					_attack("fushui")
				else:
					_idle(0.2)
				return
			if _plan == "whip" and d >= 1.1 and d <= 2.1:
				_commit_partial()
				if float(_cd["choushi"]) <= 0.0:
					_cd["choushi"] = 1.8
					_last = "choushi"
					_attack("choushi")
				else:
					_idle(0.2)
				return
			if _at_edge():
				_commit_partial()
				_idle(0.3)


func _at_edge() -> bool:
	var x: float = _px2m(draw_px())
	return (facing > 0 and x >= arena_max_m - 0.1) or (facing < 0 and x <= arena_min_m + 0.1)


func _decide() -> void:
	_face_player()
	var dx: float = _dx_m()
	var d: float = _front()
	if _quick:
		_quick = false
		_cd["choushi"] = 1.8
		_last = "choushi"
		_attack("choushi")
		return
	if absf(dx) <= OVER and float(_cd["fushui"]) <= 0.0:
		_cd["fushui"] = 2.6
		_last = "fushui"
		_attack("fushui")
		return
	# 刚抽过一下、覆水沉压也好了：换个打法，滑到他头顶压（不连着抽同一招）
	var mix: bool = _last == "choushi" and float(_cd["fushui"]) <= 0.0
	if d >= WHIP_MIN and d <= WHIP_MAX and float(_cd["choushi"]) <= 0.0 and not mix:
		_cd["choushi"] = 1.8
		_last = "choushi"
		_attack("choushi")
		return
	if _at_edge():
		_idle(0.3)
		return
	var want_over: bool = float(_cd["fushui"]) <= 0.0 and (mix or d < WHIP_MIN or float(_cd["choushi"]) > 0.0 or _rng.randf() < 0.45)
	if want_over:
		_plan = "over"
	elif float(_cd["choushi"]) <= 0.0 and d > WHIP_MAX:
		_plan = "whip"
	else:
		_idle(0.3)
		return
	_play("walk", "walk")
