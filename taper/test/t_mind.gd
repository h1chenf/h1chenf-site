extends RefCounted
## 脑子的自检：拿样板 BOSS（mind/sample_boss.gd，没有美术）当对手，假人按键操控真的主角，在灰模房左边那段空地上打。查的是脑子本身：
##   身子接得齐不齐；第一幕是不是只照固定的几句打；只会一招的假人是不是越往后的幕越吃亏；会换办法的假人是不是不吃亏；
##   裁判记的账里“没留活路的刀”是不是 0；假动作是不是只在该有的幕里有；不写旋钮的老表还跑不跑得起来。
## 改了表里的数不用改这里（照趋势查，不照死数查）。命令行加 --seed=7 换随机种子，加 --trace 它每挑一次招印一行。
##
## 假人都不还手，血当场补回去，只数挨了几刀：
##   through 只会影穿，回回往它背后穿        parry 只会架，架不住的也去架
##   mix     会换办法：金芒能架就架、架刀没好就闪；红光就闪

const Boss: GDScript = preload("res://mind/sample_boss.gd")
const Table: GDScript = preload("res://mind/sample_table.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const KINDS: PackedStringArray = ["through", "parry", "mix"]
const LEFT: float = -13.9
const SECS: int = 40

var t: Node
var h: CharacterBody3D
var b: Boss
var hits: int = 0
var starts: PackedStringArray = []           # 这一段里它每一串的头一招
var _was_step: bool = true
var _seed: int = 1


func run(test: Node) -> void:
	t = test
	h = t.main.hero
	_seed = int(t.main.args.get("seed", "1"))
	var bare: Boss = Boss.new()
	t.ok(Mind.check(bare).is_empty(), "样板身子上脑子要的东西是齐的", Mind.check(bare))
	bare.free()
	h.pad.ghost = true
	var took: Dictionary[String, Array] = {}
	var sum: Dictionary[String, int] = {"unfair": 0, "short": 0, "sent": 0}
	var feints: Array[int] = [0, 0, 0]
	var reads: Array[int] = [0, 0, 0]
	var openers: PackedStringArray = []
	var parry_reads: int = 0
	for kind: String in KINDS:
		took[kind] = []
		for act: int in [1, 2, 3]:
			await _bout(kind, act, Table.ACTS[act - 1])
			took[kind].append(hits)
			for k: String in sum:
				sum[k] += int(b.mind.ref.tally[k])
			feints[act - 1] += b.mind.feints
			for k: String in b.mind.reads:
				reads[act - 1] += int(b.mind.reads[k])
			parry_reads += int(b.mind.reads.get("parry", 0))
			if OS.is_stdout_verbose():
				print("  %s 第 %d 幕：挨 %d 刀；%s；冲着习惯 %s，假的 %d 回；架住 %d 刀" % [kind, act, hits, b.mind.ref.line(), b.mind.reads, b.mind.feints, b.stats["parried"]])
			if act == 1 and kind == "mix":
				openers = starts.duplicate()
	t.ok(sum["sent"] > 60, "它一直在出手", sum["sent"])
	t.ok(sum["unfair"] == 0, "出手时没留活路的刀，一刀都没有", sum["unfair"])
	t.ok(sum["short"] == 0, "冲着习惯去的刀，预兆都够长", sum["short"])
	var firsts: Array = Table.ACTS[0]["phrases"].map(func(ph: Array) -> String: return ph[0])
	t.ok(openers.size() >= 4 and Array(openers).all(func(m: String) -> bool: return m in firsts), "第一幕只照固定的几句起手", openers)
	t.ok(feints[0] == 0 and reads[0] == 0, "第一幕不针对、不用假的", [reads[0], feints[0]])
	t.ok(feints[2] > 0, "第三幕用了假动作或者憋招", feints[2])
	t.ok(reads[1] > 0 and reads[2] > 0, "第二、三幕针对了他的习惯", reads)
	var th: Array = took["through"]
	t.ok(th[0] <= 1 and th[2] > th[0] and th[1] + th[2] >= 4, "只会影穿的越往后越吃亏", th)
	t.ok(took["parry"][0] + took["parry"][1] + took["parry"][2] >= 6 and parry_reads > 0, "只会架的吃亏，它还多挑了架不住的招", [took["parry"], parry_reads])
	t.ok(took["mix"][0] + took["mix"][1] + took["mix"][2] <= 2, "会换办法的不吃亏", took["mix"])

	var plain: Dictionary = Table.ACTS[1].duplicate(true)      # 老表：把旋钮摘掉
	plain.erase("dial")
	await _bout("through", 1, plain)
	t.ok(b.mind.old and b.mind.reads.is_empty() and int(b.mind.ref.tally["sent"]) > 5, "不写旋钮的老表照样能打，不记人、不针对", b.mind.ref.tally["sent"])
	_drop()
	h.pad.ghost = false
	h.pad.fake.clear()
	await t.put(0.0)


func _drop() -> void:
	if b != null:
		b.get_parent().remove_child(b)
		b.queue_free()
		b = null


## 摆一个新的样板 BOSS，换上这一幕的表，让这种假人跟它打 SECS 秒。
func _bout(kind: String, act: int, table: Dictionary) -> void:
	_drop()
	b = Boss.new()
	b.left = LEFT
	b.right = LEFT + 14.0
	b.player = h
	t.main.room.put(b, Vector2(LEFT + 8.75, 0.0))
	b._rng.seed = _seed * 1000 + act * 10 + KINDS.find(kind)
	seed(_seed)
	b.phase = act
	b.mind.phase(table)
	b.mind.trace = t.main.args.has("trace")
	h.reset(Vector2(LEFT + 3.5, 0.0))
	hits = 0
	starts.clear()
	_was_step = true
	for i: int in SECS * 60:
		if h.hp < h.Nums.HP:
			hits += h.Nums.HP - h.hp
			h.hp = h.Nums.HP                         # 只数挨了几刀，不让他倒下
		if b.state == "act" and _was_step and not bool(Table.MOVES[b.move].get("turn", false)):      # 他到背后去了回身的那一下不算
			starts.append(b.move)
		_was_step = b.state == "step"
		_play(kind)
		await t.ticks(1)
	h.pad.fake.clear()


## 这一刀还有几格碰到人（-1 = 没有刀要来，或者够不着）。
func _eta() -> float:
	var q: Dictionary = b._hit()
	if b.state != "act" or b._done or b._fake >= 0.0 or q.is_empty() or b.tf >= float(q["win"][1]):
		return -1.0
	var d: float = b.ahead()
	if d < float(q["reach"][0]) - 0.6 or d > float(q["reach"][1]) + 0.9:
		return -1.0
	var c: float = float(q["win"][0])
	if b.tf >= c:
		return 0.0
	var slow: float = maxf(minf(c, b._draw_to) - b.tf, 0.0)
	return slow / maxf(b._draw_k, 0.1) + (c - b.tf - slow)


func _go(side: float) -> void:
	h.pad.fake["left"] = side < 0.0
	h.pad.fake["right"] = side > 0.0


func _play(kind: String) -> void:
	_go(0.0)
	var gap: float = b.position.x - h.position.x
	var eta: float = _eta()
	if eta < 0.0:
		if h.dodge_t < 0 and h.mv.is_empty():
			h.facing = 1 if gap >= 0.0 else -1
		if absf(gap) > 1.7:                          # 没事就站在它跟前一米七
			_go(gap)
		return
	if kind == "parry" or (kind == "mix" and b._hit()["kind"] == "gold" and h._parry_cd <= eta):
		if eta <= 4.0 and h.dodge_t < 0:
			h.facing = 1 if gap >= 0.0 else -1
			h.pad.press("parry")
		return
	if h.dodge_t < 0 and eta <= 5.0:                 # 往它背后穿
		_go(gap if absf(gap) > 0.03 else float(h.facing))
		h.pad.press("dodge")
