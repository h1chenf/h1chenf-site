extends "res://oil/foes/foe.gd"
## 滞渡（城外区①常规精英，d004 设计稿 E）：半截翘首残舟拖着拴岸断桩拼命往前划；半血把木桩倒插钉进石板缝，
## 之后每次往前冲到缆绳尽头都会被自己拴的绳扯停、弹回来；砍断木桩（3 刀）缆绳一断，船侧翻瘫在墨里，之后不再弹返。
##   一阶段：双桨划冲（重，不亮，冲 4.2 米）、拖桩甩尾（轻，亮金芒，主角贴近 / 绕到船后时）、折桨平切（轻，亮金芒，近身）。
##   二阶段（血到一半）：钉桩转场 → 划冲冲到缆绳尽头绷停 → 反向弹滑 3 米、后桨回掠（轻，亮金芒）；
##          绷停那 0.8 秒加回掠预警 0.4 秒 = 木桩暴露的 1.2 秒；木桩单独挨刀（oil/foes/zhidu_stake.gd，3 刀）。
##   断缆：船侧翻瘫痪 2.2 秒（挨刀 ×1.25），之后照常打，但划冲不再被扯回、不再甩尾。
## 图集里只有船；缆绳和木桩游戏里画（oil/foes/zhidu_extra.gd）：一阶段按烘图时每帧的绳结点 n0..n8 和桩头桩脚画，
## 二阶段木桩钉在世界里不动、缆绳从船尾实时拉过去（松的时候垂地，绷直时发颤）。
## 场地（第二屏）：整条船连拖着的木桩都留在 ARENA_L..ARENA_R 里。

const Stake: GDScript = preload("res://oil/foes/zhidu_stake.gd")
const Extra: GDScript = preload("res://oil/foes/zhidu_extra.gd")
const HALF_HULL: float = 1.3           # 船半长（米）
const TRAIL_M: float = 3.25            # 一阶段：船中心到拖着的木桩最远（米）
const PLANT_FX: float = 2.55           # 钉桩：桩脚在船中心后面多远（烘图 dingzhuang 最后一帧）
const ARENA_L: float = 19.2            # 第二屏地面（油画米）
const ARENA_R: float = 27.0

@export_group("滞渡")
@export var run_speed_m: float = 10.0  # 划冲 4.2 米 / 0.42 秒
@export var charge_dist_m: float = 4.2
@export var rope_max_m: float = 5.0    # 二阶段缆绳最长（船尾到桩头）；钉下时按场地剩多少冲的余地缩短
@export var phase2_at: float = 0.5
@export var fan_time: float = 2.2      # 断缆侧翻瘫痪多久
@export var fan_mult: float = 1.25
@export var close_m: float = 2.3       # 主角在船头前这么近：折桨平切
@export var far_m: float = 7.5         # 这么远以内：划冲
@export var behind_m: float = 3.4      # 主角绕到船后这么近：拖桩甩尾（一阶段）
@export var glide_speed_m: float = 3.5 # 钉桩转场时顺水往钉桩的好位置漂（最快米/秒；1 秒内漂到）

var phase: int = 1                     # 1 拖桩 / 2 钉桩 / 3 断缆
var stake: Node2D = null
var stake_px: float = 0.0              # 钉下的桩脚（像素世界 x）
var stake_face: int = -1
var rope_len: float = 5.0
var pool_w: float = 1.7
var view_edge_eat: float = 1.3
var taut_t: float = -1.0               # 二阶段：缆绳绷直后多久（画发颤）
var cut_t: float = -1.0                # 断缆后多久（画断绳甩回来）
var _run_left: float = 0.0
var _fan_t: float = 0.0
var _glide_to: float = NAN
var _glide_v: float = 0.0
var _extra: Node2D = null


func _init() -> void:
	max_hp = 22.0
	wake_dist = 6.0
	flinch_cd_time = 1.6
	walk_speed_m = 0.9
	arena_min_m = ARENA_L + HALF_HULL
	arena_max_m = ARENA_R - HALF_HULL


# ---------------- 画面 ----------------

func draw_extra(view: Node2D) -> void:
	if _extra == null:
		_extra = Extra.new()
		_extra.foe = self
		_extra.view = view
		view.call_deferred("add_child", _extra)


## 一阶段木桩是游戏里实时模拟的（zhidu_extra.gd）：挂在桩脚 / 桩头上的事件（金芒、扫地、拔桩的墨花、钉桩）按模拟出来的位置放
func _event(n: String) -> void:
	var parts: PackedStringArray = n.split("@")
	if parts.size() == 2 and (parts[1] == "stake_f" or parts[1] == "stake_h") and _extra != null and not _extra.P.is_empty():
		var at: Vector2 = _extra.P[9] if parts[1] == "stake_f" else _extra.P[8]
		_fx(parts[0], at if parts[0] == "glint" else Vector2(at.x, maxf(at.y, 0.0)), _sx())
		if parts[0] == "slam" and fx:
			fx.shake(3.0)
		return
	super._event(n)


# ---------------- 挨打 ----------------

func _damage_mult() -> float:
	return fan_mult if (state == "fan" or state == "fan_hold") and not (Feel.on and body.broken > 0.0) else 1.0


## 精英：出招、冲、转场、侧翻时霸体；只在待机 / 划水时挨刀才颠一下（还有冷却）
func _on_hit(_dir: int, _crit: bool) -> void:
	if state != "idle" and state != "walk":
		return
	if _flinch_cd > 0.0:
		return
	_flinch_cd = flinch_cd_time
	_commit_partial()
	_play("hit", "hit")


## 12-22 新手感：失衡攒满，船也是侧翻瘫在墨里（和断缆同一段动作）
func _on_break() -> void:
	taut_t = -1.0
	_fan_t = 0.0
	_play("fan", "fan")
	body.broken = fan_time


func _feel_parried(by: Node) -> void:
	taut_t = -1.0
	super._feel_parried(by)


func _die(dir: int) -> void:
	_commit_baked()
	super._die(dir)
	if stake != null:
		stake.cut = true


## 非循环段半路被打断：把烘进图里的那段根位移（按船头船尾中点算）记到 px 上，免得船跳回去
func _commit_baked() -> void:
	var c: Dictionary = _clip()
	if c.is_empty():
		return
	if bool(c["loop"]):
		_commit_partial()
		return
	var f0: Dictionary = c["frames"][0]
	var f1: Dictionary = frame_data()
	if not f0["kp"].has("prow") or not f1["kp"].has("prow"):
		return
	var x0: float = (float(f0["kp"]["prow"][0]) + float(f0["kp"]["stern"][0])) * 0.5
	var x1: float = (float(f1["kp"]["prow"][0]) + float(f1["kp"]["stern"][0])) * 0.5
	_commit(x1 - x0)


# ---------------- 动作 ----------------

func _idle(wait: float) -> void:
	_play("float", "idle")
	_wait_t = wait


func _on_wake() -> void:
	_face_player()
	_play("rise", "rise")


func _on_end() -> void:
	match state:
		"death":
			state = "melt"
		"chong_qi":
			_play("chong", "chong_run")
			_run_left = charge_dist_m
		"rise":
			_idle(0.3)
		"beng":
			_play("tanfan", "tanfan")
		"tanfan":
			taut_t = -1.0
			_idle(_rng.randf_range(0.5, 0.9))
		"dingzhuang":
			_plant()
			_idle(0.4)
		"fan":
			_play("fan_hold", "fan_hold")
		_:
			_idle(_rng.randf_range(0.45, 0.9))


func _attack_keep(c: String) -> void:
	## 出招但不转身（甩尾打的是船后）
	stats["attacks"] += 1
	_play(c, c)


func stake_head_m() -> Vector2:
	## 钉在地上的桩头（油画米）：zhuang 那张图里桩头相对桩脚的位置
	var fr: Dictionary = D["clips"]["zhuang"]["frames"][0]
	var a: Array = fr["kp"]["stake_h"]
	return Vector2(_px2m(stake_px) + float(a[0]) * -float(stake_face), float(a[1]))


func _stern_gap() -> float:
	## 船尾到桩头的水平距离（米）
	var stern: float = oil_x() - float(facing) * HALF_HULL
	return absf(stern - stake_head_m().x)


## 现在这个朝向下船中心能待的范围（油画米）：一阶段船尾拖着木桩、二阶段被缆绳拴着
func _lim() -> Vector2:
	var back: float = TRAIL_M if phase == 1 else HALF_HULL
	var lo: float = ARENA_L + (HALF_HULL if facing < 0 else back)
	var hi: float = ARENA_R - (back if facing < 0 else HALF_HULL)
	if phase == 2 and stake != null:
		var hx: float = stake_head_m().x
		var side: float = signf(oil_x() - hx)
		var stake_behind: bool = side == float(facing)
		var far: float = rope_len + HALF_HULL if stake_behind else maxf(rope_len - HALF_HULL, 1.9)
		if side < 0.0:
			lo = maxf(lo, hx - far)
			hi = minf(hi, hx - 1.8)
		else:
			lo = maxf(lo, hx + 1.8)
			hi = minf(hi, hx + far)
	if hi < lo:
		hi = lo
	return Vector2(lo, hi)


func _stake_behind() -> bool:
	return stake != null and (oil_x() - stake_head_m().x) * float(facing) > 0.0


func _room_m() -> float:
	var l: Vector2 = _lim()
	return (oil_x() - l.x) if facing < 0 else (l.y - oil_x())


func _think(delta: float) -> void:
	_wait_t -= delta
	if taut_t >= 0.0:
		taut_t += delta
	if cut_t >= 0.0:
		cut_t += delta
	match state:
		"idle", "walk":
			_settle(delta)
			_decide()
		"chong_run":
			_run(delta)
		"dingzhuang":
			if not is_nan(_glide_to) and _state_t < 1.1:
				var tx: float = _m2px(_glide_to)
				px = move_toward(px, tx, _glide_v * PX_PER_M * delta)
		"fan_hold":
			_fan_t += delta
			var c: Dictionary = D["clips"]["fan"]
			if _fan_t >= fan_time - float(c["n"]) / float(c["fps"]):
				_play("fan_up", "fan_up")


## 待机 / 划水时：出了范围（转身后拖着的木桩会戳进墙、二阶段缆绳不够长）就慢慢被拽回来
func _settle(delta: float) -> void:
	var l: Vector2 = _lim()
	var x: float = oil_x()
	if x < l.x - 0.01:
		px = move_toward(px, _m2px(l.x), 2.4 * PX_PER_M * delta)
	elif x > l.y + 0.01:
		px = move_toward(px, _m2px(l.y), 2.4 * PX_PER_M * delta)


func _decide() -> void:
	if phase == 1 and hp <= max_hp * phase2_at:
		_commit_partial()
		_face_player()
		_glide_to = _plant_spot()
		_glide_v = minf(maxf(absf(_glide_to - oil_x()) / 1.0, 0.5), glide_speed_m)
		_play("dingzhuang", "dingzhuang")
		return
	if not _player_ok():
		if state != "idle":
			_commit_partial()
			_idle(0.6)
		return
	var f: float = _front()
	var ad: float = absf(_dx_m())
	if f < -0.6:
		# 主角在船后
		if _wait_t > 0.0:
			return
		_commit_partial()
		if phase == 1 and ad < behind_m:
			_attack_keep("shuaiwei")
			return
		facing = -facing
		_idle(0.3)
		return
	if _wait_t > 0.0:
		if state == "walk" and f < far_m:
			_commit_partial()
			_idle(_wait_t)
		return
	if f < close_m:
		_commit_partial()
		_attack("qiejiang")
	elif f <= far_m and (_room_m() > 1.6 or (phase == 2 and _stake_behind() and _room_m() > 0.5)):
		_commit_partial()
		_attack("chong_qi")
	elif state != "walk" and _room_m() > 0.8:
		_walk()
	elif state == "walk" and _room_m() <= 0.8:
		_commit_partial()
		_idle(0.5)


func _run(delta: float) -> void:
	var step: float = run_speed_m * delta
	px += step * float(facing) * PX_PER_M
	_run_left -= step
	var x: float = oil_x()
	var l: Vector2 = _lim()
	if phase == 2 and stake != null:
		var hx: float = stake_head_m().x
		var away: bool = (x - hx) * float(facing) > 0.0
		if away and _stern_gap() >= rope_len:
			# 冲到缆绳尽头：被一把扯停
			px -= (_stern_gap() - rope_len) * float(facing) * PX_PER_M
			taut_t = 0.0
			_play("beng", "beng")
			_fx("burst", Vector2(stake_head_m().x, 0.05), 0.0)
			if fx:
				fx.shake(3.5)
			return
	if _run_left <= 0.0 or x <= l.x or x >= l.y:
		px = clampf(px, _m2px(l.x), _m2px(l.y))
		_play("chong_sha", "chong_sha")


func _plant_spot() -> float:
	## 钉桩的好位置：木桩钉在场地里、主角绕得过去，船头前面留够冲到缆绳尽头的余地
	return 23.7 if facing < 0 else 22.4


func _plant() -> void:
	## 钉桩转场结束：木桩留在世界里（之后不跟船走），二阶段开始
	phase = 2
	stake_face = facing
	stake_px = px + PLANT_FX * _sx() * PX_PER_M
	_glide_to = NAN
	# 缆绳长：船头那边场地剩多少，就让它刚好在场地边前一点被扯住（最长 rope_max_m）
	var hx: float = stake_head_m().x
	var edge: float = (ARENA_L + HALF_HULL) if facing < 0 else (ARENA_R - HALF_HULL)
	var gap_at_edge: float = absf((edge - float(facing) * HALF_HULL) - hx)
	rope_len = clampf(gap_at_edge - 0.15, 2.2, rope_max_m)
	stake = Stake.new()
	stake.boat = self
	stake.px = stake_px
	stake.ground_y = ground_y
	stake.position = Vector2(stake_px, ground_y)
	get_parent().call_deferred("add_child", stake)


func cut_rope() -> void:
	## 木桩被砍断（zhidu_stake.gd 调）：缆绳断，船侧翻瘫痪
	if phase != 2:
		return
	phase = 3
	cut_t = 0.0
	taut_t = -1.0
	var h: Vector2 = stake_head_m()
	_fx("burst", Vector2(h.x, h.y * 0.6), -float(stake_face))
	if fx:
		fx.shake(4.0)
	if is_dead():
		return
	_commit_baked()
	_fan_t = 0.0
	_play("fan", "fan")


func stake_hit(dir: int) -> void:
	var h: Vector2 = stake_head_m()
	_fx("hit", Vector2(h.x, h.y - 0.3), float(dir))
	if fx:
		fx.shake(1.5)


# ---------------- 自检（selftest.gd 用） ----------------

func selftest_prep() -> void:
	## 自检会把血直接压到 2 以下再让主角贴上去砍：转场时别往钉桩位漂，免得主角砍空
	_wait_t = 0.0
	glide_speed_m = 0.0


func selftest_gap() -> float:
	return 1.2


## 直接摆成二阶段（不放钉桩转场）：船在 23.7 米朝左、木桩钉在船尾后 2.55 米、血 10。
## 之后主角站在船头前 3 米上下，它会划冲 → 冲到缆绳尽头绷停（beng 0.8 秒）→ 弹滑回掠（tanfan）。
## 在绷停那段把主角放到木桩旁（stake_stand_m() 返回站位）连砍 3 刀 → 断缆侧翻（state == "fan" / "fan_hold"）。
func selftest_phase2() -> void:
	hp = max_hp * phase2_at - 1.0
	facing = -1
	px = _m2px(23.7)
	_plant()
	_idle(0.0)


func stake_stand_m() -> float:
	## 主角砍木桩站哪儿（油画米）：木桩靠船那边 0.7 米
	return _px2m(stake_px) + 0.7 * float(stake_face)
