extends RefCounted
## 落壁影：跑着走着、从哪头来，它都立在他前头；两招从亮金芒到打到都是半秒；架得住、穿得过、平砍打不断；
## 连砍两刀它回手；他走到够不着的地方它就回墙上，灯能歇；砍死、走开、他倒下，再来它都还在墙上，不算打赢。

const RUN: float = preload("res://hero/nums.gd").RUN

var t: Node
var m: Node3D
var h: CharacterBody3D
var w: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.deaths = 0
	m.enter_room("cliff")
	await _wall()
	await _meets()
	await _same_half_second()
	await _turns()
	await _reach()
	await _parry()
	await _through()
	await _cuts()
	await _breaks()
	await _tidy()
	await _edges()
	await _lets_go()
	await _comes_back()
	m.deaths = 0
	m.enter_room("grey")
	await t.put(0.0)


## 换一只新的，主角站在它左边 gap 米，它已经立起来了。
func _fresh(gap: float = 1.5, x: float = 140.0) -> void:
	t.release()
	m.home()
	w = m.foes()[0]
	w.passive = true
	w.position.x = x
	h.reset(Vector2(x - gap, m.room.height(x - gap)), 1)
	await t.ticks(3)
	w._wait(9999.0)


func _until(done: Callable, most: int = 900) -> int:
	for i: int in most:
		if done.call():
			return i
		await t.ticks(1)
	return -1


## 直接给它一刀，照主角砍中时的那一包。
func _cut(move: String = "pi", heavy: bool = false) -> void:
	w.take_hit({"move": move, "dmg": 1.0, "heavy": heavy, "kind": "重" if heavy else "轻", "crit": false, "dir": 1, "at": Vector2(w.position.x, 0.2), "part": "身子", "stop": 3, "push": -1.0})


func _wall() -> void:
	m.home()
	w = m.foes()[0]
	await t.ticks(120)
	t.ok(w.state == "wall" and w.hurts().is_empty() and w.attacks().is_empty() and not m.fighting(), "他没走近，它就在墙上挥手，砍不到", w.state)


## 跑、走、从右边回来：立起来的时候都在他前头，隔着两米多；再闷头往前就挨一下。看见它就站住的，头一下打不着。
func _meets() -> void:
	for c: Array in [["一路跑", 124.0, 1, true], ["一路走", 130.0, 1, false], ["从右边跑回来", 147.0, -1, true]]:
		t.release()
		m.home()
		w = m.foes()[0]
		h.reset(Vector2(c[1], m.room.height(c[1])), c[2])
		t.hold("right" if c[2] > 0 else "left")
		if c[3]:
			t.hold("run")
		var up: int = await _until(func() -> bool: return w.state == "sweep")
		var gap: float = (w.position.x - h.position.x) * c[2]
		t.ok(up > 0 and gap > 1.9 and gap < 2.7 and w.facing == -c[2], "%s，它立在他前头" % c[0], [gap, w.facing])
		await _until(func() -> bool: return h.hp < 3, 40)
		t.ok(h.hp == 2, "%s，不停就挨一下" % c[0], h.hp)
	for at: float in [133.0, 135.0, 136.6, 138.5]:
		t.release()
		m.home()
		w = m.foes()[0]
		h.reset(Vector2(at - 2.0, m.room.height(at)), 1)
		t.hold("right")
		t.hold("run")
		await _until(func() -> bool: return h.position.x >= at)
		t.release()
		await _until(func() -> bool: return w.state == "sweep")
		t.ok(w.position.x > h.position.x + 1.9, "停在 %.1f，它也立在前头" % at, w.position.x - h.position.x)
		await _until(func() -> bool: return w.state == "idle", 100)
		t.ok(h.hp == 3, "停在 %.1f，头一下打不着" % at, h.hp)


## 从亮金芒到挨着他，两招都是半秒；推袖远近都一样。
func _same_half_second() -> void:
	for c: Array in [["sweep", 1.3], ["sweep", 1.9], ["push", 0.8], ["push", 1.3], ["push", 1.9]]:
		await _fresh(c[1])
		w._start(c[0])
		await t.ticks(1)
		t.ok(m.ink._stars.size() == 1, "%s，亮了金芒" % w._move()["name"])
		var n: int = 1 + await _until(func() -> bool: return h.hp < 3, 60)
		t.near(n, 30.0, 2.0, "隔 %.1f 米，%s半秒打到" % [c[1], w._move()["name"]])


## 他绕到它身后，它转过身来：看得见它转，袖子不一格从这边换到那边；身子转到一半也还是那么厚，不压成一条线。
func _turns() -> void:
	for how: String in ["push", "sweep", "near"]:
		var far: float = {"push": 1.0, "sweep": 1.4, "near": 2.6}[how]
		await _fresh(-far)
		h.reset(Vector2(w.position.x + far * w.facing, m.room.height(w.position.x + far * w.facing)), -w.facing)
		await t.ticks(20)
		var was: int = w.facing
		h.reset(Vector2(w.position.x - far * was, m.room.height(w.position.x - far * was)), was)
		if how == "near":
			w._go("near")
		else:
			w.passive = false
			w._wait(1.0)
		var jump: float = 0.0
		var turned: int = -1
		var done: int = -1
		var at: Vector2 = w.look.cuff() - Vector2(w.position.x, 0.0)
		for i: int in 24:
			await t.ticks(1)
			var now: Vector2 = w.look.cuff() - Vector2(w.position.x, 0.0)
			jump = maxf(jump, now.distance_to(at))
			at = now
			if turned < 0 and w.facing != was:
				turned = i
			if turned >= 0 and done < 0 and w.look._now[w.look.SIDE] == float(w.facing):
				done = i - turned
		t.ok(w.state == how and turned >= 0 and done >= 5 and done <= 10 and jump < 0.6, "绕到它身后，它转过来（%s），袖子不一格换到那边" % how, [w.state, turned, done, snappedf(jump, 0.01)])
	var look: GDScript = w.look.get_script()
	var thin: float = 9.0
	for k: int in 9:
		var ring: PackedVector2Array = look.outline(cos(PI * k / 8.0))
		for i: int in 8:
			thin = minf(thin, ring[15 - i].x - ring[i].x if i < 7 else thin)
	t.ok(look.outline(1.0) == PackedVector2Array(look.TORSO) and thin > 0.36, "转到一半，身子不压成一条线", thin)


## 站在够不着的地方就是打不着；一招只算一下。
func _reach() -> void:
	for c: Array in [["sweep", 2.4, 3], ["push", 2.3, 3], ["sweep", 1.5, 2], ["push", 1.2, 2]]:
		await _fresh(c[1])
		w._start(c[0])
		await t.ticks(80)
		t.ok(h.hp == c[2], "隔 %.1f 米的%s" % [c[1], "横挥" if c[0] == "sweep" else "推袖"], h.hp)


func _parry() -> void:
	for id: String in ["sweep", "push"]:
		await _fresh(1.4)
		w._start(id)
		await t.ticks(27)
		await t.tap("parry")
		await t.ticks(6)
		t.ok(h.hp == 3 and w.state == "parried", "架得住，墨震散", [h.hp, w.state])
		await t.ticks(4)
		await t.tap("attack")
		t.ok(await _until(func() -> bool: return w.state == "fly", 40) >= 0, "架住以后还手，把它打飞", w.state)
		t.ok(await _until(func() -> bool: return w.state == "idle", 200) >= 0 and absf(w.body.tilt) < 0.01 and w.body.lift < 0.01, "爬起来站稳", w.state)


## 迎着金芒影穿过去，不挨打，落到它身后。
func _through() -> void:
	await _fresh(1.4)
	w._start("sweep")
	await t.ticks(25)
	t.hold("right")
	await t.tap("dodge")
	await t.ticks(20)
	t.release()
	t.ok(h.hp == 3 and h.position.x > w.position.x and w.stats["dodged"] == 1, "迎着它影穿过去，到了身后", [h.hp, h.position.x - w.position.x])


## 平砍五刀；连着两刀它就回推袖；金芒亮着的时候平砍只掉血。
func _cuts() -> void:
	await _fresh(1.5)
	for i: int in 5:
		t.ok(not w.dead(), "第 %d 刀以前它还在" % (i + 1), w.hp)
		_cut()
	t.ok(w.dead() and not w.fighting() and w.attacks().is_empty(), "平砍五刀打散")
	await t.ticks(100)
	t.ok(w.state == "gone" and m.won < 0, "散干净了，不算打赢", [w.state, m.won])
	for c: Array in [[1.0, "push"], [1.27, "sweep"]]:             # 头一刀的时候隔多远。两刀一共推开八十厘米
		await _fresh(c[0])
		_cut()
		t.ok(w.state == "stun", "平时挨一刀会僵", w.state)
		await t.ticks(8)
		_cut()
		var n: int = await _until(func() -> bool: return w.lit(), 60)
		t.ok(n > 0 and n < 16 and w.state == c[1] and w.stats["answer"] == 1, "连着两刀，它马上回手", [n, w.state])
	await t.ticks(10)
	_cut()
	_cut("huima")
	t.ok(w.lit() and w.hp < 2.0, "金芒亮着，平砍只掉血", [w.state, w.hp])


## 重刀、技能打得断，金芒亮着也一样。
func _breaks() -> void:
	for c: Array in [["duanyue", true], ["yishan", false]]:
		await _fresh(1.5)
		w._start("sweep")
		await t.ticks(10)
		_cut(c[0], c[1])
		t.ok(w.state in ["fly", "stun"], "%s打得断它" % c[0], w.state)


## 打断了，金芒马上灭。躺着、飞着、露着里头那个人的时候砍散它，样子从原来的接着变：不先弹成整个身子，墨和挥手的人也不悬在半空，
## 从砍散到淡掉一直看得见东西，塌平了袖子也不在地上横着一条。
func _tidy() -> void:
	for how: String in ["打飞", "打散"]:
		await _fresh(1.5)
		w._start("sweep")
		await t.ticks(4)
		if how == "打散":
			w.hp = 0.5
		_cut("duanyue", true)
		await t.ticks(6)
		t.ok(not w.lit() and m.ink._stars.is_empty(), "%s，金芒跟着灭" % how, m.ink._stars.size())
	var look: Node3D = null
	for when: String in ["air", "down", "rise", "刚要爬", "露着人"]:
		await _fresh(1.5)
		if when == "露着人":
			w._start("sweep")
			w.on_parried()
		else:
			_cut("duanyue", true)
			var want: String = "rise" if when == "刚要爬" else when
			await _until(func() -> bool: return w.body.phase == want and (when != "air" or w.body.lift > 0.3), 200)
		await t.ticks(0 if when == "刚要爬" else 4)
		look = w.look
		var was: float = look._now[look.TALL]
		w.hp = 0.5
		_cut()
		var grew: float = 0.0
		var hangs: bool = false
		var none: int = 0
		var blank: int = 0
		var strip: float = 0.0
		for i: int in 60:
			await t.ticks(1)
			var now: PackedFloat32Array = look._now
			grew = maxf(grew, now[look.TALL] - was)
			hangs = hangs or w.body.lift > 0.02 and (now[look.POOL] > 0.02 or now[look.MAN] > 0.02)
			none = 0 if now[look.TALL] > 0.02 and now[look.GONE] < 0.9 or now[look.POOL] > 0.02 or now[look.MAN] > 0.02 else none + 1
			blank = maxi(blank, none)
			if now[look.TALL] > 0.02 and now[look.TALL] < 0.06:
				var hand: float = 0.17 + now[look.LONG] * (0.43 * cos(deg_to_rad(now[look.ARM])) + 0.45 * cos(deg_to_rad(now[look.ARM] + now[look.FORE])))
				strip = maxf(strip, hand * now[look.WIDE] - now[look.POOL] * 1.12)
		t.ok(w.dead() and grew < 0.01 and not hangs and look._now[look.MAN] > 0.99, "%s的时候砍散，样子接得上" % when, [grew, hangs, look._now[look.MAN]])
		t.ok(blank < 4 and strip <= 0.0, "%s的时候砍散，一直看得见，地上不横着一条" % when, [blank, strip])


## 两头：它不上石阶、不进残亭，可他站在边上砍得着它的地方，它照样还手。
func _edges() -> void:
	for dir: int in [-1, 1]:
		await _fresh(0.0)
		w.position.x = w.left if dir < 0 else w.right
		var at: float = w.position.x + dir * 1.5
		h.reset(Vector2(at, m.room.height(at)), -dir)
		w.passive = false
		w._wait(20.0)
		await t.ticks(200)
		t.ok(h.hp < 3 and w.position.x >= w.left and w.position.x <= w.right, "站在 %.1f，它在边上够得着就打" % at, [h.hp, w.position.x])
		at += dir * 2.0
		h.reset(Vector2(at, m.room.height(at)), -dir)
		await t.ticks(200)
		t.ok(m.room_id == "cliff" and w.position.x >= w.left and w.position.x <= w.right, "他走远了，它不追出去", w.position.x)


## 跑过它，到了灯那儿：两秒半以后它挥完手塌下去，灯就能歇；它滑回墙上，满血，他再过来还会下来。
## 挥着手他又走回来，接着打，血不补。离得远可是它走得过去的地方，它照旧跟着。两头边上一厘米一厘米站过去：要么打得着他，要么放他走，没有空档。
func _lets_go() -> void:
	await _fresh(1.5, 145.0)
	_cut()
	var lamp: float = 149.5
	h.reset(Vector2(lamp, m.room.height(lamp)), 1)
	h.hp = 1
	w.passive = false
	w._wait(1.0)
	await t.tap("use")
	t.ok(h.hp == 1 and m.fighting(), "它还看着他，灯跟前歇不了", h.hp)
	var n: int = await _until(func() -> bool: return w.state == "bye", 200)
	t.ok(n >= 0 and w.hp < w.full and m.fighting(), "他站着不过去，它挥手送别", [n, w.state])
	n += await _until(func() -> bool: return not m.fighting(), 200)
	t.ok(n > 130 and n < 170, "从够不着他到不打了，两秒半上下", n)
	await t.light()
	t.ok(h.hp == h.full and m.save.lamp == "yajiao", "这就能歇脚了", [h.hp, m.save.lamp])
	var look: Node3D = w.look
	var jump: float = 0.0
	var was: PackedFloat32Array = look._now
	var up: int = -1
	for i: int in 400:
		await t.ticks(1)
		var now: PackedFloat32Array = look._now
		for k: int in ([look.X, look.TALL, look.POOL] + ([look.Z] if now[look.POOL] > 0.02 else [])):
			jump = maxf(jump, absf(now[k] - was[k]))
		was = now
		if w.state == "wall":
			up = i
			break
	t.ok(up > 0 and up < 240 and absf(w.position.x - w.wall.x) < 0.001 and w.hp == w.full and w.hurts().is_empty(), "它滑回墙上，满血", [up, w.position.x, w.hp])
	t.ok(jump < 0.4, "一路接得上，没有一格猛跳", jump)
	await t.ticks(120)
	t.ok(w.state == "wall", "他还在灯那儿，它就在墙上挥手", w.state)
	t.hold("left")
	t.ok(await _until(func() -> bool: return w.state == "sweep", 400) > 0 and w.position.x < h.position.x - 1.9, "他走回来，它又下来拦在前头", [w.state, w.position.x - h.position.x])
	await _fresh(1.5, 145.0)
	_cut()
	h.reset(Vector2(lamp, m.room.height(lamp)), -1)
	w.passive = false
	w._wait(1.0)
	await _until(func() -> bool: return w.state == "bye", 200)
	await t.ticks(20)
	h.reset(Vector2(147.6, m.room.height(147.6)), -1)
	await t.ticks(3)
	t.ok(w.state != "bye" and w.fighting() and w.hp < w.full, "挥着手他走回来，它接着打，血不补", [w.state, w.hp])
	for x: float in [118.0, 148.4]:
		await _fresh(1.5, 134.0)
		h.reset(Vector2(x, m.room.height(x)), 1)
		w.passive = false
		w._wait(1.0)
		await _until(func() -> bool: return w.state in ["bye", "sweep", "push"], 700)
		t.ok(w.state in ["sweep", "push"], "站在 %.1f，它走得过去，就一直跟过去" % x, [w.state, w.position.x])
	for dir: int in [-1, 1]:
		var stuck: PackedFloat32Array = []
		for c: int in range(197, 214, 2):
			await _fresh(1.5)
			w.position.x = w.left if dir < 0 else w.right
			var x: float = w.position.x + dir * c / 100.0
			h.reset(Vector2(x, m.room.height(x)), -dir)
			h.hp = 3
			w.passive = false
			w._wait(1.0)
			if await _until(func() -> bool: return h.hp < 3 or w.state == "bye", 200) < 0:
				stuck.append(x)
		t.ok(stuck.is_empty(), "%s边上，它要么打得着他，要么放他走" % ("左" if dir < 0 else "右"), stuck)
	m.save.wipe()


## 走开、砍死了走开、他倒下：再来它都在墙上，满血。
func _comes_back() -> void:
	for how: String in ["活着走开", "砍死了走开"]:
		await _fresh(1.5)
		_cut()
		if how == "砍死了走开":
			for i: int in 4:
				_cut()
		h.reset(Vector2(151.6, m.room.height(151.6)), 1)
		t.hold("right")
		await _until(func() -> bool: return m.room_id == "pavilion" and m._door < 0, 200)
		t.release()
		t.ok(m.won < 0 and not m._beaten.has("cliff"), "%s，不算打赢" % how)
		t.hold("left")
		await _until(func() -> bool: return m.room_id == "cliff" and m._door < 0, 300)
		t.release()
		w = m.foes()[0] if not m.foes().is_empty() else null
		t.ok(w != null and w.state == "wall" and w.hp == w.full, "%s，回来它还在墙上" % how)
	await _fresh(1.5)
	h.hp = 1
	m.save.deaths = 1
	m.save.rest("yajiao")                         # 碎了回这间右头那盏灯边上
	w._start("sweep")
	await _until(func() -> bool: return h.dead, 60)
	var n: int = w.stats["sweep"]
	w.passive = false
	w._wait(1.0)
	await t.ticks(20)
	t.ok(h.dead and w.stats["sweep"] == n, "他倒下了，它不再动手")
	await t.ticks(m._sew + 60)
	t.ok(m.foes()[0].state == "wall", "重来，它回到墙上", m.foes()[0].state)
	m.save.wipe()
