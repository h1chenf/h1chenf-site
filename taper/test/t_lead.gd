extends RefCounted
## 技能共用他那根引线：用一个就松到底，砍中、架住、擦着刀躲开往回收，收满了才能再用；木桩那间不用攒。
## 线好没好得看得出来：松着是黑的、拖在地上，绷直了发亮、斜着往上；打起来才牵出来，不打就收回去；没收紧就按，亮一小截就灭。

var t: Node
var m: Node3D
var h: CharacterBody3D
var post: Node3D
var full: int
var _balks: int = 0


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	full = h.Nums.LEAD
	h.balked.connect(_on_balked)
	await _practice()
	await _wind()
	await _spend()
	await _looks()
	await _off()
	h.balked.disconnect(_on_balked)
	m.enter_room("grey")
	await t.put(0.0)


func _on_balked() -> void:
	_balks += 1


## 出了哪些技能。
func _skills() -> Array:
	return Array(h.move_log).filter(func(id: String) -> bool: return id in h.moves.SKILLS)


## 木桩那间：想用就用，也没有那根线。
func _practice() -> void:
	m.set_thrift(true)
	m.enter_room("grey")
	await t.put(-4.0)
	h.move_log.clear()
	for i: int in 2:
		await t.tap("yishan")
		await t.ticks(100)
	t.ok(_skills() == ["yishan", "yishan"] and _balks == 0, "木桩那间技能不用攒，连着用都出得来", _skills())
	t.ok(m.lead.shown == 0.0 and m.lead._v.is_empty(), "也没有那根线")


## 什么能收线、收几格。拿木桩试，先把“要攒”打开。
func _wind() -> void:
	post = m.foes()[0]
	h.lead_on = true
	var got: Dictionary[String, int] = {}
	for way: String in ["attack", "yishan", "parry", "dodge"]:
		await t.put(post.position.x - (1.2 if way in ["attack", "yishan"] else 0.8))
		h.lead = full if way == "yishan" else 0
		if way in ["parry", "dodge"]:
			post.poke(h.position.x)
			await t.ticks(post.WIND - 4)
		await t.tap(way)
		await t.ticks(50)
		got[way] = h.lead
	t.ok(got["attack"] == h.Nums.LEAD_CUT, "砍中一刀，收一格", got)
	t.ok(got["yishan"] == 0, "用一个技能就松到底，它自己砍中的不算", got)
	t.ok(got["parry"] == h.Nums.LEAD_PARRY, "架住一下，收三格", got)
	t.ok(got["dodge"] == full, "擦着刀躲开，当场收满", got)
	await t.put(post.position.x - 1.2)
	h.lead = 0
	h.crit = true
	await t.tap("attack")
	await t.ticks(30)
	t.ok(h.lead == h.Nums.LEAD_HEAVY, "暴击、重刀，收两格", h.lead)
	h.lead_on = false


## 走到鹤跟前，它醒了，但不自己动手。
func _face() -> Node3D:
	t.release()
	m.home()
	var c: Node3D = m.foes()[0]
	c._rng.seed = 1
	c._wake()
	c.passive = true
	h.reset(Vector2(c.position.x - 2.6, 0.0))
	await t.ticks(60)
	return c


func _spend() -> void:
	m.enter_room("crane")
	await _face()
	t.ok(h.lead_on and h.taut(), "有对手的房间要攒，一开打线是绷好的", h.lead)
	h.move_log.clear()
	_balks = 0
	await t.tap("huifeng")
	t.ok(h.lead == 0 and _skills() == ["huifeng"], "用一个，线松到底", h.lead)
	await t.ticks(150)
	await t.tap("huifeng")
	await t.ticks(20)
	t.ok(_skills() == ["huifeng"] and _balks == 1, "线没收紧，按了出不来", [_skills(), _balks])
	h.lead = full - 1
	await t.tap("huifeng")
	h.reel(1)
	await t.ticks(4)
	t.ok(_skills() == ["huifeng", "huifeng"], "早按了一点点，收满那一下自己出来", _skills())
	await t.ticks(150)
	h.lead = 1
	m.home()
	t.ok(h.taut(), "重来的时候是绷好的")


## 线上最亮的一点有多亮（0 到 1），那一头比脚底高多少。
func _bright() -> float:
	var v: float = 0.0
	for c: Color in m.lead._c:
		if c.a > 0.5:
			v = maxf(v, c.v)
	return v


func _end() -> float:
	var v: PackedVector3Array = m.lead._v
	var k: int = (m.lead.N - 1) * 6 - 1            # 最后那一截两边的中间
	return (v[k].y + v[k - 2].y) * 0.5 - h.position.y


func _looks() -> void:
	m.home()
	await t.ticks(20)
	t.ok(m.lead.shown == 0.0 and m.lead._v.is_empty(), "没打起来，线收在胳膊上")
	await _face()
	t.ok(m.lead.shown == 1.0 and _bright() > 0.8 and _bright() <= 0.88, "一打起来就牵出来，绷着、亮着，没亮过 8.8", [m.lead.shown, _bright()])
	t.ok(_end() > 1.6, "绷直了，那头斜在他身后上方", _end())
	t.ok(m.lead._far.x < h.position.x - 2.0, "在他背后", m.lead._far.x - h.position.x)
	await t.tap("huifeng")
	await t.ticks(140)
	t.ok(_bright() < 0.1 and _end() < 0.1, "松了是黑的，拖在地上", [_bright(), _end()])
	var ends: Array[float] = []
	for k: int in full - 1:
		h.reel(1)
		await t.ticks(50)
		ends.append(m.lead._low.y - h.position.y)
	t.ok(range(1, ends.size()).all(func(i: int) -> bool: return ends[i] > ends[i - 1]) and _bright() < 0.1, "一格一格往上收，没满就还是黑的", ends)
	h.pad.press("huifeng")
	await t.ticks(6)
	var dud: float = _bright()
	await t.ticks(20)
	t.ok(dud > 0.3 and dud < 0.7 and _bright() < 0.1, "没收紧就按，亮起一小截又灭了", [dud, _bright()])
	h.reel(1)
	await t.ticks(m.lead.RUN / 2)
	t.ok(_bright() > 0.88, "收满那一下，一点亮跑过来", _bright())
	await t.ticks(30)
	t.ok(_bright() > 0.8 and _bright() <= 0.88, "跑完就稳在那儿亮着", _bright())
	h.facing = -1
	h.loco.enter(-1, 0, false, -1, false, false, func(_l: PackedInt32Array) -> int: return 0)
	await t.ticks(60)
	t.ok(m.lead._far.x > h.position.x + 2.0, "转过身，线跟着甩到另一边", m.lead._far.x - h.position.x)
	h._take_hit(h.position.x + 1.0, h.hp, false, m.foes()[0])
	await t.ticks(5)
	t.ok(m.lead._v.is_empty(), "他碎开的时候，线也不见了")
	await t.ticks(120)


## Esc 那一页最后一格点“不要”：回到想用就用，线也收掉。
func _off() -> void:
	m.pause.open()
	m.pause._rows[-1]["buttons"][1].pressed.emit()
	m.pause.close()
	t.ok(not m.thrift, "Esc 那一页点得掉")
	await _face()
	h.move_log.clear()
	for i: int in 2:
		await t.tap("huifeng")
		await t.ticks(150)
	t.ok(_skills() == ["huifeng", "huifeng"] and m.lead.shown == 0.0, "关掉以后想用就用，线也没了", _skills())
	m.set_thrift(true)
	m.deaths = 0
