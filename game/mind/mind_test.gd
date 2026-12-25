extends Node
## 脑子的自检（不开窗口）：godot --headless --path game --fixed-fps 60 res://mind/mind_test.tscn
## 拿样板 BOSS（mind/sample_boss.gd，没有美术）当对手，真的主角由假人按键，在崖脚那间的空地上打。查的是脑子本身：
##   身子接得齐不齐；第一幕是不是只照固定的几句打；只会一招的假人是不是越往后的幕越吃亏；会换办法的假人是不是不吃亏；
##   裁判记的账里“没留活路的刀”是不是 0；假动作是不是只在该有的幕里有；不写旋钮的老表还跑不跑得起来。
## 每条打印 [mindtest]，全过退出码 0。改了表里的数不用改这里（照趋势查，不照死数查）。
## 后面可以写：-- 30 每一段打几秒（不写是 40）；-- 30 7 再加随机种子；-- 30 7 tiao 她每挑一次招印一行。
##
## 假人（都不还手，血当场补回去，只数挨了几刀）：
##   through 只会影穿，回回往它背后穿        parry 只会架，架不住的也去架
##   mix     会换办法：金芒能架就架、架刀没好就闪；红光就闪

const Boss: GDScript = preload("res://mind/sample_boss.gd")
const Table: GDScript = preload("res://mind/sample_table.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const PPM: float = 34.285714
const X0: float = 3760.0                     # 崖脚那间里的一段平地（像素）
const X1: float = 4240.0

var main: Node
var p: CharacterBody2D
var b: Node2D
var _n: int = 0
var _fails: Array[String] = []
var _kind: String = ""                       # 这会儿是哪种假人
var _hits: int = 0
var _hp0: int = 0
var _secs: float = 40.0
var _seed: int = 1
var _starts: Array[String] = []              # 这一段里她每一串的头一招
var _was_step: bool = true


func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if a.size() > 0 and a[0].is_valid_float():
		_secs = a[0].to_float()
	if a.size() > 1 and a[1].is_valid_int():
		_seed = a[1].to_int()
	var screen: Node = (load("res://screen.tscn") as PackedScene).instantiate()
	add_child(screen)
	_run.call_deferred(screen)


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[mindtest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _ticks(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


func _run(screen: Node) -> void:
	await _ticks(3)
	main = screen.canvas.get_child(0)
	p = main.player
	main.state = "play"
	main.black.modulate.a = 0.0
	p.visible = true
	p.control_locked = false
	p.use_ai_axis = true
	p.position = Vector2(X0 + 60.0, 329.0)
	main._enter_room("luobiying")
	await _ticks(3)
	if main.enemy != null:
		main.enemy.passive = true                # 这间原来的敌人：站着别动
	for f: Node2D in main.room.foes:
		f.passive = true

	_check(Mind.check(Boss.new()).is_empty(), "样板身子上脑子要的东西是齐的")

	var took: Dictionary = {}                    # 假人 → 各幕挨了几刀
	var unfair: int = 0
	var short: int = 0
	var sent: int = 0
	var feints: Array[int] = [0, 0, 0]
	var reads: Array[int] = [0, 0, 0]
	var openers: Array = []
	var parry_reads: int = 0
	for kind: String in ["through", "parry", "mix"]:
		took[kind] = []
		for act: int in range(1, Table.ACTS.size() + 1):
			await _bout(kind, act, Table.ACTS[act - 1])
			took[kind].append(_hits)
			unfair += int(b.mind.ref.tally["unfair"])
			short += int(b.mind.ref.tally["short"])
			sent += int(b.mind.ref.tally["sent"])
			feints[act - 1] += b.mind.feints
			for k: String in b.mind.reads:
				reads[act - 1] += int(b.mind.reads[k])
			parry_reads += int(b.mind.reads.get("parry", 0))
			if act == 1 and kind == "mix":
				openers = _starts.duplicate()
			print("[mindtest]        %s 第 %d 幕 %.0f 秒：挨 %d 刀；%s；冲着习惯出招 %s，假的 %d 回" % [kind, act, _secs, _hits, b.mind.ref.line(), str(b.mind.reads), b.mind.feints])
	_check(sent > 60, "她一直在出手（一共 %d 刀）" % sent)
	_check(unfair == 0, "裁判的账：出手时没留活路的刀 %d（该是 0）" % unfair)
	_check(short == 0, "冲着习惯去的刀，预兆都够长（不够的 %d）" % short)
	var firsts: Array = []
	for ph: Array in Table.ACTS[0]["phrases"]:
		firsts.append(ph[0])
	var rote: bool = openers.size() >= 4
	for m: String in openers:
		rote = rote and firsts.has(m)
	_check(rote, "第一幕只照固定的几句起手（%s）" % " ".join(openers.slice(0, 8)))
	_check(feints[0] == 0 and reads[0] == 0, "第一幕不针对、不用假的（针对 %d，假的 %d）" % [reads[0], feints[0]])
	_check(feints[2] > 0, "第三幕用了假动作或者憋招（%d 回）" % feints[2])
	_check(reads[1] > 0 and reads[2] > 0, "第二、三幕针对了他的习惯（%d、%d 回）" % [reads[1], reads[2]])
	var th: Array = took["through"]
	_check(int(th[0]) <= 1 and int(th[2]) > int(th[0]) and int(th[1]) + int(th[2]) >= 4, "只会影穿的越往后越吃亏（各幕挨 %s 刀）" % str(th))
	var pa: Array = took["parry"]
	_check(int(pa[0]) + int(pa[1]) + int(pa[2]) >= 6 and parry_reads > 0, "只会架的吃亏，她还因为他老架多挑了架不住的招（各幕挨 %s 刀，多挑了 %d 回）" % [str(pa), parry_reads])
	var mx: Array = took["mix"]
	_check(int(mx[0]) + int(mx[1]) + int(mx[2]) <= 2, "会换办法的不吃亏（各幕挨 %s 刀）" % str(mx))

	var plain: Dictionary = (Table.ACTS[1] as Dictionary).duplicate(true)      # 老表：把旋钮摘掉
	plain.erase("dial")
	await _bout("through", 1, plain)
	_check(b.mind.old and b.mind.reads.is_empty() and int(b.mind.ref.tally["sent"]) > 5, "不写旋钮的老表照样能打，不记人、不针对（出了 %d 刀）" % int(b.mind.ref.tally["sent"]))

	print("[mindtest] ", "全部通过（%d 条）" % _n if _fails.is_empty() else "没过 %d 项：%s" % [_fails.size(), "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


## 摆一个新的样板 BOSS，换上这一幕的表，让这种假人跟它打 _secs 秒。
func _bout(kind: String, act: int, table: Dictionary) -> void:
	if b != null:
		b.queue_free()
		await _ticks(2)
	b = Boss.new()
	b.arena_min_x = X0
	b.arena_max_x = X1
	b.px = X0 + 300.0
	b.ground_y = 330.0
	b.player = p
	b.fx = main
	main.world.add_child(b)
	b._rng.seed = _seed * 1000 + act * 10 + ["through", "parry", "mix"].find(kind)
	seed(_seed)
	b.phase = act
	b.mind.phase(table)
	b.mind.trace = OS.get_cmdline_user_args().has("tiao")
	if b.mind.trace:
		print("[mindtest] ---- %s 第 %d 幕 ----" % [kind, act])
	p.respawn(Vector2(X0 + 120.0, 329.0), 0)
	p.use_ai_axis = true
	p.hp = 3
	_kind = kind
	_hits = 0
	_hp0 = p.hp
	_starts.clear()
	_was_step = true
	await _ticks(int(_secs * 60.0))
	_kind = ""
	p.ai_axis = 0.0


func _physics_process(_d: float) -> void:
	if _kind == "" or b == null or p == null:
		return
	main.state = "play"                          # 挨了刀也不走“黑场重来”
	main.state_t = 20.0
	if p.hp < _hp0:
		_hits += _hp0 - p.hp
		p.hp = 3                                 # 只数挨了几刀，不让他死
	_hp0 = p.hp
	_note_opener()
	_play()


## 记下她每一串的头一招（从踱步直接起手的那一招）。
func _note_opener() -> void:
	if b.state == "act" and _was_step and not bool(Table.MOVES[b.move].get("turn", false)):      # 他到背后去了回身的那一下不算
		_starts.append(b.move)
	_was_step = b.state == "step"


## 她这一刀还有几格碰到人（-1 = 没有刀要来，或者够不着）。
func _eta() -> float:
	if b.state != "act" or b._done or b._fake >= 0.0:
		return -1.0
	var h: Dictionary = b._hit()
	if h.is_empty() or b.tf >= float(h["win"][1]):
		return -1.0
	var d: float = b.ahead()
	if d < float(h["reach"][0]) - 0.6 or d > float(h["reach"][1]) + 0.9:
		return -1.0
	var c: float = float(h["win"][0])
	if b.tf >= c:
		return 0.0
	var slow: float = clampf(minf(c, b._draw_to) - b.tf, 0.0, 9999.0)
	return slow / maxf(b._draw_k, 0.1) + (c - b.tf - slow)


func _play() -> void:
	p.ai_axis = 0.0
	p.ai_run = false
	if p.is_dead() or p.control_locked:
		return
	var gap: float = b.px - p.position.x
	var eta: float = _eta()
	if eta < 0.0:
		if p._dodge_t < 0.0 and not p.swinging:
			p._set_facing(1 if gap >= 0.0 else -1)
		if absf(gap) > 1.7 * PPM:                # 没事就站在它跟前一米七
			p.ai_axis = signf(gap)
		return
	var gold: bool = str(b._hit()["kind"]) == "gold"
	var parry_now: bool = _kind == "parry" or (_kind == "mix" and gold and p._parry_cd * 60.0 <= eta)
	if parry_now:
		if eta <= 4.0 and p._dodge_t < 0.0:
			p._set_facing(1 if gap >= 0.0 else -1)
			p.do_parry()
		return
	if p._dodge_t >= 0.0:
		return                                   # 还在影穿里：不乱按
	if eta <= 5.0:
		p.ai_axis = signf(gap) if absf(gap) > 1.0 else float(p.facing)      # 往它背后穿
		p._set_facing(int(p.ai_axis))
		p.do_dodge()
