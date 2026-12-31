extends "res://foes/foe.gd"
## 样板 BOSS（木人）：没有美术，只有几根棍子。两个用处：
##   1. 给新 BOSS 接脑子时照着抄的身子。脑子（mind/mind.gd）要身子提供什么、身子要向脑子报什么，
##      都在这一个文件里，带“脑子要的”“向脑子报”字样的就是；
##   2. 脑子的自检（test/t_mind.gd）拿它当对手，不用等哪个 BOSS 的美术。
## 它不在游戏流程里，哪个房间都不放。招和旋钮在 mind/sample_table.gd，这里一个数都不写死在挑招上。
## 时间单位是格（1/60 秒），长度是米。

signal risen

const Mind: GDScript = preload("res://mind/mind.gd")
const Table: GDScript = preload("res://mind/sample_table.gd")
const FAST: float = 8.0                      # 碰到人之前这么多格永远原速：预警和最后这一下不骗人
const SLOW: float = 0.35                     # 起手最多放慢到这个倍数
const QUICK: float = 1.25                    # 起手最多放快到这个倍数
const SIZE: Vector2 = Vector2(0.82, 1.81)
const WAKE: float = 6.0

var left: float = -5.0                       # 场地左右两头，放它的时候给
var right: float = 5.0
var passive: bool = false
var phase: int = 1
var state: String = "wait"                   # wait 等人来 / step 踱步 / act 出招 / turn 转身 / open 露空子 / dead
var move: String = "stand"                   # 正放着哪一段（招名或者走法）
var tf: float = 0.0                          # 放到第几格
var mind: Mind
var stats: Dictionary = {"strikes": {}, "parried": 0, "hits": 0, "opens": 0}

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _serial: int = 0
var _gait_k: float = 1.0
var _draw_k: float = 1.0                     # 起手放慢几倍，到第 _draw_to 格为止
var _draw_to: float = 0.0
var _linked: bool = false
var _done: bool = false                      # 这一招的刀已经了结了（架住了、闪过去了、砍中了）
var _fake: float = -1.0                      # 这一下是假动作：走到第几格收回去
var _his_hp: int = 0
var _open_t: float = 0.0


func _init() -> void:
	super()
	body = Body.new("BOSS")
	full = 40.0
	hp = full
	_rng.randomize()
	mind = Mind.new(self, _rng)
	assert(Mind.check(self).is_empty(), "身子缺：%s" % str(Mind.check(self)))
	mind.phase(Table.ACTS[0])


# ---------------- 和别的敌人一样的接口（见 foes/foe.gd） ----------------

func hurts() -> Dictionary[String, Rect2]:
	if dead():
		return {}
	return {"木人": Rect2(position.x - SIZE.x * 0.5, ground_y, SIZE.x, SIZE.y)}


func attacks() -> Array[Dictionary]:
	var h: Dictionary = _hit()
	if state != "act" or h.is_empty() or _done or _fake >= 0.0 or tf < float(h["win"][0]) or tf >= float(h["win"][1]):
		return []
	var a: float = position.x + facing * float(h["reach"][0])
	var b: float = position.x + facing * float(h["reach"][1])
	return [{"id": "sample-%d" % _serial, "rect": Rect2(minf(a, b), ground_y + 0.17, absf(b - a), 1.52), "dmg": int(h.get("dmg", 1)),
		"heavy": h["kind"] != "gold", "from_x": position.x}]


func wounded(hit: Dictionary) -> void:
	if dead():
		return
	if state == "wait":
		_wake()
	stats["hits"] += 1
	hp -= float(hit["dmg"])
	mind.edge = maxf(mind.edge - 0.08, -1.0)
	var r: int = body.struck(hit, state == "act")
	var next: float = full * float(Table.CUTS[phase - 1]) if phase <= Table.CUTS.size() else 0.0
	if hp <= 0.0:
		hp = 0.0
		state = "dead"
		fell.emit()
	elif hp <= next:                             # 血掉过一道坎：换下一幕的表
		phase += 1
		body.new_phase()
		mind.phase(Table.ACTS[phase - 1])
	elif r == Body.BREAK:
		_open(body.t)


## 金芒那一刀被架住。
func on_parried() -> void:
	stats["parried"] += 1
	_done = true
	mind.saw("parry", str(_serial))              # 向脑子报：他架住了这一刀
	if body.parried(1 if position.x >= player.position.x else -1, player.shell["daze"]) == Body.BREAK:
		_open(body.t)
		return
	var m: String = mind.foil("N")               # 问脑子：磕一下接着打、露空子，还是借力换一招
	match m:
		"go":
			pass
		"open":
			_open(50.0)
		_:
			mind.note(m)
			strike(m)


func on_dodged() -> void:
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	_done = true
	mind.saw_dodge(str(_serial))                 # 向脑子报：他闪过去了（是穿背还是闪开，脑子自己分）


# ---------------- 每一格 ----------------

func live(rate: float) -> void:
	if dead():
		return
	if body.phase != "":
		body.go(1.0)
	if state == "wait":
		if _ok() and absf(player.position.x - position.x) < WAKE:
			_wake()
		return
	mind.tick(rate)
	_walk(rate)
	if player != null and not passive and not dead():
		_look(rate)
		if state == "step":
			mind.step(rate)                      # 踱步的时候全交给脑子：它会叫 pace() / strike() / turn_round() / feint()


func _walk(rate: float) -> void:
	match state:
		"step":
			_shift(float(Table.GAITS.get(move, 0.0)) * _gait_k * rate / 60.0)
		"open":
			_open_t -= rate
			if _open_t <= 0.0:
				var m: String = mind.pressed("N") if _ok() else ""      # 缓过来了：先抢回主动
				if m != "":
					mind.note(m)
					strike(m)
				else:
					_idle()
		"turn":
			tf += rate
			if tf >= 14.0:
				facing = -facing
				_idle()
				mind.calm = minf(mind.calm, 20.0)
		"act":
			var q: Dictionary = Table.MOVES[move]
			var f0: float = tf
			tf += rate * (_draw_k if tf < _draw_to else 1.0)
			_shift(float(q.get("step", 0.0)) * (clampf(tf, 0.0, _c()) - clampf(f0, 0.0, _c())) / maxf(_c(), 1.0))
			if _fake >= 0.0:
				if tf >= _fake:                  # 假动作抬到这儿：收回去，问脑子真的接什么
					var real: String = mind.cut() if _ok() else ""
					if real != "":
						mind.note(real)
						strike(real)
					else:
						_idle()
						mind.fresh()
				return
			if not _linked and tf >= float(q["link"]):
				_linked = true
				var m: String = mind.link("N") if _ok() else ""      # 到了能接的那一格：问脑子接什么
				if m != "":
					mind.note(m)
					strike(m)
					return
			if tf >= float(q["n"]):
				_idle()
				mind.fresh()


## 看着他：向脑子报砍中了、他闪过去了、他跳了；他到背后去了问脑子回不回身。
func _look(rate: float) -> void:
	if player.hp < _his_hp and state == "act":
		_done = true
		mind.hit_him()
	_his_hp = player.hp
	if state != "act" or _fake >= 0.0:
		return
	var now: Array[Dictionary] = attacks()
	if not now.is_empty():
		if mind.eyes.in_air(ground_y):
			mind.saw("jump", str(_serial))
		if mind.eyes.dodging() and (now[0]["rect"] as Rect2).grow(0.12).intersects(player.hurt_rect()):
			_done = true
			mind.got = "dodge"
			mind.saw_dodge(str(_serial))
	if not _linked:
		var soon: float = 0.0 if mind.expects("through") else 4.0      # 料到他要往背后穿：刃一到就留神
		var m: String = mind.behind(rate, "N") if tf >= _c() + soon else ""
		if m != "":
			mind.note(m)
			strike(m)


# ---------------- 脑子要的：照它挑的去做 ----------------

## 主角在面前多远（负 = 在背后）。
func ahead() -> float:
	return (player.position.x - position.x) * facing


## 往前（1）或往后（-1）还有多少空地。
func room(s: int) -> float:
	return right - position.x if facing * s > 0 else position.x - left


## 出一招。
func strike(m: String) -> void:
	if bool(Table.MOVES[m].get("turn", false)):
		facing = -facing                         # 回身的招：先转过去
	_go(m, "act")
	mind.got = "hop" if m == str(mind.T.get("hop", "")) else "miss"      # 往后跃开的那一招：脑子知道接下来要扑回来
	stats["strikes"][m] = int(stats["strikes"].get(m, 0)) + 1
	_time_it()


## 假动作：抬起来像是要出 m，走到第 at 格收回去。起手照原速。
func feint(m: String, at: float) -> void:
	_go(m, "act")
	mind.got = "miss"
	_fake = at


## 踱步换个走法（stand / walk / back），k = 放快几倍。
func pace(m: String, k: float) -> void:
	if move != m:
		_go(m, "step")
	_gait_k = k


## 这会儿脚下是哪一种走法。
func gait() -> String:
	return move


## 现在能不能起手、换步。
func settled() -> bool:
	return state == "step"


## 不出手，只转过来。
func turn_round(_m: String) -> void:
	_go("turn", "turn")


## 这一招这会儿许不许出（BOSS 自己的规矩，比如封了影穿就不出只能靠影穿躲的招）。样板没有这种规矩。
func fair(_m: String) -> bool:
	return true


## 这一招是哪种：gold 架得住 / red 架不住 / grab 投技 / none 不伤人。
func kind_of(m: String) -> String:
	return str(Table.MOVES[m]["hit"]["kind"]) if Table.MOVES[m].has("hit") else "none"


## 这一招从现在起手，头一刀最快、最慢要过几格才碰到人。有它，脑子才不会挑来不及留活路的招。
func tell(m: String) -> Vector2:
	if not Table.MOVES[m].has("hit"):
		return Vector2.ZERO
	var c: float = float(Table.MOVES[m]["hit"]["win"][0])
	var span: float = c - FAST
	return Vector2(c, c) if span < 4.0 else Vector2(span / QUICK + FAST, span / SLOW + FAST)


# ---------------- 身子自己的事 ----------------

func _ok() -> bool:
	return player != null and not passive and not player.dead


func _hit() -> Dictionary:
	return Table.MOVES[move].get("hit", {}) if Table.MOVES.has(move) else {}


## 这一招的刃第几格到人跟前。
func _c() -> float:
	var h: Dictionary = _hit()
	return float(h["win"][0]) if not h.is_empty() else float(Table.MOVES[move]["n"])


## 起手该拉多长：等到裁判说的那一格（他的活路已经在手里了）再到。碰到人之前那几格不动。
func _time_it() -> void:
	var h: Dictionary = _hit()
	if h.is_empty():
		return
	var c: float = float(h["win"][0])
	var span: float = c - FAST
	if span < 4.0:
		mind.sent(move, c)                       # 向脑子报：出手了，几格以后到
		return
	var need: float = maxf(mind.wait_for(move), mind.tell_for(move))
	var t: float = maxf(c, need)
	if h.has("hold") and mind.holds():           # 能憋的招，问脑子这回憋不憋
		t += _rng.randf_range(float(h["hold"][0]), float(h["hold"][1]))
	_draw_k = clampf(span / maxf(t - FAST, 1.0), SLOW, QUICK)
	_draw_to = c - FAST
	mind.sent(move, span / _draw_k + FAST)


func _go(m: String, st: String) -> void:
	move = m
	state = st
	tf = 0.0
	_serial += 1
	_gait_k = 1.0
	_draw_k = 1.0
	_draw_to = 0.0
	_linked = false
	_done = false
	_fake = -1.0


func _idle() -> void:
	_go("stand", "step")


func _wake() -> void:
	state = "step"
	_his_hp = player.hp if player != null else 0
	mind.fresh(40.0)
	risen.emit()


func _open(ticks: float) -> void:
	stats["opens"] += 1
	_go("stand", "open")
	_open_t = ticks


## 往面前走 m 米（负 = 往后），不出场地，也不从主角身子里穿过去。
func _shift(m: float) -> void:
	if _ok():
		var d: float = ahead()
		if m > 0.0 and d > 0.0:
			m = clampf(d - 0.75, 0.0, m)
	position.x = clampf(position.x + facing * m, left, right)
