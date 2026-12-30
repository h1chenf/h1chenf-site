extends RefCounted
## 连着走：五间试验房首尾接起来（rooms/film/chain.gd）。没开的时候哪一间都跟原来一样，两头走不出去；
## 开了以后从崖边路跑到塌石、再走回来，一间不落，换过去站得稳、在画里，镜头已经停在那一幅上。
## 换房间那一下是一块黑石头扫过去（ui/sweep.gd）：全盖严了才换，一共多长跟黑一下一样，哪种屏幕都盖得严。

const Chain: GDScript = preload("res://rooms/film/chain.gd")
const Sweep: GDScript = preload("res://ui/sweep.gd")
const DOOR: int = 36                 ## 黑一下一共几格（main.gd 的 DOOR 加起来）
const FRESH: int = 24                ## 换过房间以后头这么多格：石头让开那一段


func run(t: Node) -> void:
	var m: Node3D = t.main
	var h: Node3D = m.hero
	var win: Window = m.get_window()
	var was: Vector2i = win.size
	win.size = Vector2i(1920, 1080)

	var ends: Dictionary[String, Vector2] = {"edge": Vector2(-12.8, 11.2), "shore": Vector2(-3.4, 9.5), "foot": Vector2(-16.34, 17.0), "film": Vector2(-15.6, 15.6), "fall": Vector2(-8.8, -1.75)}
	var off: PackedStringArray = []
	for id: String in Chain.ROOMS:
		m.enter_room(id)
		if not m.room.ways.is_empty() or not m.room.ends.is_equal_approx(ends[id]) or m.room.origin != Vector3.ZERO or (id == "film" and not m.room.frames.is_empty()):
			off.append(id)
	t.ok(off.is_empty(), "没开连着走，单独进哪一间都没有口子，墙还在原来的地方", off)

	Chain.turn(true)
	# 表自己对得上：换过去站的那儿，离两头的口子都有半步以上，不会刚到又给弹回来；两边通着的是同一对
	off.clear()
	for id: String in Chain.ROOMS:
		for w: Dictionary in Chain.ROOMS[id]["ways"]:
			var there: Dictionary = Chain.ROOMS[w["to"]]
			var x: float = w["in"] if w.has("in") else w["x"] + Chain.ROOMS[id]["at"].x - there["at"].x
			var back: bool = false
			for v: Dictionary in there["ways"]:
				back = back or v["to"] == id
				if (float(v["x"]) - x) * v["dir"] < 0.5:
					off.append("%s 到 %s：站在 %.2f，离口子 %.2f 太近" % [id, w["to"], x, v["x"]])
			if not back:
				off.append("%s 到 %s：回不来" % [id, w["to"]])
	t.ok(off.is_empty(), "口子一对一对对得上，刚换过去不会又弹回来", off)

	off.clear()
	for id: String in Chain.ROOMS:
		m.enter_room(id)
		await t.ticks(30)
		if m.room_id != id or m._door >= 0:
			off.append(id)
	t.ok(off.is_empty(), "在哪一间按 Z 重来，都站在那一间里，不会一站上去就换走", off)

	m.enter_room("edge")
	await t.put(-9.0)
	m.cam.snap()
	for q: Array in [["right", true, ["edge", "shore", "foot", "film", "fall"]], ["left", false, ["fall", "film", "foot", "shore", "edge"]]]:
		var got: PackedStringArray = [m.room_id]
		var new: int = 0
		var gap: float = 0.0
		var edge: float = 1.0
		var slip: float = 0.0
		var first: int = -1                      # 换过去站在第几幅
		var at: Vector3 = Vector3.ZERO
		var stuck: int = 0
		var last: float = h.position.x
		var halt: int = 0
		var miss: float = 0.0
		var bare: int = 0                        # 换的那一格石头没盖严，几回
		var long: PackedInt32Array = []          # 每换一回一共几格
		var n: int = 0
		if q[1]:                                 # 往右跑着去：点一下再按住
			await t.tap(q[0])
			await t.ticks(3)
		t.hold(q[0])
		for i: int in 4000:
			await t.ticks(1)
			new += 1
			if m._door >= 0:
				n += 1
			elif n > 0:
				long.append(n)
				n = 0
			if m.room_id != got[-1]:
				bare += int(absf(m._sweep.gone - 1.0) > 0.01 or not m._sweep.visible or m._black.color.a > 0.0)
				var w: Dictionary = Chain.ROOMS[got[-1]]["ways"].filter(func(v: Dictionary) -> bool: return v["to"] == m.room_id)[0]
				if w.has("in"):
					miss = maxf(miss, absf(h.position.x - w["in"]))
				got.append(m.room_id)
				new = 0
				at = m.cam.position - Vector3(m.cam.slide, 0.0, 0.0)
				last = h.position.x
			elif m._door > 0 and absf(h.position.x - last) < 0.01:
				halt += 1
			gap = maxf(gap, absf(h.position.y - m.room.height(h.position.x)))
			if new == 1:
				first = m.cam.frame
			if new < FRESH and got.size() > 1 and m.cam.frame == first:          # 塌石跑着进，石头快让完他就走过了换画的线，镜头起步去下一幅是该的，不算
				slip = maxf(slip, absf(m.cam.position.x - m.cam.slide - at.x))
			if m._door < 0 or new < FRESH:       # 往外走黑下去的那几格不算，人本来就在走出画
				var s: float = m.cam.unproject_position(h.position).x / m.cam.get_viewport().get_visible_rect().size.x
				edge = minf(edge, minf(s, 1.0 - s))
			stuck = stuck + 1 if absf(h.position.x - last) < 0.001 else 0
			last = h.position.x
			if stuck > 40 and m._door < 0:
				break
		t.release()
		await t.ticks(10)
		var way: String = "跑着往右" if q[1] else "走着往左"
		t.ok(Array(got) == q[2], way + "，五间一间不落", got)
		t.ok(miss < 0.1, way + "，写了 in 的口子，换过去就站在那儿", miss)
		t.ok(halt == 0, way + "，黑下去的时候他还在往前走，没撞上看不见的墙", halt)
		t.ok(gap < 0.08, way + "，脚一路贴着地，上下台阶、换房间都不悬空、不陷下去", gap)
		t.ok(edge > 0.015, way + "，人一直在画里", edge)
		t.ok(slip < 0.02, way + "，换过去镜头已经停在那一幅上，只差石头带着挪的那一点", slip)
		t.ok(bare == 0, way + "，石头把旧的画面全盖住了才换，没有黑一下", bare)
		t.ok(long.size() == 4 and Array(long).all(func(i: int) -> bool: return absi(i - DOOR) <= 1), way + "，换一回跟黑一下一样长", long)
		t.ok(not m._sweep.visible and m.cam.slide == 0.0, way + "，换完石头收走了，镜头不多挪", [m._sweep.gone, m.cam.slide])
	t.ok(m.room_id == "edge" and h.position.x < -12.0, "走回到崖边路最左头", [m.room_id, h.position.x])

	# 按 Z 重来、倒下，正扫着也得收干净
	for how: String in ["重来", "倒下"]:
		m.enter_room("edge")
		await t.put(10.6)
		t.hold("right")
		for i: int in 60:
			await t.ticks(1)
			if m._sweep.visible and m._sweep.gone > 0.5:
				break
		t.release()
		var mid: bool = m._sweep.visible
		if how == "重来":
			m.again()
		else:
			m.hero.died.emit()
		await t.ticks(1)
		t.ok(mid and not m._sweep.visible and m.cam.slide == 0.0 and m._door < 0, "石头扫到一半%s，石头收走、镜头不多挪" % how, [mid, m._sweep.gone, m.cam.slide, m._door])
		await t.ticks(90)

	# 换房间那一格机器愣一下，愣完一口气补好几格：石头得等画面又动起来再走，不然一睁眼已经过去半截
	m.enter_room("edge")
	await t.put(10.6)
	t.hold("right")
	for i: int in 60:
		await t.ticks(1)
		if m.room_id == "shore":
			break
	for i: int in 8:
		m.tick()
	t.ok(m.room_id == "shore" and absf(m._sweep.gone - 1.0) < 0.01, "愣完一口气补八格，石头还全盖着", m._sweep.gone)
	t.release()
	await t.ticks(60)

	Chain.turn(true, true)
	m.enter_room("edge")
	await t.put(10.6)
	t.hold("right")
	var dark: float = 0.0
	var rock: bool = false
	for i: int in 90:
		await t.ticks(1)
		dark = maxf(dark, m._black.color.a)
		rock = rock or m._sweep.visible
	t.release()
	t.ok(m.room_id == "shore" and dark > 0.99 and not rock, "写 --chain=black 就照旧黑一下，没有石头", [m.room_id, dark, rock])
	Chain.turn(false)
	win.size = was

	# 石头够不够大：竖一点、方一点、带鱼屏都算上，盖住的时候一点不漏，没来和走了的时候一点不剩
	var s: Sweep = Sweep.new()
	s.set_anchors_preset(Control.PRESET_TOP_LEFT)
	off.clear()
	for shape: float in [4.0 / 3.0, 16.0 / 10.0, 16.0 / 9.0, 21.0 / 9.0]:
		s.size = Vector2(1000.0 * shape, 1000.0)
		for q: Array in [[0.0, Sweep.FRONT, 1.0, false], [1.0, Sweep.FRONT, 1.0, true], [1.001, Sweep.BACK, -1.0, true], [2.0, Sweep.BACK, -1.0, false]]:
			s.to(q[0])
			var now: Vector2 = s.where()
			for p: Vector2 in q[1]:
				var a: float = now.x + q[2] * p.x                       # 实心的从哪儿到哪儿
				var b: float = now.x + q[2] * (Sweep.DEEP + Sweep.BODY)
				var haze: float = now.x + q[2] * (p.x - now.y)          # 糊开的边最远到哪儿
				var full: bool = minf(a, b) <= 0.001 and maxf(a, b) >= shape - 0.001
				var none: bool = minf(haze, b) >= shape - 0.001 or maxf(haze, b) <= 0.001
				if full != q[3] or none == q[3]:
					off.append("屏幕 %.2f，扫到 %.1f，高 %.2f 那儿" % [shape, q[0], p.y])
	s.free()
	t.ok(off.is_empty(), "哪种屏幕都盖得严，来以前、走以后都干干净净在画外", [off.size(), off.slice(0, 3)])
	m.enter_room("grey")
	await t.put(0.0)
