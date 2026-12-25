extends Node2D
## 濡墨鹤（12-17）：残亭里的城外精英。招式是 Gemini 给的四招 + 暗的失衡值 + 斩颈处决（见仓库记录 ruomohe-moveset）：
##   点墨      颈缩成 Z 字蓄力，喙尖亮一点金芒（能架），水平瞬刺约 3 米；被架住 → 喙插进地里拔三下（约 1.2 秒白打）
##   拖笔      喙蘸一下水洼，贴地横扫着往前滑 1.5 米（低，跳过去）
##   鹤步折返  腿上挨超过两刀（3 秒内第三刀）→ 单腿连踢两下 → 往后滑 → 45° 斜啄「落墨」，落地炸一圈墨点
##   悬针      半血以后：跳上檐、倒挂在挑梁下，身子藏进檐影只垂喙；檐影里先甩下一滴墨标出落点，落地约 0.3 秒后垂直急啄，
##             连啄三下，第三下扎进地里拔不出 → 倒挂挣扎（大段白打）→ 拔出来翻身落地；之后隔一阵再来
##   暗的失衡  不显示：砍腿攒失衡，快满了鹤腿发抖；满了两腿跪折、头垂到主角刀的高度，这时砍头/颈伤害翻倍；
##             血到红线以下再跪折 = 斩颈处决（砍头/颈那一刀直接处决）。血掉光也会跪折等处决，不会站着死。
## 画面：鹤画在油画那层（oil/crane_view.gd 照这里的动作、第几帧、朝向、位置画），这里只管像素世界里的东西：
##   位置、血、失衡、出招、挨打的框、出手的框（和 player.gd、luobiying.gd 同一套接口）。
## 动作和判定框都来自 oil/art/crane/crane_anim.json（仓库 tools/art/blender/ruomohe：clips.py 关键帧 → anim.py 烘帧 → pack_game.py 打包），
## 12 fps 跳帧，每段的伤害时段、事件（金芒、滴墨、炸墨…）也在里面。
## 原点 = 鹤两脚中间、地面上。像素世界 34.29px = 1 米；动作图里的 x 是“朝左”画的（负 = 鹤前面）。
## 挨打分四块（头、颈、腿、身子），各是一个进 enemy 组的小节点（Part），主角的刀一挥只算砍中最先碰到的那一块。
## 12-25 脑子：在地上挑哪一招、打完歇多久、他到背后去了多久回头，交给所有 BOSS 共用的那个脑子（mind/mind.gd），
##   鹤只填表（oil/crane_table.gd）。这个文件是鹤的身子：照脑子挑的去做，再把看见的报给它（他架住了、影穿了、跳了、被啄中了）。
##   上檐、跪折、腿上挨够三刀就连踢、他钻到喙底下就跨过去，是鹤自己的机关，还在这里，脑子不管。

signal risen
signal defeated

const save_name: String = "crane"            # 12-24 存档里记它用的名字。别叫 foe_name：刀痕、练功房靠有没有 foe_name 认六只洇影

const PX_PER_M: float = 34.285714
const ANIM_PATH: String = "res://oil/art/crane/crane_anim.json"
const Feel = preload("res://feel/feel.gd")       # 12-22 新手感
const Body: GDScript = preload("res://feel/body.gd")
const ArtCache: GDScript = preload("res://art_cache.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const Table: GDScript = preload("res://oil/crane_table.gd")
const GROUND_MOVES: PackedStringArray = ["dianmo", "tuobi", "hebu"]     # 在地上出的三招
const PARTS: Array[String] = ["head", "neck", "leg", "body"]     # 一刀同时碰到几块时，先算前面的
const EAVE_TIP_X: float = -0.84              # 倒挂时喙尖在鹤脚下往前多远（米，动作图朝左，poses.EAVE_TIP）
const DROP_FALL: float = 0.72                # 悬针滴墨从檐口甩下到落地的秒数（第 1 帧甩出，约 0.81 秒落地；竖针约 1.10 秒到地）

@export_group("血和失衡")
@export var max_hp: float = 24.0
@export var red_line: float = 0.2            # 血到这以下，跪折就是斩颈处决
@export var phase2_at: float = 0.5           # 半血进二阶段（悬针）
@export var stagger_per_leg: float = 0.2     # 砍一刀腿攒多少失衡（满 = 1）
@export var stagger_decay: float = 0.06      # 腿上 2.5 秒没挨刀以后每秒退多少
@export var shaky_at: float = 0.6            # 失衡到这里鹤腿开始发抖（唯一的提示）
@export var kneel_hold_time: float = 2.2     # 跪着垂头多久（重击窗口）
@export var kneel_mult: float = 2.0          # 跪着时砍头/颈的伤害倍数
@export_group("出招")
@export var hebu_hits: int = 3               # 3 秒内腿上挨到第几刀就鹤步折返
@export var hebu_window: float = 3.0
@export var xuanzhen_cd: float = 16.0        # 悬针下来以后隔多久再上檐
@export var struggle_time: float = 3.2       # 第三下扎地后倒挂挣扎多久
@export var wake_dist: float = 6.2           # 主角走到离鹤这么近（米）开打
@export var arena_min_m: float = -2.8        # 鹤脚在这一屏里能到的范围（油画米，0 = 游戏镜头正中）
@export var arena_max_m: float = 2.3         # 右边 2.9 米起是柱脚的石墙，鹤的后脚、长绦不能伸进去

var player: Node2D = null                    # main.gd 给
var fx: Node = null                          # main：顿帧、慢镜、震屏
var passive: bool = false                    # 截图用：只站着，不开打
var X0_PX: float = 4700.0                    # 油画这一屏左边在像素世界的 x（oil_room 给）
var ground_y: float = 330.0

var D: Dictionary = {}                       # crane_anim.json
var px: float = 0.0                          # 鹤脚下（像素世界）
var facing: int = -1                         # -1 朝左（动作图本来的方向），1 朝右
var hp: float = 24.0
var stagger: float = 0.0
var phase: int = 1
var state: String = "wait"
var clip: String = "idle"
var t: float = 0.0                           # 这一段动作放了多久（秒）
var frame: int = 0
var flash: float = 0.0                       # 挨刀提亮（crane_view 读）
var wobble: float = 0.0                      # 挨刀抖一下
var melt: float = 0.0                        # 死后化成墨 0..1
var executable: bool = false
var fxq: Array = []                          # 特效事件 {n, x, z, d}（油画米），crane_view 取走

## 自检用的计数
var stats: Dictionary = {"parried": 0, "stuck": 0, "kneel": 0, "hebu": 0, "xuanzhen": 0, "strikes": 0, "hits": 0, "executed": 0}
var last_hit: Dictionary = {}                # 最近挨的一刀 {part, dmg, mult}（自检看跪着砍头是不是翻倍）

var mind: RefCounted = null                  # 12-25 脑子（mind/mind.gd）
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _act: int = 0                            # 脑子手里是第几半场的表
var _turn_due: bool = false                  # 脑子叫回头了，身子还没缓过来：缓过来就转
var _his_hp: int = 0                         # 上一格主角还有几滴血（掉了 = 啄中了）
var _parts: Dictionary = {}
var _serial: int = 0
var _ev_i: int = 0
var _wait_t: float = 0.0                     # idle 里身子还要缓多久（缓完了什么时候出手，脑子定）
var _close_t: float = 0.0
var _flinch_cd: float = 0.0
var _leg_hits: Array[float] = []             # 最近几刀砍腿的时间
var _leg_quiet: float = 99.0
var _clock: float = 0.0
var _pend_kneel: bool = false
var _pend_hebu: bool = false
var _xz_ready: bool = false
var _xz_cd: float = 0.0
var _strikes: int = 0
var _hang_moves: int = 0
var _wait_keep: float = 0.0                  # 12-22 被打僵之前还要等多久出招
var _aim_px0: float = 0.0                    # 这一啄开始时鹤脚下在哪（像素）
var _aim_dx: float = 0.0                     # 这一啄要在缩进檐影时挪多少（像素）：喙尖正对着滴墨落点
var _fx_serial: int = 0
var _state_t: float = 0.0                    # 这个状态（不是这段动作）待了多久：倒挂挣扎、跪着用
var _stagger_immune: float = 0.0
var _walk_goal: int = 0                      # 还要走几步（一步 = walk 一个循环）
var body: RefCounted = Body.new(Feel.tier_of("crane"))     # 12-22 挨打的身体：精英，轻刀只颤，重刀在它待机时才僵一下


class Part extends Node2D:
	## 鹤身上挨刀的一块（进 enemy 组，主角的刀判定按块算）。
	var crane: Node2D
	var part: String

	func _ready() -> void:
		add_to_group("enemy")

	func is_hittable() -> bool:
		return crane._part_hittable(part)

	func hurt_rect() -> Rect2:
		return crane._part_rect(part)

	func take_hit(dmg: float, dir: int, crit: bool) -> void:
		crane._hit_part(part, dmg, dir, crit)

	func active_attacks() -> Array:
		return []

	func is_combat() -> bool:
		return crane.is_combat()

	func is_dead() -> bool:
		return crane.is_dead()

	func feel_body() -> RefCounted:
		return crane.body


func _init() -> void:
	body.own_break = true                    # 失衡用它自己的（砍腿 → 跪折 → 斩颈）
	body.lean_max = deg_to_rad(1.6)
	# 动作表在 new() 时就读好：oil_room 搭画面（crane_view）时要用，那时鹤还没进场景树
	D = ArtCache.table(ANIM_PATH)
	if D.is_empty():
		push_error("缺 %s，请检查工程是否完整" % ANIM_PATH)


func _ready() -> void:
	add_to_group("enemy")
	_rng.seed = 1217
	hp = max_hp
	for p: String in PARTS:
		var n: Part = Part.new()
		n.crane = self
		n.part = p
		n.name = "挨打_" + p
		add_child(n)
		_parts[p] = n
	mind = Mind.new(self, _rng)
	assert(Mind.check(self).is_empty(), "鹤的身子上缺脑子要的：%s" % ", ".join(Mind.check(self)))
	_act = phase
	mind.phase(Table.ACTS[phase - 1])
	_play("idle", "wait")


static func clip_names() -> PackedStringArray:
	return PackedStringArray((ArtCache.table(ANIM_PATH).get("clips", {}) as Dictionary).keys())


# ---------------- 接口（player.gd / main.gd / selftest 用） ----------------

func is_combat() -> bool:
	return state != "wait" and not is_dead()


func is_dead() -> bool:
	return state == "death" or state == "melt" or state == "gone"


## 12-24 存档里已经打赢过的：一进房间就不在了。
func leave_beaten() -> void:
	state = "gone"
	visible = false


## 鹤本身不挨刀（挨刀的是四块 Part）；出手的框在这里。
func is_hittable() -> bool:
	return false


func hurt_rect() -> Rect2:
	return Rect2()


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
				# from_x：出手的是鹤（脚下这一点）。鹤喙够长，刺出去会越过主角站的地方，按框的中心算会把正面当成背后
				out.append({"id": "crane:%d:%s" % [_serial, h["id"]], "rect": _box_rect(a["r"]), "dmg": int(h["dmg"]), "heavy": bool(h["heavy"]),
					"from_x": px})
	return out


## 点墨被架住：喙歪进地里拔不出来。
func on_parried(_by: Node) -> void:
	if state == "dianmo":
		stats["parried"] += 1
		mind.saw("parry", str(_serial))          # 向脑子报：他架住了这一下
		mind.foil("N")                           # 脑子记一笔“被架开了”（表里 give = 1：架开一次就露空子）
		_commit_partial()
		_play("dianmo_stuck", "dianmo_stuck")


func on_perfect_dodged() -> void:
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	mind.saw_dodge(str(_serial))                 # 向脑子报：他擦着刃影穿过去了（往背后穿还是闪开，脑子自己分）


## 现在鹤在油画这一屏的 x（米，0 = 游戏镜头正中）
func oil_x() -> float:
	return (px - X0_PX) / PX_PER_M - 9.4


## 现在这一帧的关键点（油画米：x 横、z 高），朝向已经翻好
func kp(name: String) -> Vector2:
	var c: Dictionary = _clip()
	if c.is_empty():
		return Vector2(oil_x(), 0.0)
	var a: Array = c["frames"][frame]["kp"][name]
	return Vector2(oil_x() + float(a[0]) * _sx(), float(a[1]))


func frame_data() -> Dictionary:
	var c: Dictionary = _clip()
	return {} if c.is_empty() else c["frames"][frame]


# ---------------- 动作 ----------------

func _clip() -> Dictionary:
	if D.is_empty():
		return {}
	return D["clips"].get(clip, {})


func _sx() -> float:
	return -float(facing)


func _play(c: String, s: String) -> void:
	clip = c
	state = s
	t = 0.0
	frame = 0
	_ev_i = 0
	_serial += 1
	_state_t = 0.0


## 段尾（或循环回到开头）：这段动作里走掉的距离记到鹤脚下。
func _commit(move: float) -> void:
	px += move * _sx() * PX_PER_M


## 走到一半被打断：按走了几成记（走路是匀速的，误差几厘米）。
func _commit_partial() -> void:
	var c: Dictionary = _clip()
	if c.is_empty() or not bool(c["loop"]):
		return
	var dur: float = float(c["n"]) / float(c["fps"])
	_commit(float(c["move"]) * clampf(t / dur, 0.0, 1.0))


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


func _event(n: String) -> void:
	match n:
		"glint", "stuck", "pop", "dip", "flick", "burst":
			_fx(n, kp("tip"), _sx() * -1.0)
		"drop":
			# 悬针的预告：檐影里甩下一滴墨，正落在这一啄要扎的地方（鹤缩进檐影时会挪到它正上方，最多差 0.45 米）。
			# 从檐口带一点往下的初速甩出来，DROP_FALL 秒落地，落地后约 0.3 秒竖针扎下来
			var tip_x: float = (_aim_px0 + _aim_dx - X0_PX) / PX_PER_M - 9.4 + EAVE_TIP_X * _sx()
			var ez: float = float(D.get("eave_z", 3.7)) - 0.05
			var v0: float = (ez - 4.9 * DROP_FALL * DROP_FALL) / DROP_FALL
			_fx(n, Vector2(tip_x, ez), -maxf(v0, 0.0))
		"strike":
			_fx(n, Vector2(kp("tip").x, 0.0))
			stats["strikes"] += 1
			if fx:
				fx.shake(3.0)
		"kick":
			_fx(n, kp("toeF"), -_sx())
		"slide", "land":
			_fx(n, Vector2((kp("ankF").x + kp("ankB").x) * 0.5, 0.0), _sx())
			if n == "land" and fx:
				fx.shake(2.5)
		"kneel":
			_fx(n, Vector2((kp("kneeF").x + kp("kneeB").x) * 0.5, 0.0))
			if fx:
				fx.shake(2.0)
		"cut":
			pass                     # 斩颈的刀光在 _execute 里按主角出刀的方向发；这里再发会多出一道反向的
		"neck_down":
			_fx(n, Vector2(kp("tip").x, 0.0))
		"trail_on", "trail_off":
			_fx(n, kp("tip"))


# ---------------- 主循环 ----------------

## 12-22 新手感：重刀把待机的鹤打僵 0.3 秒。返回 true = 这一帧到此为止（停顿、僵直里动作和想法都不走）
func _feel_step(delta: float) -> bool:
	if body.tick(delta):
		flash = maxf(flash - delta, 0.0)
		return true
	if body.phase != "stun":
		return false
	_clock += delta
	flash = maxf(flash - delta, 0.0)
	var n: int = int(_clip().get("n", 1))
	frame = mini(1 + int(body.k() * float(n - 1)), n - 1)
	t = float(frame) / float(_clip().get("fps", 12.0))
	if str(body.step(delta)) == "end":
		_on_end()
		_wait_t = minf(_wait_t, _wait_keep)
	position = Vector2(px, ground_y)
	return true


func _physics_process(delta: float) -> void:
	if Feel.on and _feel_step(delta):
		return
	_clock += delta
	flash = maxf(flash - delta, 0.0)
	wobble = maxf(wobble - delta * 3.5, 0.0)
	_flinch_cd = maxf(_flinch_cd - delta, 0.0)
	_stagger_immune = maxf(_stagger_immune - delta, 0.0)
	_leg_quiet += delta
	_state_t += delta
	if _leg_quiet > 2.5 and stagger > 0.0 and state != "kneel" and state != "kneel_hold":
		stagger = maxf(stagger - stagger_decay * delta, 0.0)
	if phase == 2 and not _xz_ready and state != "up" and not state.begins_with("hang") and state != "strike" \
			and state != "stuck" and state != "struggle" and state != "free":
		_xz_cd -= delta
		if _xz_cd <= 0.0:
			_xz_ready = true
	if state == "melt":
		melt = minf(melt + delta / 1.6, 1.0)
		if melt >= 1.0:
			state = "gone"
			visible = false
			defeated.emit()
		return
	if state == "gone":
		return
	mind.tick(delta * 60.0)
	_advance(delta)
	if state == "strike" or state == "stuck":
		# 缩进檐影那一段（0.1–1.0 秒）顺手挪到滴墨落点正上方：最多 0.45 米，身子在檐影里看不见
		px = _aim_px0 + _aim_dx * smoothstep(0.1, 1.0, t)
	_think(delta)
	_look()
	px = clampf(px, _m2px(arena_min_m - 0.1), _m2px(arena_max_m + 0.1))
	position = Vector2(px, ground_y)


func _m2px(m: float) -> float:
	return X0_PX + (m + 9.4) * PX_PER_M


## 主角在鹤前面多远（米）：正 = 在鹤面朝的那边。
func _front() -> float:
	if player == null:
		return 99.0
	return (player.position.x - px) * float(facing) / PX_PER_M


func _player_ok() -> bool:
	return player != null and not bool(player.call("is_dead"))


func _think(delta: float) -> void:
	if passive and (state == "wait" or state == "idle"):
		return                       # 截图用：只站着（挨刀会抖一下，但不开打）
	match state:
		"wait":
			if not _player_ok():
				return
			if absf(_front()) < wake_dist:
				_wake()
		"idle":
			if _try_pending():
				return
			if not _player_ok():
				return
			if _act != phase:                    # 换半场了：脑子换那半场的表
				_act = phase
				mind.phase(Table.ACTS[phase - 1])
			var f: float = _front()
			_close_t = _close_t + delta if (f >= -0.3 and f < 1.1) else 0.0
			_wait_t -= delta
			if _turn_due and ahead() >= 0.0:
				_turn_due = false                # 他自己又绕回面前来了
			if _wait_t <= 0.0 and _turn_due:
				_turn_due = false
				_play("turn", "turn")
				return
			if _wait_t <= 0.0 and mind.calm <= 0.0 and _own_move():
				return
			mind.step(delta * 60.0)              # 别的全交给脑子：它会叫 strike() / pace() / turn_round()
		"walk":
			if _pend_kneel:
				_commit_partial()
				_try_pending()
		"hang":
			if _state_t >= 0.45:
				_aim_strike()
		"struggle":
			if _state_t >= struggle_time:
				_play("free", "free")
		"kneel_hold":
			if not executable and _state_t >= kneel_hold_time:
				_play("getup", "getup")


func _wake() -> void:
	risen.emit()
	_play("idle", "idle")
	_wait_t = 0.6
	mind.fresh(0.0)
	_his_hp = int(player.hp) if player != null else 0


## 跪折 / 鹤步折返：能打断的时候马上来。
func _try_pending() -> bool:
	if _pend_kneel:
		_pend_kneel = false
		_pend_hebu = false
		stats["kneel"] += 1
		_play("kneel", "kneel")
		return true
	if _pend_hebu:
		_pend_hebu = false
		if _front() < -0.3:
			_pend_hebu = true          # 先回身再踢
			_play("turn", "turn")
			return true
		mind.note("hebu")
		strike("hebu")
		return true
	return false


## 鹤自己的机关这会儿有没有要做的：半血以后该上檐了；他钻到喙底下、两腿之间赖着不走。
## 有的话脑子先别出手（settled() 说“还不能”），等歇够了这边先来。
func _own_due() -> bool:
	return (_xz_ready and phase == 2) or _close_t > 0.6


## 鹤自己的机关，比脑子挑的招先来（歇够了才做）。做了返回 true。
func _own_move() -> bool:
	if _xz_ready and phase == 2:
		_xz_ready = false
		_strikes = 0
		stats["xuanzhen"] += 1
		_play("xuanzhen_up", "up")
		return true
	if _close_t > 0.6:
		# 主角钻到鹤喙底下、两腿之间：跨过去两步再回身；跨不过去（到头了）就踢
		_close_t = 0.0
		if _can_walk():
			_walk_goal = 2
			_play("walk", "walk")
		else:
			mind.note("hebu")
			strike("hebu")
		return true
	return false


func _can_walk() -> bool:
	var after: float = px + 1.072 * float(facing) * PX_PER_M
	return after >= _m2px(arena_min_m) and after <= _m2px(arena_max_m)


func _start_attack(name: String) -> void:
	if name == "hebu":
		stats["hebu"] += 1
		_leg_hits.clear()
	_play(name, name)


## 回到待机，身子自己说“过 wait 秒就能动”：脑子本来想多歇的也不许超过它。
func _idle(wait: float) -> void:
	_play("idle_shaky" if stagger >= shaky_at else "idle", "idle")
	_wait_t = wait
	mind.calm = minf(mind.calm, wait * 60.0)


## 一招打完了（或者从卡住、跪折、倒挂里缓过来了），回到待机重新开始。wait < 0：歇多久照表里的 calm，脑子定
## （占上风歇得短，被压着歇得长）；否则歇这么多格。
func _rest(wait: float = -1.0) -> void:
	mind.fresh(wait)
	_play("idle_shaky" if stagger >= shaky_at else "idle", "idle")
	_wait_t = 0.0


func _on_loop() -> void:
	match state:
		"walk":
			_walk_goal -= 1
			if _walk_goal <= 0 or not _can_walk() or _pend_kneel or _pend_hebu:
				_idle(0.25)
		"idle":
			# 失衡涨到发抖 / 退下去：换待机的样子（在循环接缝换，不跳）
			var want: String = "idle_shaky" if stagger >= shaky_at else "idle"
			if want != clip:
				_play(want, "idle")


func _on_end() -> void:
	match state:
		"turn":
			facing = -facing
			_idle(0.15)
		"hit":
			_idle(0.2)
		"dianmo", "tuobi", "hebu":
			var m: String = mind.link("N") if _player_ok() else ""      # 问脑子接不接下一招（鹤现在的表里没有能接的）
			if m != "":
				mind.note(m)
				strike(m)
			else:
				_rest()
		"dianmo_stuck":
			_rest(21.0)
		"kneel":
			_play("kneel_hold", "kneel_hold")
		"getup":
			stagger = 0.0
			_stagger_immune = 6.0
			_rest(24.0)
		"up":
			_play("hang", "hang")
		"hang_fwd", "hang_back":
			_play("hang", "hang")
			_state_t = 0.45
		"strike":
			_play("hang", "hang")
			_state_t = 0.2
		"stuck":
			_play("struggle", "struggle")
		"free":
			_xz_cd = xuanzhen_cd
			_rest(30.0)
		"death":
			state = "melt"
		_:
			_idle(0.3)


## 倒挂着往主角头顶挪（一步 0.8 米），对准了就滴墨急啄；第三下扎地卡住。
func _aim_strike() -> void:
	var target: float = player.position.x if _player_ok() else px
	# 倒挂时喙尖在鹤脚下往前 0.84 米：要喙尖对准主角
	var want: float = target + EAVE_TIP_X * float(facing) * PX_PER_M
	want = clampf(want, _m2px(arena_min_m + 0.6), _m2px(arena_max_m - 0.6))     # 留出拔出来往前落地的 0.53 米
	var d: float = (want - px) * float(facing) / PX_PER_M
	if absf(d) > 0.45 and _hang_moves < 3:
		_hang_moves += 1
		_play("hang_fwd" if d > 0.0 else "hang_back", "hang_" + ("fwd" if d > 0.0 else "back"))
		return
	_hang_moves = 0
	_strikes += 1
	_aim_px0 = px
	_aim_dx = clampf(want - px, -0.45 * PX_PER_M, 0.45 * PX_PER_M)
	if _strikes >= 3:
		stats["stuck"] += 1
		_play("stuck", "stuck")
	else:
		_play("strike", "strike")


# ---------------- 脑子要的：照它挑的去做（mind/说明.md） ----------------

## 主角在面前多远（米，负 = 在背后）。鹤身子长：他站在两脚中间往后 0.3 米以内，还算在喙底下，不算背后。
func ahead() -> float:
	var f: float = _front()
	return maxf(f, 0.0) if f > -0.3 else f


## 往前（1）或往后（-1）还有多少空地（米）。
func room(s: int) -> float:
	return absf((_m2px(arena_max_m) if facing * s > 0 else _m2px(arena_min_m)) - px) / PX_PER_M


## 出一招（脑子挑的；鹤自己的连踢也走这里，好让裁判记一笔）。鹤的动作是烘好的，起手拉不长，照原样出。
func strike(m: String) -> void:
	_start_attack(m)
	mind.got = "miss"
	mind.sent(m, tell(m).x)


## 踱步。鹤歇着的时候不踱；歇够了、他又在够不着的地方，才往前走一步。走不了、不用走，就原地再等 0.3 秒。
func pace(m: String, _k: float) -> void:
	if _wait_t > 0.0 or mind.calm > 0.0:
		return
	if m == str(mind.T["walk"]) and ahead() > float(mind.T["band"][1]) and _can_walk():
		_walk_goal = 1
		_play("walk", "walk")
	else:
		_wait_t = 0.3


func gait() -> String:
	return "walk" if state == "walk" else "idle"


## 现在能不能起手。鹤自己的机关要先来的时候（上檐、跨过去）不能。
func settled() -> bool:
	return state == "idle" and _wait_t <= 0.0 and not _own_due()


## 不出手，只转过来。身子还没缓过来就先记着，缓过来再转。
func turn_round(_m: String) -> void:
	_turn_due = true


func fair(_m: String) -> bool:
	return true


## 这一招是哪种：gold 架得住（点墨）/ red 架不住（拖笔、连踢）/ none 不伤人。
func kind_of(m: String) -> String:
	var hits: Array = (D["clips"].get(m, {}) as Dictionary).get("hits", [])
	if hits.is_empty():
		return "none"
	return "red" if bool(hits[0]["heavy"]) else "gold"


## 这一招从起手到头一下碰到人要几格（最快, 最慢）。鹤的起手拉不长，两个数一样。
func tell(m: String) -> Vector2:
	var hits: Array = (D["clips"].get(m, {}) as Dictionary).get("hits", [])
	var c: float = float(hits[0]["t0"]) * 60.0 if not hits.is_empty() else 0.0
	return Vector2(c, c)


## 看着他，向脑子报：啄中了；这一下快到、正到的时候他影穿了；刃从他脚底下过去的时候他在空中。
func _look() -> void:
	if not _player_ok():
		return
	var hp_now: int = int(player.hp)
	var mine: bool = GROUND_MOVES.has(state)
	if hp_now < _his_hp and mine:
		mind.hit_him()
	_his_hp = hp_now
	if not mine:
		return
	var near: bool = false
	for h: Dictionary in _clip().get("hits", []):
		near = near or (t >= float(h["t0"]) - 0.2 and t <= float(h["t1"]))
	if not near or absf(_front()) > 4.8:
		return
	if mind.eyes.dodging():
		mind.got = "dodge"
		mind.saw_dodge(str(_serial))
		return
	if mind.eyes.in_air(ground_y):
		for a: Dictionary in active_attacks():
			var r: Rect2 = a["rect"]
			if player.position.x >= r.position.x - 8.0 and player.position.x <= r.end.x + 8.0:
				mind.saw("jump", str(_serial))


# ---------------- 挨打 ----------------

func _part_box(part: String) -> Array:
	var fr: Dictionary = frame_data()
	if fr.is_empty():
		return []
	var b: Array = fr["hurt"][part]
	var top: float = float(b[3])
	var eave: float = float(D.get("eave_z", 3.7))
	if top > eave:
		top = eave                    # 檐口以上藏在檐影里，砍不到
	if top - float(b[1]) < 0.05:
		return []
	return [b[0], b[1], b[2], top]


func _box_rect(b: Array) -> Rect2:
	var x0: float = px + float(b[0]) * _sx() * PX_PER_M
	var x1: float = px + float(b[2]) * _sx() * PX_PER_M
	var z0: float = float(b[1])
	var z1: float = float(b[3])
	return Rect2(minf(x0, x1), ground_y - z1 * PX_PER_M, absf(x1 - x0), (z1 - z0) * PX_PER_M)


func _part_rect(part: String) -> Rect2:
	var b: Array = _part_box(part)
	return Rect2() if b.is_empty() else _box_rect(b)


func _part_hittable(part: String) -> bool:
	if not _part_exposed(part):
		return false
	# 一刀只算一块：这一刀已经砍中了鹤的别处，就不再算
	if player != null:
		var hit: Array = player.get("_swing_hit")
		for p: String in PARTS:
			if p != part and hit.has(_parts[p]):
				return false
	return true


## 这一块现在露在外面、砍得到吗（不管这一刀砍没砍过别处）
func _part_exposed(part: String) -> bool:
	if is_dead() or D.is_empty():
		return false
	match state:
		"up":
			if t > 0.75:
				return false
		"hang", "hang_fwd", "hang_back", "strike":
			return false
		"stuck":
			if t < 1.4:
				return false
		"free":
			if t > 0.35:
				return false
	return not _part_box(part).is_empty()


func _hit_part(part: String, dmg: float, dir: int, crit: bool) -> void:
	if is_dead():
		return
	stats["hits"] += 1
	if state == "wait" and not passive:
		_wake()
	var mult: float = 1.0
	if (state == "kneel_hold" or state == "kneel") and (part == "head" or part == "neck"):
		if executable:
			_execute(dir)
			return
		mult = kneel_mult
	hp -= dmg * mult
	mind.edge = maxf(mind.edge - 0.08, -1.0)     # 脑子：挨了一刀，势往下掉一点
	last_hit = {"part": part, "dmg": dmg, "mult": mult}
	flash = 0.055 if Feel.on else 0.09
	wobble = 0.0 if Feel.on else 1.0         # 12-22 新手感的颤在 body.jolt 里
	var r: Rect2 = _part_rect(part)
	var c: Vector2 = r.get_center()
	if not Feel.on:                          # 12-22 新手感的墨顺着刀甩（feel/impact.gd 发 slice）
		_fx("hit", Vector2((c.x - X0_PX) / PX_PER_M - 9.4, (ground_y - c.y) / PX_PER_M), float(dir))
	if phase == 1 and hp <= max_hp * phase2_at:
		phase = 2
		_xz_ready = true
	if hp <= max_hp * red_line:
		executable = true
	if hp <= 0.0:
		hp = 0.0
		executable = true
		_pend_kneel = state != "kneel" and state != "kneel_hold"
	var grounded: bool = not (state == "up" or state.begins_with("hang") or state == "strike" or state == "stuck" \
		or state == "struggle" or state == "free")
	if part == "leg" and grounded and state != "kneel" and state != "kneel_hold" and state != "getup":
		_leg_quiet = 0.0
		_leg_hits.append(_clock)
		while not _leg_hits.is_empty() and _clock - _leg_hits[0] > hebu_window:
			_leg_hits.pop_front()
		if _stagger_immune <= 0.0:
			stagger = minf(stagger + stagger_per_leg * (1.5 if crit else 1.0), 1.0)
		if stagger >= 1.0:
			_pend_kneel = true
		elif _leg_hits.size() >= hebu_hits and state != "hebu":
			_pend_hebu = true
	if state == "idle" and (_pend_kneel or _pend_hebu):
		_try_pending()
		return
	if Feel.on:
		var wait: float = _wait_t if state == "idle" else 0.2
		wobble = 0.0
		if int(body.struck(dir, state != "idle" and state != "wait")) == Body.STAGGER and not _pend_kneel:
			_play("hit", "hit")
			_wait_keep = maxf(wait, 0.0)
		return
	if (state == "idle" or state == "wait") and _flinch_cd <= 0.0 and not _pend_kneel:
		_flinch_cd = 1.1
		_play("hit", "hit")


## 斩颈处决：顿帧 + 慢镜 + 泼墨刀光，鹤的头往上一抽、颈软下来、身子塌下去，最后化成墨。
func _execute(dir: int) -> void:
	stats["executed"] += 1
	hp = 0.0
	executable = false
	_play("death", "death")
	_fx("cut", (kp("neck_base") + kp("head")) * 0.5, float(dir))
	if Feel.on:
		body.phase = ""
	if fx:
		if not Feel.on:
			fx.hitstop(0.16)                 # 12-22 新手感里停顿归 feel/strike.gd
		fx.slowmo(0.3, 0.7)
		fx.shake(5.0)
