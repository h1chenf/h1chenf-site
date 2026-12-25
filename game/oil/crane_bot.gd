extends Node
## 拿假人打濡墨鹤，量它的打法（不开窗口）：
##   godot --headless --path game --fixed-fps 60 res://oil/crane_bot.tscn -- [假人] [每段秒数] [种子] [tiao]
## 最后写 tiao：鹤每挑一次招印一行（脑子的 [pick]）。
## 不写假人 = 四种都打。每种和同一只鹤连着打两段：前半场（鹤没到半血）、后半场（半血以后，鹤还记得前半场）。
## 假人都不还手，血当场补回去，只数挨了几刀；鹤不掉血，到点由这里把它拨到后半场，上檐那一套关掉，只看它在地上怎么打。
##   through 只会影穿，回回往鹤背后穿
##   parry   只会架，架不住的也去架
##   jump    只会跳，什么来了都跳
##   mix     会换办法：点墨架住，拖笔跳过去，连踢往后闪开
## 每段印一行 [cranebot]：挨几刀（哪一招打中的）、鹤各招出了几回、他到鹤背后以后鹤多久才回过头。
## 假人知道得比人多（直接看鹤这一招第几秒到），量的是鹤，不是人。

const PPM: float = 34.285714
const MOVES: PackedStringArray = ["dianmo", "tuobi", "hebu"]
const KINDS: PackedStringArray = ["through", "parry", "jump", "mix"]
const NAMES: Dictionary = {"dianmo": "点墨", "tuobi": "拖笔", "hebu": "连踢", "turn": "回身", "walk": "走近"}

var main: Node
var p: CharacterBody2D
var e: Node2D
var _kind: String = ""
var _secs: float = 60.0
var _seed: int = 1
var _hits: int = 0
var _hp0: int = 0
var _by: Dictionary = {}                     # 哪一招打中的 → 几刀
var _did: Dictionary = {}                    # 鹤做了什么 → 几回
var _last: String = ""
var _back_ticks: int = 0                     # 他在鹤背后、鹤还没回过头的格数
var _back_n: int = 0                         # 到背后去了几回
var _was_back: bool = false
var _t: int = 0
var _flee: bool = false


func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var kinds: PackedStringArray = KINDS
	var i: int = 0
	if a.size() > 0 and kinds.has(a[0]):
		kinds = [a[0]]
		i = 1
	if a.size() > i and a[i].is_valid_float():
		_secs = a[i].to_float()
	if a.size() > i + 1 and a[i + 1].is_valid_int():
		_seed = a[i + 1].to_int()
	var screen: Node = (load("res://screen.tscn") as PackedScene).instantiate()
	add_child(screen)
	_run.call_deferred(screen, kinds)


func _ticks(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


func _run(screen: Node, kinds: PackedStringArray) -> void:
	await _ticks(3)
	main = screen.canvas.get_child(0)
	p = main.player
	for kind: String in kinds:
		await _fresh(kind)
		for half: int in [1, 2]:
			await _bout(kind, half)
	get_tree().quit(0)


## 重进一次残亭：鹤是新的，什么都不记得。
func _fresh(kind: String) -> void:
	main.state = "play"
	main.black.modulate.a = 0.0
	p.visible = true
	p.control_locked = false
	main._enter_room("canting")
	await _ticks(3)
	e = main.enemy
	for f: Node2D in main.room.foes:
		f.passive = true                         # 右边两屏的洇影：站着别动
	e._rng.seed = _seed * 100 + KINDS.find(kind)
	seed(_seed)
	p.respawn(Vector2(e.px - 2.6 * PPM, 329.0), 0)
	p.use_ai_axis = true
	if e.get("mind") != null:
		e.mind.trace = OS.get_cmdline_user_args().has("tiao")


## 让这种假人跟这只鹤打 _secs 秒。half = 2：拨到后半场。
func _bout(kind: String, half: int) -> void:
	p.hp = 3
	_hits = 0
	_hp0 = p.hp
	_by.clear()
	_did.clear()
	_last = ""
	_back_ticks = 0
	_back_n = 0
	_was_back = false
	_t = 0
	_flee = false
	_kind = kind
	var sent0: int = int(e.mind.ref.tally["sent"]) if e.get("mind") != null else 0
	var reads0: Dictionary = e.mind.reads.duplicate() if e.get("mind") != null else {}
	for i: int in range(int(_secs * 60.0)):
		if half == 2:
			e.phase = 2                          # 后半场，但不让它上檐
			e._xz_ready = false
			e._xz_cd = 99.0
		await get_tree().physics_frame
	_kind = ""
	p.ai_axis = 0.0
	var by: PackedStringArray = PackedStringArray()
	for k: String in _by:
		by.append("%s %d" % [NAMES.get(k, k), _by[k]])
	var did: PackedStringArray = PackedStringArray()
	for k: String in ["dianmo", "tuobi", "hebu", "turn", "walk"]:
		did.append("%s %d" % [NAMES[k], int(_did.get(k, 0))])
	var line: String = "%s %s %.0f 秒：挨 %d 刀（%s）；鹤 %s；他到背后 %d 回，每回鹤背对着他 %.2f 秒" % [kind, "前半场" if half == 1 else "后半场", _secs,
		_hits, "、".join(by) if not by.is_empty() else "没有", "、".join(did), _back_n, float(_back_ticks) / 60.0 / maxf(float(_back_n), 1.0)]
	var mind: Variant = e.get("mind")
	if mind != null:
		var reads: PackedStringArray = PackedStringArray()
		for k: String in mind.reads:
			if int(mind.reads[k]) > int(reads0.get(k, 0)):
				reads.append("%s %d 回" % [k, int(mind.reads[k]) - int(reads0.get(k, 0))])
		line += "；这一段出了 %d 招，冲着习惯出的：%s；最后记得他 %s" % [int(mind.ref.tally["sent"]) - sent0, "、".join(reads) if not reads.is_empty() else "没有", " ".join(mind.mem.seen)]
		if half == 2:
			line += "；裁判两段的账：%s" % mind.ref.line()
	print("[cranebot] ", line)


func _physics_process(_d: float) -> void:
	if _kind == "" or e == null or p == null:
		return
	_t += 1
	main.state = "play"                          # 挨了刀也不走“黑场重来”
	main.state_t = 20.0
	if p.hp < _hp0:
		_hits += _hp0 - p.hp
		_by[e.state] = int(_by.get(e.state, 0)) + (_hp0 - p.hp)
		p.hp = 3                                 # 只数挨了几刀，不让他死
		if e.get("mind") != null:
			e.mind.hit_him()                     # 血当场补回去了，鹤看不见这一下中了：这里替它报
	_hp0 = p.hp
	if e.state != _last and NAMES.has(e.state):
		_did[e.state] = int(_did.get(e.state, 0)) + 1
	_last = e.state
	var back: bool = e._front() < -0.3
	if back and not MOVES.has(e.state):
		_back_ticks += 1
		if not _was_back:
			_back_n += 1
	_was_back = back and not MOVES.has(e.state)
	_play()


## 鹤这一招下一下还有几格碰到人（-1 = 没有刀要来，或者够不着他）。照动作表一帧一帧看：哪一帧的框碰得到他现在站的地方。
func _eta() -> float:
	if not MOVES.has(e.state):
		return -1.0
	var c: Dictionary = e.D["clips"][e.clip]
	var fps: float = float(c["fps"])
	var me: Rect2 = p.hurt_rect().grow_individual(3.0, 0.0, 3.0, 0.0)
	for i: int in range(e.frame, int(c["n"])):
		var t0: float = float(i) / fps
		for a: Dictionary in c["frames"][i]["atk"]:
			if not (e._box_rect(a["r"]) as Rect2).intersects(me):
				continue
			for h: Dictionary in c["hits"]:
				if h["id"] != a["id"] or e.t > float(h["t1"]) or t0 > float(h["t1"]) or t0 + 1.0 / fps < float(h["t0"]):
					continue
				return maxf((maxf(t0, float(h["t0"])) - e.t) * 60.0, 0.0)
	return -1.0


func _play() -> void:
	p.ai_axis = 0.0
	p.ai_run = false
	if p.is_dead() or p.control_locked:
		return
	var gap: float = e.px - p.position.x
	var f: float = e._front()
	var eta: float = _eta()
	if not MOVES.has(e.state):
		_flee = false
	if _flee:                                    # 连踢：闪开以后接着往远处走，等它落完墨
		p.ai_axis = -signf(gap)
		return
	if eta < 0.0:
		if p._dodge_t < 0.0 and not p.swinging:
			p._set_facing(1 if gap >= 0.0 else -1)
		if f >= 0.0 and not MOVES.has(e.state):  # 没事就在它面前站着：一阵站在点墨的距离，一阵站近
			var want: float = 2.7 if (_t / 420) % 2 == 0 else 1.6
			if f > want + 0.25:
				p.ai_axis = signf(gap)
			elif f < want - 0.25:
				p.ai_axis = -signf(gap)
		return
	if p._dodge_t >= 0.0:
		return                                   # 还在影穿里：不乱按
	var way: String = _kind
	if _kind == "mix":
		way = "parry" if e.state == "dianmo" else ("jump" if e.state == "tuobi" else "away")
	match way:
		"parry":
			if eta <= 4.0:
				p._set_facing(1 if gap >= 0.0 else -1)
				p.do_parry()
		"through":
			if eta <= 5.0:
				p.ai_axis = signf(gap) if absf(gap) > 1.0 else float(p.facing)
				p._set_facing(int(p.ai_axis))
				p.do_dodge()
		"jump":
			if eta <= 7.0:
				p.do_jump()
		"away":
			if eta <= 5.0:
				p.ai_axis = -signf(gap) if absf(gap) > 1.0 else -float(p.facing)
				p._set_facing(int(p.ai_axis))
				p.do_dodge()
				_flee = true
