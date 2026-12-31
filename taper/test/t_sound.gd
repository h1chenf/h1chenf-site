extends RefCounted
## 声音：脚一沾地响一声，踩什么地、穿哪一段壳响哪一套；雨照地方换，屋里小，翻窗落地一下打开；
## 碎了雨闷下去，黑屏正中剪线，换一段壳的那回先一块一块缝，亮起来雨回来；架崩多一声线绷断。碎开时掉下来的刀磕一头、拍平，全黑就断。怪照时间表响，没使完的招被架住就收掉。自检里不真放，看记下来的名字和雨的大小。
## 刀离开背、落回背的那一格响；跳、闪照壳放；崖边有风，廊桥底下有水，灯火走到跟前才有；菜单里他自己动了才响，停住那页开着，外头退到一层纸后头；选档站在窗外头听雨，挑中一个，全黑里只剩那点火。地图的在 t_map.gd，招里头的脚步、刀进地、线在 t_cues.gd。

const Rival: GDScript = preload("res://test/t_sheath.gd").Rival
const Dance: GDScript = preload("res://test/t_tailor.gd")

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
	_turns()
	await _feet()
	await _shells()
	await _rooms()
	await _around()
	await _shore()
	await _lamps()
	await _window()
	await _death()
	await _sewing()
	await _broke()
	await _swings()
	await _bites()
	await _shatters()
	await _dropped()
	await _steel()
	await _legs()
	await _crane()
	await _waver()
	await _tailor()
	await _menus()
	await _slots()
	await _behind()
	m.save.wipe()
	m.deaths = 0
	m.enter_room("grey")
	await t.put(0.0)


func _files() -> void:
	var lost: Array = []
	for k: String in s._snd:
		if (s._snd[k] as Array).has(null):
			lost.append(k)
	t.ok(lost.is_empty() and (s._rain.values() + s._bed.values()).all(func(p: AudioStreamPlayer) -> bool: return p.stream.loop), "声音一个不缺，雨、风、水、灯火接得上头尾", lost)
	t.ok(s._bed["wind"].bus == s.RAIN_BUS and s._bed["stream"].bus == s.RAIN_BUS and s._bed["flame"].bus == &"Master", "风和水跟着雨闷、跟着雨调，灯火不跟")
	t.ok(range(h.Nums.SHELL.size()).all(func(i: int) -> bool: return s._snd.has("act/dash_%d" % i) and s._snd.has("act/jump_%d" % i)), "壳有几段，闪和跳就有几套")
	var top: AudioEffectHardLimiter = AudioServer.get_bus_effect(0, AudioServer.get_bus_effect_count(0) - 1) as AudioEffectHardLimiter
	t.ok(top != null and top.pre_gain_db == s.table["master"]["db"] and AudioServer.get_bus_volume_db(0) == 0.0, "总音量先放小，再过硬限幅")
	t.ok(Array(s.GROUNDS).all(func(g: String) -> bool: return s.table["step"][g].size() == h.Nums.SHELL.size()), "壳有几段，脚步就有几套")
	var trod: Array = m.sound.table["places"].values().map(func(p: Dictionary) -> String: return p["step"])
	t.ok(trod.all(func(g: String) -> bool: return range(h.Nums.SHELL.size()).all(func(i: int) -> bool: return ["walk_l", "walk_r", "run_l", "run_r"].all(func(k: String) -> bool: return s._snd["%s/%d/%s" % [g, i, k]].size() >= 6))), "踩得到的地，走、跑一只脚各有六个声音")
	var rate: int = ProjectSettings.get_setting("audio/driver/mix_rate")
	var slow: Array = s._snd.keys().filter(func(k: String) -> bool: return s._snd[k].any(func(a: AudioStream) -> bool: return (a.mix_rate if a is AudioStreamWAV else a.packet_sequence.sampling_rate) != rate))
	t.ok(slow.is_empty(), "引擎照文件本来的速率混，不来回换算，高的那一截不掉", [rate, slow])
	var again: Array = []
	for k: String in s._snd:
		var n: int = s._snd[k].size()
		var got: Array = range(60).map(func(_i: int) -> AudioStream: return s._fresh(k))
		if range(60).any(func(i: int) -> bool: return got.slice(maxi(i - n / 2, 0), i).has(got[i])) or not s._snd[k].all(func(a: AudioStream) -> bool: return a in got):
			again.append(k)
	t.ok(again.is_empty(), "每样声音一个个都轮得到，最近放过的那一半不会马上又来", again)


## 一直放着的，隔一阵换到别处接着放，不会一圈一圈转出规律来。换的那几下，两根针合起来还是那么大。
func _turns() -> void:
	for k: String in ["eaves", "flame"]:
		var p: AudioStreamPlayer = s._rain.get(k, s._bed.get(k))
		var off: float = 0.0
		var at: Array[int] = []
		var was: AudioStreamPlayer = null
		for i: int in 60 * 240:
			p.keep(-7.0, 0.5, true)
			var sum: float = 0.0
			for q: AudioStreamPlayer in [p, p._twin]:
				sum += pow(db_to_linear(q.volume_db + 7.0), 2.0) if q.playing else 0.0
			off = maxf(off, absf(sum - 0.25))
			if p._now != was:
				at.append(i)
				was = p._now
		var gaps: Array = range(1, at.size()).map(func(i: int) -> int: return at[i] - at[i - 1])
		t.ok(off < 0.001, "%s：换地方的时候两根针合起来一直一样大" % k, off)
		t.ok(gaps.max() <= (p.stay.y + p.over) * 60 + 1 and gaps.min() >= (p.stay.x + p.over) * 60 - 1 and gaps.max() - gaps.min() > 60 and gaps.max() < p.stream.get_length() * 60, "%s：不到一圈就换，隔多久没准" % k, gaps)
		p.keep(-7.0, 0.0, true)
		t.ok(not p.playing and not p._twin.playing, "%s：收到没有，两根都停住" % k)
	var big: Array = (s._rain.values() + s._bed.values()).filter(func(p: AudioStreamPlayer) -> bool: return p.stream.packet_sequence.granule_positions.size() < p.stream.get_length() * 20.0)
	t.ok(big.is_empty(), "从半中间放起不用先解开一大段，一页最多几十毫秒（压的时候 -page_duration 20000）", big.map(func(p: AudioStreamPlayer) -> String: return p.stream.resource_path))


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
	await t.put(-12.0)
	t.hold("right")
	t.hold("run")
	await t.ticks(90)
	t.release()
	s.heard.clear()
	await t.ticks(60)
	var stop: PackedStringArray = _steps().map(func(k: String) -> String: return k.get_slice("/", 2).left(-2))
	t.ok(stop.size() >= 2 and stop[0] == "run" and stop[-1] == "walk", "跑着停下：先是撑住的那只脚，照跑的分量，再轻轻收拢一步", _steps())
	await t.put(0.0)
	s.heard.clear()
	t.hold("jump")
	await t.ticks(2)
	t.release("jump")
	await t.ticks(20)
	t.ok(_steps().is_empty(), "起跳、在半空都不响", _steps())
	await t.ticks(50)
	t.ok(_steps().size() == 1 and "land" in _steps()[0], "落地响一声", _steps())
	var odd: Array = []
	for late: int in 18:                                  # 跑一步 18 格，每一格上跳一回
		await t.put(-12.0)
		t.hold("right")
		t.hold("run")
		await t.ticks(50 + late)
		s.heard.clear()
		t.hold("jump")
		await t.ticks(2)
		t.release("jump")
		await _until(func() -> bool: return _steps().any(func(k: String) -> bool: return "land" in k), 90)
		t.release()
		var after: Array = s.heard.slice(s.heard.find("act/jump_0") + 1)
		if after.size() != 1 or not "land" in after[0]:
			odd.append([late, after])
	t.ok(odd.is_empty(), "跑着跳，哪一格跳都一样：蹬地、伸脚够地都不另外响，只有落地那一声", odd)


## 壳换到第几段，脚步就是第几套。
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
	for r: Array in [["shop", 1.9, "indoor"], ["village", -36.0, "eaves"], ["village", 20.0, "street"], ["village", 100.0, "ledge"], ["upper", 10.0, "boards"],
			["upper", 50.0, "deck"], ["cliff", 130.0, "open"], ["pavilion", -10.0, "open"], ["pavilion", 0.0, "eaves"], ["crane", 0.0, "eaves"], ["tailor", 0.0, "stage"]]:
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


## 崖边风大，街上没有；廊桥底下有水。慢慢起、慢慢收，不会一脚踩进风里。
func _around() -> void:
	var at: Dictionary = s.table["places"]
	m.enter_room("village")
	h.reset(Vector2(84.0, m.room.height(84.0)))
	await t.ticks(s.DRIFT["wind"] + 2)
	t.ok(s._bed_amount["wind"] == 0.0 and s._bed_amount["stream"] == 0.0, "街上没有风声、水声", s._bed_amount)
	h.reset(Vector2(88.0, m.room.height(88.0)))
	await t.ticks(20)
	t.ok(s._bed_amount["wind"] > 0.1 and s._bed_amount["wind"] < 0.4, "走到崖边，风慢慢起来", s._bed_amount["wind"])
	await t.ticks(s.DRIFT["wind"])
	t.near(s._bed_amount["wind"], db_to_linear(at["ledge"]["beds"]["wind"]), 0.001, "崖边的风有多大")
	await _tower()
	m.enter_room("upper")
	h.reset(Vector2(50.0, m.room.height(50.0)))
	await t.ticks(s.DRIFT["stream"] + 2)
	t.ok(absf(s._bed_amount["stream"] - db_to_linear(at["deck"]["beds"]["stream"])) < 0.001 and absf(s._bed_amount["wind"] - db_to_linear(at["deck"]["beds"]["wind"])) < 0.001, "廊桥上听得见底下的水，风小一点", s._bed_amount)
	s.heard.clear()
	t.hold("right")
	await t.ticks(60)
	t.release()
	t.ok(not _steps().is_empty() and _steps().all(func(k: String) -> bool: return k.begins_with("wood/0/")), "廊桥上踩的是木板", _steps())


## 挨着一大片水：雨有一半落在水面上，跟空地上的雨叠着换，合起来不会忽然小下去一截。钻进水边的亭子，头顶换成檐下的雨，水还在。
func _shore() -> void:
	var at: Dictionary = s.table["places"]
	var loud: Callable = func() -> float: return AudioServer.get_bus_volume_db(s._bus)
	t.ok(at.values().all(func(p: Dictionary) -> bool: return p.get("beds", {}).keys().all(func(k: String) -> bool: return s._bed.has(k) and s.DRIFT.has(k))), "每种地方四周响着的，都有声音、都知道几格起来")
	t.ok(s._bed["water"].bus == s.RAIN_BUS, "水面上的雨也是雨，跟着闷、跟着调")
	m.enter_room("grey")
	(m.room.airs as Array).assign([[-99.0, "open"]])
	await t.ticks(s.DRIFT["wind"] + 2)
	t.ok(s._bed_amount["water"] == 0.0 and s._amount["open"] == 1.0 and loud.call() == 0.0, "空地上没有水面的声音", [s._bed_amount["water"], loud.call()])
	(m.room.airs as Array).assign([[-99.0, "shore"]])
	var least: float = 9.0
	for i: int in s.DRIFT["wind"] + 2:
		await t.ticks(1)
		least = minf(least, db_to_linear(2.0 * loud.call()) * (pow(db_to_linear(s.table["rain"]["db"]), 2.0) + pow(db_to_linear(s.table["beds"]["water"]["db"]) * s._bed_amount["water"], 2.0)))
	t.ok(linear_to_db(least) / 2.0 > s.table["rain"]["db"] - 1.0, "走到水边，雨和水面叠着换，中间小下去不到一分贝", linear_to_db(least) / 2.0 - s.table["rain"]["db"])
	t.ok(s._amount["open"] == 1.0 and s._bed_amount["water"] == 1.0 and is_equal_approx(loud.call(), at["shore"]["rain_db"]), "水边：一半的雨落在水面上", [s._amount, s._bed_amount["water"], loud.call()])
	t.near(s._bed_amount["wind"], db_to_linear(at["shore"]["beds"]["wind"]), 0.001, "水边的风比崖边小")
	(m.room.airs as Array).assign([[-99.0, "shore_eaves"]])
	await t.ticks(s.DRIFT["wind"] + 2)
	t.ok(s._amount["eaves"] == 1.0 and is_equal_approx(s._bed_amount["water"], db_to_linear(at["shore_eaves"]["beds"]["water"])) and s._bed_amount["wind"] == 0.0, "水边的亭子跟前：头顶是檐下的雨，水还听得见", [s._amount, s._bed_amount])
	t.ok(at["shore"]["step"] == "wet" and at["shore_eaves"]["step"] == "wet", "水边两种地方脚下都是湿石板")
	m.enter_room("grey")
	await t.ticks(s.DRIFT["wind"] + 2)
	t.ok(s._bed_amount["water"] == 0.0 and s._amount.values().max() == 0.0, "离开水边就没了", s._bed_amount)


## 崖边看见整座塔：镜头放开，跟前的雨退远，谷里的风雨涌上来；往前走，镜头收回来，雨也回来。没有风的地方镜头拉远，谷里那一层不出来。
func _tower() -> void:
	var off: Dictionary = s.table["away"]
	var loud: Callable = func() -> float: return AudioServer.get_bus_volume_db(s._bus)
	h.reset(Vector2(78.0, m.room.height(78.0)))
	m.cam.snap()
	await t.ticks(s.OFF + 2)
	t.ok(m.cam.opened() == 0.0 and loud.call() == 0.0 and s._bed_amount["valley"] < 0.75, "镜头没放开，雨就在跟前", [m.cam.opened(), loud.call()])
	h.reset(Vector2(92.0, m.room.height(92.0)))
	await t.ticks(30)
	var early: Vector2 = Vector2(m.cam.opened(), s._bed_amount["valley"])
	await t.ticks(270)
	t.ok(m.cam.opened() > 0.97 and early.x > early.y, "塔露出来：画面先开，谷里的风后到", [early, m.cam.opened()])
	t.ok(absf(loud.call() - off["rain_db"]) < 0.15 and absf(s._pass.cutoff_hz - off["lowpass_hz"]) < 300.0 and s._bed_amount["valley"] > 0.95 and s._amount["open"] == 1.0, "跟前的雨退远了，没停", [loud.call(), s._pass.cutoff_hz, s._bed_amount["valley"]])
	h.reset(Vector2(104.0, m.room.height(104.0)))
	await t.ticks(300)
	t.ok(m.cam.opened() < 0.02 and loud.call() > -0.1 and s._bed_amount["valley"] < 0.03, "镜头收回来，雨回到跟前", [m.cam.opened(), loud.call(), s._bed_amount["valley"]])
	h.reset(Vector2(20.0, m.room.height(20.0)))
	m.cam.force = m.cam.WIDE
	m.cam.snap()
	await t.ticks(s.DRIFT["valley"] + 2)
	t.ok(m.cam.opened() > 0.1 and s._bed_amount["valley"] == 0.0 and loud.call() > -1.0, "巷子里镜头拉远一点，听不见谷里", [m.cam.opened(), s._bed_amount["valley"], loud.call()])
	m.cam.force = m.cam.PLAY
	m.cam.snap()


## 灯：没点的，按一下点着，走到跟前听得见它烧；再按晃一下；正打着，点不着的窜一下。碎了醒来只有剪线，灯不另外响。
func _lamps() -> void:
	m.save.wipe()
	m.enter_room("village")
	var use: Callable = func() -> Array:
		s.heard.clear()
		await t.light()
		return s.heard.filter(func(k: String) -> bool: return k.begins_with("act/"))
	h.reset(Vector2(106.8, m.room.height(106.8)))
	await t.ticks(40)
	t.ok(s._bed_amount["flame"] == 0.0, "没点的灯没有声音", s._bed_amount["flame"])
	t.ok(await use.call() == ["act/light"], "手碰到灯，火苗起来一声", s.heard)
	await t.ticks(maxi(s.DRIFT["flame"], 60))
	t.ok(s._bed_amount["flame"] == 1.0, "点着了，跟前听得见它烧", s._bed_amount["flame"])
	t.ok(await use.call() == ["act/sway"], "再按，火晃一下", s.heard)
	h.reset(Vector2(110.0, m.room.height(110.0)))
	await t.ticks(s.DRIFT["flame"])
	t.ok(s._bed_amount["flame"] > 0.02 and s._bed_amount["flame"] < 0.3, "走开三米，小下去", s._bed_amount["flame"])
	h.reset(Vector2(101.0, m.room.height(101.0)))
	await t.ticks(s.DRIFT["flame"])
	t.ok(s._bed_amount["flame"] == 0.0, "六米外头就没了", s._bed_amount["flame"])
	h.reset(Vector2(107.0, m.room.height(107.0)))
	await t.ticks(s.DRIFT["flame"])
	s.veil(true, 10)
	await t.ticks(s.DRIFT["flame"])
	t.ok(s._bed_amount["flame"] == 0.0, "碎了，灯火也听不见", s._bed_amount["flame"])
	s.veil(false, 10)
	for id: String in ["village", "cliff"]:
		m.enter_room(id)
		for f: Node3D in m.foes():
			f.passive = true
		var foe: Node3D = Rival.new()
		foe.on = true
		foe.position.x = 60.0
		m.room.add_child(foe)
		var x: float = 107.0 if id == "village" else 149.5
		h.reset(Vector2(x, m.room.height(x)))
		h.blade.held = true
		await t.ticks(10)
		t.ok(await use.call() == ["act/sway" if id == "village" else "act/gasp"], "正打着，点着的晃一下" if id == "village" else "正打着，没点的窜一下又灭", s.heard)
		foe.free()
	m.save.wipe()
	m.enter_room("shop")
	h.reset(Vector2(m.room.flames[0], 0.0))
	await t.ticks(s.DRIFT["flame"] + 2)
	t.ok(m.room.flames.size() == 1 and absf(s._bed_amount["flame"] - db_to_linear(s.table["places"]["indoor"]["beds"]["flame"])) < 0.001 and s._bed_amount["flame"] < 0.5, "修锁铺里灯芯那盏灯，走到跟前听得见，屋里静，放得小", [m.room.flames, s._bed_amount["flame"]])


## 屋里的雨小；翻出窗还小着，脚沾地六格里全打开。
func _window() -> void:
	m.enter_room("shop")
	await t.ticks(60)
	t.ok(s._amount["indoor"] == 1.0 and s._veil.y == s.table["places"]["indoor"]["rain_db"], "屋里是屋里的雨，小一截", [s._amount, s._veil])
	await t.put(4.2)
	t.hold("right")
	s.heard.clear()
	await t.tap("jump")
	var when: Dictionary = {}                 # 哪一声，响在翻到第几格
	var out: int = await _until(func() -> bool:
		for k: String in s.heard:
			when[k] = h.vault_t
		s.heard.clear()
		return m.room_id == "village", 200)
	var sill: Dictionary = h._vault_clip()["sill"]
	t.ok(when == {"act/window": int(sill["touch"]), "wood/0/walk_l": int(sill["catch"])} or when == {"act/window": int(sill["touch"]), "wood/0/walk_r": int(sill["catch"])}, "翻窗：手撑上去响一声，脚踩上窗台再响一声木头", when)
	t.ok(out >= 0 and m._dropping and s._amount["indoor"] == 1.0, "翻出窗，脚没沾地，还是屋里的雨", [out, s._amount])
	s.heard.clear()
	await _until(func() -> bool: return not m._dropping, 120)
	t.ok(_steps() == ["wet/0/land"], "头一脚踩在外头湿石板上，不是屋里的木板", _steps())
	await t.ticks(m.OUT + 1)
	t.release()
	t.ok(s._amount["street"] == 1.0 and s._amount["indoor"] == 0.0 and s._veil.y == 0.0, "一落地雨全打开", [s._veil, s._amount])


## 碎一次：雨闷下去但不停，剪断落在全黑里，头一次和以后不一样，一秒之内雨回来。换一段壳的那回多黑一会儿：缝完了才剪线，剪完才亮。
func _death() -> void:
	for k: String in ["first", "wake"]:
		m.enter_room("cliff")
		m.foes()[0].passive = true
		if k == "wake":
			m.save.rest("yajiao")
		await t.ticks(40)
		s.heard.clear()
		h.hp = 0
		h._die()
		var cut: int = await _until(func() -> bool: return k in s.heard, 60)
		cut += s.lead(k) + 1
		t.ok(cut > m.DIE[0] + m.DIE[1] and cut <= m.DIE[0] + m.DIE[1] + m.DIE[2], "%s，剪断落在全黑里" % k, cut)
		await _until(func() -> bool: return m._fall >= m.DIE[0] + m.DIE[1], 60)
		t.ok(s._pass.cutoff_hz < 410.0 and s._veil.y == s.HUSH.y and s._amount.values().max() > 0.0, "黑屏里雨闷着，没停", [s._pass.cutoff_hz, s._veil, s._amount])
		await t.ticks(m._sew + m.DIE[2] + 60)
		t.ok(not s.hush and s._veil.is_equal_approx(s._veil_to), "一秒之内雨回来", s._veil)
	m.set_deaths(int(h.Nums.SHELL[2]["from"]) - 1)
	await t.ticks(5)
	s.heard.clear()
	h.hp = 0
	h._die()
	var up: int = m.DIE[0] + m.DIE[1] + m._sew
	var at: int = await _until(func() -> bool: return "wake" in s.heard, 200) + s.lead("wake") + 1
	t.ok(m._sew > 0 and at > up and at <= up + m.DIE[2], "换一段壳：缝完了才剪线，还黑着", [at, up])
	await t.ticks(m.falls())
	t.ok(s._bed_amount["flame"] == 1.0 and not s.heard.any(func(e: String) -> bool: return e in ["act/light", "act/sway"]), "在灯边醒来，听得见它烧，火晃那一下不另外响", [s._bed_amount["flame"], s.heard])


## 换一段壳的那几回，黑屏里多缝几块响几声，什么料子响哪一套，跟着那一块盖上去起头。壳没换就不响。
func _sewing() -> void:
	var b: Control = m.hud.blood
	var tight: Array = range(3).map(func(n: int) -> float: return (b.DROP + b.PULL * n + b.TIE) / b.SLOW / 60.0)
	t.ok(range(3).all(func(n: int) -> bool: return absf(tight[n] - s.table["acts"]["tight"][n]) < 0.008), "血条上三针勒住，正是声音里勒住的那三下", [tight, s.table["acts"]["tight"]])
	t.ok(range(int(h.Nums.SHELL[-1]["hp"]) - h.Nums.HP).all(func(i: int) -> bool: return i < b.STUFF.size() and s._snd.has("act/sew_%d" % b.STUFF[i])), "补上去的每一块都有料子，都有声音", b.STUFF)
	for n: int in h.Nums.SHELL.size():
		var had: int = h.Nums.SHELL[maxi(n - 1, 0)]["hp"]
		var more: int = int(h.Nums.SHELL[n]["hp"]) - had
		m.set_deaths(maxi(int(h.Nums.SHELL[n]["from"]) - 1, 0) if n > 0 else int(h.Nums.SHELL[1]["from"]))      # 头一趟换成壳不变的
		await t.ticks(2)
		s.heard.clear()
		h.hp = 0
		h._die()
		var rung: Array = []
		var at: Array = []
		for i: int in m.falls():
			await t.ticks(1)
			var now: Array = s.heard.filter(func(k: String) -> bool: return k.begins_with("act/sew"))
			if now.size() > rung.size():
				at.append(b._cells[mini(had + rung.size(), b._cells.size() - 1)]["t"])
				rung = now
		t.ok(rung == range(more).map(func(i: int) -> String: return "act/sew_%d" % b.STUFF[had - h.Nums.HP + i]) and at.all(func(x: int) -> bool: return x == 0), "换上%s：多 %d 块，盖一块响一声" % [h.Nums.SHELL[n]["name"], more] if n > 0 else "壳没换，黑屏里没有缝的声音", [rung, at])
		await t.ticks(4)
	m.deaths = 0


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
	t.ok(", ".join(s.heard.slice(0, 3)) == "parry, burst, hurt/0" and s.heard.slice(3).all(func(e: String) -> bool: return e.begins_with("limb/slip") or "/run_" in e), "紧跟着线绷断，再是挨打声，脚底下的最后", s.heard)
	await t.put(0.0)
	s.heard.clear()
	h._take_hit(1.0, 1, false, m.foes()[0])
	t.ok("hurt/0" in s.heard and not "parry" in s.heard, "平常挨打当格就响", s.heard)


## 每一段能砍中人的，风声都提前起来，不多不少一声；来不及提前那么多的也照样有。
func _swings() -> void:
	m.enter_room("grey")
	var bad: Array = []
	for id: String in h.moves.known():
		if id == "huizhen" or not h.moves.get_move(id)["swing"]:
			continue                                                # 架住了才还手；飞梭的风声自己有一套，在 t_cues.gd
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


## 刀碰上了，挥过来的风声几格里收掉，不盖着砍中声、打铁声。砍空了、接着出下一招，风声照样响完；抡着飞梭的那一圈也不收。
func _bites() -> void:
	var n: int = int(s.table["foes"]["fade_ticks"]) + 1
	var going: Callable = func() -> Array: return s._ringing.filter(func(r: Dictionary) -> bool: return r["fade"] < 0).map(func(r: Dictionary) -> String: return r["k"])
	var bad: Array = []
	s.on = true
	for k: String in ["cut", "heavy", "parry"]:
		s.swing(k == "heavy")
		s.drop()
		s.cue("whirl", 2)
		var before: Array = going.call()
		s.play(k)
		await t.ticks(n)
		if before != ["swing", "whirl"] or going.call() != ["whirl"] or s._ringing.size() != 1:
			bad.append([k, before, going.call()])
		s.drop()
		await t.ticks(n)
	t.mute()
	t.ok(bad.is_empty(), "刀碰上了，风声就收，没碰上的响完", bad)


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


## 碎开时掉下来的刀：先磕一头，再整条拍平，照那块地是什么放，都在全黑以前。碰得越重越响，响到头为止；拍下去那声顶掉前头磕的那声。
## 还没响完的都跟着雨一起闷下去，全黑就断，那以后刀再碰着地也不响：剪线前头不留东西。剪线自己、黑屏里缝的那几下不闷。
func _dropped() -> void:
	for spot: Array in [["cliff", 20.0, "wet", "湿石板"], ["crane", 0.0, "dry", "亭子底下"], ["upper", 10.0, "wood", "木板"]]:
		m.set_deaths(0)
		m.enter_room(spot[0])
		for foe: Node3D in m.foes():
			foe.passive = true
		await t.put(spot[1])
		await t.ticks(20)
		s.heard.clear()
		h.hp = 0
		h._die()
		var got: Array = []
		for i: int in m.DIE[0] + m.DIE[1]:
			await t.ticks(1)
			got.append_array(s.heard.filter(func(k: String) -> bool: return k.begins_with("limb/")))
			s.heard.clear()
		t.ok(got == ["limb/knock_" + spot[2], "limb/flat_" + spot[2]], "%s上碎开：刀先磕一头，再拍平，都赶在全黑以前" % spot[3], got)
		await t.ticks(m.falls())
	s.on = true
	var loud: Array = []
	for hard: float in [2.0, 8.0, 10.0, 14.0]:
		s.fell(hard, false)
		loud.append(s._fallen.volume_db)
	t.ok(loud[0] < loud[1] - 12.0 and loud[1] < loud[2] and loud[2] < loud[3] and is_equal_approx(loud[3] - loud[1], s.table["limbs"]["fell"]["most_db"]), "刀磕得越重越响，响到头为止", loud)
	var knock: AudioStream = s._fallen.stream
	s.fell(8.0, true)
	t.ok(s._fallen.playing and s._fallen.stream != knock, "拍下去那声顶掉前头磕的那声")
	s.shatter(h.Nums.SHELL.size() - 1)
	var body: AudioStreamPlayer = s._players[s._i]
	s.tread(h.Nums.SHELL.size() - 1, true, false)
	var foot: AudioStreamPlayer = s._players[s._i]
	s.snip("first")
	s.veil(true, m.DIE[1])
	for i: int in m.DIE[1] - 1:
		s.step()
	var ringing: Array = [body, foot, s._fallen]
	t.ok(ringing.all(func(p: AudioStreamPlayer) -> bool: return p.playing and p.bus == s.UNDER_BUS) and s._dull.cutoff_hz < 700.0, "黑下去，碎掉的尾巴、最后一脚的水、刀，都跟着闷", s._dull.cutoff_hz)
	s.step()
	s.heard.clear()
	s.fell(8.0, true)
	t.ok(not ringing.any(func(p: AudioStreamPlayer) -> bool: return p.playing) and s.heard.is_empty(), "全黑就断，刀再碰着地也不响", s.heard)
	s.act("sew", 0)
	s.step()
	t.ok(s._thread.playing and s._thread.bus == s._open and s._players[s._i].playing and s._players[s._i].bus == s._open, "剪线照旧，黑屏里缝的那几下也照旧")
	s.veil(false, m.BACK)
	for i: int in m.BACK:
		s.step()
	t.ok(s._dull.cutoff_hz > s.CLEAR - 1.0 and AudioServer.get_bus_volume_db(AudioServer.get_bus_index(s.UNDER_BUS)) == 0.0, "醒来以后，下一回掉的刀照旧响", s._dull.cutoff_hz)
	s.on = false


## 刀：慢慢拔的，抓背带那一声提前起来，手搭上刀柄正好到最响那儿；一把抽出来的、送回背上的，响在那一格。一回只有一声。
func _steel() -> void:
	m.enter_room("grey")
	m.set_deaths(0)
	var foe: Node3D = Rival.new()
	foe.position.x = 40.0
	m.room.add_child(foe)
	var steel: Callable = func() -> Array: return s.heard.filter(func(k: String) -> bool: return k in ["act/draw", "act/quick", "act/sheathe", "act/raise"])
	await t.put(-6.0)
	s.heard.clear()
	foe.on = true
	var from: int = await _until(func() -> bool: return "act/draw" in s.heard, 60)
	var grab: int = await _until(func() -> bool: return h.blade.held, 60)
	t.ok(from >= 0 and grab == s.draw_lead(), "慢慢拔：先响，过这么多格手才搭上刀柄", [from, grab, s.draw_lead()])
	await t.ticks(60)
	t.ok(steel.call() == ["act/draw"], "慢慢拔只有一声", steel.call())
	foe.on = false
	s.heard.clear()
	var back: int = await _until(func() -> bool: return not h.blade.held, h.Nums.SHEATHE + 120)
	t.ok(back >= 0 and steel.call() == ["act/sheathe"], "刀落回背上那一格响一声", [back, steel.call()])
	await t.ticks(60)
	for a: String in ["attack", "parry", "chansi"]:
		await t.put(-6.0)
		s.heard.clear()
		t.hold(a)
		var out: int = await _until(func() -> bool: return h.blade.held, 20)
		t.ok(out >= 0 and out <= 5 and steel.call() == ["act/quick"], "刀背着按%s，抽出来那一格响" % a, [out, steel.call()])
		t.release()
		await t.ticks(20)
		t.ok(steel.call() == ["act/quick"], "只有一声", steel.call())
		await t.ticks(80)
	await t.put(-6.0)
	h.blade.held = true
	await t.ticks(2)
	s.heard.clear()
	var cut: Callable = func(id: String) -> void:
		foe.hit = [{"id": id, "rect": Rect2(h.position.x - 1.0, -1.0, 2.0, 4.0), "dmg": 1, "heavy": false, "from_x": h.position.x + h.facing}]
		await t.ticks(1)
		foe.hit = []
	await t.tap("parry")
	t.ok(steel.call() == ["act/raise"], "刀在手里按架刀，举起来一声", steel.call())
	await cut.call("头一刀")
	await t.ticks(h.Nums.PARRY_AGAIN)
	await t.tap("parry")
	t.ok(steel.call() == ["act/raise"] and h.parry_n < 4 and h._by == "guard", "架中了，举着又按，不再响", [steel.call(), h.parry_n, h._by])
	await t.put(-6.0)
	h.blade.held = true
	await t.ticks(2)
	s.heard.clear()
	await t.tap("huizhen")
	await t.ticks(30)
	t.ok(steel.call() == ["act/raise"] and h.mv.get("id", "") == "huizhen", "回针先举着刀等，也是举起来一声", [steel.call(), h.mv.get("id", "")])
	await t.ticks(120)
	await t.put(-6.0)
	s.heard.clear()
	t.hold("parry")
	await t.ticks(1)
	await cut.call("早")
	t.release()
	await t.ticks(20)
	t.ok("parry" in s.heard and h.blade.held and steel.call().is_empty(), "手还没够着刀就架住了：只有铁声", s.heard)
	await t.put(-6.0)
	s.on = true
	foe.on = true
	await _until(func() -> bool: return s._steel.playing, 60)
	await cut.call("拔着")
	t.ok(h.hurt_t > 0 and not h.blade.held and not s._steel.playing, "没拔出来就挨了一下，拔刀声停住", [h.hurt_t, h.blade.held, s._steel.playing])
	foe.free()
	t.mute()
	await t.ticks(80)


## 跳、闪照身上的壳放，一回一声；擦着刀躲开多一声。翻窗的时候人是给送出去的，不算跳。
func _legs() -> void:
	m.enter_room("grey")
	var foe: Node3D = Rival.new()
	foe.position.x = 40.0
	m.room.add_child(foe)
	var acts: Callable = func() -> Array: return s.heard.filter(func(k: String) -> bool: return k.begins_with("act/"))
	for i: int in h.Nums.SHELL.size():
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		await t.put(-6.0)
		s.heard.clear()
		await t.tap("jump")
		await t.ticks(60)
		await t.tap("dodge")
		await t.ticks(30)
		t.ok(acts.call() == ["act/jump_%d" % i, "act/dash_%d" % i], "%s跳一下、闪一下，各响一声" % h.Nums.SHELL[i]["name"], acts.call())
	m.set_deaths(0)
	await t.put(-6.0)
	s.heard.clear()
	t.hold("dodge")
	await t.ticks(1)
	foe.hit = [{"id": "擦", "rect": Rect2(h.position.x - 1.0, -1.0, 2.0, 4.0), "dmg": 1, "heavy": false, "from_x": h.position.x + h.facing}]
	await t.ticks(3)
	foe.hit = []
	t.release()
	t.ok(acts.call() == ["act/dash_0", "act/graze"], "擦着刀躲开，多一声", acts.call())
	await t.ticks(30)
	s.heard.clear()
	h.climb(Vector2(-6.0, 1.0))
	await t.ticks(30)
	t.ok(acts.call().is_empty(), "从窗口送出去的，不算跳", acts.call())
	foe.free()
	await t.put(0.0)


## 菜单：打开、合上、挪一个、按下去各有各的声音。替他选中的不响，标题自己出来也不响；按一下只听得见一样。
func _menus() -> void:
	m.enter_room("grey")
	await t.ticks(2)
	_paper()
	m._menu()
	t.ok(m.pause.visible and _paper() == ["open"], "停住那页打开，只有摊开一声")
	var next: InputEventAction = InputEventAction.new()
	next.action = "ui_focus_next"
	next.pressed = true
	m.get_viewport().push_input(next)
	t.ok(not _button(m.pause, "接着玩").has_focus() and _paper() == ["move"], "他自己挪到下一个，响一声")
	_button(m.pause, "设置").pressed.emit()
	t.ok(m.options.visible and _paper().back() == "open", "进设置，听见的是摊开")
	m.options.find_children("*", "HSlider", true, false)[0].value = 9
	t.ok(_paper() == ["move"], "拖音量，挪一格响一声")
	m.options.find_children("*", "HSlider", true, false)[0].value = 10
	m.options._cells["attack"][0].pressed.emit()
	_paper()
	m._menu()
	t.ok(m.options.visible and _paper() == ["back"], "等着按键，按 Esc 是退")
	m._menu()
	t.ok(m.pause.visible and _paper().back() == "back", "从设置退回来，听见的是合上")
	_button(m.pause, "接着玩").pressed.emit()
	t.ok(not m.halted() and _paper() == ["press"], "点接着玩，响一声")
	m.to_title()
	t.ok(m.title.visible and _paper().is_empty(), "标题自己出来，不响")
	_button(m.title, "换一个档").pressed.emit()
	t.ok(m.title.picking and _paper() == ["press"], "点换一个档，只有按下去一声")
	m._menu()
	t.ok(not m.title.picking and _paper() == ["back"], "退回标题，响一声")
	m._menu()
	t.ok(m.title.visible and _paper().is_empty(), "标题上再按 Esc 什么也没有，也不响")
	m.title.close()


## 选档那三扇窗：人在雨里隔着窗看，屋里的灯火听不见。空的那扇先点上灯；别的灯灭了，雨闷下去，只剩那点火，挪过来一声；到了那儿雨再回来。清掉一个，灯灭一声。
func _slots() -> void:
	var was: int = m._slot
	m.enter_room("shop")
	h.reset(Vector2(m.room.flames[0], 0.0))
	await t.ticks(60)
	m.save.rest("yajiao")                 # 正走着的这个档有人，另外两个空着
	m.title.open()
	m.title._turn(true)
	await t.ticks(s.CROSS + 2)
	var out: Vector2 = s._veil
	t.ok(s._amount["street"] == 1.0 and s._amount["indoor"] == 0.0 and s._bed_amount["flame"] == 0.0 and s._pass.cutoff_hz > 20000.0, "选档的时候站在窗外头：街上的雨，屋里的灯火听不见", [s._amount, s._bed_amount["flame"]])
	_paper()
	m.title.windows[was % 3].pressed.emit()
	t.ok(_paper() == ["press", "kindle"], "挑中空的那扇，灯点上一声")
	await _until(func() -> bool: return m.title._go >= 0, 60)
	t.ok(s._veil == out and _paper().is_empty(), "灯点着了，雨还照旧", s._veil)
	await _until(func() -> bool: return m.title._go >= m.title.DARKEN, 60)
	var early: Array = _paper()
	await t.ticks(1)
	t.ok(is_equal_approx(s._pass.cutoff_hz, s.HUSH.x) and is_equal_approx(s._veil.y, s.HUSH.y) and s._amount["street"] == 1.0 and s._bed_amount["flame"] > 0.5, "别的灯灭了：雨闷下去，没停，那点火在耳朵边上", [s._veil, s._amount["street"], s._bed_amount["flame"]])
	t.ok(early.is_empty() and m.title._go == m.title.DARKEN + 1 and _paper() == ["ember"], "火刚要挪过来，响一声", [early, m.title._go])
	await _until(func() -> bool: return not m.halted(), 60)
	await t.ticks(s.CROSS + 2)
	t.ok(m._slot == was % 3 + 1 and s.air == "indoor" and s._amount["indoor"] == 1.0 and s._pass.cutoff_hz > 20000.0 and is_equal_approx(s._veil.y, float(s.table["places"]["indoor"]["rain_db"])) and s._bed_amount["flame"] < 0.5, "到了修锁铺，雨和灯火都回到屋里该有的样子", [s.air, s._veil, s._bed_amount["flame"]])
	m.save.rest("yajiao")
	m.title.open()
	m.title._turn(true)
	_paper()
	m.title.windows[m._slot - 1].pressed.emit()
	await _until(func() -> bool: return not m.halted(), 90)
	t.ok(_paper() == ["press", "ember"], "有人在走的，灯本来就点着，不再点一回")
	m.title.open()
	m.title._turn(true)
	m.title.wipes[m._slot - 1].pressed.emit()
	_paper()
	_button(m.title, "清掉，不要了").pressed.emit()
	t.ok(m.save.fresh() and _paper().back() == "out", "清掉一个，那扇窗的灯灭了")
	m.title.close()
	m.take_slot(was, false)


## 菜单刚响过哪几声。
func _paper() -> Array:
	var got: Array = s.heard.filter(func(k: String) -> bool: return k.begins_with("act/menu_")).map(func(k: String) -> String: return k.trim_prefix("act/menu_"))
	s.heard.clear()
	return got


func _button(page: Control, begins: String) -> Button:
	for b: Button in page.find_children("*", "Button", true, false):
		if b.text.begins_with(begins) and not b.disabled:
			return b
	return null


## 停住那页开着，雨和灯火退到一层纸后头，不停；合上就回来。设置里他拖着雨声，得听见真有多大；标题也照旧听雨。
func _behind() -> void:
	m.enter_room("shop")
	h.reset(Vector2(m.room.flames[0], 0.0))
	await t.ticks(60)
	var out: Vector2 = s._veil
	var flame: float = s._bed_amount["flame"]
	var back: Callable = func() -> bool: return s._veil.is_equal_approx(out) and is_equal_approx(s._bed_amount["flame"], flame)
	var far: Callable = func() -> bool: return is_equal_approx(s._pass.cutoff_hz, s.PAPER.x) and is_equal_approx(s._veil.y, out.y + s.PAPER.y) and s._bed_amount["flame"] < flame * 0.5 and s._amount["indoor"] == 1.0
	m._menu()
	await t.ticks(s.SHEET + 1)
	t.ok(flame > 0.0 and far.call(), "停住那页开着，雨和灯火退到纸后头，没停", [s._veil, s._bed_amount["flame"]])
	m.options.open_from(m.pause)
	await t.ticks(s.SHEET + 1)
	t.ok(back.call(), "设置里雨有多大就多大", [s._veil, s._bed_amount["flame"]])
	m._menu()
	await t.ticks(s.SHEET + 1)
	t.ok(m.pause.visible and far.call(), "退回停住那页，又隔着纸", [s._veil, s._bed_amount["flame"]])
	m._menu()
	await t.ticks(s.SHEET + 1)
	t.ok(not m.halted() and back.call(), "合上，全回来", [s._veil, s._bed_amount["flame"]])
	m.to_title()
	await t.ticks(s.SHEET + 1)
	t.ok(m.title.visible and not s.sheet and s._pass.cutoff_hz > 20000.0, "标题上照旧听雨", s._veil)
	m.title.close()
	s.on = true
	s.chart("wide")
	s.menu("move")
	t.ok(s._chart.playing and s._paper.playing, "地图刚铺开就换地区，没落定的纸声不掐断")
	t.mute()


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
		h.hp = h.full                           # 站得近，会挨上几下：倒下了要换房间，鹤就没了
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
	t.ok(s._ringing.is_empty() and not s.heard.any(func(k: String) -> bool: return k.begins_with("foe/")), "黑下去，怪不出声", s.heard)
	s.veil(false, 10)
	t.mute()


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


## 裁缝那一个来回：每一声一轮只响一回，落在表上那一格；金芒、架不住、断针、八音盒跟着拍子和刀走。她的动作重算过、表没跟着改，这里就不过。
func _tailor() -> void:
	var table: Dictionary = s.table["foes"]["tailor"]
	var d: RefCounted = Dance.new()
	d.t = t
	d.m = m
	d.h = h
	m.enter_room("tailor")
	h.pad.ghost = true
	d._fresh(7.0)
	await t.ticks(s.DRIFT["hall"] + 2)
	t.ok(s._bed_amount["hall"] > 0.99 and s._amount.values().all(func(a: float) -> bool: return a == 0.0), "戏台里没有雨，只有屋子自己的动静", [s._bed_amount["hall"], s._amount])
	s.heard.clear()
	await t.ticks(400)
	var idle: Array = s.heard.filter(func(k: String) -> bool: return k.begins_with("foe/"))
	t.ok(idle.size() >= 2 and idle.all(func(k: String) -> bool: return k == "foe/rustle"), "她抱着空位置等，只有绸子蹭一蹭", idle)

	d._fresh()
	var got: Array = await _dance(d, "right")
	var her: Node3D = d.her
	var lai: Array = got.filter(func(e: Array) -> bool: return e[3] == "lai")
	var bad: Array = []
	for e: Array in table["lai"]:
		if e[0] > her._frame(her.TURN) and e[0] < her._frame(her.CATCH):
			continue                            # 归他砍的那两秒，她在一刀一刀往后让，放的不是这段
		var hit: Array = lai.filter(func(g: Array) -> bool: return g[0] == e[1] and g[2] >= e[0] and g[2] < e[0] + 3.0)
		if hit.size() != 1:
			bad.append([e, hit.size()])
	t.ok(bad.is_empty(), "全接对的一轮，表上每一声都响一回，正在那一格", bad)
	t.ok(_when(got, "gold") == [-28, 18, 58, 176], "四下能架的，亮金芒那一格灯芯爆一下", _when(got, "gold"))
	t.ok(_when(got, "pull") == [her.LIT] and _when(got, "pull2").size() == 1, "架不住的两下，先往回抽一口", [_when(got, "pull"), _when(got, "pull2")])
	var into: int = d.cut.filter(func(c: Dictionary) -> bool: return not c["warded"]).size()
	t.ok(into >= 3 and _when(got, "seam").size() == into, "砍进去几刀，断几针", [into, _when(got, "seam")])
	t.ok(_when(got, "pawl") == range(-40, her.AGAIN + her.SINK + 1, 40).filter(func(b: int) -> bool: return b != her.OVER), "八音盒一拍走一齿，他的刀被夹住、拍子往前跳的那一下没有", _when(got, "pawl"))
	var once: Array = ["whirl", "over", "spin", "stamp", "skim", "lift", "mate", "gape", "shut", "ebb", "home"].filter(func(k: String) -> bool: return _when(got, k).size() != 1)
	t.ok(once.is_empty(), "从半当中接回那段舞，前头的不再响一遍", once)

	var rung: Array = []                        # 架住的那一刻，她身上哪几样还响着，哪几样在收
	var look: Callable = func(_at: Vector2) -> void: rung.append(s._ringing.filter(func(r: Dictionary) -> bool: return r["id"] != 0).map(func(r: Dictionary) -> Array: return [r["k"], r["fade"] >= 0]))
	d._fresh()
	s.on = true
	h.parried.connect(look)
	await d._dance("right", 1, 100)
	h.parried.disconnect(look)
	t.mute()
	var met: Array = s.table["foes"]["fade_met"]
	t.ok(rung.size() == 3 and range(3).all(func(i: int) -> bool: return [met[i], true] in rung[i] and rung[i].all(func(r: Array) -> bool: return r[1] == (r[0] in met))), "裁缝架住了还接着跳，碰上的那片刃的风声也收，鞋跟、灯芯照样响完", rung)

	d._fresh(3.0, 0.6, 9)
	got = await _dance(d, "stand")
	t.ok(_when(got, "twirl").size() == 1 and _when(got, "home").is_empty() and _when(got, "shut").size() == 1, "没穿过去，她拧着转回来", [_when(got, "twirl"), _when(got, "home")])

	d._fresh()
	her = d.her
	await d._dance("lit", 1, her.CATCH + 1)
	s.heard.clear()
	h.pad.clear()
	h.position.x = her.position.x + her.facing * 1.2
	h.facing = -her.facing
	h.pad.press("attack")
	await _until(func() -> bool: return her.state == "home" and d.cut.any(func(c: Dictionary) -> bool: return c["warded"]), 30)
	await t.ticks(8)
	t.ok(s.heard.count("foe/hook") == 1 and s.heard.count("foe/home") == 1 and not "foe/seam" in s.heard, "刀被夹住：顺着刃滑脱，她借劲转回去", s.heard)
	_table(table)
	h.pad.ghost = false
	h.pad.fake.clear()


## 那一样是在这一轮的第几格响的，每一回。
func _when(got: Array, k: String) -> Array:
	return got.filter(func(g: Array) -> bool: return g[0] == k).map(func(g: Array) -> int: return g[1])


## 照一种打法打完一轮，记下她每一声：[哪一样, 这一轮第几格, 动作第几格, 哪段动作]。
func _dance(d: RefCounted, way: String) -> Array:
	var got: Array = []
	var her: Node3D = d.her
	h.parried.connect(d._met)
	h.struck.connect(d._cut)
	for i: int in 900:
		if her.rounds > 1 or her.rounds == 1 and her.state == "wait" or h.dead:
			break
		d._think(way)
		s.heard.clear()
		await t.ticks(1)
		for k: String in s.heard:
			if k.begins_with("foe/") and her.rounds == 1:
				got.append([k.trim_prefix("foe/"), her.beat, her.tf, her.clip["name"]])
	h.parried.disconnect(d._met)
	h.struck.disconnect(d._cut)
	return got


## 表对着她的动作：鞋跟响的那一格真有一只脚踩下去，一脚不多一脚不少；四片刃的风声，最响的一刻就在碰上那会儿。
func _table(table: Dictionary) -> void:
	var data: GDScript = preload("res://foes/tailor/data.gd")
	var bad: Array = []
	for id: String in ["lai", "hui", "zhuan", "ai1", "ai2", "ai3"]:
		var foot: Array = data.clip(id)["foot"]
		var down: Array = range(1, foot.size()).filter(func(i: int) -> bool: return [0, 2].any(func(k: int) -> bool: return int(foot[i][k]) == 1 and int(foot[i - 1][k]) == 0))
		for e: Array in table[id]:
			if int(e[0]) >= foot.size() - 1 or e[1] in ["heel", "stamp"] and not down.any(func(i: int) -> bool: return absi(i - int(e[0])) <= 2):
				bad.append([id, e, down])
	t.ok(bad.is_empty(), "六段动作，每一声都放得到，鞋跟响的时候脚真踩下去了", bad)
	bad = []
	var wind: Dictionary[String, Array] = {"over": ["2", 16], "spin": ["3", 28], "lift": ["4", 29], "shut": ["jia", 9]}          # 对着哪一下，声音里最响的在开头以后几格
	for k: String in wind:
		var win: Array = data.clip("lai")["hits"].filter(func(x: Dictionary) -> bool: return x["id"] == wind[k][0])[0]["win"]
		var from: Array = table["lai"].filter(func(e: Array) -> bool: return e[1] == k)[0]
		if absi(int(from[0]) + int(wind[k][1]) - int(win[0])) > 6:
			bad.append([k, from[0], win])
	t.ok(bad.is_empty(), "刃碰上的那会儿，风声正好最响", bad)


## 等到为止，返回等了几格，等不到 -1。
func _until(what: Callable, most: int) -> int:
	for i: int in most:
		if what.call():
			return i
		await t.ticks(1)
	return -1
