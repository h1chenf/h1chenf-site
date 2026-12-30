extends RefCounted
## 地图：走进哪间记哪间，墨照着让开；站稳了、不在打才打得开；一下地区、两下整张图、三下回去，Esc 停在哪页都直接回去；
## 头一格跟游戏画面严丝合缝；回到游戏以后镜头、画面、按键、雨声都还是原来的。

const Map: GDScript = preload("res://ui/map.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const OPEN: int = 50                 ## 打开、退一层，最多走这么多格

var t: Node
var m: Node3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	_table()
	_old_saves()
	await _walked()
	await _pages()
	await _picks()
	await _sounds()
	await _refuses()
	await _in_place()
	await _ink()
	m.save.seen = PackedStringArray()
	m.save.lit = PackedStringArray()
	m.enter_room("grey")
	await t.put(0.0)


func _enter(id: String, x: float = INF) -> void:
	t.release()
	m.enter_room(id)
	for f: Node in m.foes():
		f.queue_free()
	await t.ticks(2)
	if x != INF:
		await t.put(x, m.room.height(x) + 0.01)
	m.cam.snap()
	await t.ticks(2)


## 图上每一间都有画、有名字、有墨，左右接得上，不漏一截路。
func _table() -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Map.DIR + "pics.json"))
	var pics: Dictionary = info["pics"]
	for id: String in Map.PLACES:
		var p: Dictionary = Map.PLACES[id]
		var need: Array = [p["page"] + "/" + id, p["page"] + "/" + id + "g", "w" + p["page"] + "/" + id, "w" + p["page"] + "/" + id + "g", "names/" + p["name"]]
		t.ok(need.all(func(n: String) -> bool: return pics.has(n)), id + " 的画和名字都在", need.filter(func(n: String) -> bool: return not pics.has(n)))
		t.ok(info["pages"][p["page"]]["box"].has(id) and info["pages"]["w"]["box"].has(id), id + " 在两张图上都占着地方")
	var ends: Dictionary[String, PackedFloat32Array] = {}
	for id: String in Map.PLACES:
		var w: Vector2 = Map.PLACES[id]["walk"]
		ends.get_or_add(Map.PLACES[id]["room"], PackedFloat32Array()).append_array([w.x, w.y])
	for room: String in ends:
		var e: PackedFloat32Array = ends[room]
		e.sort()
		var gap: bool = false
		for i: int in range(1, e.size() - 1, 2):
			gap = gap or not is_equal_approx(e[i], e[i + 1])
		t.ok(not gap, room + " 里几间前后接着，中间不漏", e)
	for at: Array in [["shop", 0.0, "V2"], ["village", -20.0, "V1"], ["village", 7.0, "V2"], ["village", 30.0, "V3"], ["village", 60.0, "V4"], ["village", 105.0, "V7"], ["village", 113.5, "V7"], ["upper", 3.0, "V5"], ["upper", 50.0, "V6"], ["cliff", 130.0, "K1"], ["pavilion", 0.0, "K2"], ["pavilion", -20.0, "K2"]]:
		t.ok(Map.place_at(at[0], at[1]) == at[2], "%s 的 %.0f 是 %s" % at, Map.place_at(at[0], at[1]))
	for id: String in Map.LANTERNS:
		t.ok(Lamps.ALL.has(id) and Map.place_at(Lamps.ALL[id]["room"], Lamps.ALL[id]["x"]) == Map.LANTERNS[id][0], "灯 %s 画在它那一间" % id)


## 以前的档没记过走到哪儿：照点过的灯、打赢过的补。
func _old_saves() -> void:
	m.save.seen = PackedStringArray(["V5"])
	m.save.lit = PackedStringArray()
	m.save.beaten = PackedStringArray()
	t.ok(Array(m.map.known()) == ["V5", "V2"], "什么都没点过，只有走过的和修锁铺", m.map.known())
	m.save.lit = PackedStringArray(["yajiao"])
	t.ok(["V2", "V3", "V4", "V7", "K1"].all(func(id: String) -> bool: return id in m.map.known()) and not "K2" in m.map.known() and not "V1" in m.map.known(), "点过崖脚的灯，到崖脚的大路都走过", m.map.known())
	m.save.lit = PackedStringArray()
	m.save.beaten = PackedStringArray(["pavilion"])
	t.ok("K2" in m.map.known() and "K1" in m.map.known(), "打赢过鹤，残亭也走过", m.map.known())
	m.save.beaten = PackedStringArray()
	m.save.seen = PackedStringArray()


func _walked() -> void:
	await _enter("shop")
	t.ok(Array(m.save.seen) == ["V2"], "在修锁铺屋里，记下的是修锁铺", m.save.seen)
	await _enter("village", 12.0)
	t.hold("right")
	t.hold("run")
	await t.ticks(60)
	t.release()
	t.ok("V3" in m.save.seen and not "V4" in m.save.seen, "往右跑进寄居巷，当场记下，没到的不记", m.save.seen)
	m.save.seen = PackedStringArray()
	m.enter_room("grey")
	await t.ticks(4)
	t.ok(m.save.seen.is_empty(), "单独试打的房间不记")


## 一下、两下、三下；Esc 从哪儿都直接回去。
func _pages() -> void:
	m.save.seen = PackedStringArray(["V2", "V3", "V4", "V7", "K1"])
	await _enter("village", 60.0)
	var was: Vector3 = h.position
	await t.tap("map")
	t.ok(m.map.visible and m.halted() and not m.hud.visible, "按一下打开，游戏停住，屏幕上的字和血条收起来")
	t.hold("right")
	await t.ticks(OPEN)
	t.release()
	t.ok(m.map.z == 1.0 and h.position == was, "不到一秒停在这个地区，人不动", m.map.z)
	t.ok(m.map.page == "v" and m.map.here == "V4", "开在他站的那一间", [m.map.page, m.map.here])
	await t.ticks(30)
	t.ok(m.map._grow == Vector2(1.0, 0.0), "墨洇到头，整张图的墨还没出来", m.map._grow)
	await t.tap("map")
	await t.ticks(OPEN + 30)
	t.ok(m.map.z == 2.0 and m.map._grow == Vector2.ONE, "再按一下是整张图", m.map.z)
	t.ok(m.cam.cull_mask == 0, "整屏都是纸的时候，底下的房间不画")
	await t.tap("map")
	await t.ticks(OPEN + 20)
	_shut("第三下回游戏")
	for deep: int in [1, 2]:
		for i: int in deep:
			await t.tap("map")
			await t.ticks(OPEN)
		m._menu()
		await t.ticks(OPEN + 20)
		_shut("停在第 %d 层按 Esc，直接回游戏" % deep)
	await t.tap("map")
	await t.ticks(8)
	m._menu()
	await t.ticks(OPEN)
	_shut("才打开一半就按 Esc，也回得去")
	await t.tap("map")
	await t.ticks(4)
	m.enter_room("cliff")
	m.map.close()
	t.ok(not m.map.visible and m.cam.cull_mask == 0xFFFFF, "半路当场收掉，镜头也还原")


func _shut(what: String) -> void:
	t.ok(not m.map.visible and not m.halted() and m.cam.cull_mask == 0xFFFFF and m.map._shots.is_empty() and h.mv.is_empty(), what, [m.map.visible, m.cam.cull_mask, m.map._shots.size(), h.mv])


## 整张图上左右挑地区，只挑得到去过的；凑近的那一下不会变成出招。
func _picks() -> void:
	m.save.seen = PackedStringArray(["V2", "V3"])
	await _enter("village", 30.0)
	await _whole()
	await t.tap("right")
	await t.ticks(4)
	t.ok(m.map.page == "v", "没去过的地区挑不到", m.map.page)
	m._menu()
	await t.ticks(OPEN + 20)
	m.save.seen = PackedStringArray(["V2", "V3", "V4", "V7", "K1"])
	await _whole()
	await t.tap("right")
	await t.ticks(4)
	t.ok(m.map.page == "k", "往右挑到喀斯特荒径", m.map.page)
	await t.tap("right")
	await t.ticks(4)
	t.ok(m.map.page == "k", "到头了就停在那儿", m.map.page)
	t.hold("attack")
	await t.ticks(OPEN + 30)
	t.release()
	t.ok(m.map.z == 1.0 and m.map.page == "k" and h.mv.is_empty(), "按砍是凑近看，不出招", [m.map.z, m.map.page])
	m._menu()
	await t.ticks(OPEN + 20)
	_shut("在别的地区那页按 Esc，也直接回他身边")
	await t.tap("map")
	await t.ticks(4)
	t.ok(m.map.page == "v", "下回打开，还是先看他在的地区", m.map.page)
	m.map.close()


func _whole() -> void:
	await t.tap("map")
	await t.ticks(OPEN)
	await t.tap("map")
	await t.ticks(OPEN + 30)


## 开、翻、换一处、凑近、合上，各响一下；挑不动的时候不响。看图的时候外头的雨退到纸后头，一往回走就跟着回来，不等它收完。
func _sounds() -> void:
	var s: Node = m.sound
	var got: Callable = func() -> Array:
		var all: Array = s.heard.filter(func(k: String) -> bool: return k.get_slice("_", 0) in ["act/menu", "act/map"]).map(func(k: String) -> String: return k.trim_prefix("act/"))
		s.heard.clear()
		return all
	m.save.seen = PackedStringArray(["V2", "V3", "V4", "V7", "K1"])
	await _enter("village", 30.0)
	await t.ticks(s.CROSS)
	var out: Vector2 = s._veil
	var behind: Callable = func() -> bool: return is_equal_approx(exp(s._veil.x), s.PAPER.x) and is_equal_approx(s._veil.y, out.y + s.PAPER.y)
	got.call()
	await t.tap("map")
	await t.ticks(s.SHEET + 1)
	t.ok(behind.call(), "图还在往外摊，雨已经退到纸后头", s._veil)
	await t.ticks(OPEN - s.SHEET)
	await t.tap("map")
	await t.ticks(OPEN + 30)
	var on: Array = got.call()
	t.ok(on == ["map_open", "map_wide"], "打开响一下，翻到整张图响一下", on)
	await t.tap("right")
	await t.tap("right")
	on = got.call()
	t.ok(on == ["menu_move"], "换一处响一下，到头了不响", on)
	await t.tap("attack")
	await t.ticks(OPEN)
	on = got.call()
	t.ok(on == ["map_turn"] and behind.call(), "凑近看响一下，雨还隔着纸", [on, s._veil])
	m._menu()
	await t.ticks(s.SHEET + 2)
	t.ok(m.map.visible and s._veil.is_equal_approx(out), "图还没收完，雨先回来了", [m.map.z, s._veil])
	await t.ticks(OPEN)
	on = got.call()
	t.ok(on == ["map_back"], "合上响一下", on)
	await t.tap("map")
	await t.ticks(6)
	m._menu()
	await t.ticks(OPEN)
	on = got.call()
	t.ok(on == ["map_open", "map_back"] and s._veil.is_equal_approx(out), "摊到一半反悔，也是合上那一声，雨照样回来", [on, s._veil])


## 打着、倒着、出着招、别的菜单开着，都打不开；跳着按，落地了再打开。
func _refuses() -> void:
	await _enter("grey", 0.0)
	await t.tap("map")
	await t.ticks(4)
	t.ok(not m.map.visible, "单独试打的房间没有地图")
	m._beaten.erase("pavilion")
	m.enter_room("pavilion")
	await t.ticks(4)
	var foe: Node3D = m.foes()[0] if not m.foes().is_empty() else null
	t.ok(foe != null, "残亭里有鹤")
	if foe != null:
		var guard: int = 0
		t.hold("right")
		while not m.fighting() and guard < 600:
			await t.ticks(1)
			guard += 1
		t.release()
		await t.tap("map")
		await t.ticks(4)
		t.ok(m.fighting() and not m.map.visible, "跟鹤打着打不开", m.fighting())
	await _enter("village", 30.0)
	t.ok(not m.map.visible, "打着的时候按的，换了房间也不会自己冒出来")
	t.hold("jump")
	await t.ticks(10)
	var up: bool = not h.is_on_floor()
	t.release("jump")
	var guard2: int = 0
	while h.velocity.y > -4.0 and guard2 < 120:
		await t.ticks(1)
		guard2 += 1
	await t.tap("map")
	var early: bool = m.map.visible
	await t.ticks(Map.WAIT)
	t.ok(up and not early and m.map.visible and h.is_on_floor(), "跳着按，落地再打开", [up, early, m.map.visible, h.is_on_floor()])
	m.map.close()
	await t.ticks(4)
	await t.tap("attack")
	var busy: bool = not h.mv.is_empty()
	await t.tap("map")
	t.ok(busy and not m.map.visible, "刀没收完不打开", [busy, m.map.visible])
	await t.ticks(Map.WAIT + 4)
	m.map.close()
	m.pause.open()
	await t.tap("map")
	await t.ticks(2)
	t.ok(not m.map.visible, "停住那页开着打不开")
	m.pause.close()
	await t.ticks(2)


## 头一格就是眼前这一幕：游戏画面铺满整个屏幕，他一个点不挪。
func _in_place() -> void:
	for at: Array in [["shop", 0.0], ["village", 60.0], ["upper", 50.0], ["cliff", 130.0], ["pavilion", 0.0]]:
		m._beaten["pavilion"] = true
		await _enter(at[0], at[1])
		await t.tap("map")
		var z: float = m.map.z
		m.map.z = 0.0
		var w: Vector3 = m.map.window()
		m.map.z = z
		var full: Vector2 = m.map.get_viewport_rect().size
		var foot: Vector2 = m.cam.unproject_position(h.global_position)
		var on: Vector2 = (m.map._him - Vector2(w.x, w.y)) * full.x / w.z
		t.near(on.distance_to(foot), 0.0, 0.05, at[0] + " 里打开，他脚下还在原来那个点")
		var cell: Rect2 = m.map._cell_at
		t.ok(cell.has_point(m.map._him) and cell.size.x > 20.0, at[0] + " 里他站在自己那一格里", [cell, m.map._him])
		m.map.close()
		await t.ticks(2)
	m._beaten.erase("pavilion")


## 去过的没有墨，没去过的有；看过图以后新走过的，墨当着他的面让开。
func _ink() -> void:
	m.save.seen = PackedStringArray(["V2"])
	await _enter("shop")
	await t.tap("map")
	await t.ticks(OPEN)
	t.ok(_wet("a", "V3") == 1.0 and _wet("b", "K2") == 1.0, "没去过的有墨", [_wet("a", "V3"), _wet("b", "K2")])
	t.ok(m.map._ink.material.get_shader_parameter("a_n") == 1, "去过一间，让开一块")
	m._menu()
	await t.ticks(OPEN)
	m.save.seen = PackedStringArray(["V2", "V3", "V4"])
	await _enter("village", 60.0)
	await t.tap("map")
	await t.ticks(20)
	var first: float = _wet("a", "V3")
	await t.ticks(60)
	t.ok(first > 0.9 and _wet("a", "V3") == 0.0, "新走过的寄居巷，墨先在，再让开", [first, _wet("a", "V3")])
	t.ok(_wet("a", "V5") == 1.0, "上头的晒坪没去过，还是墨")
	m.map.close()
	await t.ticks(2)


## 这间房的墨还有几成。tag = a 地区那张、b 整张图。
func _wet(tag: String, id: String) -> float:
	var who: Array = m.map._info["pages"][m.map.page if tag == "a" else "w"]["who"]
	var on: PackedVector2Array = m.map._ink.material.get_shader_parameter(tag + "_on")
	for i: int in who.size():
		if id in who[i]:
			return on[i].x if who[i].find(id) == 0 else on[i].y
	return -1.0
