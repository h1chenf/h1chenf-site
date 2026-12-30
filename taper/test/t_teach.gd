extends RefCounted
## 教学提示：到了用得着的地方才写，会了就沉下去、再也不写；打架的时候一个字没有；跑着过去也来得及看；
## 键盘、手柄、改过的键都写对；窗口多大字都够大、不出屏幕、压在脚底下；会了哪几样存得住，老存档读得了。

const Save: GDScript = preload("res://core/save.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const Teach: GDScript = preload("res://ui/teach.gd")
const Page: GDScript = preload("res://ui/page.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const DIR: String = "user://自检提示"
const SIZES: Array[Vector2i] = [Vector2i(1920, 1080), Vector2i(960, 540), Vector2i(1200, 900), Vector2i(2560, 1080), Vector2i(900, 506)]

var t: Node
var m: Node3D
var h: CharacterBody3D
var teach: Control


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	teach = m.hud.teach
	var big: Vector2i = m.get_window().size
	m.get_window().size = SIZES[0]
	await t.ticks(2)
	_words()
	await _wake()
	await _road()
	await _stairs()
	await _lamp()
	await _rest()
	await _foe()
	await _finish()
	await _nag()
	await _names()
	await _fits()
	_kept()
	Keys.reset()
	teach.with_pad = false
	m.save = Save.new()
	m.save.on = false
	m.deaths = 0
	m._beaten.clear()
	m.get_window().size = big
	m.enter_room("grey")
	await t.put(0.0)


## 从头开始的一个档，会了 known 这几样，站在地图上的左右 x。has 里写别的：lit 点着哪几盏灯、beaten 打赢了哪间、hurt 少几滴血。
func _at(room: String, x: float, known: Array = [], has: Dictionary = {}) -> void:
	t.release()
	m.save = Save.new()
	m.save.on = false
	m.save.knows = PackedStringArray(known)
	m.save.lit = PackedStringArray(has.get("lit", []))
	m.deaths = 0
	m._beaten.clear()
	teach._told.clear()
	m.enter_room(room)
	if has.has("beaten"):                # 直接进一间是从头打，算过的赢会抹掉，所以放在后头
		m.save.beaten = PackedStringArray(has["beaten"])
		m._beaten[room] = true
		m._people()
	x -= m.room.origin.x
	h.reset(Vector2(x, m.room.height(x)))
	h.hp -= has.get("hurt", 0)
	m.cam.snap()
	teach.reset()


## 这会儿屏幕上写着的几句。
func _up() -> Array:
	return teach.spots.filter(func(s: Dictionary) -> bool: return s["a"] > 0.0).map(func(s: Dictionary) -> String: return s["id"])


## 往右走到地图上的 x，返回路上每一句完完整整在屏幕上的有几格。
func _go(x: float, fast: bool = false) -> Dictionary:
	var seen: Dictionary = {}
	var screen: Rect2 = Rect2(Vector2.ZERO, m.hud.size)
	t.hold("right")
	if fast:
		t.hold("run")
	for i: int in 1500:
		if h.position.x + m.room.origin.x >= x:
			break
		await t.ticks(1)
		var lie: Array[Rect2] = []
		for s: Dictionary in teach.spots:
			if s["a"] <= 0.0:
				continue
			var r: Rect2 = teach.lay(s, m.hud.least(teach.SIZE))["rect"]
			if lie.any(func(o: Rect2) -> bool: return o.intersects(r)):
				seen["叠"] = s["id"]
			lie.append(r)
			if s["a"] >= 1.0 and screen.encloses(r):
				seen[s["id"]] = seen.get(s["id"], 0) + 1
	t.release()
	return seen


## 写的话、动作名对得上，每个字字体里都有。
func _words() -> void:
	var acts: PackedStringArray = Keys.actions()
	var all: String = "左摇杆" + "".join(teach.PUSH.values()) + teach.COLD
	for id: String in teach.SAY:
		var say: Array = teach.SAY[id]
		t.ok(Array(say[1]).all(func(a: String) -> bool: return a in acts), "%s 写的键，按键表里有" % id, say[1])
		all += say[0] + say[2]
	for a: String in acts:
		all += Keys.say_key(Keys.row(a)[1][0]) + Keys.say_pad(a)
	var lack: PackedStringArray = []
	for c: String in all:
		if not Page.SONG.has_char(c.unicode_at(0)):
			lack.append(c)
	t.ok(lack.is_empty(), "每个字字体里都有", lack)
	for room: String in teach.ROAD:
		for s: Array in teach.ROAD[room]:
			t.ok(teach.SAY.has(s[0]), "路上写的那句有话", s[0])


## 头一回醒来：先不说话，站着不动才写怎么走；走几步就沉下去；到窗底下写怎么翻，翻出去就算会了。
func _wake() -> void:
	_at("shop", 8.3)
	h.wake()
	await t.ticks(teach.WAIT["walk"] - 10)
	t.ok(_up().is_empty(), "刚醒，一个字没有", _up())
	await t.ticks(40)
	t.ok(_up() == ["walk"], "站着不动，写怎么走；别的先不写", _up())
	t.hold("right")
	await t.ticks(teach.ENOUGH + 20)
	t.release()
	t.ok(teach.knows("walk"), "走几步就算会了")
	await t.ticks(int(teach.SINK) + 2)
	t.ok(not "walk" in _up(), "会了就沉下去", _up())
	await t.ticks(teach.WAIT["vault"])
	t.ok(_up() == ["vault"], "窗底下写怎么翻出去", _up())
	t.hold("right")
	for i: int in 200:
		if h.position.x > m.room.sill.x - 0.7:
			break
		await t.ticks(1)
	await t.tap("jump")
	await t.ticks(20)
	t.ok(teach.knows("vault"), "翻过去就算会了", m.save.knows)
	for i: int in 200:
		if m.room_id == "village":
			break
		await t.ticks(1)
	t.release()
	t.ok(m.room_id == "village", "真翻出去了", m.room_id)
	_at("shop", 8.3, ["walk", "vault"])
	await t.ticks(240)
	t.ok(_up().is_empty(), "都会了，再醒来一个字没有", _up())
	t.hold("right")
	await t.ticks(160)
	t.ok(_up().is_empty(), "走到窗跟前，也没有", _up())
	await t.ticks(teach.SHOVE + teach.WAIT["vault"])
	t.release()
	await t.ticks(60)
	t.ok(_up() == ["vault"], "忘了怎么翻，顶着窗台走不动，再写一回；松开手也还写着", _up())
	await t.tap("jump")
	await t.ticks(int(teach.SINK) + 4)
	t.ok(_up().is_empty(), "一翻就收", _up())


func _road() -> void:
	_at("village", 18.0, ["walk"])
	var seen: Dictionary = await _go(27.0)
	t.ok(seen.get("run", 0) > 120, "巷子里写怎么跑，走着看得完", seen)
	await _go(30.0, true)
	await t.ticks(int(teach.SINK) + 2)
	t.ok(teach.knows("run") and _up().is_empty(), "跑起来就沉下去", [m.save.knows, _up()])


## 石阶：底下写怎么上；上去了，刚站定不写怎么下，走开再回来才写。
func _stairs() -> void:
	_at("village", 32.0, ["walk", "run"])
	var seen: Dictionary = await _go(36.9, true)
	await t.ticks(30)
	t.ok(_up() == ["up"], "石阶跟前写怎么上", _up())
	await t.tap("up")
	await t.ticks(m.DOOR[0] + m.DOOR[1] + m.DOOR[2] + 10)
	t.ok(m.room_id == "upper" and teach.knows("up"), "上去了，就算会了", [m.room_id, m.save.knows])
	await t.ticks(60)
	t.ok(_up().is_empty(), "刚上来，不写怎么下去", _up())
	h.reset(Vector2(28.0, m.room.height(28.0)))
	await t.ticks(5)
	h.reset(Vector2(21.4, 0.0))
	await t.ticks(30)
	t.ok(_up() == ["down"], "走开再回来，写怎么下", _up())
	await t.tap("down")
	await t.ticks(m.DOOR[0] + m.DOOR[1] + m.DOOR[2] + 10)
	t.ok(m.room_id == "village" and teach.knows("down"), "下来了", [m.room_id, m.save.knows, seen.size()])


## 灯：没点写点灯；手一伸就收；点着了写看地图；开过一回，合上就没了。
func _lamp() -> void:
	var x: float = Lamps.ALL["yakou"]["x"]
	_at("village", x - 0.6, ["walk", "run"])
	await t.ticks(30)
	t.ok(_up() == ["light"], "灯底下写怎么点", _up())
	h.reset(Vector2(x - teach.NEAR - teach.LINGER + 0.05, h.position.y))
	await t.ticks(2)
	t.ok(_up() == ["light"] and await t.light() > 0, "写着字的地方，最远那一点按下去也点得着", _up())
	await t.ticks(30)
	t.ok(teach.knows("light") and not "light" in _up(), "点着了就不写了", _up())
	await t.ticks(150)
	t.ok(_up() == ["map"], "点着以后写怎么看地图", _up())
	await t.tap("map")
	await t.ticks(4)
	t.ok(m.map.visible and not m.hud.visible, "地图开着，提示不压在图上")
	m._menu()
	for i: int in 200:
		if not m.halted():
			break
		await t.ticks(1)
	await t.ticks(4)
	t.ok(teach.knows("map") and _up().is_empty(), "看过一回，合上就没了", [m.save.knows, _up()])


## 这一句屏幕上写的话，键不算。
func _says(id: String) -> String:
	for s: Dictionary in teach.spots:
		if s["id"] == id and s["a"] > 0.0:
			return "".join(teach.lay(s, teach.SIZE)["bits"].filter(func(b: Array) -> bool: return not b[2].has_area()).map(func(b: Array) -> String: return b[0]))
	return ""


## 受着伤到了灯跟前，写能回满血，先不写别的：点着的写歇脚，没点着的写点灯。回过一回血就算会了；没受伤不写。
func _rest() -> void:
	var x: float = Lamps.ALL["yajiao"]["x"] - 0.6
	_at("cliff", x, ["walk", "run", "light"], {"lit": ["yajiao"], "hurt": 2})
	await t.ticks(100)
	t.ok(_up() == ["rest"] and _says("rest") == "歇脚，回满血", "受着伤，灯底下写能歇脚", _up())
	t.ok(await t.light() > 0 and h.hp == h.full, "歇了，血满了", h.hp)
	await t.ticks(int(teach.SINK) + 2)
	t.ok(teach.knows("rest") and not "rest" in _up(), "歇过一回就算会了", [m.save.knows, _up()])
	await t.ticks(teach.WAIT["map"] + 30)
	t.ok(_up() == ["map"], "歇完了才轮到看地图", _up())
	_at("cliff", x, ["walk", "run", "light", "map"], {"lit": ["yajiao"]})
	await t.ticks(100)
	t.ok(_up().is_empty(), "没受伤，不写歇脚", _up())
	_at("cliff", x, ["walk", "run", "light"], {"hurt": 1})
	await t.ticks(100)
	t.ok(_up() == ["rest"] and _says("rest") == teach.COLD, "灯没点着，写点灯能回血", [_up(), _says("rest")])
	t.ok(await t.light() > 0 and h.hp == h.full, "点上，血满了", h.hp)
	await t.ticks(4)
	t.ok(teach.knows("rest") and _says("rest") in ["", teach.COLD], "这就算会了；字沉下去的时候不换字", [m.save.knows, _says("rest")])
	_at("cliff", x, ["walk", "run"])
	t.ok(await t.light() > 0 and not teach.knows("rest"), "没受伤，点灯不算歇脚", m.save.knows)


## 打倒了濡墨鹤，走到落石跟前，写第一章先到这儿；没打倒不写；来几回都写。
func _finish() -> void:
	_at("pavilion", 183.0, ["walk", "run"])
	await t.ticks(60)
	t.ok(_up().is_empty(), "鹤还站着，走到头也不写", _up())
	_at("pavilion", 174.0, ["walk", "run"], {"beaten": ["pavilion"]})
	var seen: Dictionary = await _go(186.0)
	t.ok(seen.get("end", 0) >= 120 and not seen.has("叠"), "打倒了，走到落石跟前写第一章先到这儿", seen)
	for i: int in teach.MOST + 2:
		h.reset(Vector2(0.0, 0.0))
		await t.ticks(int(teach.SINK) + 2)
		h.reset(Vector2(13.0, 0.0))
		await t.ticks(60)
	t.ok(_up() == ["end"], "来几回都写", _up())


## 头一只怪：走到它跟前之前三句都来得及看；打起来一个字没有；它倒了就不再写怎么打。鹤那儿也一样。
func _foe() -> void:
	_at("cliff", 112.4, ["walk", "run"])
	var seen: Dictionary = await _go(130.4, true)
	for id: String in ["attack", "dodge", "parry"]:
		t.ok(seen.get(id, 0) >= 60, "跑着过去，%s 那句看得全的有一秒往上" % id, seen)
	t.ok(not seen.has("叠"), "几句不叠在一起", seen)
	t.ok(not m.fighting(), "它还没醒，话先说完了")
	await _go(135.5)
	for i: int in 400:
		if m.fighting():
			break
		await t.ticks(1)
	t.ok(m.fighting(), "它下来了")
	await t.ticks(int(teach.HUSH) + 1)
	t.ok(_up().is_empty(), "打起来一个字没有", _up())
	h.reset(Vector2(127.0, m.room.height(127.0)))
	await t.ticks(30)
	t.ok(m.fighting() and _up().is_empty(), "打着往回退，也没有", [m.fighting(), _up()])
	_at("cliff", 121.0, ["walk", "run"])
	m.foes()[0].state = "gone"
	await t.ticks(40)
	t.ok(_up().is_empty(), "它倒了，不再写怎么打", _up())
	_at("pavilion", 152.4, ["walk", "run", "attack", "dodge"])
	seen = await _go(166.0, true)
	t.ok(seen.get("parry", 0) >= 60 and seen.get("slip", 0) >= 60 and not seen.has("叠"), "鹤跟前那两句，跑着也看得完", seen)
	t.ok(not m.fighting(), "鹤还没醒")
	h.grazed.emit()
	h.parried.emit(Vector2.ZERO)
	h.swung.emit("pi")
	t.ok(["attack", "parry", "slip"].all(func(id: String) -> bool: return teach.knows(id)), "砍过、架住过、擦着躲开过，就都会了", m.save.knows)
	m.enter_room("crane")
	await t.ticks(30)
	t.ok(teach.spots.is_empty(), "单独试打的那间没有提示")


## 说过几回他还不用，就不说了。
func _nag() -> void:
	_at("village", 32.0, ["walk", "run"])
	var times: int = 0
	for i: int in teach.MOST + 2:
		h.reset(Vector2(32.0, m.room.height(32.0)))
		await t.ticks(int(teach.SINK) + 2)
		h.reset(Vector2(36.0, m.room.height(36.0)))
		await t.ticks(60)
		times += int("up" in _up())
	t.ok(times == teach.MOST, "一样最多说 %d 回" % teach.MOST, times)


func _keys(id: String) -> PackedStringArray:
	return teach.keys(teach.SAY[id][1])


func _names() -> void:
	_at("shop", 8.3)
	t.ok(_keys("walk") == PackedStringArray(["A", "D"]) and _keys("vault") == PackedStringArray(["空格"]), "键盘的键名", [_keys("walk"), _keys("vault")])
	Keys.rebind("parry", KEY_U)
	t.ok(_keys("parry") == PackedStringArray(["U"]), "改过的键写新的", _keys("parry"))
	var e: InputEventJoypadButton = InputEventJoypadButton.new()
	e.button_index = JOY_BUTTON_A
	teach._input(e)
	t.ok(_keys("vault") == PackedStringArray(["A"]) and _keys("map") == PackedStringArray(["LT"]) and _keys("walk") == PackedStringArray(["左摇杆"]), "拿起手柄就写手柄的", [_keys("vault"), _keys("map"), _keys("walk")])
	teach._input(InputEventKey.new())
	t.ok(_keys("vault") == PackedStringArray(["空格"]), "放下手柄又写键盘的", _keys("vault"))
	Keys.row("run")[1].clear()
	t.ok(_keys("run").is_empty() and teach.lay({"id": "run", "x": 0.0}, teach.SIZE)["bits"].is_empty(), "没有键的，这一句不写")
	Keys.reset()
	await t.ticks(1)


## 每个地方、每种窗口：字够大，整句在屏幕里，压在脚底下。
func _fits() -> void:
	var at: Array = [["shop", 8.3, []], ["shop", 9.6, ["walk"]], ["village", 23.0, ["walk"]], ["village", 36.0, ["walk", "run"]], ["village", 106.0, ["walk", "run"]],
		["cliff", 113.0, ["walk", "run"]], ["cliff", 119.5, ["walk", "run", "attack"]], ["cliff", 125.0, ["walk", "run", "attack", "dodge"]], ["pavilion", 156.0, ["walk", "run", "attack", "dodge"]],
		["village", 106.4, ["walk", "run"], {"lit": ["yakou"], "hurt": 1}], ["cliff", 148.9, ["walk", "run"], {"lit": ["yajiao"], "hurt": 1}], ["pavilion", 182.6, ["walk", "run"], {"beaten": ["pavilion"]}]]
	for pad: bool in [false, true]:
		for w: Vector2i in SIZES:
			m.get_window().size = w
			await t.ticks(2)
			var bad: PackedStringArray = []
			var least: float = INF
			for a: Array in at:
				_at(a[0], a[1], a[2], a[3] if a.size() > 3 else {})
				for s: Dictionary in teach.spots:
					s["fresh"] = false
				teach.with_pad = pad
				await t.ticks(2)
				var foot: float = m.cam.unproject_position(h.global_position).y
				var px: int = m.hud.least(teach.SIZE)
				least = minf(least, px * m.get_viewport().get_final_transform().get_scale().y)
				var near: Array = teach.spots.filter(func(s: Dictionary) -> bool: return absf(s["x"] - h.position.x) < 2.0 and teach._due(s))
				if near.is_empty():
					bad.append("%s 没有话" % a[0])
				for s: Dictionary in near:
					var r: Rect2 = teach.lay(s, px)["rect"]
					if not Rect2(Vector2.ZERO, m.hud.size).grow(-6.0).encloses(r) or r.position.y < foot + 20.0:
						bad.append("%s %s %s" % [a[0], s["id"], r])
			t.ok(bad.is_empty() and least >= 14.9, "窗口 %s，%s的几句都在屏幕里、在脚底下，字不小于 15 个点" % [w, "手柄" if pad else "键盘"], [bad, snappedf(least, 0.1)])
	m.get_window().size = SIZES[0]
	var wet: float = 0.40                # 新画风的房间，脚底下是水，映着天的地方有这么亮
	for rim: Vector2 in teach.RIM:
		wet *= 1.0 - rim.y
	var clear: float = (teach.TONE.srgb_to_linear().get_luminance() + 0.05) / (Color(wet, wet, wet).srgb_to_linear().get_luminance() + 0.05)
	t.ok(clear > 7.0, "写在映着天的水上，垫了黑的字也看得清", snappedf(clear, 0.1))
	await t.ticks(2)
	for x: float in [36.9, 75.9]:                # 石阶口那句写在石阶上，两头不出石阶的边。石阶多宽照 tools/taper/world/chapter1.py 的 stairs
		_at("upper", x, ["walk", "run"])
		for pad: bool in [false, true]:
			teach.with_pad = pad
			var near: Array = teach.spots.filter(func(s: Dictionary) -> bool: return s["id"] == "down" and absf(s["x"] - h.position.x) < 1.0)
			var r: Rect2 = teach.lay(near[0], m.hud.least(teach.SIZE))["rect"]
			var side: Array = [-1.15, 1.15].map(func(w: float) -> float: return m.cam.unproject_position(Vector3(x + w, 7.0, -21.4) - m.room.origin).x)
			t.ok(r.position.x > side[0] and r.end.x < side[1], "%s，下石阶那句不出石阶的边" % ("手柄" if pad else "键盘"), [r, side])
	teach.with_pad = false


## 存盘、读回来一样；老存档里没有这一项，读得了。
func _kept() -> void:
	var was: String = Save.keep_in(DIR)
	var s: Save = Save.new()
	s.path = Save.file(1)
	s.knows = PackedStringArray(["walk", "vault"])
	s.rest("yakou")
	var again: Save = Save.new()
	again.path = s.path
	t.ok(again.fetch() and again.knows == s.knows, "会了哪几样，存得住", again.knows)
	var old: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(s.path))
	old.erase("knows")
	var f: FileAccess = FileAccess.open(s.path, FileAccess.WRITE)
	f.store_string(JSON.stringify(old))
	f.close()
	t.ok(again.fetch() and again.lamp == "yakou" and again.knows.is_empty(), "老存档没有这一项，照样读", [again.lamp, again.knows])
	for x: String in [s.path, s.path + ".bak"]:
		if FileAccess.file_exists(x):
			DirAccess.remove_absolute(x)
	Save.keep_in(was)
