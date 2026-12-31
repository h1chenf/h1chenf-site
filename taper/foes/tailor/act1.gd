extends "res://foes/foe.gd"
## 裁缝第一幕的一个来回，反复打。八秒，十二拍，一拍 40 格，头一刀碰上是第 0 格：
##   0 左刃，架　40 右刃从头顶劈，架　80 转一圈左刃，架　160 拿腿扫，跳　200 右刃从下往上撩，架
##   240 两片刃举过头顶憋住　290 整条刃亮起来，架不住　320 合上
##   亮了以后迎着她影穿过去，她就剪空了，334 到 440 归他砍（擦着刃穿的，还有主角自己那一下慢镜和暴击）；到点她把刃一挂，搭住他的刀，借劲转一圈，又抱回那个空位置，第 640 格再来
##   没穿着：她顺着劲转回来面朝他，第 560 格再来
## 拍子（beat）每一格都走，架住、砍中的停顿也算在里头；动作（tf）追着拍子走，停顿里慢，后头几格补上，所以刀总踩在拍子上。
## 她自己凑到够得着他的地方，太近了让开一点；他影穿的时候不追，刃亮起来以后不回头。
## 转着的时候两片刃护着身子，砍上去只磕一下；放腿扫、举着刃憋住的时候砍得进，只是打不断她。
## 只练这一个来回：她砍不死，每一轮开头两个人的血都补满。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const Pose: GDScript = preload("res://foes/tailor/pose.gd")
const Shade: GDScript = preload("res://foes/tailor/shade.gd")
const Strings: GDScript = preload("res://foes/tailor/strings.gd")

## 每一下：碰上在第几格，那时候他离她多远最合适（米），提前几格在哪片刃的尖上亮金芒（0 右 1 左）。没有金芒的架不住。
## 重手的远近算的是亮起来那一格（lit），而且 set 那一格就得凑好：影穿一步只有一米八，她站远了，一亮就穿的人会停在她刃底下
const BLOWS: Array[Dictionary] = [
	{"id": "1", "say": "头一刀", "beat": 0, "near": 1.6, "far": 2.05, "gold": 28, "by": 1},
	{"id": "2", "say": "从头顶劈", "beat": 40, "near": 1.6, "far": 1.95, "gold": 22, "by": 0},
	{"id": "3", "say": "转一圈砍", "beat": 80, "near": 1.6, "far": 2.10, "gold": 22, "by": 1},
	{"id": "sao", "say": "拿腿扫", "beat": 160, "near": 0.8, "far": 1.15},
	{"id": "4", "say": "往上撩", "beat": 200, "near": 1.5, "far": 1.95, "gold": 24, "by": 0},
	{"id": "jia", "say": "合上", "beat": 320, "near": 1.3, "far": 1.7, "set": 250, "lit": 290},
]
const KEYS: PackedInt32Array = [-112, 0, 40, 80, 160, 200, 320, 334, 440, 572]   ## 动作在这几格要正好对上拍子，中间匀着走
const SINK: int = -72                ## 抱着空位置，从这一格开始沉下去、转起来
const LIT: int = 290                 ## 重手亮起来（BLOWS 里也写着）
const LOCK: int = 284                ## 从这儿起不回头，也不再挪地方找他
const SHUT: int = 334                ## 两片刃合死了。他这时候已经到了她身后，就开始归他
const TURN: int = 344                ## 最晚到这儿，看他穿没穿过去
const TIRED: int = 412               ## 从这儿起挨刀只颤一下，不再往后让：她要收回来了
const CATCH: int = 424               ## 从这儿起砍她，刀就被挂住
const OVER: int = 440
const AGAIN: int = 640               ## 接对了，下一轮的头一刀
const SOON: int = 560                ## 没接对，快两拍
const HUG: int = 500                 ## 转完、抱好了。这时候砍她，她马上接着跳
const HUG_SOON: int = 432
const WAKE: float = 3.4              ## 他走到这么近，她才开始
const CLOSE: float = 0.75            ## 不从他身子里走过去
const COME: PackedFloat32Array = [0.010, 0.045, 0.060]   ## 往他跟前凑，一格最多几米：两脚都踩着、一只抬着、两只都离地
const YIELD: float = 0.022           ## 往后让，一格最多几米；他钻到她身子里来了，让得快一倍
const EASE: float = 0.005            ## 凑过去、让开，快慢一格最多变这么多，不一顿一顿的
const EARLY: int = 6                 ## 碰上之前这么多格不再挪
const FAR: float = 1.9               ## 归他砍的时候，离他最多这么远
const INSIDE: Rect2 = Rect2(0.0, 0.9, 1.3, 0.6)          ## 贴在她身上也躲不进刃的里圈：抡过来的是整条胳膊
const FULL: float = 24.0             ## 普通一刀拆一针

var state: String = "wait"           ## wait 等他过来 / dance 转着打 / open 剪空了，归他 / home 挂住刀，转回去 / turn 没穿着，转回来
var beat: int = SINK                 ## 这一轮的第几格
var clip: Dictionary
var tf: float = 0.0                  ## 动作放到第几格
var rounds: int = 0                  ## 第几轮
var edge: Vector2 = Vector2(-9.0, 9.0)           ## 胯能到的左右两头，房间给
var pose: Pose
var figure: Shade
var strings: Strings
var stats: Dictionary[String, int] = {}          ## 数一数，自检用
# 下面几样是 strings.gd 要看的：三根线都在，没有甩出去的刃和粉线
var phase: int = 1
var fight: Dictionary = {"ropes": [3]}
var origin: float = 0.0
var aim: float = 0.0
var flown: Dictionary = {}

var _at: PackedFloat32Array = []     # KEYS 对上动作的第几格
var _woke: bool = false
var _slip: int = 0                   # 这一轮：1 = 刃亮起来以后他迎着她穿了，-1 = 挨了重手
var _ahead: bool = true              # 他穿以前在她面前没有
var _hits: int = 0                   # 归他的时候，她往后让了几回
var _sway: float = 0.0               # 抱着空位置，慢慢晃
var _went: float = 0.0               # 这一格动作走了几格
var _drift: float = 0.0              # 这会儿凑过去多快（米每格），负的 = 往后让
var _since: float = 99.0             # 换到这段动作以后过了几格
var _blend: float = 8.0
var _cuts: Array[Array] = []         # 这一格换的动作：[左右翻不翻, 几格接过去]
var _fresh: bool = true
var _flash: float = 0.0
var _flinch: float = 0.0             # 挨了刀身子一缩，1 → 0
var _from_back: bool = false
var _his_hp: int = 0
var _last: String = ""               # 最近过去的是哪一下


func _init() -> void:
	super()
	Data.ready("act1")
	full = FULL
	hp = FULL
	facing = -1
	body = Body.new("BOSS")
	body.own_break = true
	body.lean_most = deg_to_rad(2.0)
	for k: int in KEYS:
		_at.append(float(Data.J["beat"]["frame"][k + int(Data.J["beat"]["lead"])]))
	pose = Pose.new()
	figure = Shade.new()
	strings = Strings.new()
	add_child(figure)
	add_child(strings)
	clip = Data.clip("lai")
	tf = _frame(-92)


func _ready() -> void:
	_draw_her()


# ---------------- 和别的敌人一样的接口（见 foes/foe.gd） ----------------

func dead() -> bool:
	return false


func fighting() -> bool:
	return _woke and _ok()


func hurts() -> Dictionary[String, Rect2]:
	return {"body": _rect(clip["hurt"][int(tf)])}


func attacks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var h: Dictionary = _live()
	if h.is_empty():
		return out
	var red: bool = h["kind"] == "red"
	var boxes: Array = h["box"][int(tf) - int(h["win"][0])].duplicate()
	if not red:
		boxes.append([INSIDE.position.x, INSIDE.position.y, INSIDE.end.x, INSIDE.end.y])
	for b: Array in boxes:
		out.append({"id": "%d/%s" % [rounds, h["id"]], "rect": _rect(b), "dmg": int(h["dmg"]), "heavy": red, "from_x": position.x})
	return out


func wounded(hit: Dictionary) -> void:
	if _warded():
		hit["warded"] = true
		hit["dmg"] = 0.0
		_count("磕开")
		if state == "open":                  # 挂住了：借他这一刀的劲转回去
			_count("挂住")
			_ring("caught")
			beat = OVER
			state = "home"
			_change("lai", _frame(OVER), 5.0)
		elif _hugging():
			_begin(SINK + 12)
		return
	_flash = 1.0
	_ring("cut")
	_from_back = int(hit["dir"]) == facing
	body.struck(hit)
	hp = maxf(hp - float(hit["dmg"]), 1.0)
	_count("砍中")
	if state == "open" and beat < TIRED and _since > 8.0:
		_reel()
	else:
		_flinch = 1.0


func on_parried() -> void:
	_tell("架住")


func on_dodged() -> void:
	_tell("擦着躲开")


func between(k: float) -> void:
	figure.between(k)


## 声音照着动作响。抱着空位置等的时候动作来回晃，单算一段，叫 bao：隔一阵绸子蹭一下。
func cue() -> Dictionary:
	if state == "wait":
		return {"who": "tailor", "clip": "bao", "t": 0.0, "n": 0.0}
	return {"who": "tailor", "clip": clip["name"], "t": tf, "n": float(int(clip["n"]))}


## 不跟着动作、跟着拍子和他的刀的，到那一刻自己叫一声。有哪几样见 core/sfx/sfx_table.json 的 foes.tailor。
func _ring(what: String) -> void:
	get_tree().call_group("sound", "mark", self, what)


## 练功房那一条：整个来回，从沉下去到又抱好。
func bar() -> Dictionary:
	if state == "wait":
		return {}
	var hs: Array = BLOWS.map(func(b: Dictionary) -> Array: return [int(b["beat"]) - SINK, 4, not b.has("gold")])
	return {"name": "裁缝的一个来回", "total": (SOON if state == "turn" else AGAIN) + 1, "at": beat - SINK, "hits": hs,
		"note": "第 %d 轮　%s" % [rounds, "归你砍，还剩 %d 格" % (OVER - beat) if state == "open" else "离她 %.1f 米" % absf(_gap())]}


# ---------------- 一格 ----------------

func live(rate: float) -> void:
	_flash = maxf(_flash - 0.2, 0.0)
	_flinch = maxf(_flinch - rate / 14.0, 0.0)
	if state == "wait":
		_wait(rate)
	else:
		beat += 1
		_play(rate)
		_on_beat()
	if player != null:
		_watch_him()
	_draw_her()


## 他挨了没有；刃亮起来以后，他是不是迎着她影穿了，或者用一招从她身上穿到背后去了（走过去的不算）。
func _watch_him() -> void:
	var lit: bool = state == "dance" and beat >= LIT
	if _his_hp > player.hp:
		_tell("挨了")
		if lit:
			_slip = -1
	_his_hp = player.hp
	if player.dodge_t < 0 and player.mv.is_empty():
		_ahead = _gap() > 0.0
	elif lit and _ahead and _slip == 0 and (player.dodge_t >= 0 or _gap() < 0.0):
		_slip = 1


## 抱着空位置慢慢晃，等他走近。他绕到另一边，就转过去面朝他。
func _wait(rate: float) -> void:
	_sway += rate
	_since += rate
	var f: float = _frame(-92) + 18.0 * sin(_sway * TAU / 150.0)
	_went = absf(f - tf)
	tf = f
	if not _ok():
		return
	if _gap() < -0.3:
		_change("lai", tf, 26.0, true)
	if absf(_gap()) < WAKE:
		_begin(SINK)


## 新的一轮：两个人的血都补满，从第 from 格跳起来。
func _begin(from: int) -> void:
	rounds += 1
	_woke = true
	state = "dance"
	beat = from
	hp = full
	if _ok():
		player.hp = player.full
		_his_hp = player.hp
	_slip = 0
	_hits = 0
	_last = ""
	_count("一轮")
	_change("lai", _frame(from), 16.0, _gap() < 0.0)


## 动作往前放，脚下跟着走。
func _play(rate: float) -> void:
	var f0: float = tf
	if clip["name"] == "lai":
		tf = _chase(rate)
	else:
		tf = minf(tf + rate, float(int(clip["n"]) - 1))
	_went = tf - f0
	_since += rate
	var m: float = _root(tf) - _root(f0)
	if str(clip["name"]).begins_with("ai") and not _from_back:
		m = -m * 0.6                         # 他绕到前头来砍：往后让
	elif state == "open" and m > 0.0:
		m *= clampf((FAR - absf(_gap())) / 0.4, 0.0, 1.0)        # 归他的这两秒，不退出他够得着的地方
	if rate >= 1.0:
		_drift = move_toward(_drift, _reach(), EASE)
		m += _drift
	_shift(m)


## 追着拍子走一步：停顿里最多走 rate，拖下的后头匀着补，到 KEYS 那一格正好对上。
func _chase(rate: float) -> float:
	for i: int in KEYS.size():
		if KEYS[i] >= beat:
			var go: float = (_at[i] - tf) / float(KEYS[i] - beat + 1)
			return tf + (minf(go, rate) if rate < 1.0 else go)
	return _at[-1]


## 第 b 格的时候，动作该放到第几格。
func _frame(b: int) -> float:
	for i: int in range(1, KEYS.size()):
		if KEYS[i] >= b:
			return lerpf(_at[i - 1], _at[i], float(b - KEYS[i - 1]) / float(KEYS[i] - KEYS[i - 1]))
	return _at[-1]


## 到了哪一格该做什么。
func _on_beat() -> void:
	for b: Dictionary in BLOWS:
		if beat == int(b["beat"]) + 1 and state == "dance":
			_last = b["say"]
		if b.has("gold") and state == "dance" and beat == int(b["beat"]) - int(b["gold"]):
			get_tree().call_group("ink", "glint", _tip.bind(int(b["by"])))
			_ring("glint")
	if beat % 40 == 0:                       # 顶上的八音盒一拍走一齿，数得着拍子
		_ring("bar" if beat % 160 == 0 else "beat")
	match state:
		"dance":
			if beat == LIT:
				_ring("lit")
			if beat >= TURN or (beat >= SHUT and _slip == 1 and _gap() < -0.2):
				_judge()
			elif _gap() < -0.05 and _since > 16.0 and _may_turn():
				_change("lai", tf, 10.0, true)
				_count("回头")
		"open":
			if clip["name"] != "lai" and (tf >= float(int(clip["n"]) - 1) or beat >= CATCH - 4):
				_change("lai", _frame(beat), 14.0)
			if beat >= OVER:
				state = "home"
		"home", "turn":
			if beat >= (AGAIN if state == "home" else SOON) + SINK:
				if _ok() and absf(_gap()) < WAKE:
					_begin(SINK)
				else:
					state = "wait"
					hp = full
					_sway = 0.0
					_change("lai", _frame(-92), 26.0, _gap() < 0.0)


## 剪完了：他穿过去了、人在她身后，就归他两秒；不然她转回来面朝他。
func _judge() -> void:
	var past: bool = _gap() < 0.0
	if _slip == 1 and past and _ok():
		state = "open"
		_count("归他")
		return
	state = "turn"
	var to: Dictionary = Data.clip("hui" if past else "zhuan")
	_change(to["name"], tf - float(to["from_"]), 6.0)


func _may_turn() -> bool:
	if player.dodge_t >= 0:
		return false
	return beat < -20 or (beat > 8 and beat < 24) or (beat > 48 and beat < 64) or (beat > 88 and beat < 108) or (beat > 206 and beat < LOCK)


## 挨了一刀，往后让开：头一刀从背后来，她往前一个踉跄转过身；后面几刀正面来，一左一右地仰。
func _reel() -> void:
	var n: int = 1 if beat < 378 else (2 if beat < 402 else 3)
	if _hits > 0:
		n = 3 if clip["name"] == "ai2" else 2
	_hits += 1
	_change("ai%d" % n, 0.0, 5.0)


# ---------------- 站在哪 ----------------

func _ok() -> bool:
	return player != null and not player.dead


## 他在她面前几米，负的 = 在她身后。
func _gap() -> float:
	return (player.position.x - position.x) * facing if player != null else 99.0


## 往面前挪 m 米。不出房间，也不从他身子里走过去，除非他正影穿。
func _shift(m: float) -> void:
	if _ok() and player.dodge_t < 0:
		var d: float = _gap()
		if d > 0.0 and m > 0.0:
			m = clampf(d - CLOSE, 0.0, m)
		elif d < -0.3 and m < 0.0:            # 他就在她身子里的时候不拦：往后退开，把他让到前头
			m = clampf(d + CLOSE, m, 0.0)
	position.x = clampf(position.x + facing * m, edge.x, edge.y)


## 照现在这样走下去，下一下碰上的时候他站得合不合适：远了凑过去，太近了让一让，匀在剩下的几格里。
func _reach() -> float:
	if state != "dance" or beat >= LOCK or not _ok() or player.dodge_t >= 0:
		return 0.0
	for b: Dictionary in BLOWS:
		var left: int = int(b["beat"]) - EARLY - beat
		if b.has("set") and beat < int(b["set"]):
			left = int(b["set"]) - beat
		if left <= 0:
			if beat <= int(b["beat"]):
				return 0.0                   # 快碰上了，站定
			continue
		var then: float = _gap() - (_root(_frame(maxi(int(b.get("lit", b["beat"])), beat))) - _root(tf))
		var feet: Array = clip["foot"][int(tf)]
		var up: int = int(int(feet[0]) == 0) + int(int(feet[2]) == 0)
		var back: float = YIELD * (2.0 if absf(_gap()) < CLOSE else 1.0)
		return clampf((then - clampf(then, b["near"], b["far"])) * 1.6 / left, -back, COME[up])        # 先快后慢，到了就站住
	return 0.0


## 动作第 f 格，胯离这段动作的起点几米。
func _root(f: float) -> float:
	var r: PackedFloat32Array = clip["root"]
	var i: int = clampi(int(f), 0, r.size() - 1)
	return lerpf(r[i], r[mini(i + 1, r.size() - 1)], f - i)


# ---------------- 打与被打 ----------------

## 这一格活着的是哪一下，没有就是空的。
func _live() -> Dictionary:
	if state == "dance":
		var k: int = int(tf)
		for h: Dictionary in clip["hits"]:
			if k >= int(h["win"][0]) and k < int(h["win"][1]):
				return h
	return {}


## 刃护着身子：砍上去只磕一下。
func _warded() -> bool:
	match state:
		"wait", "home", "turn":
			return true
		"open":
			return beat >= CATCH
	return beat < 104 or (beat >= 186 and beat < 236)


## 正抱着空位置，没在转。
func _hugging() -> bool:
	return state == "wait" or (state == "home" and beat >= HUG) or (state == "turn" and beat >= HUG_SOON)


## 相对胯、朝前为正的框 → 世界里的框。
func _rect(b: Array) -> Rect2:
	var x0: float = float(b[0]) if facing > 0 else -float(b[2])
	return Rect2(position.x + x0, ground_y + float(b[1]), float(b[2]) - float(b[0]), float(b[3]) - float(b[1]))


## 第 i 片刃的尖在世界的哪儿。
func _tip(i: int) -> Vector2:
	var t: Vector3 = pose.blade[i] * Vector3(0.0, Shade.TIP, 0.0)
	return Vector2(position.x + t.x * facing, ground_y + t.y)


## 整条刃亮到几成。
func warn() -> float:
	if state != "dance" or beat < LIT:
		return 0.0
	return clampf((beat - LIT + 1) / 6.0, 0.0, 1.0) * (1.0 - smoothstep(322.0, 334.0, beat))


func _count(what: String) -> void:
	stats[what] = stats.get(what, 0) + 1
	noted.emit("裁缝 " + what)


## 记一笔：哪一下，他怎么接的。
func _tell(how: String) -> void:
	var h: Dictionary = _live()
	for b: Dictionary in BLOWS:
		if b["id"] == h.get("id", ""):
			_last = b["say"]
	if _last != "":
		_count(_last + "，" + how)


# ---------------- 画 ----------------

## 换一段动作，从第 f 格放起，blend 格接过去。flip = 换一边朝，画面从现在的样子转过去。
func _change(to: String, f: float, blend: float, flip: bool = false) -> void:
	if flip:
		facing = -facing
	clip = Data.clip(to)
	tf = clampf(f, 0.0, float(int(clip["n"]) - 1))
	_since = 0.0
	_cuts.append([int(flip), blend])


func _draw_her() -> void:
	if not _cuts.is_empty():
		var flips: int = 0
		for q: Array in _cuts:
			flips += int(q[0])
			_blend = float(q[1])
		_cuts.clear()
		if not _fresh:
			if flips % 2 == 1:
				pose.flip()
			pose.hand_over(clip, tf, 0.0)
			_blend = clampf(pose.far / 0.13, _blend, maxf(_blend * 1.8, 9.0))
	_fresh = false
	origin = position.x
	pose.keep()
	pose.take(clip, tf, 0.0, _since, _blend)
	pose.press(Data.clip("ai1" if _from_back else "ai2"), 7.0, sin(_flinch * PI) * 0.30, false)
	pose.pin(clip, int(tf), position.x, float(facing), _went, state == "wait")
	pose.grip(position.x, float(facing), _went, clip)
	_went = 0.0
	figure.shine(warn())
	figure.flash(_flash)
	figure.show_pose(pose, position.x + body.jolt * 0.5, facing, -body.lean * 0.35)
	strings.show_lines(self)
