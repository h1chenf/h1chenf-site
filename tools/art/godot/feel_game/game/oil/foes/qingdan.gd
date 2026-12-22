extends "res://oil/foes/foe.gd"
## 倾担（d004 方案 F · 城外区②常规精英 · 双态节奏考官）：一架走不平山道的活体大扁担。
##   中间一道瘦拱墨脊、两条细长支腿，顶上 2.8 米的弯弓扁担；一头灌满墨的重囊拖地，一头是没点的破白纸灯笼（放空的墨囊瘪在灯笼顶上）。
##   · 主角在重头那边：沉囊夯地（重 · 不亮，架不住）——重囊抡过肩停在高处，砸地（1.6×2.0 米）再往前涌一道贴地墨浪（2.4×0.65 米）；
##     贴进支点脚下 0.6 米内躲得开砸点。
##   · 主角在轻头那边（它身后）：轻笼抽鞭（轻 · 亮金芒，能架）——借竹竿的韧性往身后下方抽一道长弧（2.6×1.8 米）。
##   · 倾墨换秤（机制）：一阶段每出 2 招、二阶段（13 血以下）每招都换：踮高举平扁担，浓墨顺着担顶从重头倒流到轻头（0.65 秒），
##     新重头砸地（1.5×1.9 米）、旧重头放空翘扫上天（1.6–2.6 米高）。换完重头朝向另一边（图集永远“重头朝前”，换完翻朝向）。
##     举平倒墨那 0.65 秒中脊（1.85 米高）空门大开：跳起来上挑（惊鸿）/ 空中斩（踏云、断岳）砍中中脊 = 打断倒墨，歪担倒地 1.8 秒。
##   · 精英霸体：出招时挨刀不打断（只有砍中脊能打断换秤）；待机 / 走路时挨刀晃一下（1.6 秒冷却）。
## 动作图集 oil/art/foes/qingdan/（仓库 tools/art/blender/foes/qingdan.py 烘、pack_foe.py 打包）。数值都是暂定（设计稿的提议）。

const SWING_MOVES: Array = ["jinghong", "tayun", "duanyue"]

@export_group("倾担")
@export var hang_min: float = 0.45           # 主角在重头那边这么远以外才夯（更近 = 贴在支点脚下）
@export var hang_max: float = 4.0            # 这么远以内夯（砸点到 2.2 米、墨浪到 4.6 米）
@export var whip_range: float = 2.9          # 主角在身后（轻头那边）这么近抽鞭；更远就换秤把重头转过去
@export var phase2_at: float = 0.5           # 血到这么多以下：每招都换秤
@export var break_window: Vector2 = Vector2(0.25, 0.90)    # 换秤里能打断的那段（举平倒墨）

var pool_w: float = 1.3                      # 死后墨潭半宽
var view_edge_eat: float = 1.2               # 细腿、吊绳细：干笔吃边少吃一点
var phase: int = 1
var since_swap: int = 0
var _break_pending: bool = false
var _hold_t: float = 0.0                     # 自检：把换秤停在举平倒墨的窗口里等主角跳起来砍
var _quick: bool = false


func _init() -> void:
	max_hp = 26.0
	wake_dist = 4.5
	arena_min_m = 16.5
	arena_max_m = 21.5
	flinch_cd_time = 1.6
	poise = 99.0                             # 出招霸体
	walk_speed_m = 0.4


func _on_ready() -> void:
	stats["swaps"] = 0
	stats["breaks"] = 0


# ---------------- 自检接口 ----------------

func selftest_prep() -> void:
	_quick = true


func selftest_gap() -> float:
	return 1.2


## 自检：直接摆进“举平倒墨”（重头朝主角），停在窗口里最多 1.5 秒；主角站在它重头那边 0.9–1.2 米、面朝它，
## 原地 上 + J（惊鸿）往上挑：砍中中脊 → state == "break"（stats.breaks +1），换秤作废，重头还在原来那边。
func selftest_break() -> void:
	_face_player()
	_play("huancheng", "huancheng")
	t = 0.30
	frame = int(t * float(_clip()["fps"]))
	var evs: Array = _clip()["events"]
	while _ev_i < evs.size() and int(evs[_ev_i]["frame"]) <= frame:
		_ev_i += 1
	_hold_t = 1.5


# ---------------- 位置 ----------------

## 主角在重头那边多远（米，正 = 重头那边）：走路时按画出来的位置算
func _front_now() -> float:
	if player == null:
		return 99.0
	return (player.position.x - draw_px()) * float(facing) / PX_PER_M


func _front() -> float:
	return _front_now()


func _dx_m() -> float:
	if player == null:
		return 99.0
	return (player.position.x - draw_px()) / PX_PER_M


func _room_ahead(dist: float) -> bool:
	var to: float = _px2m(draw_px()) + dist * float(facing)
	return to >= arena_min_m - 0.01 and to <= arena_max_m + 0.01


# ---------------- 挨打 ----------------

## 这一刀是不是跳起来 / 往上挑砍中了中脊
func _spine_hit() -> bool:
	if player == null or not player.has_method("attack_rect"):
		return false
	var mv: String = str(player.get("_move"))
	if player.is_on_floor() and not SWING_MOVES.has(mv):
		return false
	var fr: Dictionary = frame_data()
	if fr.is_empty() or not (fr["hurt"] as Dictionary).has("spine"):
		return false
	var r: Rect2 = player.call("attack_rect")
	return r.intersects(_box_rect(fr["hurt"]["spine"]).grow(3.0))


func take_hit(dmg: float, dir: int, crit: bool) -> void:
	if is_dead():
		return
	_break_pending = state == "huancheng" and t >= break_window.x and t <= break_window.y and _spine_hit()
	super.take_hit(dmg, dir, crit)
	if not is_dead() and phase == 1 and hp <= max_hp * phase2_at:
		phase = 2
		since_swap = 99                      # 进二阶段：下一个动作先换秤，以后每招都换


## 12-22 新手感：砍中中脊照旧打断换秤；失衡攒满也是歪担倒地
func _react(dir: int, front: bool = false) -> void:
	if _break_pending:
		body.struck(dir, true)
		_on_hit(dir, false)
		body.broken = 1.8
		return
	super._react(dir, front)


func _on_break() -> void:
	stats["breaks"] += 1
	_hold_t = 0.0
	_play("break", "break")
	body.broken = 2.4                        # 图里第 29 帧才直起腰


func _on_hit(dir: int, crit: bool) -> void:
	if _break_pending:
		_break_pending = false
		_hold_t = 0.0
		stats["breaks"] += 1
		_play("break", "break")
		return
	if state == "break":
		return
	super._on_hit(dir, crit)


## 换秤后半段（墨已经倒过去大半）被砍死：死法图集是“重头朝前”，翻过来让重囊留在画面上原来那一头
func _die(dir: int) -> void:
	_break_pending = false
	_hold_t = 0.0
	if state == "huancheng" and t >= 0.6:
		facing = -facing
	super._die(dir)


# ---------------- 出招 ----------------

## 出招不先转身：重头 / 轻头朝哪边就是哪边（抽鞭本来就是往身后抽）
func _act(c: String) -> void:
	stats["attacks"] += 1
	since_swap += 1
	_play(c, c)


func _swap() -> void:
	stats["swaps"] += 1
	_play("huancheng", "huancheng")


func _advance(delta: float) -> void:
	if _hold_t > 0.0 and state == "huancheng" and t >= 0.55:
		_hold_t -= delta
		return
	super._advance(delta)


func _think(delta: float) -> void:
	if not _player_ok():
		if state == "walk":
			_commit_partial()
			_idle(1.0)
		return
	match state:
		"idle":
			_wait_t -= delta
			if _wait_t > 0.0 and not _quick:
				return
			var first: bool = _quick
			_quick = false
			var every: int = 1 if phase == 2 else 2
			var d: float = _front_now()
			if d >= 0.0:
				if since_swap >= every and not first and d <= whip_range:
					_swap()                  # 主角离得远（被墨浪推开了）就先接着夯，免得换过去又得马上换回来
				elif d >= hang_min and d <= hang_max:
					_act("hangnang")
				elif d > hang_max and _room_ahead(0.4):
					_walk()
				elif d < hang_min:
					_swap()                  # 贴在支点脚下：把重头换走，下一下轻头就在主角这边
				else:
					_wait_t = 0.3
			else:
				if (since_swap >= every and not first) or -d > whip_range:
					_swap()
				else:
					_act("choubian")
		"walk":
			var dn: float = _front_now()
			if dn < 0.0 or dn <= hang_max - 0.5 or not _room_ahead(0.2):
				_commit_partial()
				_idle(0.1)


func _on_end() -> void:
	match state:
		"huancheng":
			facing = -facing                 # 图集永远“重头朝前”：换完翻过来
			since_swap = 0
			_idle(0.35)
		"hangnang":
			_idle(_rng.randf_range(0.5, 0.9))
		"choubian":
			_idle(_rng.randf_range(0.4, 0.7))
		"break":
			_idle(0.3)
		_:
			super._on_end()
