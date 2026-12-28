extends RefCounted
## 裁缝第一幕那一个来回：刀踩不踩在拍子上，每一下该怎么接就怎么接得住，亮了以后穿过去才归他打，到点收回去再来一轮。
## 顺带看她凑过来、换边、换动作的时候，脚不拖、刃不跳，不出房间。

const WAYS: Dictionary[String, String] = {
	"right": "全接对：四下架、扫腿跳、亮了穿过去，再砍",
	"stand": "站着不动",
	"parry": "从头架到尾",
	"back": "亮了往后闪",
	"soon": "还没亮就穿",
	"lit": "一亮就穿",
	"cross": "接两刀就穿到她另一边去",
}

var t: Node
var m: Node3D
var h: CharacterBody3D
var her: Node3D
var met: Array[int] = []             # 架住的时候是第几格
var hurt: Array[int] = []            # 挨打的时候是第几格
var cut: Array[Dictionary] = []      # 每一刀砍上去的时候：第几格、磕开没有、她掉了多少血
var gave: Dictionary[int, Array] = {}            # 第几轮：从第几格起归他，到第几格
var drag: float = 0.0                # 一只脚踩下去以后，被拖着滑了多远，最远的一回
var jerk: float = 0.0                # 刃尖一格里快慢变了多少，最狠的一回；碰上了一顿、顿完再走的那几格不算
var jerk_at: Array = []              # 那是第几格、哪段动作
var wide: Vector2 = Vector2.ZERO     # 她去过的最左、最右


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.deaths = 0
	m.enter_room("tailor")
	h.pad.ghost = true
	h.parried.connect(_met)
	h.struck.connect(_cut)
	await _door()
	await _right()
	await _lamps()
	await _wrong()
	await _pass()
	await _ward()
	await _catch()
	await _again()
	await _cross()
	await _walls()
	await _inside()
	await _books()
	h.parried.disconnect(_met)
	h.struck.disconnect(_cut)
	h.pad.ghost = false
	h.pad.fake.clear()
	m.enter_room("grey")
	await t.put(0.0)


func _met(_at: Vector2) -> void:
	met.append(her.beat + 1)                 # 主角先走这一格，她的拍子还没翻过去


func _cut(_f: Node3D, hit: Dictionary) -> void:
	cut.append({"beat": her.beat + 1, "warded": hit.get("warded", false), "dmg": hit["dmg"], "in": her.state})


## 新的一局：她在 x，他在她左边 gap 米。
func _fresh(gap: float = 3.0, x: float = 0.6, hp: int = 3) -> void:
	h.pad.fake.clear()
	h.pad.clear()
	m.home()
	her = m.foes()[0]
	her.position.x = x
	h.reset(Vector2(x - gap, 0.0))
	h.full = hp
	h.hp = hp
	met.clear()
	hurt.clear()
	cut.clear()
	gave.clear()
	drag = 0.0
	jerk = 0.0
	jerk_at = []
	wide = Vector2(x, x)


## 照一种打法打到第 rounds 轮开头，或者打到第 to 格。
func _dance(way: String, rounds: int = 1, to: int = 9999) -> void:
	var feet: Array = [null, null]
	var slid: Array[float] = [0.0, 0.0]
	var tips: Array = []
	var speed: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	var face: int = her.facing
	var ran: Array[bool] = [false, false]            # 上一格、这一格，动作照常往前走了没有
	for i: int in (rounds + 1) * 800:
		if her.rounds > rounds or (her.rounds == rounds and her.beat >= to) or h.dead:
			return
		_think(way)
		var was: int = h.hp
		var stuck: bool = her.body._stop > 0.0
		await t.ticks(1)
		ran = [ran[1], not stuck and her.body._stop <= 0.0]
		if h.hp < was:
			hurt.append(her.beat)
		if her.state == "open":
			gave[her.rounds] = [gave.get(her.rounds, [her.beat])[0], her.beat]
		wide = Vector2(minf(wide.x, her.position.x), maxf(wide.y, her.position.x))
		if her.facing != face:               # 朝向翻过来，左右手、左右脚换了名字
			face = her.facing
			feet = [null, null]
			tips.reverse()
			speed.reverse()
		for k: int in 2:
			var foot: Object = her.pose._feet[k]
			var on: bool = foot.pinned and foot.hop <= 0.0 and int(her.clip["foot"][int(her.tf)][k * 2]) == 1
			var x: float = her.position.x + her.pose.gp[her.pose.foot[k] + 1].x * her.facing
			slid[k] = slid[k] + absf(x - float(feet[k])) if on and feet[k] != null else 0.0
			feet[k] = x if on else null
			drag = maxf(drag, slid[k])
			var tip: Vector2 = her._tip(k)
			if tips.size() == 2:
				var kick: float = (tip - tips[k] - speed[k]).length()
				if kick > jerk and ran[0] and ran[1]:
					jerk = kick
					jerk_at = [her.beat, her.clip["name"], snappedf(kick, 0.001)]
				speed[k] = tip - tips[k]
				tips[k] = tip
		if tips.is_empty():
			tips = [her._tip(0), her._tip(1)]


## 这一格按什么。
func _think(way: String) -> void:
	h.pad.fake.clear()
	var b: int = her.beat + 1
	var gap: float = her.position.x - h.position.x
	var to_her: String = "right" if gap > 0.0 else "left"
	var off: String = "left" if gap > 0.0 else "right"
	if her.state == "wait":
		h.pad.fake[to_her] = absf(gap) > 3.0
		return
	if way == "stand":
		return
	if her.state == "dance":
		if way == "cross" and b in [94, 216]:
			h.pad.fake[to_her] = true
			h.pad.press("dodge")
			return
		for k: int in [0, 40, 80, 200] + ([157, 318] if way == "parry" else []):
			if b == k - 3:
				h.facing = 1 if gap > 0.0 else -1
				h.pad.press("parry")
		if way == "parry":
			return
		if b == 142:
			h.pad.press("jump")
		if b == {"soon": 274, "lit": 294}.get(way, 312):
			h.pad.fake[off if way == "back" else to_her] = true
			h.pad.press("dodge")
	if way in ["right", "cross"] and (her.state == "open" or (b > 326 and b < 440)) and h.dodge_t < 0:
		if h.mv.is_empty() and absf(gap) > 1.3:
			h.pad.fake[to_her] = true
		else:
			h.pad.press("attack")


# ---------------- 一条一条 ----------------

func _door() -> void:
	await _fresh(6.0)
	await t.ticks(60)
	t.ok(her.state == "wait" and not her.fighting(), "他没走近，她抱着空位置等着，不动手")
	h.position.x = her.position.x - her.WAKE + 0.05
	await t.ticks(2)
	t.ok(her.state == "dance" and her.fighting(), "他走到 3.4 米里，她沉下去转起来")


## 全接对，连着两轮。
func _right() -> void:
	await _fresh()
	await _dance("right", 1)
	t.ok(met.size() == 4 and range(met.size()).all(func(i: int) -> bool: return absi(met[i] - [0, 40, 80, 200][i]) <= 1), "四下架住的时候，正好在 0、40、80、200 格", met)
	t.ok(hurt.is_empty(), "全接对，一滴血不掉", hurt)
	t.ok(gave.size() == 1 and gave[1][0] <= 336 and gave[1][1] == her.OVER - 1, "穿过去就归他，到第 440 格为止", gave)
	var into: Array = cut.filter(func(c: Dictionary) -> bool: return not c["warded"])
	t.ok(into.size() == 4 and into.all(func(c: Dictionary) -> bool: return c["dmg"] > 0.0 and c["in"] == "open"), "归他的时候，砍得进去四刀", into.size())
	t.ok(her._gap() > 0.0, "收完了还是面朝他", her._gap())
	t.ok(h.hp == h.full and her.hp == her.full, "新的一轮，两个人的血都补满", [h.hp, her.hp])
	await t.ticks(4)
	t.ok(m.hud.stitches.left == m.hud.stitches.MANY, "拆掉的针脚也缝回去了", m.hud.stitches.left)
	await _dance("right", 2)
	t.ok(hurt.is_empty() and gave.size() == 2, "再来一轮，还是一样", [hurt, gave])
	t.ok(drag < 0.08, "她凑过来、让开，踩着的脚最多拖几厘米就倒一步", snappedf(drag, 0.001))
	t.ok(jerk < 0.65, "换动作的时候刃不跳", jerk_at)


## 能架的四下，碰上以前先在刃尖上亮一点金芒；重手整条刃亮起来，合上以后灭。
func _lamps() -> void:
	await _fresh()
	var stars: Array[int] = []
	var red: Array[int] = []
	var last: Dictionary = {}
	while her.beat < 344:
		_think("right")
		await t.ticks(1)
		for s: Dictionary in m.ink._stars:
			if not s["now"] and not is_same(s, last):
				last = s
				stars.append(her.beat)
		if her.warn() > 0.9:
			red.append(her.beat)
	t.ok(stars == ([-28, 18, 58, 176] as Array[int]), "四下能架的，提前亮金芒", stars)
	t.ok(red[0] in range(294, 298) and red[-1] in range(320, 330), "重手从 290 格亮起来，合上以后灭", [red[0], red[-1]])


## 接错了：站着不动三下就倒；扫腿和重手架不住。
func _wrong() -> void:
	await _fresh()
	await _dance("stand", 1, 300)
	t.ok(h.dead and hurt.size() == 3, "站着不动，挨三下倒下", hurt)
	await t.ticks(90)                        # 等黑场过去，人重新摆好
	t.ok(not h.dead and m.foes()[0].state == "wait", "倒下重来，她又抱着空位置等着")
	await _fresh(3.0, 0.6, 9)
	await _dance("parry", 1, 400)
	t.ok(met.size() == 4 and hurt.size() == 2, "扫腿和重手架不住，别的四下架得住", [met, hurt])
	t.ok(hurt.size() == 2 and absi(hurt[0] - 157) <= 4 and absi(hurt[1] - 319) <= 3, "架不住的那两下，正是扫腿和重手", hurt)
	t.ok(her.state == "turn" and gave.is_empty(), "挨了重手，不归他")


## 怎么才算穿过去。
func _pass() -> void:
	for way: String in ["lit", "right"]:
		await _fresh()
		await _dance(way, 1, 325)
		h.lead = 0
		await _dance("stand", 1, 350)
		t.ok(her.state == "open" and hurt.is_empty() and h.lead == h.Nums.LEAD, "%s：归他，身后那根线绷直" % WAYS[way], [her.state, h.lead])
	await _fresh()
	await _dance("right", 1, 292)
	h.reset(Vector2(her.position.x - 0.1, 0.0))
	for i: int in 60:                        # 贴着她走过去，不闪
		h.pad.fake = {"right": true} as Dictionary[String, bool]
		await t.ticks(1)
	t.ok(her.state == "turn" and hurt.is_empty(), "从她身上走过去的不算", her.state)
	for way: String in ["back", "soon"]:
		await _fresh()
		await _dance(way, 1, 350)
		t.ok(her.state == "turn" and hurt.is_empty(), "%s：没挨着，可也不归他" % WAYS[way], [her.state, hurt])
		await _dance(way, 1)
		t.ok(her.rounds == 2 and her._gap() > 0.0, "%s：她转回来面朝他，接着来" % WAYS[way], her._gap())


## 转着的时候两片刃护着身子；放腿扫的时候砍得进，打不断。
func _ward() -> void:
	await _fresh()
	await _dance("right", 1, 60)
	h.lead = 3
	await _swing()
	t.ok(cut.size() == 1 and cut[0]["warded"] and her.hp == her.full and h.lead == 3, "转着的时候砍上去磕开，不掉血，也不收线", [cut, her.hp, h.lead])
	await _fresh()
	await _dance("right", 1, 108)
	var beat: int = her.beat
	await _swing()
	t.ok(cut.size() == 1 and not cut[0]["warded"] and her.hp < her.full, "放腿扫的时候砍得进", cut)
	t.ok(her.state == "dance" and her.beat == beat + 30 and her.clip["name"] == "lai", "砍得进，打不断她，拍子也不停", [her.state, her.beat - beat])


## 站着原地砍一刀，走 30 格。
func _swing() -> void:
	cut.clear()
	h.pad.fake.clear()
	h.position.x = her.position.x - 1.2 * her.facing * -1.0 if her.facing > 0 else her.position.x - 1.2
	h.facing = 1 if her.position.x > h.position.x else -1
	h.pad.press("attack")
	await t.ticks(30)


## 到点了，砍上去的那一刀被挂住，她借劲转走。
func _catch() -> void:
	await _fresh()
	await _dance("lit", 1, 420)
	t.ok(her.state == "open", "没砍她，也还是归他的时候", her.state)
	await _swing()
	t.ok(cut.size() == 1 and cut[0]["warded"] and her.state == "home" and her.beat >= her.OVER, "最后一刀被她的刃挂住，借劲转走", [cut, her.state, her.beat])


## 抱着空位置的时候砍她，不等到点，马上接着来。
func _again() -> void:
	await _fresh()
	await _dance("back", 1, her.HUG_SOON + 4)
	var was: int = her.rounds
	h.position.x = her.position.x - 1.3
	await _swing()
	t.ok(her.rounds == was + 1 and her.state == "dance", "抱着的时候砍她，她马上接着跳", [her.rounds, her.state])
	await _fresh()
	await _dance("stand", 1, 20)
	h.hp = 9
	h.position.x = her.position.x + 8.0
	for i: int in 700:
		h.position.x = clampf(her.position.x + (8.0 if her.position.x < 0.0 else -8.0), -10.0, 10.0)
		await t.ticks(1)
		if her.state == "wait":
			break
	t.ok(her.state == "wait" and her.rounds == 1, "他走远了，她跳完这一轮就抱着等", her.state)


## 他老绕到另一边：她转过身接着打，刀照样踩在拍子上，照样归他。
func _cross() -> void:
	await _fresh(3.0, 0.6, 9)
	await _dance("cross", 2)
	t.ok(her.stats.get("回头", 0) >= 2 and gave.size() == 2, "来回绕，她转过身来，接对了照样归他", [her.stats, gave])
	t.ok(drag < 0.08 and jerk < 0.65, "转身的时候脚不拖、刃不跳", [snappedf(drag, 0.001), jerk_at])


## 贴着两头的墙也打得成。
func _walls() -> void:
	for x: float in [-9.0, 9.0]:
		await _fresh(0.0, x)
		h.reset(Vector2(x + (1.3 if x > 0.0 else -1.3), 0.0))
		await _dance("right", 1)
		t.ok(hurt.is_empty() and gave.size() == 1, "在%s头的墙边，也接得成" % ("右" if x > 0.0 else "左"), [hurt, gave])
		t.ok(wide.x >= her.edge.x - 0.001 and wide.y <= her.edge.y + 0.001, "她不出台子", wide)


## 他钻到她身子里站着，她自己让开。
func _inside() -> void:
	await _fresh(3.0, 0.6, 9)
	await _dance("right", 1, 212)
	h.safe_t = 999
	h.reset(Vector2(her.position.x + 0.03, 0.0))
	h.safe_t = 999
	await t.ticks(60)
	t.ok(her._gap() > 1.0, "他钻到她身子里，她一秒里让开一米多", snappedf(her._gap(), 0.01))


## 每一下他是怎么接的，记进给用户看的文本；练功房里排得出一条。
func _books() -> void:
	t.ok(m.picks.text().contains("打裁缝，那一个来回") and m.picks.text().contains("头一刀，架住"), "每一下架住、躲开还是挨了，都记了数")
	await _fresh()
	await _dance("right", 1, 100)
	var b: Dictionary = her.bar()
	t.ok(b["hits"].size() == 6 and b["at"] == her.beat - her.SINK and b["total"] == her.AGAIN + 1, "练功房里，六下排成一条", [b["at"], b["total"]])
