extends Node2D
## 洇影通用底子（12-17 批量做的杂兵 / 精英）：油画房间里的敌人，照濡墨鹤（oil/crane.gd）那一套接口。
##   · 动作和判定框都来自 oil/art/foes/<名>/<名>_anim.json（仓库 tools/art/blender/foes：每只怪一个建模+动作脚本 →
##     foekit.bake 烘帧 → pack_foe.py 打包），12 fps 跳帧；每段的伤害时段、能不能架（glint = 亮金芒 = 能架的轻击）、事件都在里面。
##   · 位置、血、出招、挨打的框、出手的框在像素世界里算（和 player.gd、luobiying.gd、crane.gd 同一套接口），
##     画面交给 foe_view.gd 在油画那层照着画。
##   · 原点 = 怪两脚（或墨潭）中间、地面上。像素世界 34.29px = 1 米；动作图一律“朝左”画（负 = 怪前面）。
## 每只怪是它的子类（oil/foes/<名>.gd），只写 _think（什么时候出哪招）和特别的反应。

signal risen
signal defeated

const PX_PER_M: float = 34.285714

@export_group("通用")
@export var max_hp: float = 6.0
@export var wake_dist: float = 7.0           # 主角走到离它这么近（米）开打
@export var arena_min_m: float = -50.0       # 怪脚下能到的范围（油画米，0 = 残亭游戏镜头正中）
@export var arena_max_m: float = 50.0
@export var flinch_cd_time: float = 0.9      # 挨刀后多久内不再打断（杂兵小，精英大）
@export var poise: float = 0.0               # 霸体值：一段动作里挨这么多刀以内不打断（0 = 不在出招时每刀都硬直，只在待机 / 走时硬直）
@export var walk_speed_m: float = 1.0

var foe_name: String = ""
var D: Dictionary = {}
var player: Node2D = null                    # main.gd / oil_room 给
var fx: Node = null                          # main：顿帧、慢镜、震屏
var passive: bool = false
var X0_PX: float = 4700.0
var ground_y: float = 330.0
var px: float = 0.0
var facing: int = -1                         # -1 朝左（动作图本来的方向），1 朝右
var hp: float = 6.0
var state: String = "wait"
var clip: String = "idle"
var t: float = 0.0
var frame: int = 0
var flash: float = 0.0
var wobble: float = 0.0
var melt: float = 0.0
var hidden_until_risen: bool = false         # 埋伏的：开打前不画（例如还贴在墙上、还是一摊墨）
var fxq: Array = []
var stats: Dictionary = {"hits": 0, "parried": 0, "dodged": 0, "attacks": 0}

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _serial: int = 0
var _ev_i: int = 0
var _fx_serial: int = 0
var _flinch_cd: float = 0.0
var _state_t: float = 0.0
var _wait_t: float = 0.0
var _poise_hits: int = 0
var _clock: float = 0.0


func setup(name_: String, x0_px: float, gy: float, at_m: float) -> void:
	foe_name = name_
	X0_PX = x0_px
	ground_y = gy
	px = _m2px(at_m)
	position = Vector2(px, ground_y)
	var path: String = "res://oil/art/foes/%s/%s_anim.json" % [name_, name_]
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if v is Dictionary:
		D = v
	else:
		push_error("缺 %s，请检查工程是否完整" % path)


static func clip_names_of(name_: String) -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://oil/art/foes/%s/%s_anim.json" % [name_, name_]))
	if v is Dictionary:
		for k: String in (v as Dictionary)["clips"]:
			out.append(k)
	return out


func _ready() -> void:
	add_to_group("enemy")
	_rng.seed = hash(foe_name + str(px))
	hp = max_hp
	_play("idle" if not D.is_empty() and D["clips"].has("idle") else "", "wait")
	_on_ready()


func _on_ready() -> void:
	pass


# ---------------- 接口（player.gd / main.gd / selftest 用） ----------------

func is_combat() -> bool:
	return state != "wait" and not is_dead()


func is_dead() -> bool:
	return state == "death" or state == "melt" or state == "gone"


func is_hittable() -> bool:
	if is_dead() or D.is_empty():
		return false
	if hidden_until_risen and state == "wait":
		return false
	return _hurt_open()


## 子类可以在某些动作里关掉挨打（钻进地里、贴墙）
func _hurt_open() -> bool:
	return true


func hurt_rect() -> Rect2:
	var fr: Dictionary = frame_data()
	if fr.is_empty():
		return Rect2()
	var r: Rect2 = Rect2()
	var first: bool = true
	for k: String in fr["hurt"]:
		var rr: Rect2 = _box_rect(fr["hurt"][k])
		r = rr if first else r.merge(rr)
		first = false
	return r


func active_attacks() -> Array:
	var c: Dictionary = _clip()
	var out: Array = []
	if c.is_empty() or player == null or is_dead():
		return out
	var fr: Dictionary = c["frames"][frame]
	for h: Dictionary in c["hits"]:
		if t < float(h["t0"]) or t > float(h["t1"]):
			continue
		for a: Dictionary in fr["atk"]:
			if a["id"] == h["id"]:
				out.append({"id": "%s:%d:%d:%s" % [foe_name, get_instance_id(), _serial, h["id"]], "rect": _box_rect(a["r"]),
					"dmg": int(h["dmg"]), "heavy": bool(h["heavy"]), "from_x": px})
	return out


func on_parried(_by: Node) -> void:
	stats["parried"] += 1
	_on_parried()


func _on_parried() -> void:
	pass


func on_perfect_dodged() -> void:
	stats["dodged"] += 1


func take_hit(dmg: float, dir: int, crit: bool) -> void:
	if is_dead():
		return
	stats["hits"] += 1
	if state == "wait" and not passive:
		_wake()
	hp -= _damage_mult() * dmg
	flash = 0.09
	wobble = 1.0
	var c: Vector2 = hurt_rect().get_center()
	_fx("hit", Vector2(_px2m(c.x), (ground_y - c.y) / PX_PER_M), float(dir))
	if hp <= 0.0:
		hp = 0.0
		_die(dir)
		return
	_on_hit(dir, crit)


func _damage_mult() -> float:
	return 1.0


## 挨刀的反应：待机、走路时硬直一下；出招时攒够霸体才打断（poise）
func _on_hit(_dir: int, _crit: bool) -> void:
	_poise_hits += 1
	var busy: bool = state != "idle" and state != "walk" and state != "wait" and state != "hit"
	if busy and _poise_hits <= int(poise):
		return
	if _flinch_cd > 0.0 or not D["clips"].has("hit"):
		return
	_flinch_cd = flinch_cd_time
	_commit_partial()
	_play("hit", "hit")


func _die(dir: int) -> void:
	_commit_partial()
	_fx("die", kp_or("core", Vector2(oil_x(), 0.6)), float(dir))
	if D["clips"].has("death"):
		_play("death", "death")
	else:
		state = "melt"


# ---------------- 位置 / 关键点 ----------------

func oil_x() -> float:
	return _px2m(px)


func _px2m(p: float) -> float:
	return (p - X0_PX) / PX_PER_M - 9.4


func _m2px(m: float) -> float:
	return X0_PX + (m + 9.4) * PX_PER_M


func kp(name: String) -> Vector2:
	return kp_or(name, Vector2(oil_x(), 0.0))


func kp_or(name: String, dflt: Vector2) -> Vector2:
	var fr: Dictionary = frame_data()
	if fr.is_empty() or not fr["kp"].has(name):
		return dflt
	var a: Array = fr["kp"][name]
	return Vector2(oil_x() + float(a[0]) * _sx(), float(a[1]))


func frame_data() -> Dictionary:
	var c: Dictionary = _clip()
	return {} if c.is_empty() else c["frames"][mini(frame, int(c["n"]) - 1)]


func _box_rect(b: Array) -> Rect2:
	var x0: float = px + float(b[0]) * _sx() * PX_PER_M
	var x1: float = px + float(b[2]) * _sx() * PX_PER_M
	var z0: float = float(b[1])
	var z1: float = float(b[3])
	return Rect2(minf(x0, x1), ground_y - z1 * PX_PER_M, absf(x1 - x0), (z1 - z0) * PX_PER_M)


# ---------------- 动作 ----------------

func _clip() -> Dictionary:
	if D.is_empty() or clip == "":
		return {}
	return D["clips"].get(clip, {})


func _sx() -> float:
	return -float(facing)


func has_clip(c: String) -> bool:
	return not D.is_empty() and D["clips"].has(c)


func _play(c: String, s: String) -> void:
	clip = c
	state = s
	t = 0.0
	frame = 0
	_ev_i = 0
	_serial += 1
	_state_t = 0.0
	_poise_hits = 0


func _commit(move: float) -> void:
	px += move * _sx() * PX_PER_M


func _commit_partial() -> void:
	var c: Dictionary = _clip()
	if c.is_empty() or not bool(c["loop"]):
		return
	var dur: float = float(c["n"]) / float(c["fps"])
	_commit(float(c["move"]) * clampf(t / dur, 0.0, 1.0))
	t = 0.0


## 现在这段动作走到哪儿了（非循环段的根位移在烘图时已经画进图里；循环段（走）整段位移按时间平摊）
func draw_px() -> float:
	var c: Dictionary = _clip()
	if c.is_empty() or not bool(c["loop"]):
		return px
	var dur: float = float(c["n"]) / float(c["fps"])
	return px + float(c["move"]) * clampf(t / dur, 0.0, 1.0) * _sx() * PX_PER_M


func _advance(delta: float) -> void:
	var c: Dictionary = _clip()
	if c.is_empty():
		return
	t += delta
	var fps: float = float(c["fps"])
	var n: int = int(c["n"])
	var dur: float = float(n) / fps
	if bool(c["loop"]):
		var ser: int = _serial
		while t >= dur:
			t -= dur
			_commit(float(c["move"]))
			_ev_i = 0
			_on_loop()
			if _serial != ser:
				return
		frame = mini(int(t * fps), n - 1)
		_events(c)
		return
	frame = mini(int(t * fps), n - 1)
	_events(c)
	if t >= dur:
		_commit(float(c["move"]))
		_on_end()


func _events(c: Dictionary) -> void:
	var evs: Array = c["events"]
	while _ev_i < evs.size() and int(evs[_ev_i]["frame"]) <= frame:
		_event(str(evs[_ev_i]["name"]))
		_ev_i += 1


func _fx(n: String, at: Vector2, d: float = 0.0) -> void:
	_fx_serial += 1
	fxq.append({"n": n, "x": at.x, "z": at.y, "d": d, "k": _fx_serial})


## 动作里的事件（烘图时写进 json 的）：默认按名字找同名关键点发特效；子类可以接着处理
func _event(n: String) -> void:
	var at: String = n
	var parts: PackedStringArray = n.split("@")
	if parts.size() == 2:
		at = parts[1]
		n = parts[0]
	match n:
		"glint":
			_fx("glint", kp_or(at if at != "glint" else "glint_at", kp("core")), 0.0)
		"shake":
			if fx:
				fx.shake(2.5)
		"land", "slam", "splash", "burst", "spit", "drip", "sweep", "stamp":
			_fx(n, kp_or(at if at != n else "fx_at", Vector2(oil_x(), 0.0)), _sx())
			if (n == "slam" or n == "land") and fx:
				fx.shake(3.0 if n == "slam" else 2.0)
		_:
			_on_event(n, at)


func _on_event(_n: String, _at: String) -> void:
	pass


# ---------------- 主循环 ----------------

func _physics_process(delta: float) -> void:
	_clock += delta
	flash = maxf(flash - delta, 0.0)
	wobble = maxf(wobble - delta * 3.5, 0.0)
	_flinch_cd = maxf(_flinch_cd - delta, 0.0)
	_state_t += delta
	if state == "melt":
		melt = minf(melt + delta / 1.2, 1.0)
		if melt >= 1.0:
			state = "gone"
			visible = false
			defeated.emit()
		return
	if state == "gone":
		return
	_advance(delta)
	if passive and (state == "wait" or state == "idle"):
		pass
	elif state == "wait":
		if _player_ok() and absf(_dx_m()) < wake_dist:
			_wake()
	else:
		_think(delta)
	px = clampf(px, _m2px(arena_min_m), _m2px(arena_max_m))
	position = Vector2(draw_px(), ground_y)


func _player_ok() -> bool:
	return player != null and not bool(player.call("is_dead"))


## 主角在怪前面多远（米）：正 = 在怪面朝的那边
func _front() -> float:
	if player == null:
		return 99.0
	return (player.position.x - px) * float(facing) / PX_PER_M


## 主角离怪多远（米，带符号：正 = 在右边）
func _dx_m() -> float:
	if player == null:
		return 99.0
	return (player.position.x - px) / PX_PER_M


func _face_player() -> void:
	if player == null:
		return
	var want: int = 1 if player.position.x > px else -1
	facing = want


func _wake() -> void:
	risen.emit()
	_face_player()
	_on_wake()


func _on_wake() -> void:
	_idle(0.5)


func _idle(wait: float) -> void:
	_play("idle", "idle")
	_wait_t = wait


func _walk() -> void:
	if has_clip("walk"):
		_play("walk", "walk")


func _on_loop() -> void:
	pass


func _on_end() -> void:
	match state:
		"death":
			state = "melt"
		_:
			_idle(_rng.randf_range(0.35, 0.8))


## 子类：什么时候出哪招
func _think(_delta: float) -> void:
	pass


func _attack(c: String) -> void:
	_face_player()
	stats["attacks"] += 1
	_play(c, c)
