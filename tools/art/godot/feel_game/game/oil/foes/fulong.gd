extends "res://oil/foes/foe.gd"
## 负笼（d004 方案 D · 杂兵 · 守位 / 硬面屏障）：交叉封条封死的两只竹箱笼泡成的墨墩，箱后一截无头软背，背上垂一条粗墨臂。
##   · 正面（箱面）砍不动：伤害减半、不溅墨、不打断出招（霸体）；绕到背后（影穿穿身过去）或从上面跳劈打背，吃全额、会被打断。
##   · 垂绳钝拍（轻 · 亮金芒，能架）：主角在面前 2 米内；叠箱压进（重 · 不亮，架不住）：正面连挨两刀、或僵持太久时扛箱前撞 2.4 米。
##   · 主角绕到背后，它要停一拍、原地跺两步才转得过来（turn），这就是绕背的窗口；背后挨刀踉跄完马上转。
## 动作图集 oil/art/foes/fulong/（仓库 tools/art/blender/foes/fulong.py 烘、pack_foe.py 打包）。数值都是暂定（设计稿的提议）。

@export_group("负笼")
@export var front_mult: float = 0.5          # 正面（箱面）伤害倍数
@export var chuisheng_range: float = 2.0     # 主角在面前这么近（米）出垂绳钝拍
@export var push_range: float = 3.4          # 这么近时可能扛箱前撞
@export var push_chance: float = 0.35
@export var stall_time: float = 2.6          # 主角在面前 3 米内耗这么久不走 → 前撞
@export var turn_delay: float = 0.55         # 主角到背后多久它开始转身

var pool_w: float = 0.9                      # 死后墨潭半宽（foe_view 读）
var view_edge_eat: float = 1.6
var _front_hits: Array = []
var _behind_t: float = 0.0
var _stall_t: float = 0.0
var _last_front: bool = true


func _init() -> void:
	max_hp = 7.0
	wake_dist = 5.0
	arena_min_m = 9.0
	arena_max_m = 14.0
	flinch_cd_time = 0.9
	poise = 0.0
	walk_speed_m = 0.375


func selftest_gap() -> float:
	return 1.2


## 主角在它面朝的那边（砍在箱面上）；从上面（离地 0.9 米以上）劈下来的算打在背上；转身过半按转过去的朝向算
func _hit_from_front() -> bool:
	if player == null:
		return true
	var above: float = (ground_y - player.position.y) / PX_PER_M
	if above > 0.9:
		return false
	if state == "turn" and t > 0.33:
		return _front() < 0.15          # 转过半身，箱面已经朝向身后那边了
	return _front() > -0.15


func _damage_mult() -> float:
	return front_mult if _last_front else 1.0


func take_hit(dmg: float, dir: int, crit: bool) -> void:
	if is_dead():
		return
	_last_front = _hit_from_front() and not (body.phase in ["air", "down", "rise"])      # 12-22 翻倒的时候箱面护不住
	if not _last_front:
		super.take_hit(dmg, dir, crit)
		return
	# 正面：刀砍在湿竹箱上，闷响一下——减半、不溅墨、不打断出招
	stats["hits"] += 1
	if state == "wait" and not passive:
		_wake()
	hp -= front_mult * dmg
	flash = 0.05
	wobble = 0.0 if Feel.on else 0.5
	_front_hits.append(_clock)
	if hp <= 0.0:
		hp = 0.0
		_die(dir)
		return
	if Feel.on:
		_react(dir, true)                    # 12-22 箱面：轻刀只晃一下，重刀僵半秒退半步
		return
	if (state == "idle" or state == "walk") and has_clip("hit_front"):
		_commit_partial()
		_play("hit_front", "hit_front")


## 背后挨刀：出招里的“出手”那段是霸体；叠箱压进收招时被打断，先把这一冲的位移落地（图里已经冲出去了）
func _on_hit(dir: int, crit: bool) -> void:
	if state == "diexiang":
		if t < 1.14 or _flinch_cd > 0.0:
			return
		_commit(_root_now())
	elif state == "chuisheng" and t >= 0.74 and t < 0.92:
		return
	elif state == "turn" and t > 0.3:
		return
	super._on_hit(dir, crit)


func _room_ahead(dist: float) -> bool:
	var to: float = _px2m(draw_px()) + dist * float(facing)     # 走路时 px 还没落地，按画出来的位置算
	return to >= arena_min_m - 0.01 and to <= arena_max_m + 0.01


## 这一帧图里根已经走了多少米（模型坐标，负 = 往前）：挨打框挂在 root 上，拿它的中心和站定时比
func _root_now() -> float:
	var c: Dictionary = _clip()
	if c.is_empty() or bool(c["loop"]) or absf(float(c.get("move", 0.0))) < 0.01:
		return 0.0
	var b: Array = frame_data().get("hurt", {}).get("body", [])
	var b0: Array = D["clips"]["idle"]["frames"][0]["hurt"]["body"]
	if b.size() < 4 or b0.size() < 4:
		return 0.0
	return (float(b[0]) + float(b[2])) * 0.5 - (float(b0[0]) + float(b0[2])) * 0.5


## 冲到半路被砍死：先把图里已经走出去的那段落地，死在画面上的位置（不然会跳回起点）
func _die(dir: int) -> void:
	var m: float = _root_now()
	if absf(m) > 0.01:
		_commit(m)
	super._die(dir)


## 主角在面前多远（米）：走路时按画出来的位置算
func _d_now() -> float:
	if player == null:
		return 99.0
	return (player.position.x - draw_px()) * float(facing) / PX_PER_M


func _attack(c: String) -> void:
	# 不像别的怪那样出招前瞬间转过来：负笼笨重，转身要专门的 turn
	stats["attacks"] += 1
	_play(c, c)


func _think(delta: float) -> void:
	if not _player_ok():
		if state == "walk":
			_commit_partial()
			_idle(1.0)
		return
	var d: float = _front()
	_behind_t = _behind_t + delta if d < -0.2 else 0.0
	_stall_t = _stall_t + delta if (d > 0.0 and d < 3.0) else maxf(_stall_t - delta, 0.0)
	while not _front_hits.is_empty() and _clock - float(_front_hits[0]) > 1.6:
		_front_hits.pop_front()
	match state:
		"idle":
			_wait_t -= delta
			if _behind_t > turn_delay and _wait_t <= 0.2:
				_play("turn", "turn")
				return
			if _wait_t > 0.0 or d < 0.0:
				return
			if (_front_hits.size() >= 2 or _stall_t > stall_time) and d < push_range + 0.4 and _room_ahead(2.4):
				_front_hits.clear()
				_stall_t = 0.0
				_attack("diexiang")
				return
			if d < chuisheng_range:
				_attack("chuisheng")
				return
			if d < push_range and _rng.randf() < push_chance and _room_ahead(2.4):
				_attack("diexiang")
				return
			if d > 1.7 and _room_ahead(0.4):
				_walk()
			else:
				_wait_t = 0.3
		"walk":
			var dn: float = _d_now()
			if dn < 1.8 or dn < 0.0 or not _room_ahead(0.2):
				_commit_partial()
				_idle(0.12)


func _on_end() -> void:
	match state:
		"turn":
			facing = -facing
			_behind_t = 0.0
			_idle(0.25)
		"diexiang":
			_idle(0.35)
		"chuisheng":
			_idle(_rng.randf_range(0.4, 0.8))
		"hit_front":
			_idle(0.1)
		"hit":
			# 背后挨了一刀：缓过来就转身（不然会被一直按在背上砍）
			if _behind_t > 0.1 and _player_ok():
				_play("turn", "turn")
			else:
				super._on_end()
		_:
			super._on_end()
