extends RefCounted
## 濡墨鹤的身子：骨头跟着数据走，每样机关都按该有的样子来；主角倒下重来以后，新的鹤照样打得到他。
## 打得公不公平、分不分得出胜负，在 t_duel.gd。

const Clips: GDScript = preload("res://foes/crane/clips.gd")
## 这几根骨头的根，就是数据里的这几个点
const PAIRS: Dictionary[String, String] = {"hips": "hips", "head": "head", "shin_F": "kneeF", "foot_F": "ankF", "shin_B": "kneeB", "foot_B": "ankB"}

var t: Node
var m: Node3D
var h: CharacterBody3D
var c: Node3D
var tilted: bool = false             # 镜头转过没有


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.deaths = 0
	m.enter_room("crane")
	t.get_tree().physics_frame.connect(_watch)
	await _bones()
	_touches()
	await _door()
	await _gold()
	await _red()
	await _legs()
	await _kneel()
	await _feet()
	await _eave()
	await _neck()
	await _again()
	await _slow()
	await _lab()
	t.get_tree().physics_frame.disconnect(_watch)
	t.ok(not tilted, "从头到尾镜头没转过，一直正对侧面")
	m.enter_room("grey")
	await t.put(0.0)


func _watch() -> void:
	tilted = tilted or not m.cam.rotation.is_equal_approx(Vector3(-m.cam.TILT, 0.0, 0.0))


## 换一只新的鹤，主角在它面前 gap 米。鹤醒着，但不自己动手，要它出哪招这里叫。
func _fresh(gap: float = 2.4, x: float = 0.5) -> void:
	t.release()
	m.home()
	c = m.foes()[0]
	c._rng.seed = 1
	c.position.x = x
	c._wake()
	c.passive = true
	h.reset(Vector2(x - gap, 0.0))
	await t.ticks(3)


func _do(id: String) -> void:
	c._play(id, id)


## 等到鹤进了某个状态，返回等了几格；等过头了返回 -1。
func _until(state: String, most: int = 600) -> int:
	for i: int in most:
		if c.state == state:
			return i
		await t.ticks(1)
	return -1


## 照主角砍中时的那一包，直接给它一刀。
func _cut(part: String, dmg: float = 1.0) -> void:
	c.take_hit({"move": "pi", "dmg": dmg, "heavy": false, "kind": "轻", "crit": false, "dir": 1, "at": c.at("hips"), "part": part, "stop": 4, "push": -1.0})


func _bones() -> void:
	await _fresh()
	t.ok(c.figure._sk.find_bone("neutral_bone") < 0, "鹤身上每一块都挂在会动的骨头上")
	var off: float = 0.0
	var worst: String = ""
	for id: String in Clips.info["clips"]:
		var n: int = int(Clips.clip(id)["n"])
		for k: int in [0, n / 2, n - 1]:
			for face: int in [-1, 1]:
				c.clip = id
				c.t = k
				c.facing = face
				c.figure._mix = 99
				c._show()
				if absf(Clips.turned(c._row())) > 0.01:
					continue                 # 正转着身，正侧面的点对不上
				for bone: String in PAIRS:
					var d: float = c.figure.bone_at(bone).distance_to(c.at(PAIRS[bone]))
					if d > off:
						off = d
						worst = "%s %d %s" % [id, k, bone]
	t.ok(off < 0.02, "21 段动作，画出来的骨头和算判定的点对得上", [snappedf(off, 0.001), worst])


## 溅墨、溅水跟真碰到的那一格对得上：喙扎下去、拔出来，脚往后滑。差一格可以，不能等动作做完了墨才来。
func _touches() -> void:
	var bad: Array = []
	for q: Array in [["strike", "strike", true], ["stuck", "strike", true], ["dianmo_stuck", "stuck", true], ["hebu", "burst", true], ["dianmo_stuck", "pop", false], ["free", "pop", false]]:
		var clip: Dictionary = Clips.clip(q[0])
		var said: int = -99
		for e: Array in clip["events"]:
			if e[1] == q[1]:
				said = int(e[0])
		var low: Callable = func(i: int) -> bool: return Clips.point(Clips.row(q[0], i), "tip").y < 0.06
		var real: int = range(1, int(clip["n"])).filter(func(i: int) -> bool: return low.call(i) == q[2] and low.call(i - 1) != q[2])[0 if q[2] else -1]
		if absi(real - said) > 1:
			bad.append([q[0], q[1], said, real])
	t.ok(bad.is_empty(), "喙碰地、拔出来的那一格，墨就溅起来", bad)
	var on: Array = Clips.clip("hebu")["events"].filter(func(e: Array) -> bool: return e[1].begins_with("slide"))
	var far: Array = []
	for i: int in 3:                         # 蹭地以前、蹭着、蹭完以后，后脚各挪了多远
		far.append(absf(Clips.point(Clips.row("hebu", [int(on[0][0]), int(on[1][0]), 100][i]), "toeB").x - Clips.point(Clips.row("hebu", [30, int(on[0][0]), int(on[1][0])][i]), "toeB").x))
	t.ok(far[0] < 0.05 and far[1] > 0.6 and far[2] < 0.05, "往后滑的水，脚蹭着地的时候溅", far)


## 进门：站着不动，镜头拉远；走近了才醒。
func _door() -> void:
	m.home()
	c = m.foes()[0]
	await t.ticks(30)
	t.ok(c.state == "wait" and m.cam.shot == m.cam.WIDE, "没走近，鹤不动，镜头拉远看得见两边")
	h.reset(Vector2(c.position.x - c.WAKE + 0.1, 0.0))
	await t.ticks(3)
	t.ok(c.fighting(), "走到 6.2 米里它就醒")
	await t.ticks(1)
	t.ok(m.cam.shot == m.cam.PLAY, "醒了镜头就回平时")


## 点墨：先亮金芒，架得住；架住了喙卡在地里，砍得到。
func _gold() -> void:
	await _fresh(2.4)
	_do("dianmo")
	await t.ticks(47)
	t.ok(m.ink._stars.size() == 1, "出手前喙尖亮了金芒")
	await t.ticks(17)
	await t.tap("parry")
	await t.ticks(8)
	t.ok(h.hp == 3 and c.state == "dianmo_stuck", "点墨架得住，喙卡在地里", [h.hp, c.state])
	var was: float = c.hp
	await t.ticks(20)
	h.position.x = c.at("head").x - 0.9
	await t.tap("attack")
	await t.ticks(30)
	t.ok(c.hp < was, "卡着的时候砍得到", c.hp)
	await _fresh(2.4)
	_do("dianmo")
	await t.ticks(100)
	t.ok(h.hp == 2, "不架就挨一下，一招只算一下", h.hp)
	await _fresh(2.4)
	_do("dianmo")
	await t.ticks(66)
	await t.tap("dodge")
	await t.ticks(10)
	t.ok(h.hp == 3 and h.crit, "擦着喙尖影穿过去，下一刀暴击")


## 拖笔、连踢架不住；拖笔跳得过去。
func _red() -> void:
	for id: String in ["tuobi", "hebu"]:
		await _fresh(2.4 if id == "tuobi" else 1.6)
		_do(id)
		await t.ticks(int(Clips.clip(id)["hits"][0]["t"]) - 3)
		await t.tap("parry")
		await t.ticks(8)
		t.ok(h.hp < 3, "%s架不住" % c.NAMES[id], h.hp)
	await _fresh(2.4)
	_do("tuobi")
	await t.ticks(56)
	await t.tap("jump")
	await t.ticks(60)
	t.ok(h.hp == 3, "拖笔跳得过去", h.hp)


## 三秒里腿上挨第三刀，它连踢；隔得开就不踢。
func _legs() -> void:
	await _fresh()
	for i: int in 3:
		_cut("腿")
		await t.ticks(20)
	t.ok(c.state == "hebu", "三秒里腿上挨了三刀，连踢", c.state)
	await _fresh()
	for i: int in 3:
		_cut("腿")
		await t.ticks(100)
	t.ok(c.state == "idle" and c.clip == "idle_shaky", "隔得开就不踢；攒到六成腿发抖", [c.state, c.clip])


## 腿砍够了两腿跪折：砍头颈翻倍，过一阵站起来，刚站起来那会儿不攒。
func _kneel() -> void:
	await _fresh()
	c.stagger = 0.95
	_cut("腿")
	await t.ticks(2)
	t.ok(c.state == "kneel", "失衡满了，跪折", c.state)
	await _until("kneel_hold")
	var was: float = c.hp
	_cut("头")
	t.near(was - c.hp, 2.0, 0.001, "跪着砍头，伤害翻倍")
	was = c.hp
	_cut("腿")
	t.near(was - c.hp, 1.0, 0.001, "跪着砍腿不翻倍")
	var held: int = await _until("getup")
	t.near(held, c.KNEEL, 14.0, "跪多久")
	await _until("idle")
	_cut("腿")
	t.ok(c.stagger == 0.0, "刚站起来，不攒失衡", c.stagger)


## 脚不贴着地滑：起跳上檐，脚留在原地蹬；走到半步腿一软跪下去，岔着的两只脚是慢慢收过去的。
func _feet() -> void:
	var slid: Array = [0.0]
	for wait: int in [10, 35, 65]:
		await _fresh()
		await t.ticks(wait)
		c.phase = 2
		c._xz_ready = true
		var was: Array[Vector2] = [c.figure.bone_at("foot_F"), c.figure.bone_at("foot_B")]
		c._own_move()
		for i: int in 8:
			await t.ticks(1)
			for k: int in 2:
				var off: float = absf(c.figure.bone_at(["foot_F", "foot_B"][k]).x - was[k].x)
				if off > slid[0]:
					slid = [snappedf(off, 0.001), wait, i]
	t.ok(c.state == "up" and slid[0] < 0.05, "上檐之前，脚留在原地", slid)
	var quick: Array = [0.0]
	for step: int in [12, 30, 50, 75]:
		await _fresh()
		c._steps = 2
		c._play("walk", "walk")
		await t.ticks(step)
		c._pend_kneel = true
		var was: Array[Vector2] = [c.figure.bone_at("foot_F"), c.figure.bone_at("foot_B")]
		for i: int in 20:
			await t.ticks(1)
			for k: int in 2:
				var now: Vector2 = c.figure.bone_at(["foot_F", "foot_B"][k])
				if absf(now.x - was[k].x) > quick[0]:
					quick = [snappedf(absf(now.x - was[k].x), 0.001), step, i]
				was[k] = now
	t.ok(c.state == "kneel" and quick[0] < 0.08, "走到半步跪下去，脚不一下滑过去", quick)


## 半血上檐：倒挂着砍不到，镜头拉远；滴墨落在哪，喙就啄在哪；架不住、伤两滴；第三下扎住，砍得到；拔出来落地。
func _eave() -> void:
	await _fresh(2.0)
	c.hp = 12.5
	_cut("身子")
	c.passive = false
	c._wait = 0.0
	t.ok(await _until("up", 60) >= 0, "血过半，上檐", c.state)
	h.hp = 99
	var hidden: bool = true
	var wide: bool = true
	var off: float = 0.0
	var warn: float = INF
	var pokes: int = 0
	var dmg: int = 0
	var drop: float = NAN                # 这一啄的墨滴落在哪
	var wet: int = 0                     # 墨落地几格了
	var was: String = ""
	var pushed: bool = false
	var looked: bool = false
	for i: int in 1500:
		await t.ticks(1)
		var hanging: bool = c.state in ["hang", "hang_fwd", "hang_back", "strike"] or (c.state == "stuck" and c.t < 80.0)
		if hanging:
			hidden = hidden and c.hurts().is_empty()
			wide = wide and m.cam.shot == m.cam.WIDE
		for d: Dictionary in m.ink._drops:
			drop = d["at"].x
			wet = 0
		wet += int(m.ink._drops.is_empty())
		if c.state in ["strike", "stuck"]:
			if c.state != was:
				h.hp = 99
				pushed = false
				looked = false
			if not pushed and c.t >= 62.0:
				pushed = true
				h.pad.press("parry")          # 去架这一啄
			if not looked and c.t >= 72.0:        # 喙扎到地上了
				looked = true
				pokes += 1
				off = maxf(off, absf(c.at("tip").x - drop))
				warn = minf(warn, wet)
				dmg = maxi(dmg, 99 - h.hp)
		was = c.state
		if c.state == "struggle":
			break
	t.ok(pokes == 3 and c.state == "struggle", "啄三下，第三下扎住拔不出", [pokes, c.state])
	t.ok(hidden, "倒挂在檐影里的时候一块都砍不到")
	t.ok(wide, "它在檐上，镜头一直拉远")
	t.ok(off < 0.12, "墨滴落在哪，喙就啄在哪", snappedf(off, 0.001))
	t.ok(warn >= 15, "墨先落地，隔了四分之一秒喙才到", warn)
	t.ok(dmg == 2, "悬针架不住，一下两滴", dmg)
	t.ok(not c.hurts().is_empty(), "扎住了，砍得到")
	h.position.x = -7.0                  # 走远点，看它自己下来
	h.hp = 3
	t.ok(await _until("free", 300) >= 0 and await _until("idle", 200) >= 0, "挣扎完拔出来，落回地上", c.state)
	t.ok(absf(c.position.x) <= 2.9 and c.at("ankF").y < 0.3, "落在亭子里，脚踩着地", [snappedf(c.position.x, 0.01), c.at("ankF")])


## 斩颈：血不到两成，跪下来砍头颈那一刀。血掉光了也是跪着等，不会站着死。
func _neck() -> void:
	await _fresh()
	c.hp = 0.5
	_cut("身子")
	await t.ticks(2)
	t.ok(c.hp == 0.0 and c.state == "kneel" and not c.dead(), "血掉光，跪着，不站着死", c.state)
	await _until("kneel_hold")
	await t.ticks(int(c.KNEEL) + 60)
	t.ok(c.state == "kneel_hold", "能斩颈了就一直跪着等", c.state)
	_cut("腿")
	t.ok(not c.dead(), "这时砍腿不算")
	_cut("颈")
	await t.ticks(1)
	t.ok(c.state == "death" and m.cam.shot == m.cam.CLOSE, "砍颈就是斩颈，镜头推近", c.state)
	t.ok(await _until("gone", 300) >= 0 and m.won >= 0, "塌下去化成墨，这一场算赢")
	t.ok(c.attacks().is_empty() and c.hurts().is_empty(), "没了就不再伤人，也砍不到")


## 主角倒下：碎开，黑下去，回门口；鹤是新的，不记得刚才的事，照样打得到他。
func _again() -> void:
	await _fresh(2.4)
	c.hp = 5.0
	c.mind.mem.seen.append("parry")
	h.hp = 1
	_do("dianmo")
	await t.ticks(80)
	t.ok(h.dead and not h.figure.visible, "血没了，人碎开")
	await t.ticks(m.DIE[0] + m.DIE[1] - 6)
	t.ok(m._black.color.a > 0.9 or m._fall < 0, "黑下去", m._black.color.a)
	await t.ticks(m._sew + 40)
	var new: Node3D = m.foes()[0]
	t.ok(m.foes().size() == 1 and new != c and new.hp == new.full and new.mind.mem.seen.is_empty(), "换了一只新的鹤，满血，什么都不记得")
	t.ok(not h.dead and h.hp == 4 and absf(h.position.x - m.room.spawn.x) < 0.5 and m._black.color.a == 0.0, "人回到门口，亮了，满血还多一格", h.hp)
	c = new
	c._wake()
	c.passive = true
	h.reset(Vector2(c.position.x - 2.4, 0.0))
	_do("dianmo")
	await t.ticks(90)
	t.ok(h.hp == 3, "新的鹤打得到他", h.hp)
	m.deaths = 0


## 慢镜：真的慢下来；画面是连着的，不会一顿一顿，也不往回晃。
func _slow() -> void:
	await _fresh(6.0, 1.5)
	m.slow_ok = true
	_do("tuobi")
	await t.ticks(70)                     # 喙贴着地往前扫，正滑得快
	var from: float = c.t
	var fast: float = 0.0                # 原速的时候，一格最多挪多远
	for k: int in 12:
		fast = maxf(fast, Clips.point(Clips.row("tuobi", 68 + k), "hips").distance_to(Clips.point(Clips.row("tuobi", 69 + k), "hips")))
	m.slow(0.3, 30)
	var tip: float = c.figure.bone_at("hips").x
	var back: float = 0.0
	var jump: float = 0.0
	for i: int in 30:
		await t.ticks(1)
		var now: float = c.figure.bone_at("hips").x
		back = maxf(back, now - tip)
		if i > 1:
			jump = maxf(jump, tip - now)
		tip = now
	m.slow_ok = false
	t.near(c.t - from, 9.0, 1.1, "慢到三成，三十个物理帧只走九格")
	t.ok(back < 0.003 and jump < fast * 0.36, "慢着的时候一点一点往前挪，不顿也不回晃", [snappedf(back, 0.0001), snappedf(jump, 0.0001), snappedf(fast, 0.0001)])
	await t.ticks(5)


## 练功房看得见鹤：这一招第几格、哪几格伤人；走一格它也走一格。
func _lab() -> void:
	await _fresh()
	m.lab.toggle()
	m.lab.speed = 0
	_do("dianmo")
	await t.ticks(5)
	t.ok(c.t == 0.0, "停住的时候鹤也不动", c.t)
	m.lab.steps = 70
	await t.ticks(75)
	var b: Dictionary = c.bar()
	t.ok(b["name"] == "点墨" and b["at"] == 70 and b["total"] == 140 and b["hits"] == [[68, 18, false]], "走七十格，它就在第七十格", b)
	t.ok(c.attacks().size() == 1 and c.hurts().size() == 4, "伤人的框和头、颈、腿、身子四块都有")
	m.lab.toggle()
