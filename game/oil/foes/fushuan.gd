extends "res://oil/foes/foe.gd"
## 伏闩（d004 方案 A · 杂兵 · 伏击 / 下段突袭）：横躺在地上像一根泡烂的黑门闩，底下一摊墨潭；主角走近“咔哒”一缩，贴地平冲。
##   · 插闩平冲（重 · 不亮，架不住）：贴地 3.6 米、判定只有 0.75 米高——跳起来就躲过去了，落下来正好劈它。
##   · 甩绳磕扫（轻 · 亮金芒，能架）：主角贴在它身后（绕过去 / 跳过去之后）时，尾绳往后半弧抽。
##   · 主角贴在它正前方太近、或者前面不够 3.6 米冲：先往后缩一身位（0.8 米）再冲（插闩要助跑）。
##   · 伪装时不动，只有墨潭隔一会儿冒一圈（不让初见无解偷袭，设计稿的建议）。
## 动作图集 oil/art/foes/fushuan/（仓库 tools/art/blender/foes/fushuan.py 烘、pack_foe.py 打包）。数值都是暂定。

const CHARGE: float = 3.6

@export_group("伏闩")
@export var charge_near: float = 1.0         # 主角在面前比这还近：先后缩
@export var charge_far: float = 4.6          # 这么远以内冲
@export var whip_back: float = 1.9           # 主角在身后这么近：甩绳

var pool_w: float = 1.0
var view_edge_eat: float = 1.2


func _init() -> void:
	max_hp = 4.0
	wake_dist = 4.0
	arena_min_m = 5.0
	arena_max_m = 10.0
	flinch_cd_time = 0.7
	poise = 0.0
	walk_speed_m = 0.6


func _on_ready() -> void:
	if has_clip("lurk"):
		_play("lurk", "wait")


func selftest_gap() -> float:
	return 1.5


## 伪装时墨潭隔一会儿冒一圈
func _on_loop() -> void:
	if state == "wait":
		_fx("drip", kp_or("mid", Vector2(oil_x(), 0.1)), 0.0)


func _on_wake() -> void:
	_play("wake", "wake")


func _room(dist: float) -> bool:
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
	if c == "chongshuan":
		_face_player()
	stats["attacks"] += 1
	_play(c, c)


## 平冲冲出去以后（图里已经在 3.6 米外）才能被打断；后缩那半秒不打断（免得画面跳回去）
func _on_hit(dir: int, crit: bool) -> void:
	if state == "chongshuan":
		if t < 1.12 or _flinch_cd > 0.0:
			return
		_commit(_root_now())
	elif state == "tui" or state == "wake":
		return
	elif state == "shuaisheng" and t >= 0.6 and t < 0.76:
		return
	super._on_hit(dir, crit)


func _think(delta: float) -> void:
	if not _player_ok():
		if state == "walk":
			_commit_partial()
			_idle(1.0)
		return
	var d: float = _front()
	match state:
		"idle":
			_wait_t -= delta
			if _wait_t > 0.0:
				return
			if d < 0.0:
				if -d < whip_back:
					_attack("shuaisheng")
				else:
					_play("wake", "flip")          # 一缩、掉个头
				return
			if d < charge_near:
				if _room(-0.8):
					_play("tui", "tui")
				else:
					_attack("shuaisheng")
				return
			if d <= charge_far:
				_face_player()
				if _room(CHARGE):
					_attack("chongshuan")
				elif _room(-0.8):
					_play("tui", "tui")
				else:
					_wait_t = 0.4
				return
			if _room(CHARGE + 0.5):
				_walk()
			else:
				_wait_t = 0.5                     # 再往前就冲不开了：原地伏着等
		"walk":
			var dn: float = _d_now()
			if dn < charge_far - 0.3 or dn < 0.0 or not _room(CHARGE + 0.05):
				_commit_partial()
				_idle(0.1)


func _on_end() -> void:
	match state:
		"flip":
			facing = -facing
			_idle(0.2)
		"wake":
			_idle(0.15)
		"tui":
			_idle(0.05)
		"chongshuan":
			_idle(_rng.randf_range(0.5, 0.9))
		"shuaisheng":
			_idle(_rng.randf_range(0.4, 0.7))
		_:
			super._on_end()
