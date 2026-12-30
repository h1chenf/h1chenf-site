extends RefCounted
## 声音：脚一沾地响一声，踩什么地、穿哪一段壳响哪一套；雨照地方换，屋里小，翻窗落地一下打开；
## 碎了雨闷下去，黑屏正中剪线，亮起来雨回来；架崩多一声线绷断。两只怪照时间表响，没使完的招被架住就收掉。自检里不真放，看记下来的名字和雨的大小。

var t: Node
var m: Node3D
var h: CharacterBody3D
var s: Node


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	s = m.sound
	m.deaths = 0
	m.save.wipe()
	_files()
	await _feet()
	await _shells()
	await _rooms()
	await _window()
	await _death()
	await _broke()
	await _swings()
	await _shatters()
	await _crane()
	await _waver()
	m.save.wipe()
	m.deaths = 0
	m.enter_room("grey")
	await t.put(0.0)


func _files() -> void:
	var lost: Array = []
	for k: String in s._snd:
		if (s._snd[k] as Array).has(null):
			lost.append(k)
	t.ok(lost.is_empty() and s._rain.values().all(func(p: AudioStreamPlayer) -> bool: return p.stream.loop), "声音一个不缺，雨接得上头尾", lost)
	var top: AudioEffectHardLimiter = AudioServer.get_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1) as AudioEffectHardLimiter
	t.ok(top != null and top.pre_gain_db == s.table["master"]["db"] and AudioServer.get_bus_volume_db(0) == 0.0, "总音量先放小，再过硬限幅")
	t.ok(Array(s.GROUNDS).all(func(g: String) -> bool: return s.table["step"][g].size() == h.Nums.SHELL.size()), "壳有几段，脚步就有几套")


func _steps() -> Array:
	return s.heard.filter(func(k: String) -> bool: return k.get_slice("/", 0) in s.GROUNDS)


## 走 27 格一步，跑 18 格一步，站着没声，左右脚轮着来。
func _feet() -> void:
	m.enter_room("grey")
	await t.put(-12.0)
	s.heard.clear()
	await t.ticks(120)
	t.ok(_steps().is_empty(), "站着不响", _steps())
	for how: Array in [["walk", 27], ["run", 18]]:
		await t.put(-12.0)
		t.hold("right")
		if how[0] == "run":
			t.hold("run")
		await t.ticks(60)
		var at: Array[int] = []
		var feet: String = ""
		s.heard.clear()
		for i: int in 160:
			await t.ticks(1)
			if not _steps().is_empty():
				at.append(i)
				feet += str(_steps()[0]).right(1)
				t.ok(how[0] in str(_steps()[0]), "放的是%s那一套" % how[0], _steps()) if at.size() == 1 else null
				s.heard.clear()
		t.release()
		var gaps: Array = range(1, at.size()).map(func(i: int) -> int: return at[i] - at[i - 1])
		t.ok(at.size() >= 4 and gaps.all(func(g: int) -> bool: return absi(g - how[1]) <= 1), "%s，约 %d 格一声" % how, gaps)
		t.ok(not "ll" in feet and not "rr" in feet, "左右脚轮着来", feet)
	await t.put(0.0)
	s.heard.clear()
	t.hold("jump")
	await t.ticks(2)
	t.release("jump")
	await t.ticks(20)
	t.ok(_steps().is_empty(), "起跳、在半空都不响", _steps())
	await t.ticks(50)
	t.ok(_steps().size() == 1 and "land" in _steps()[0], "落地响一声", _steps())


## 壳换到第几段，脚步就是第几套；挥刀站在原地不带出脚步来。
func _shells() -> void:
	for i: int in h.Nums.SHELL.size():
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		await t.put(-12.0)
		s.heard.clear()
		t.hold("right")
		await t.ticks(60)
		t.release()
		t.ok(not _steps().is_empty() and _steps().all(func(k: String) -> bool: return k.begins_with("dry/%d/" % i)), "%s放第 %d 套" % [h.Nums.SHELL[i]["name"], i], _steps())
	m.set_deaths(0)


## 每间房走到哪儿是哪种地方，都在表里；雨换过去两段叠着，加起来一直一样大。
func _rooms() -> void:
	for r: Array in [["shop", 1.9, "indoor"], ["village", -36.0, "eaves"], ["village", 20.0, "street"], ["village", 100.0, "open"], ["upper", 10.0, "open"],
			["upper", 50.0, "eaves"], ["cliff", 130.0, "open"], ["pavilion", -10.0, "open"], ["pavilion", 0.0, "eaves"], ["crane", 0.0, "eaves"]]:
		if m.room_id != r[0]:
			m.enter_room(r[0])
		t.ok(m.room.air(r[1]) == r[2] and s.table["places"].has(r[2]), "%s %.0f 是 %s" % r, m.room.air(r[1]))
	m.enter_room("village")
	h.reset(Vector2(84.0, m.room.height(84.0)))
	await t.ticks(40)
	t.ok(s._amount["street"] == 1.0 and s._amount["open"] == 0.0, "街上是街上的雨", s._amount)
	h.reset(Vector2(88.0, m.room.height(88.0)))
	await t.ticks(15)
	t.near(s._amount["street"] + s._amount["open"], 1.0, 0.01, "走到崖边，两段雨叠着换")
	await t.ticks(20)
	t.ok(s._amount["open"] == 1.0 and s._amount["street"] == 0.0, "半秒换完", s._amount)
	m.enter_room("grey")
	await t.ticks(40)
	t.ok(s._amount.values().all(func(a: float) -> bool: return a == 0.0), "没填的房间没有雨", s._amount)


## 屋里的雨小；翻出窗还小着，脚沾地六格里全打开。
func _window() -> void:
	m.enter_room("shop")
	await t.ticks(60)
	t.ok(s._amount["indoor"] == 1.0 and s._veil.y == s.table["places"]["indoor"]["rain_db"], "屋里是屋里的雨，小一截", [s._amount, s._veil])
	await t.put(4.2)
	t.hold("right")
	await t.tap("jump")
	var out: int = await _until(func() -> bool: return m.room_id == "village", 200)
	t.ok(out >= 0 and m._dropping and s._amount["indoor"] == 1.0, "翻出窗，脚没沾地，还是屋里的雨", [out, s._amount])
	await _until(func() -> bool: return not m._dropping, 120)
	await t.ticks(m.OUT + 1)
	t.release()
	t.ok(s._amount["street"] == 1.0 and s._amount["indoor"] == 0.0 and s._veil.y == 0.0, "一落地雨全打开", [s._veil, s._amount])


## 碎一次：雨闷下去但不停，剪断落在全黑里，头一次和以后不一样，一秒之内雨回来。
func _death() -> void:
	for k: String in ["first", "wake"]:
		m.enter_room("cliff")
		m.foes()[0].passive = true
		await t.ticks(40)
		s.heard.clear()
		h.hp = 0
		h._die()
		var cut: int = await _until(func() -> bool: return k in s.heard, 60)
		cut += s.lead(k) + 1
		t.ok(cut > m.DIE[0] + m.DIE[1] and cut <= m.DIE[0] + m.DIE[1] + m.DIE[2], "%s，剪断落在全黑里" % k, cut)
		await _until(func() -> bool: return m._fall >= m.DIE[0] + m.DIE[1], 60)
		t.ok(s._pass.cutoff_hz < 410.0 and s._veil.y == s.HUSH.y and s._amount.values().max() > 0.0, "黑屏里雨闷着，没停", [s._pass.cutoff_hz, s._veil, s._amount])
		await t.ticks(m.DIE[2] + 60)
		t.ok(not s.hush and s._veil.is_equal_approx(s._veil_to), "一秒之内雨回来", s._veil)


func _broke() -> void:
	m.enter_room("grey")
	m.set_deaths(0)
	await t.put(0.0)
	s.heard.clear()
	h._take_hit(1.0, 1, true, m.foes()[0])
	t.ok(", ".join(s.heard) == "parry", "架崩：铁先响", s.heard)
	var late: int = await _until(func() -> bool: return "burst" in s.heard, 20)
	t.ok(late - 1 == s.BURST_LATE, "隔 %d 格绷断" % s.BURST_LATE, late - 1)            # 响了，要到下一格才看得见
	await t.ticks(8)
	t.ok(", ".join(s.heard) == "parry, burst, hurt/0", "紧跟着线绷断，挨打声最后", s.heard)
	await t.put(0.0)
	s.heard.clear()
	h._take_hit(1.0, 1, false, m.foes()[0])
	t.ok("hurt/0" in s.heard and not "parry" in s.heard, "平常挨打当格就响", s.heard)


## 每一段能砍中人的，风声都提前起来，不多不少一声；来不及提前那么多的也照样有。
func _swings() -> void:
	m.enter_room("grey")
	var bad: Array = []
	for id: String in h.moves.known():
		if id == "huizhen":
			continue                                                # 架住了才还手
		var sky: bool = id in h.moves.AIR and id != "jinghong"
		await t.put(-12.0)
		if sky:
			h.jump()
			await t.ticks(14)
		s.heard.clear()
		h.blade.hold(true)                                          # 刀背着的话，撩和刺会先变成劈
		h.start(id)
		h._queued = id == "tayun"                                  # 踏云要再按一下才有第二刀
		var hs: Array = h.mv["hits"].duplicate(true)
		var at: Array[int] = []
		for i: int in 220:
			if h.mv.is_empty() or h.mv["id"] != id:
				break
			var had: int = s.heard.filter(func(k: String) -> bool: return k.begins_with("swing")).size()
			while at.size() < had:
				at.append(h.mt)
			await t.ticks(1)
		var want: Array = hs.map(func(x: Dictionary) -> int: return maxi(int(x["t"]) - s.swing_lead(h._heavy(x)), 16 if id == "duanyue" else 0))
		if at.size() != want.size() or range(want.size()).any(func(i: int) -> bool: return absi(at[i] - want[i]) > 1):
			bad.append([id, at, want])
	t.ok(bad.is_empty(), "每一段刀都有风声，提前的格数对", bad)
	await t.put(0.0)


## 碎掉和挨打都用碎之前身上那一段。
func _shatters() -> void:
	for i: int in h.Nums.SHELL.size():
		m.enter_room("grey")
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		await t.put(0.0)
		s.heard.clear()
		h._take_hit(1.0, 99, false, m.foes()[0])
		t.ok(", ".join(s.heard) == "hurt/%d, shatter/%d" % [i, i], "%s碎掉，放第 %d 套" % [h.Nums.SHELL[i]["name"], i], s.heard)
		await t.ticks(80)


func _foe() -> Array:
	return s.heard.filter(func(k: String) -> bool: return k.begins_with("foe/") and k != "foe/bead")


## 跟着一只怪走 n 格，记下每一声响在这段动作的第几格。
func _cues(foe: Node3D, n: int) -> Array:
	var got: Array = []
	s.heard.clear()
	for i: int in n:
		await t.ticks(1)
		for k: String in _foe():
			got.append([int(foe.t), k.trim_prefix("foe/")])
		s.heard.clear()
	return got


## 濡墨鹤：每段动作，每一声都落在表上写的那一格；架住了，刺出来的那一声马上收掉，收之前响着的墨滴不掐；离远了小下去；黑下去不出声。
func _crane() -> void:
	m.set_deaths(0)
	m.enter_room("crane")
	var c: Node3D = m.foes()[0]
	c._wake()
	c.passive = true
	h.reset(Vector2(c.position.x - 2.4, 0.0))
	var f: Dictionary = s.table["foes"]
	var bad: Array = []
	for id: String in f["crane"]:
		if id == "melt":
			continue
		c._play(id, "只放动作")
		var got: Array = await _cues(c, int(c.cue()["n"]) - 2)
		var want: Array = f["crane"][id].map(func(e: Array) -> Array: return [maxi(int(e[0]), 1), e[1]])      # 这里是在两格中间换的动作，头一眼看到的是第 1 格
		if got != want:
			bad.append([id, got, want])
	t.ok(bad.is_empty(), "鹤的每一声都落在表上那一格", bad)
	s.on = true
	c._play("dianmo", "dianmo")
	await _until(func() -> bool: return c.t >= 63.0, 90)
	s._ring(c, s._at[c.get_instance_id()]["turn"], [0, "bead"])
	var ringing: Callable = func() -> Array: return s._ringing.map(func(r: Dictionary) -> String: return r["k"])
	t.ok("stab" in ringing.call(), "刺出来，风声响着", ringing.call())
	c.on_parried()
	await t.ticks(int(f["fade_ticks"]) + 1)
	t.ok(not "stab" in ringing.call() and "bead" in ringing.call(), "架住了，风声收掉，滴下来的墨照样响完", ringing.call())
	h.reset(Vector2(c.position.x - f["far"]["from_m"] - 4.0, 0.0))
	s._ring(c, -1, [0, "gold"])
	t.near(s._ringing.back()["db"], f["db"]["gold"] + 4.0 * f["far"]["db_per_m"], 0.05, "离远四米，小几分贝")
	s.veil(true, 10)
	await t.ticks(int(f["fade_ticks"]) + 1)
	c._play("tuobi", "只放动作")
	s.heard.clear()
	await t.ticks(70)
	t.ok(s._ringing.is_empty() and s.heard.is_empty(), "黑下去，怪不出声", s.heard)
	s.veil(false, 10)
	s.on = false
	for p: AudioStreamPlayer in s.get_children():
		p.stop()


## 落壁影：在墙上没有声音；淌下来、拖过来、立起来，两招都是灯芯先爆，半空摔下来响一声，散开比刀晚几格。
func _waver() -> void:
	m.enter_room("cliff")
	var w: Node3D = m.foes()[0]
	w.passive = true
	var at: float = w.position.x - 1.5
	h.reset(Vector2(at, m.room.height(at)))
	t.ok((await _cues(w, 60)).is_empty(), "它在墙上挥手，没有声音")
	var bad: Array = []
	for id: String in ["drip", "rise", "sweep", "push", "sink", "dead"]:
		w._face()
		w._go(id)
		var got: Array = (await _cues(w, 26 if id in ["rise", "sink"] else 55)).filter(func(e: Array) -> bool: return e[1] != "slide")
		var want: Array = s.table["foes"]["waver"][id].map(func(e: Array) -> Array: return [int(e[0]), e[1]])
		if got.map(func(e: Array) -> String: return e[1]) != want.map(func(e: Array) -> String: return e[1]) or range(want.size()).any(func(i: int) -> bool: return absi(got[i][0] - want[i][0]) > 1):
			bad.append([id, got, want])
	t.ok(bad.is_empty(), "落壁影的每一声都落在表上那一格", bad)
	m.home()
	w = m.foes()[0]
	w.passive = true
	h.reset(Vector2(at, m.room.height(at)))
	await t.ticks(3)
	w._wait(9999.0)
	s.heard.clear()
	w.take_hit({"move": "pi", "dmg": 1.0, "heavy": true, "kind": "挑", "crit": false, "dir": 1, "at": Vector2(w.position.x, 1.0), "part": "身子", "stop": 3, "push": -1.0})
	var up: bool = w.body.airborne()
	await _until(func() -> bool: return not w.body.airborne(), 120)
	t.ok(up and ", ".join(_foe()) == "foe/flop", "打飞了，摔下来响一声", s.heard)


## 等到为止，返回等了几格，等不到 -1。
func _until(what: Callable, most: int) -> int:
	for i: int in most:
		if what.call():
			return i
		await t.ticks(1)
	return -1
