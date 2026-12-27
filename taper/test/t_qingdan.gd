extends RefCounted
## 倾担：骨头跟着数据走；夯地架不住、墨浪跳得过去、贴着脚砸不着；抽鞭先亮金芒、架得住；换完秤整个翻过来，眼睛看不出跳了一下；
## 换秤的时候中脊砍得断；攒满了瘫；半血以后每招都换；倒下化成墨。末了拿假人打几场：看招换办法的不吃亏，死按一个键的吃亏。

const Clips: GDScript = preload("res://foes/qingdan/clips.gd")
const Table: GDScript = preload("res://foes/qingdan/table.gd")
const Bot: GDScript = preload("res://test/bot_qingdan.gd")
## 这几根骨头的根，就是数据里的这几个点
const PAIRS: Dictionary[String, String] = {"hip": "hip", "beam": "beam_c", "ropef1": "tip_f", "ropeb1": "tip_b"}

var t: Node
var m: Node3D
var h: CharacterBody3D
var c: Node3D
var tilted: bool = false


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.enter_room("street")
	t.get_tree().physics_frame.connect(_watch)
	await _bones()
	await _wake()
	await _slam()
	await _whip()
	await _swap()
	await _spine()
	await _posture()
	await _second()
	await _end()
	await _bouts()
	t.get_tree().physics_frame.disconnect(_watch)
	t.ok(not tilted, "从头到尾镜头没转过，一直正对侧面")
	m.enter_room("grey")
	await t.put(0.0)


func _watch() -> void:
	tilted = tilted or not m.cam.rotation.is_equal_approx(Vector3(-m.cam.TILT, 0.0, 0.0))


## 换一只新的，主角在它重囊那边 gap 米（负的 = 灯笼那边）。它醒着，但不自己动手。
func _fresh(gap: float = 2.0) -> void:
	t.release()
	m.home()
	c = m.foes()[0]
	c._rng.seed = 1
	c._wake()
	c.passive = true
	h.reset(Vector2(c.position.x + gap * c.facing, 0.0))
	h.facing = -c.facing if gap >= 0.0 else c.facing
	await t.ticks(3)


func _do(id: String) -> void:
	c._play(id, id)


func _until(state: String, most: int = 600) -> int:
	for i: int in most:
		if c.state == state:
			return i
		await t.ticks(1)
	return -1


## 照主角砍中时的那一包，直接给它一刀。
func _cut(part: String, dmg: float = 1.0, move: String = "duanshui", heavy: bool = false) -> void:
	c.take_hit({"move": move, "dmg": dmg, "heavy": heavy, "kind": "重" if heavy else "轻", "crit": false, "dir": 1, "at": c.at("core"), "part": part, "stop": 4, "push": -1.0})


## 每段动作抽几格，两边朝向都看。
func _bones() -> void:
	await _fresh()
	t.ok(c.figure._sk.find_bone("neutral_bone") < 0, "身上每一块都挂在会动的骨头上")
	var off: float = 0.0
	var worst: Array = []
	for id: String in Clips.info["clips"]:
		var n: int = int(Clips.clip(id)["n"])
		for k: int in [0, n / 3, n / 2, n - 1]:
			for face: int in [-1, 1]:
				c.clip = id
				c.t = k
				c.facing = face
				c.figure._mix = 99
				c._show()
				for bone: String in PAIRS:
					var d: float = c.figure.bone_at(bone).distance_to(c.at(PAIRS[bone]))
					if d > off:
						off = d
						worst = [id, k, bone]
	t.ok(off < 0.02, "八段动作，画出来的骨头和算判定的点对得上", [snappedf(off, 0.001), worst])


func _wake() -> void:
	m.home()
	c = m.foes()[0]
	await t.ticks(60)
	t.ok(c.state == "wait", "没走近，它站着不动", c.state)
	h.reset(Vector2(c.position.x - c.WAKE + 0.1, 0.0))
	await t.ticks(3)
	t.ok(c.fighting(), "走近就醒")


## 沉囊夯地：架不住、伤两滴；远处的墨浪伤一滴，跳得过去；贴进它脚下砸不着；影穿过得去。
func _slam() -> void:
	await _fresh(1.6)
	_do("hangnang")
	await t.ticks(int(Clips.clip("hangnang")["hits"][0]["t"]) - 3)
	await t.tap("parry")
	await t.ticks(20)
	t.ok(h.hp == h.Nums.HP - 2, "夯地架不住，伤两滴", h.hp)
	await _fresh(3.4)
	_do("hangnang")
	await t.ticks(90)
	t.ok(h.hp == h.Nums.HP - 1, "远处挨墨浪，伤一滴", h.hp)
	await _fresh(3.4)
	_do("hangnang")
	await t.ticks(54)
	await t.tap("jump")
	await t.ticks(40)
	t.ok(h.hp == h.Nums.HP, "墨浪跳得过去", h.hp)
	await _fresh(0.25)
	_do("hangnang")
	await t.ticks(100)
	t.ok(h.hp == h.Nums.HP, "贴在它脚下，砸不着", h.hp)
	await _fresh(1.6)
	_do("hangnang")
	await t.ticks(49)
	t.hold("left" if c.position.x < h.position.x else "right")
	await t.tap("dodge")
	t.release()
	await t.ticks(40)
	t.ok(h.hp == h.Nums.HP and c.ahead() < 0.0, "影穿过得去，人到了它背后", [h.hp, snappedf(c.ahead(), 0.01)])


## 轻笼抽鞭：先亮金芒，架得住；架住了它僵一下。
func _whip() -> void:
	await _fresh(-1.8)
	_do("choubian")
	await t.ticks(14)
	t.ok(m.ink._stars.size() == 1, "抽鞭前灯笼底亮了金芒")
	await t.ticks(int(Clips.clip("choubian")["hits"][0]["t"]) - 16)
	await t.tap("parry")
	await t.ticks(6)
	t.ok(h.hp == h.Nums.HP and c.state == "hit" and c.stats["parried"] == 1, "架得住，它僵一下", [h.hp, c.state])
	await _fresh(-1.8)
	_do("choubian")
	await t.ticks(70)
	t.ok(h.hp == h.Nums.HP - 1, "不架就挨一下", h.hp)


## 换完秤：重头换到另一边，整个翻过来的那一格，画面上哪儿都没跳。
func _swap() -> void:
	await _fresh(5.0)
	var face: int = c.facing
	_do("huancheng")
	var most: float = 0.0
	var at_flip: float = 0.0
	var was: Dictionary[String, Vector2] = {}
	for i: int in 112:
		await t.ticks(1)
		var now: Dictionary[String, Vector2] = {}
		var flipped: bool = c.facing != face
		for b: String in ["sack_f", "sack_b", "lant_f", "lant_b"]:
			# 翻过来以后前后两头对调：前头那只就是翻之前后头那只
			var name_: String = b if not flipped else (b.trim_suffix("_f") + "_b" if b.ends_with("_f") else b.trim_suffix("_b") + "_f")
			now[name_] = c.figure.bone_at(b)
		for b: String in now:
			if was.has(b):
				var d: float = now[b].distance_to(was[b])
				most = maxf(most, d)
				if c.state == "idle" and c.t <= 2.0:
					at_flip = maxf(at_flip, d)
		was = now
	t.ok(c.facing == -face and c.state == "idle", "换完秤，重头朝另一边", [c.facing, c.state])
	t.ok(at_flip < 0.06, "翻过来那一格，墨囊和灯笼都没跳", snappedf(at_flip, 0.001))


## 举平倒墨的时候：往上挑、跳起来砍中中脊，打断，瘫一阵；早了晚了、站着平砍都不算。
func _spine() -> void:
	await _fresh(5.0)
	_do("huancheng")
	await t.ticks(30)
	_cut("中脊", 1.0, "duanshui")
	t.ok(c.state == "huancheng", "站着平砍中脊，打不断", c.state)
	_cut("中脊", 1.0, "jinghong")
	await t.ticks(1)
	t.ok(c.state == "break" and c.body.broken > 100.0, "往上挑中中脊，打断，瘫一阵", [c.state, c.body.broken])
	var held: int = await _until("idle")
	t.ok(held > 95 and held < 180, "瘫多久", held)
	await _fresh(5.0)
	_do("huancheng")
	await t.ticks(70)
	_cut("中脊", 1.0, "jinghong")
	await t.ticks(1)
	t.ok(c.state == "huancheng", "过了那一阵，挑中也打不断", c.state)
	# 真的走到跟前按上加 J：砍得到中脊
	await _fresh(-0.7)
	_do("huancheng")
	await t.ticks(12)
	t.hold("up")
	await t.tap("attack")
	t.release()
	await t.ticks(30)
	t.ok(c.stats["breaks"] == 1, "站到担子底下按上加 J，真能打断它", [c.state, c.stats["hits"]])


func _posture() -> void:
	await _fresh(5.0)
	var n: int = 0
	while c.state != "break" and n < 40:
		_cut("身子", 0.01)
		await t.ticks(4)
		n += 1
	t.ok(n >= 15 and n <= 24, "轻刀攒二十下左右瘫", n)
	var was: float = c.hp
	_cut("身子", 1.0)
	t.near(was - c.hp, 1.5, 0.01, "瘫着挨刀更疼")


## 半血以后：每一招后头都换秤。
func _second() -> void:
	await _fresh(2.0)
	c.hp = c.FULL * 0.5 + 0.5
	_cut("身子", 1.0)
	await t.ticks(1)
	t.ok(c.phase == 2, "血过半，进后半场", c.phase)
	c.passive = false
	c._wait = 0.0
	var seq: PackedStringArray = []
	var last: String = ""
	for i: int in 60 * 30:
		h.hp = h.Nums.HP
		h.position.x = clampf(h.position.x, c.position.x - 2.4, c.position.x + 2.4)       # 被推开了就拉回来
		await t.ticks(1)
		if c.state != last and c.state in ["hangnang", "choubian", "huancheng"]:
			seq.append(c.state)
		last = c.state
	var two: int = 0
	for i: int in range(1, seq.size()):
		two += int(seq[i] != "huancheng" and seq[i - 1] != "huancheng")
	t.ok(seq.size() >= 8 and seq[0] == "huancheng" and two <= 1, "后半场每招都换秤", [seq.size(), two])


## 倒下：化成墨，这一场算赢；没了就不再伤人，也砍不到。重来换一只新的。
func _end() -> void:
	await _fresh(2.0)
	_do("huancheng")
	await t.ticks(60)
	var sack: float = c.figure.bone_at("sack_b").x
	c.hp = 0.5
	_cut("身子", 1.0)
	await t.ticks(1)
	t.ok(c.dead() and c.attacks().is_empty() and c.hurts().is_empty(), "倒下就不再伤人，也砍不到")
	t.ok(absf(c.figure.bone_at("sack_f").x - sack) < 0.5, "墨倒过去了才死的，重囊留在原来那一头", [snappedf(sack, 0.01), snappedf(c.figure.bone_at("sack_f").x, 0.01)])
	t.ok(await _until("gone", 400) >= 0 and m.won >= 0, "化成墨，这一场算赢")
	m.home()
	t.ok(m.foes().size() == 1 and m.foes()[0].hp == c.FULL and m.foes()[0].figure.lit != Vector2.ZERO, "重来换一只新的")


## 假人打几场。前四种不还手，血当场补回去，只数挨了几刀；后两种打到它化成墨。
func _bouts() -> void:
	var took: Dictionary[String, int] = {}
	var unfair: int = 0
	var did: Dictionary[String, int] = {}
	for kind: String in ["through", "parry", "jump", "mix"]:
		m.home()
		c = m.foes()[0]
		c._rng.seed = int(m.args.get("seed", "1"))
		seed(1)
		h.reset(Vector2(c.position.x - 2.6, 0.0))
		var b: Bot = Bot.new(h, c, kind)
		took[kind] = 0
		for i: int in 60 * 40:
			b.think()
			await t.ticks(1)
			if h.hp < h.Nums.HP:
				took[kind] += h.Nums.HP - h.hp
				h.hp = h.Nums.HP
				c._his_hp = h.hp
		b.done()
		unfair += int(c.mind.ref.tally["unfair"])
		for k: String in ["hangnang", "choubian", "huancheng"]:
			did[k] = did.get(k, 0) + c.stats[k]
	t.ok(unfair == 0, "出手时没留活路的刀，一刀都没有", unfair)
	t.ok(["hangnang", "choubian", "huancheng"].all(func(k: String) -> bool: return did[k] > 3), "三样都用上了", did)
	t.ok(took["mix"] <= 2 and took["through"] <= 3, "看招换办法的、老往背后穿的，不吃亏", took)
	t.ok(took["parry"] >= 6 and took["jump"] >= 6, "什么来了都架、都跳的，吃亏", took)
	for kind: String in ["fight", "poke"]:
		m.home()
		c = m.foes()[0]
		c._rng.seed = 5
		var b: Bot = Bot.new(h, c, kind)
		var i: int = 0
		while i < 90 * 60 and m.won < 0 and not h.dead:
			b.think()
			await t.ticks(1)
			i += 1
		b.done()
		t.ok(m.won >= 0 and i > 6 * 60, ("手熟的" if kind == "fight" else "手生的") + "，从照面打到它化成墨", {"秒": snappedf(i / 60.0, 0.1), "挨": m.tally["hurt"], "做过": c.stats})
