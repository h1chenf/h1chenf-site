extends "res://oil/foes/foe.gd"
## 缄伞（d004 方案 C · 杂兵 · 远程牵制 / 逼近身）：合死的旧油纸伞，伞尖朝前上当炮口。
##   · 弹墨落滴（3.5–7.5 米，重击不亮）：伞尖抬到 55°、伞缝裂开露一点核光，甩出一团慢速抛物线浓墨（飞 0.65 秒），
##     落地前 0.35 秒落点先洇出一圈暗墨；墨团飞的时候半径 0.35 米带判定，落地溅开 1.1×0.8 米。
##   · 斜扇三点（3.0–5.5 米，重击不亮）：伞尖压到 35°，伞骨连响两声，三滴墨低平扫出去（间隔 0.8 米、高 1.3→0.9 米、射程 5.5 米、直径 0.5 米）。
##   · 惊撑顶伞（1.8 米内，轻击亮金芒）：伞面骤撑三分之一往前顶（前方 1.6×1.3 米），自己同时后滑 1.4 米；架住 = 止退，伞在原地晃一下。
##   · 1.8–3 米之间踮步后挪拉开距离；太远就碎步往前凑。4 血，挨刀就抖（脆皮）。
## 墨弹不走图集：这里算位置和判定（active_attacks 里追加），foe_view 每帧调 draw_extra 画；落点暗墨圈借 foe_view 的地上墨渍层画。

const TANMO_MIN: float = 3.5
const TANMO_MAX: float = 7.5
const FAN_MIN: float = 3.0
const FAN_MAX: float = 5.5
const CLOSE: float = 1.8
const SAFE_X: float = 6.0                    # 墨弹不往鹤那边落：落点不越过 6 米（鹤在 2 米上下、石台 2.9 米起）
const INK: Color = Color(0.03, 0.031, 0.036, 0.95)

@export_group("缄伞")
@export var lob_time: float = 0.65           # 墨团飞多久
@export var lob_g: float = 20.0              # 墨团的“重力”（米/秒²）：决定弧多高
@export var mark_lead: float = 0.35          # 落点暗墨圈提前多久出现
@export var lob_r: float = 0.35
@export var splash_w: float = 1.1
@export var splash_h: float = 0.8
@export var drop_speed: float = 7.0
@export var drop_r: float = 0.25
@export var drop_gap: float = 0.8
@export var drop_range: float = 5.5
@export var drop_z_end: float = 0.9

var pool_w: float = 0.7                      # 死后地上那摊墨的半宽
var view_edge_eat: float = 1.1               # 撑脚、伞骨细，干笔吃边少吃一点
var shots: Array = []                        # 飞着的墨：{"k": "lob"/"drop"/"splash", "x","z"（油画米）,"vx","vz","t","id",…}
var _pending_drops: Array = []               # 斜扇还没出手的几滴：离 fan 事件多少秒
var _fan_t: float = 0.0
var _marks_new: Array = []                   # 要交给 foe_view 地上墨渍层的落点圈
var _shot_serial: int = 0
var _cd: Dictionary = {"tanmo": 0.0, "xieshan": 0.0, "jingcheng": 0.0}
var _quick: bool = false                     # 自检：醒来第一下直接出招，不先后撤
var _last_ranged: String = ""


func _init() -> void:
	max_hp = 4.0
	wake_dist = 7.5
	arena_min_m = 12.0
	arena_max_m = 17.5
	flinch_cd_time = 0.7
	poise = 0.0
	walk_speed_m = 0.4


# ---------------- 自检接口 ----------------

func selftest_prep() -> void:
	_cd = {"tanmo": 0.0, "xieshan": 0.0, "jingcheng": 0.0}
	_quick = true


func selftest_gap() -> float:
	return 1.0


# ---------------- 动作 / 判定 ----------------

## 非循环段（惊撑后滑）的根位移画在图里：被打断时先把这一帧画到的位置记进 px，换段不跳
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
	# 架刀可止退：撑到一半被架住，伞在原地抖一下
	if state == "jingcheng":
		_commit_partial()
		_play("hit", "hit")
		_flinch_cd = flinch_cd_time


func _die(dir: int) -> void:
	shots.clear()
	_pending_drops.clear()
	super._die(dir)


func active_attacks() -> Array:
	var out: Array = super.active_attacks()
	if player == null:
		return out
	for s: Dictionary in shots:
		var r: Rect2
		if s["k"] == "splash":
			r = Rect2(_m2px(float(s["x"]) - splash_w * 0.5), ground_y - splash_h * PX_PER_M, splash_w * PX_PER_M, splash_h * PX_PER_M)
		else:
			var rad: float = (lob_r if s["k"] == "lob" else drop_r) * PX_PER_M
			var c: Vector2 = Vector2(_m2px(float(s["x"])), ground_y - float(s["z"]) * PX_PER_M)
			r = Rect2(c.x - rad, c.y - rad, rad * 2.0, rad * 2.0)
		out.append({"id": s["id"], "rect": r, "dmg": 1, "heavy": true, "shot": true, "from_x": _m2px(float(s["x"]))})
	return out


func _new_id(kind: String) -> String:
	_shot_serial += 1
	return "jiansan:%d:%s%d" % [get_instance_id(), kind, _shot_serial]


func _on_event(n: String, _at: String) -> void:
	match n:
		"fire":
			_fire_lob()
		"fan":
			_pending_drops = [0.0, drop_gap / drop_speed, 2.0 * drop_gap / drop_speed]
			_fan_t = 0.0


func _fire_lob() -> void:
	if player == null:
		return
	var tip: Vector2 = kp_or("tip", Vector2(oil_x(), 1.4))
	var px_m: float = _px2m(player.position.x)
	var reach: float = clampf((px_m - tip.x) * float(facing), 1.2, TANMO_MAX + 0.6)
	var tx: float = tip.x + reach * float(facing)
	if facing < 0:
		tx = maxf(tx, SAFE_X)
	var vz0: float = (0.5 * lob_g * lob_time * lob_time - tip.y) / lob_time
	# 侧视镜头里地面压得很扁：圈的进深给足 0.55 米，投到屏上才有几像素高、看得出是一摊
	var mark: Dictionary = {"x": tx, "w": splash_w * 0.5, "d": 0.55, "seed": _rng.randf(), "age": 0.0, "life": INF,
		"fade": 0.25, "a": 0.0, "grow": 0.3}
	# 墨团往下落到人头那么高（1.6 米）就会砸中站着的主角，比落地早：暗墨圈按“砸到人头高度前 0.35 秒”出，
	# 不然站在落点上的人只看得到不到 0.1 秒的圈。
	var t_head: float = lob_time
	var disc: float = vz0 * vz0 - 2.0 * lob_g * (1.6 - tip.y)
	if disc >= 0.0:
		t_head = clampf((vz0 + sqrt(disc)) / lob_g, 0.0, lob_time)
	var mark_t: float = maxf(t_head - mark_lead, 0.0)
	shots.append({"k": "lob", "x": tip.x, "z": tip.y, "vx": (tx - tip.x) / lob_time, "vz": vz0, "t": 0.0, "tx": tx,
		"id": _new_id("lob"), "mark": mark, "marked": false, "mark_t": mark_t, "trail": []})
	_fx("spit", tip, float(facing))


func _fire_drop() -> void:
	var tip: Vector2 = kp_or("tip", Vector2(oil_x(), 1.3))
	var z0: float = clampf(tip.y, 1.05, 1.35)
	var dur: float = drop_range / drop_speed
	shots.append({"k": "drop", "x": tip.x, "z": z0, "vx": drop_speed * float(facing), "vz": (drop_z_end - z0) / dur, "t": 0.0,
		"life": dur, "id": _new_id("drop"), "trail": []})


func _step_shots(delta: float) -> void:
	if not _pending_drops.is_empty():
		if state != "xieshan":
			_pending_drops.clear()
		else:
			_fan_t += delta
			while not _pending_drops.is_empty() and _fan_t >= float(_pending_drops[0]):
				_pending_drops.pop_front()
				_fire_drop()
	var hit_ids: Dictionary = player.get("_hit_ids") if player != null else {}
	var keep: Array = []
	for s: Dictionary in shots:
		s["t"] = float(s["t"]) + delta
		var k: String = s["k"]
		if k == "splash":
			if float(s["t"]) < 0.12:
				keep.append(s)
			continue
		var tr: Array = s["trail"]
		tr.push_front(Vector2(float(s["x"]), float(s["z"])))
		if tr.size() > 5:
			tr.pop_back()
		s["x"] = float(s["x"]) + float(s["vx"]) * delta
		if k == "lob":
			s["vz"] = float(s["vz"]) - lob_g * delta
		s["z"] = float(s["z"]) + float(s["vz"]) * delta
		if hit_ids.has(s["id"]) and not bool(s.get("dodged", false)):
			if float(player.get("_dodge_t")) >= 0.0:
				s["dodged"] = true          # 影穿擦身过去：墨接着飞
				keep.append(s)
				continue
			# 砸在主角身上：就地散开
			_fx("spit", Vector2(float(s["x"]), float(s["z"])), float(signf(float(s["vx"]))))
			if k == "lob":
				_end_mark(s)
			continue
		if k == "lob":
			var m: Dictionary = s["mark"]
			var mt: float = float(s["mark_t"])
			if not bool(s["marked"]) and float(s["t"]) >= mt:
				s["marked"] = true
				_marks_new.append(m)
			if bool(s["marked"]):
				var e: float = clampf((float(s["t"]) - mt) / maxf(lob_time - mt, 0.01), 0.0, 1.0)
				m["grow"] = 0.35 + 0.65 * e
				m["a"] = 0.45 + 0.45 * e
			if float(s["t"]) >= lob_time or float(s["z"]) <= 0.0:
				var tx: float = float(s["tx"])
				_end_mark(s)
				_fx("slam", Vector2(tx, 0.0), 0.0)
				keep.append({"k": "splash", "x": tx, "z": 0.0, "t": 0.0, "id": _new_id("splash")})
				continue
		else:
			if float(s["t"]) >= float(s["life"]):
				_fx("drip", Vector2(float(s["x"]), float(s["z"])), 0.0)
				continue
		keep.append(s)
	shots = keep


func _end_mark(s: Dictionary) -> void:
	var m: Dictionary = s["mark"]
	if bool(s["marked"]):
		m["life"] = float(m["age"]) + 0.25
	else:
		_marks_new.erase(m)


## foe_view 每帧调：飞着的墨团 / 墨滴（拖一小截尾巴），落点暗墨圈交给地上墨渍层
func draw_extra(view: Node2D) -> void:
	for m: Dictionary in _marks_new:
		(view.get("_stains") as Array).append(m)
	_marks_new.clear()
	var ppm: float = float(view.get("_ppm"))
	for s: Dictionary in shots:
		if s["k"] == "splash":
			continue
		var r_m: float = lob_r * 0.62 if s["k"] == "lob" else drop_r * 0.55
		var p: Vector2 = view.call("_s", float(s["x"]), float(s["z"]))
		var v: Vector2 = Vector2(float(s["vx"]), -float(s["vz"])) * ppm
		var tr: Array = s["trail"]
		for i: int in range(tr.size()):
			var q: Vector2 = tr[i]
			var c: Color = INK
			c.a = 0.55 * (1.0 - float(i + 1) / float(tr.size() + 1))
			view.call("_bead", view.call("_s", q.x, q.y), v, r_m * ppm * (0.55 - 0.07 * i), c)
		view.call("_bead", p, v, r_m * ppm, INK)


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	for k: String in _cd:
		_cd[k] = maxf(float(_cd[k]) - delta, 0.0)
	_step_shots(delta)


# ---------------- 想法 ----------------

func _on_wake() -> void:
	_idle(0.3)


func _think(delta: float) -> void:
	match state:
		"idle":
			_wait_t -= delta
			if _wait_t > 0.0:
				return
			_decide()
		"walk", "back":
			var d: float = _front()
			var at_wall: bool = (state == "back" and _at_edge(-1)) or (state == "walk" and _at_edge(1))
			if at_wall or (state == "back" and d >= FAN_MIN + 0.4) or (state == "walk" and d <= TANMO_MAX - 0.6) or d < CLOSE:
				_commit_partial()
				_idle(0.05)


## 往主角那边（dir=1）/ 往背后（dir=-1）是不是到了活动范围的头
func _at_edge(dir: int) -> bool:
	var toward: float = float(facing * dir)
	var x: float = _px2m(draw_px())
	return (toward > 0.0 and x >= arena_max_m - 0.15) or (toward < 0.0 and x <= arena_min_m + 0.15)


func _decide() -> void:
	_face_player()
	var d: float = _front()
	if _quick and d >= CLOSE:
		_quick = false
		_shoot("xieshan")
		return
	if d < CLOSE:
		if float(_cd["jingcheng"]) <= 0.0:
			_cd["jingcheng"] = 1.6
			_attack("jingcheng")
			return
		if not _at_edge(-1):
			_play("back", "back")
			return
		_idle(0.25)
		return
	if d < FAN_MIN:
		if not _at_edge(-1):
			_play("back", "back")
			return
		if float(_cd["xieshan"]) <= 0.0:
			_shoot("xieshan")
			return
		_idle(0.3)
		return
	var can_lob: bool = d >= TANMO_MIN and d <= TANMO_MAX and float(_cd["tanmo"]) <= 0.0 and _px2m(player.position.x) >= SAFE_X
	var can_fan: bool = d >= FAN_MIN and d <= FAN_MAX and float(_cd["xieshan"]) <= 0.0
	if can_lob and can_fan:
		_shoot("xieshan" if _last_ranged == "tanmo" or (_last_ranged == "" and _rng.randf() < 0.5) else "tanmo")
		return
	if can_lob:
		_shoot("tanmo")
		return
	if can_fan:
		_shoot("xieshan")
		return
	if d > TANMO_MAX and not _at_edge(1):
		_play("walk", "walk")
		return
	_idle(0.3)


func _shoot(c: String) -> void:
	_last_ranged = c
	_cd[c] = 2.2 if c == "tanmo" else 2.0
	_attack(c)
