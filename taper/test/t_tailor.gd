extends RefCounted
## 裁缝：动作表对得上，网格真跟着骨架动，会醒、会出招、会挡、架得开、闪得过，一幕幕打到倒下；她倒下重来，换上来的那个照样能打。

const Bot: GDScript = preload("res://test/bot_tailor.gd")
const Data: GDScript = preload("res://foes/tailor/data.gd")
const SECS: int = 45                 ## 每种打法打几秒

var t: Node
var m: Node3D
var h: CharacterBody3D
var e: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.enter_room("loom")
	e = m.foes()[0]
	_tables()
	await _wake()
	await _bouts()
	await _acts()
	m.enter_room("grey")
	await t.put(0.0)


## 四张表里写到的招都有；每一刀的框不空、窗口在动作里头。
func _tables() -> void:
	var lost: PackedStringArray = []
	var odd: PackedStringArray = []
	for n: String in Data.J["clips"]:
		var c: Dictionary = Data.clip(n)
		if not e.NAMES.has(n):
			lost.append(n)
		for q: Dictionary in c["hits"]:
			if int(q["win"][0]) >= int(q["win"][1]) or int(q["win"][1]) > int(c["n"]) or q["box"].size() < int(q["win"][1]) - int(q["win"][0]):
				odd.append(n)
	for n: String in ["jinjin", "bai", "jia", "jia2", "tan", "tan2"]:
		if not Data.J["clips"].has(n):
			lost.append(n)
	t.ok(lost.is_empty() and odd.is_empty(), "动作表：该有的都有、都有名字，每一刀的框对得上", [lost, odd])
	t.ok((e.fight["mind"] as Array).size() == 4 and (e.fight["ropes"] as Array).size() == 4, "一幕一张表，一幕少一根线")


## 离得远她等着，走近了才动；动起来以后身子每根骨头都算得出数。
func _wake() -> void:
	h.reset(Vector2(-5.4, 0.0))
	await t.ticks(60)
	t.ok(e.state == "wait" and e.moment() == "进门照面", "人还远，她站着等，镜头拉远")
	h.reset(Vector2(e.position.x - 5.0, 0.0))
	await t.ticks(4)
	t.ok(e.fighting(), "走近了，她醒过来", e.state)
	t.ok(e.pose.gp[e.pose.hand[0]].is_finite() and e.pose.gp[e.pose.hand[0]].y > 0.2, "骨头算得出数", e.pose.gp[e.pose.hand[0]])
	t.ok(e.figure._body.is_inside_tree() and e.figure.bound, "网格进了场景以后才接上骨架（早接会被引擎摘掉，她就一直僵站着）")


## 三种打法各打一段，血当场补回去，只数挨了几刀。
func _bouts() -> void:
	var took: Dictionary[String, int] = {}
	var st: Dictionary[String, Dictionary] = {}
	var out: float = 0.0
	for k: String in ["mix", "parry", "hack"]:
		m.home()
		e = m.foes()[0]
		e._rng.seed = 5
		h.reset(Vector2(e.position.x - 5.0, 0.0))
		var b: Bot = Bot.new(h, e, k)
		took[k] = 0
		for i: int in SECS * 60:
			b.think()
			await t.ticks(1)
			if h.hp < h.Nums.HP:
				took[k] += h.Nums.HP - h.hp
				h.hp = h.Nums.HP
				e._his_hp = h.hp
			out = maxf(out, absf(e.position.x))
			if e.dead():
				break
		b.done()
		st[k] = e.stats
	t.ok(took["mix"] * 2 < took["hack"], "看招应对的比硬上的少挨刀", took)
	t.ok(st["mix"]["parried"] > 2 and st["mix"]["hits"] > 4, "金芒架得开，空子里砍得到她", st["mix"])
	t.ok(st["hack"]["warded"] > 0, "正面乱砍，她会抬手挡", st["hack"])
	t.ok(st["mix"]["strikes"].size() >= 6, "她用得出六种以上的招", st["mix"]["strikes"].size())
	t.ok(out <= e.EDGE + 0.01, "她不出台", out)


## 一刀再重也不会跳过一幕；四幕走完她倒下，化没。
func _acts() -> void:
	m.home()
	e = m.foes()[0]
	h.reset(Vector2(e.position.x - 5.0, 0.0))
	await t.ticks(4)
	h.reset(Vector2(-7.0, 0.0))
	var fell: Array[bool] = [false]
	e.fell.connect(func() -> void: fell[0] = true)
	var seen: Array[int] = [e.phase]
	for i: int in 4000:
		await t.ticks(1)
		h.hp = h.Nums.HP
		if e.dead():
			break
		if e.state != "turn" and i % 6 == 0:
			e.take_hit({"dmg": 30.0, "heavy": true, "kind": "heavy", "crit": true, "dir": 1, "at": e.position, "part": "裁缝", "stop": 0, "push": 0.0})
		if e.phase != seen[-1]:
			seen.append(e.phase)
	t.ok(str(seen) == "[1, 2, 3, 4]", "一刀再重也一幕一幕来", seen)
	t.ok(fell[0], "打完四幕，她倒下")
	await t.ticks(int(Data.clip("bai")["n"]) + int(e.MELT) + 10)
	t.ok(not is_instance_valid(e) or e.state == "gone", "倒下以后化没了")
