extends RefCounted
## 招里的动静：脚踩下去、滑出去、刀砍进地里、线绷紧、从地上站起来，每一声响在表上写的那一格，不多不少；踩什么地、穿哪一段壳，放哪一套。
## 表是 hero/data/cues.json，tools/taper/cues.py 照动作算的。动作换过、表没重算，头一条就不过。自检里不真放，看记下来的名字。

const Rival: GDScript = preload("res://test/t_sheath.gd").Rival
const Lamps: GDScript = preload("res://world/lamps.gd")
const STEPS: PackedStringArray = ["walk", "run", "land"]
const LIMBS: PackedStringArray = ["skid", "slip", "slam", "ram", "fling", "whirl", "yank", "catch", "taut", "tug", "rise"]
const BLOWS: PackedStringArray = ["hurt", "hurt_on", "parry_break"]          ## 挨打、架崩：抢一步撑住的那只脚落了地人还在往后滑，落脚表里要等它停住才算踩实。真碰着地是哪一格，在 _stamps 里看
const DROPS: PackedStringArray = ["knock", "flat"]          ## 碎开时掉下来的刀，物理算出来的，不在哪段动作里

var t: Node
var m: Node3D
var h: CharacterBody3D
var s: Node
var _fell: int = 0                   # 从半空落下来的那一声是落地响的，不在表里，数出来刨掉


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	s = m.sound
	h.trod.connect(_on_trod)
	m.save.wipe()
	m.set_deaths(0)
	m.enter_room("grey")
	_table()
	_once()
	await _walks()
	await _shuffles()
	await _stamps()
	await _each()
	await _guard()
	await _chained()
	await _grounds()
	await _off_edge()
	await _slam()
	await _rope()
	await _thread()
	await _ram()
	await _cut_short()
	await _wakes()
	h.trod.disconnect(_on_trod)
	m.save.wipe()
	m.set_deaths(0)
	m.enter_room("grey")
	await t.put(0.0)


func _on_trod(_run: bool, land: bool) -> void:
	_fell += int(land)


## 记下来的名字是哪一样，跟招没关系的 = 空。
func _kind(k: String) -> String:
	if k.begins_with("limb/"):
		return k.trim_prefix("limb/").get_slice("_", 0)
	if k.begins_with("act/jump_"):
		return "jump"
	return k.get_slice("/", 2).get_slice("_", 0) if k.get_slice("/", 0) in s.GROUNDS else ""


## 这一格新响的：[第几格, 哪一样]。
func _heard(at: int) -> Array:
	var got: Array = []
	for k: String in s.heard:
		var what: String = _kind(k)
		if what == "land" and _fell > 0:
			_fell -= 1
		elif what != "":
			got.append([at, what])
	s.heard.clear()
	return got


func _hush() -> void:
	s.heard.clear()
	_fell = 0


## 看着手上这一段放完（或者换成别的），记下它响了什么。at = 放到第几格了，-1 = 放完了。
func _watch(at: Callable, most: int = 300) -> Array:
	var got: Array = []
	for i: int in most:
		var k: int = at.call()
		if k < 0:
			break
		got.append_array(_heard(k))
		await t.ticks(1)
	return got


func _move_at(id: String) -> int:
	return h.mt if not h.mv.is_empty() and h.mv["id"] == h.moves.get_move(id)["id"] else -1


## 表里这一段该响的，从第 from 格到第 to 格以前。
func _want(id: String, from: int = 0, to: int = 999) -> Array:
	return h.moves.get_move(id)["cues"].filter(func(e: Array) -> bool: return int(e[0]) >= from and int(e[0]) < to).map(func(e: Array) -> Array: return [int(e[0]), e[1]])


# ---------------- 表 ----------------

func _table() -> void:
	var raw: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(h.moves.CUES))
	t.ok(raw["of"] == FileAccess.get_md5("res://hero/data/poses.bin.gz"), "响表是照现在的动作算的（不是的话跑一遍 python3 tools/taper/cues.py）")
	t.ok(raw["clips"].keys().all(func(id: String) -> bool: return h.moves.get_move(id).get("cues") == raw["clips"][id]) and raw["clips"].size() > 20, "表里每一段都读进来了", raw["clips"].keys())
	var plan: PackedFloat32Array = h.figure.soles._d
	var bad: Array = []
	for id: String in h.moves.ids():
		var c: Dictionary = h.moves.get_move(id)
		var was: int = 0
		for e: Array in c["cues"]:
			var f: int = (int(c["start"]) + int(e[0])) * 4
			var lands: bool = id in BLOWS or range(2).any(func(k: int) -> bool: return plan[f + k * 2] <= 0.0 and plan[f + k * 2 - 4] > 0.0)
			if int(e[0]) < was or int(e[0]) >= int(c["n"]) or not (lands if e[1] in STEPS else e[1] == "jump" or e[1] in LIMBS):
				bad.append([id, e])
			was = int(e[0])
	t.ok(bad.is_empty(), "每一声都在那一段里头，脚步都在脚真踩下去的那一格", bad)
	var lost: Array = []
	var grounds: Array = s.table["places"].values().map(func(p: Dictionary) -> String: return p["step"])
	for k: String in LIMBS + DROPS:
		var by: Dictionary = s.table["limbs"]["by"][k]
		for g: String in (["any"] if by.has("any") else grounds):
			if not by.has(g) or not by[g].size() in [1, h.Nums.SHELL.size()] or not by[g].all(func(e: Array) -> bool: return s._snd.has("limb/" + str(e[0]))):
				lost.append([k, g])
	t.ok(lost.is_empty() and s.table["limbs"]["by"].size() == LIMBS.size() + DROPS.size(), "每一样都有声音，分地的，走得到的地都有，分壳的四段都有", lost)


## 顿住了、来回放，响过的不再响；一下跳过去的，中间那些不补，落在哪一格就响哪一格的；下一段从头数。
func _once() -> void:
	var said: Callable = func(ticks: Array) -> Array:
		h._cued = -1
		var got: Array = []
		for k: int in ticks:
			_hush()
			h._ring_cues([[5, "whirl", 0], [9, "yank", 0]], k)
			got.append_array(_heard(k))
		return got
	t.ok(said.call([4, 5, 5, 3, 4, 5, 6]) == [[5, "whirl"]] and said.call([0, 8]) == [] and said.call([0, 9, 10]) == [[9, "yank"]] and said.call([4, 6]) == [[6, "whirl"]],
			"顿住、来回放不响第二遍，跳过去的不补，只差一格的不漏")


# ---------------- 走、停、转身 ----------------

## 一格一格做 play，看 n 格：[[第几格响了脚步…], [画出来的脚掌抬过 lift 米、又落回地上，在第几格…]]。only = 只听哪几样。
func _feet(n: int, play: Callable, lift: float = 0.03, only: PackedStringArray = STEPS + LIMBS) -> Array:
	var said: Array = []
	var down: Array = []
	var high: Array[float] = [0.0, 0.0]
	_hush()
	for i: int in n:
		play.call(i)
		await t.ticks(1)
		if _heard(i).any(func(e: Array) -> bool: return e[1] in only):
			said.append(i)
		for k: int in 2:
			var y: float = h.figure.toe(k) - h.figure.soles.SOLE
			if y < lift - 0.01 and high[k] > lift:
				down.append(i)
			high[k] = 0.0 if y < lift - 0.01 else maxf(high[k], y)
	t.release()
	return [said, down]


## 每一步都响，响在脚踩下去的那几格（走路脚跟先着地，脚掌晚三格）；停下来最后收拢的那一步也有，轻一点。
## 走，一步对一步；跑，急停的时候脚跟先蹭着地，数不准，只对最后收住的那一步。
func _walks() -> void:
	var off: Array = []
	for run: bool in [false, true]:
		for k: int in range(12 if run else 9, 60, 3):
			await t.put(-12.0)
			var got: Array = await _feet(k + 50, func(i: int) -> void:
				if i == 0:
					t.hold("right")
					if run:
						t.hold("run")
				elif i == k:
					t.release())
			var said: Array = got[0]
			var down: Array = got[1]
			var tail: bool = not said.is_empty() and not down.is_empty() and absi(int(said[-1]) - int(down[-1])) <= 4
			if not tail or not run and (said.size() != down.size() or range(said.size()).any(func(j: int) -> bool: return absi(int(said[j]) - int(down[j])) > 4)):
				off.append(["跑" if run else "走", k] + got)
	t.ok(off.is_empty(), "走几步响几步，收住的那一步也响，跟脚踩下去差不过四格", off)
	await t.put(-12.0)
	var turned: Array = await _feet(60, func(i: int) -> void:
		if i == 0:
			t.hold("left")
		elif i == 3:
			t.release())
	t.ok(h.facing == -1 and turned[0].size() == turned[1].size() and turned[0].size() == 2, "站着掉头，一只脚一声，原地拧的那一下不响", turned)
	s.on = true
	await t.put(-12.0)
	t.hold("right")
	await t.ticks(8)
	t.release()
	await t.ticks(50)
	var j: Dictionary = s.table["step"]["jitter"]
	t.near(s._players[s._i].volume_db, float(s.table["step"]["dry"][0]) + h.SETTLE, float(j["db"]) + 0.001, "收住的那一步比走路轻")
	t.mute()


## 站在灯底下伸手，先往后退半步：两只脚各响一声。
func _shuffles() -> void:
	m.enter_room(Lamps.ALL["yakou"]["room"])
	var x: float = Lamps.ALL["yakou"]["x"] - m.room.origin.x
	h.reset(Vector2(x, m.room.height(x)))
	await t.ticks(20)
	var got: Array = await _feet(60, func(i: int) -> void:
		if i == 0:
			t.hold("use")
		elif i == 2:
			t.release(), 0.02)
	t.ok(got[0].size() == 2 and got[1].size() == 2 and absi(got[0][0] - got[1][0]) <= 4 and absi(got[0][1] - got[1][1]) <= 4, "灯底下往后退的那半步，两只脚各一声", got)
	m.save.wipe()
	m.enter_room("grey")


## 踩着地挨打、架被打崩：退出去撑住的那只脚跺在地上，正好那一格响一声；往后退的，前头那只脚跟着收回来，也是踩下去那一格响。
func _stamps() -> void:
	var foe: Node3D = Rival.new()
	foe.position.x = 50.0
	m.room.add_child(foe)
	for e: Array in [["从前头挨", 1.0, false], ["从后头挨", -1.0, false], ["架被打崩", 1.0, true]]:
		await t.put(0.0)
		if e[2]:
			await t.tap("parry")
			await t.ticks(10)
		var got: Array = await _feet(h.Nums.STOP_HURT + h.Nums.HURT_TICKS, func(i: int) -> void:
			if i == 0:
				h._take_hit(h.position.x + e[1], 0, e[2], foe), 0.04, STEPS)
		var same: bool = got[0].size() == got[1].size() and range(got[0].size()).all(func(k: int) -> bool: return absi(got[0][k] - got[1][k]) <= 1)
		t.ok(same and got[0].size() == (1 if e[1] < 0.0 else 2) and got[0][0] < 11, "%s，撑住的那只脚跺下去响一声；前头那只收回来，踩下去也响" % e[0], got)
		await t.ticks(40)
	foe.free()


# ---------------- 一招一招放 ----------------

## 每一招从头放到完，响的跟表上一格不差。
func _each() -> void:
	var bad: Array = []
	for id: String in h.moves.known():
		await t.put(-12.0)
		if id in ["tayun", "duanyue"]:
			h.reset(Vector2(-12.0, 5.0))                            # 高一点，两刀都出完了才落地
			await t.ticks(2)
		h.blade.hold(true)                                          # 刀背着的话，撩和刺会先变成劈
		h.start(id)
		h._queued = id == "tayun"                                  # 再按一下，两刀都出
		_hush()
		var want: Array = _want(id, 0, int(h.mv["guard"]["end"]) if h.mv.has("guard") else 999).filter(func(e: Array) -> bool: return not e[1] in ["taut", "tug"])
		var got: Array = await _watch(_move_at.bind(id))
		if got != want:
			bad.append([id, got, want])
	t.ok(bad.is_empty(), "每一招放完，响的跟表上一格不差", bad)


## 站在原地架刀，脚往下一踩、收回来各一声；架住了往后滑，蹭一下。
func _guard() -> void:
	var foe: Node3D = _rival(40.0)
	for held: bool in [true, false]:
		await t.put(-6.0)
		h.blade.held = held
		await t.ticks(1)
		_hush()
		await t.tap("parry")
		var id: String = "guard" if held else "guard_back"
		var got: Array = await _watch(func() -> int: return h._still_t if h._by == "guard" else -1)
		t.ok(got == _want(id), "架刀（%s），脚下响的跟表上一格不差" % ("刀在手里" if held else "刀背着"), [got, _want(id)])
	for i: int in [0, 2]:
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		await t.put(-6.0)
		h.blade.held = true
		await t.tap("parry")
		foe.hit = [_blow("架%d" % i)]
		await t.ticks(1)
		foe.hit = []
		await t.ticks(1)
		_hush()
		var id: String = h._still
		var got: Array = await _watch(func() -> int: return h._still_t if h._by == "guard" else -1)
		t.ok(id == ["guard_took", "", "guard_stay"][i] and got == _want(id), "%s架住了，脚下响的跟表上一格不差" % h.Nums.SHELL[i]["name"], [id, got, _want(id)])
	m.set_deaths(0)
	foe.free()


## 连着按：上一刀没收完就接下一刀，下一刀的脚步从它自己那儿重新数；惊鸿接上去的那一段是从半截进的，前头的不补。
func _chained() -> void:
	await t.put(-12.0)
	h.blade.hold(true)
	h.start("pi")
	_hush()
	var got: Array = []
	for i: int in 70:
		h._queued = h.mv["id"] != "ci"
		await t.ticks(1)
		got.append_array(_heard(h.mt).map(func(e: Array) -> Array: return [h.mv["id"]] + e))
	var next: Array = [["pi", 0, h.moves.get_move("pi")["chain"]], ["liaojie", h.moves.get_move("liaojie")["lead"], h.moves.get_move("liaojie")["chain"]], ["cijie", h.moves.get_move("cijie")["lead"], 70 - 2 * int(h.moves.get_move("pi")["chain"])]]
	var want: Array = []
	for n: Array in next:
		want.append_array(_want(n[0], int(n[1]), int(n[2])).map(func(e: Array) -> Array: return [h.moves.get_move(n[0])["id"]] + e))
	t.ok(got == want, "平砍三下连着，每一下的脚步各数各的", [got, want])
	await t.ticks(60)
	await t.put(-12.0)
	h.blade.hold(true)
	h.start("jinghong")
	_hush()
	h._queued = true
	got = await _watch(_move_at.bind("jinghong"))
	var on: bool = h.mv.get("id", "") == "jingyun"
	got.append_array(await _watch(_move_at.bind("jingyun")))
	t.ok(on and got == _want("jinghong", 0, int(h.moves.get_move("jinghong")["chain"])), "惊鸿接上去，那一段前头的蹬地、离地不再响一遍", [on, got])


## 干石头、湿石板、木板，四段壳：滑的那一道、脚步都放对应的那一套，大小照表，再加上响表里添的那几分贝。
func _grounds() -> void:
	for g: Array in [["grey", -12.0, "dry"], ["village", 20.0, "wet"], ["upper", 50.0, "wood"]]:
		m.enter_room(g[0])
		var bad: Array = []
		for i: int in h.Nums.SHELL.size():
			m.set_deaths(int(h.Nums.SHELL[i]["from"]))
			h.reset(Vector2(g[1], m.room.height(g[1])))
			await t.ticks(20)
			h.blade.hold(true)
			h.start("lueying")
			s.heard.clear()
			await t.ticks(20)
			var want: String = "limb/" + str(s.table["limbs"]["by"]["skid"][g[2]][i][0])
			if s.heard.count(want) != 1 or not s.heard.any(func(k: String) -> bool: return k.begins_with("%s/%d/run_" % [g[2], i])):
				bad.append([i, want, s.heard.duplicate()])
			s.on = true
			for c: Array in [["skid", s.table["limbs"]["by"]["skid"][g[2]][i][1], 0.0], ["run", s.table["step"][g[2]][i], s.table["step"]["jitter"]["db"]]]:
				s.cue(c[0], i, -5.0)
				if absf(s._players[s._i].volume_db - (c[1] - 5.0)) > c[2] + 0.001:
					bad.append([i, c, s._players[s._i].volume_db])
			t.mute()
		t.ok(bad.is_empty(), "%s上，四段壳各滑各的" % {"dry": "干石头", "wet": "湿石板", "wood": "木板"}[g[2]], bad)
	m.set_deaths(0)
	m.enter_room("grey")


# ---------------- 刀和线 ----------------

func _rival(x: float) -> Node3D:
	var foe: Node3D = Rival.new()
	foe.position.x = x
	m.room.add_child(foe)
	return foe


func _blow(id: String) -> Dictionary:
	return {"id": id, "rect": Rect2(h.position.x - 1.0, -1.0, 2.0, 4.0), "dmg": 1, "heavy": false, "from_x": h.position.x + h.facing}


## 招带着人冲出了崖边：脚底下没有地，踩、滑都不响。
func _off_edge() -> void:
	await t.put(-12.0)
	h.reset(Vector2(-12.0, 9.0))
	await t.ticks(2)
	h.blade.hold(true)
	h.start("lueying")
	_hush()
	await t.ticks(24)
	t.ok(h.mt > 20 and not h.is_on_floor() and s.heard.all(func(k: String) -> bool: return _kind(k) == ""), "招带着人冲出崖边，脚底下没有地，踩、滑都不响", [h.mt, s.heard])


## 断岳从高处往下扎，贯落那几格来回放好几遍：地里那一声只响一回，在脚落地以后。
func _slam() -> void:
	await t.put(-12.0, 9.0)
	h.reset(Vector2(-12.0, 9.0))
	h.blade.hold(true)
	h.start("duanyue")
	_hush()
	var plunged: int = 0
	var early: bool = false
	while not h.is_on_floor() and plunged < 200:
		await t.ticks(1)
		plunged += 1
		early = early or s.heard.any(func(k: String) -> bool: return k.begins_with("limb/"))
	_fell = 0
	s.heard.clear()
	await _watch(_move_at.bind("duanyue"))
	t.ok(plunged > 25 and not early, "断岳还在往下掉，没有刀进地的声音", plunged)
	await t.put(-12.0)
	h.jump()
	await t.ticks(14)
	h.blade.hold(true)
	h.start("duanyue")
	_hush()
	var all: Array = []
	while not h.mv.is_empty():
		await t.ticks(1)
		all.append_array(s.heard.filter(func(k: String) -> bool: return _kind(k) in ["land", "slam"]).map(_kind))
		s.heard.clear()
	t.ok(all == ["land", "slam"], "先是脚落地，再是刀进地，各一声", all)


## 飞梭：没有平常的挥刀声；脱手、抡一圈、拽回来、接住，挨着来。
func _rope() -> void:
	var foe: Node3D = _rival(-12.0 + 2.6)
	await t.put(-12.0)
	h.blade.hold(true)
	h.start("feisuo")
	_hush()
	var all: Array = []
	while not h.mv.is_empty():
		await t.ticks(1)
		all.append_array(s.heard)
		s.heard.clear()
	var rope: Array = all.map(_kind).filter(func(k: String) -> bool: return k in ["fling", "whirl", "yank", "catch"])
	t.ok(rope == ["fling", "whirl", "yank", "catch"] and not all.any(func(k: String) -> bool: return k.begins_with("swing")), "飞梭：脱手、抡、拽、接住各一声，没有平常的挥刀声", all)
	t.ok(all.has("cut") or all.has("heavy"), "打着人，砍中的声音照旧", all)
	foe.free()


## 穿针：线穿着人才有绷紧、拽断那两声，谁也没穿着就没有。
func _thread() -> void:
	for there: bool in [false, true]:
		var foe: Node3D = _rival(-12.0 + (1.8 if there else 40.0))
		await t.put(-12.0)
		h.blade.hold(true)
		h.start("chuanzhen")
		_hush()
		var got: Array = (await _watch(_move_at.bind("chuanzhen"))).filter(func(e: Array) -> bool: return e[1] in ["taut", "tug"])
		var want: Array = _want("chuanzhen").filter(func(e: Array) -> bool: return there and e[1] in ["taut", "tug"])
		t.ok(got == want, "穿着人了，线绷紧、一拽" if there else "谁也没穿着，线不响", [got, want])
		foe.free()


## 回针架住以后，头一下是肩膀撞上去，不是刀砍中；第二下才是刀。
func _ram() -> void:
	var foe: Node3D = _rival(-12.0 + 1.0)
	await t.put(-12.0)
	h.blade.hold(true)
	h.start("huizhen")
	await t.ticks(12)
	foe.hit = [_blow("回针")]
	await t.ticks(1)
	foe.hit = []
	await t.ticks(1)
	_hush()
	var all: Array = []
	while not h.mv.is_empty():
		await t.ticks(1)
		all.append_array(s.heard.filter(func(k: String) -> bool: return k in ["cut", "heavy", "limb/ram"]))
		s.heard.clear()
	t.ok(all == ["limb/ram", "heavy"], "回针：肩膀撞上去一声闷的，再一刀", all)
	foe.free()


## 抡到一半挨了一下：抡着的风声几格收掉，后头的拽、接、脚步都不响了，只有人往后滑、脚底下蹭的那一声。响完了、播放器换了别的放，不再去收它。
func _cut_short() -> void:
	await t.put(-12.0)
	h.blade.hold(true)
	h.start("feisuo")
	s.on = true
	var mine: Callable = func() -> Array: return s._ringing.filter(func(r: Dictionary) -> bool: return r["id"] == 0).map(func(r: Dictionary) -> String: return r["k"])
	while h.mt < 44 and not h.mv.is_empty():
		await t.ticks(1)
	t.ok("whirl" in mine.call(), "抡着，风声响着", mine.call())
	h._take_hit(h.position.x + 1.0, 1, false, _rival(40.0))
	_hush()
	await t.ticks(int(s.table["foes"]["fade_ticks"]) + 1 + h.Nums.STOP_HURT)
	t.ok(not "whirl" in mine.call(), "挨了一下，风声收掉", mine.call())
	await t.ticks(90)
	t.ok(s.heard.filter(func(k: String) -> bool: return k.begins_with("limb/")) == ["limb/slip_dry"], "后头的拽、接都不响了，只有往后滑、脚底下蹭一声", s.heard)
	m.room.get_child(-1).free()
	s.cue("whirl", 0)
	for i: int in s._players.size():
		s.act("graze")
	t.ok(mine.call().is_empty(), "播放器都换了别的放，不再记着它", mine.call())
	t.mute()
	await t.put(0.0)


## 碎了再醒：从地上站起来，衣裳骨节一声，脚踩稳一声，照身上的壳；没站完就走开，起身那一声收掉。
func _wakes() -> void:
	for i: int in h.Nums.SHELL.size():
		m.set_deaths(int(h.Nums.SHELL[i]["from"]))
		await t.put(-12.0)
		_hush()
		h.wake()
		var names: Array = []
		var got: Array = []
		while h._by == "rest":
			names.append_array(s.heard)
			got.append_array(_heard(h._still_t))
			await t.ticks(1)
		t.ok(got == _want("wake") and names.has("limb/rise_%d" % i) and names.any(func(k: String) -> bool: return k.begins_with("dry/%d/walk_" % i)), "%s醒来站起身，响的跟表上一格不差" % h.Nums.SHELL[i]["name"], [got, names])
	m.set_deaths(0)
	await t.put(-12.0)
	s.on = true
	h.wake()
	await t.ticks(int(_want("wake")[0][0]) + 2)
	var up: bool = s._ringing.any(func(r: Dictionary) -> bool: return r["k"] == "rise")
	t.hold("right")
	await t.ticks(int(s.table["foes"]["fade_ticks"]) + 3)
	t.release()
	t.ok(up and not s._ringing.any(func(r: Dictionary) -> bool: return r["k"] == "rise"), "没站完就走开，起身那一声收掉", up)
	t.mute()
