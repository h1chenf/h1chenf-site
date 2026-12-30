extends RefCounted
## 打架时屏幕上那两样：不打全收着，一打起来都出来；挨打先撕她缝的、后洒他自己的墨；死过几次血条就有多长；
## 砍一刀拆一针，过半的那一针打叉，没斩颈最后一针就不拆；赢了、重来了都收掉。

var t: Node
var m: Node3D
var h: CharacterBody3D
var c: Node3D
var hud: Control


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	hud = m.hud
	m.deaths = 0
	m.enter_room("crane")
	_pieces()
	await _quiet()
	await _stitches()
	await _tear()
	await _sew()
	await _death()
	await _win()
	await _others()
	m.deaths = 0
	m.enter_room("grey")
	await t.put(0.0)


## 走到跟前，鹤醒了，但不自己动手。
func _face() -> void:
	t.release()
	m.home()
	c = m.foes()[0]
	c._rng.seed = 1
	c._wake()
	c.passive = true
	h.reset(Vector2(c.position.x - 2.4, 0.0))
	await t.ticks(40)


func _cut(part: String, dmg: float = 1.0) -> void:
	c.take_hit({"move": "pi", "dmg": dmg, "heavy": false, "kind": "轻", "crit": false, "dir": 1, "at": c.at("hips"), "part": part, "stop": 4, "push": -1.0})


func _hurt(dmg: int = 1) -> void:
	h.safe_t = 0
	h._take_hit(c.position.x, dmg, false, c)


## 第 i 格（从 0 数）她缝的那块，三针都收紧了没有。
func _tight(i: int) -> bool:
	var c: Dictionary = hud.blood._cells[i]
	return c["on"] and c["t"] * c["rate"] >= hud.blood.DROP + hud.blood.PULL * 2 + 4.0


## 血条上还在的是哪几格。
func _whole() -> Array:
	return hud.blood._cells.map(func(x: Dictionary) -> bool: return x["on"])


## 每一块料子图上都有，都在图里头；格子够最多的那一档用。
func _pieces() -> void:
	var need: PackedStringArray = ["fog", "eye", "cross"]
	var cells: int = hud.blood.info["cells"].size()
	for i: int in h.Nums.HP:
		need.append_array(["ink%d" % i, "dry%d" % i])
	for k: int in cells - h.Nums.HP:
		need.append_array(["patch%d" % k, "rest%d" % k, "torn%d" % k, "seam%d0" % k, "seam%d1" % k, "seam%d2" % k])
	for i: int in 4:
		need.append("stitch%d" % i)
	var sheet: Rect2 = Rect2(Vector2.ZERO, hud.blood.SHEET.get_size())
	var lost: Array = Array(need).filter(func(id: String) -> bool:
		var p: Array = hud.blood.info["pieces"].get(id, [0, 0, 0, 0])
		return not sheet.encloses(Rect2(p[0], p[1], p[2], p[3])) or p[2] * p[3] == 0)
	t.ok(lost.is_empty(), "血条和针脚用的料子，图上一块不缺", lost)
	var all: Image = hud.blood.SHEET.get_image()
	all.decompress()
	var bare: Array = ["stitch0", "stitch1", "stitch2", "stitch3", "cross"].filter(func(id: String) -> bool:
		var p: Array = hud.blood.info["pieces"][id]
		var pale: int = 0
		var dark: int = 0
		for y: int in int(p[3]):
			for x: int in int(p[2]):
				var c: Color = all.get_pixel(p[0] + x, p[1] + y)
				pale += int(c.a > 0.9 and c.v > 0.4)
				dark += int(c.a > 0.4 and c.v < 0.1)
		return pale == 0 or dark < pale)
	t.ok(bare.is_empty(), "每一针底下都垫着黑，压在灯的倒影上也断不了", bare)
	t.ok(h.Nums.SHELL.all(func(row: Dictionary) -> bool: return int(row["hp"]) <= cells), "死得最多的那一档，格子也够", cells)


func _quiet() -> void:
	m.home()
	hud.help = true
	hud._met = false
	await t.ticks(30)
	t.ok(not hud.blood.visible and not hud.stitches.visible, "没打起来，血条和针脚都收着")
	await _face()
	t.ok(hud.blood.shown == 1.0 and hud.stitches.shown == 1.0, "一打起来，两样都出来", [hud.blood.shown, hud.stitches.shown])
	t.ok(not hud.help, "按键说明收掉了")
	var bottom: float = hud.size.y - hud.blood.UP - 45.0
	t.ok(bottom > m.cam.unproject_position(h.position).y + 40.0, "两样都在脚底下，不挡人")


func _stitches() -> void:
	await _face()
	var s: Control = hud.stitches
	t.ok(s.left == s.MANY, "开打的时候一针不少", s.left)
	_cut("身子")
	await t.ticks(4)
	t.ok(s.left == s.MANY - 1, "砍一刀拆一针", s.left)
	_cut("身子", 3.0)
	await t.ticks(10)
	t.ok(s.left == s.MANY - 4, "一刀三点血，拆三针", s.left)
	while c.phase == 1:
		_cut("身子")
	await t.ticks(40)
	t.ok(s._turns() == ([12] as Array[int]) and s.left == 12, "打叉的那一针拆掉，正好进后半场", [s._turns(), s.left])
	c.hp = 0.4
	_cut("身子")
	await t.ticks(60)
	t.ok(c.hp == 0.0 and not c.dead() and s.left == 1, "血光了还没斩颈，留着最后一针", s.left)


func _tear() -> void:
	m.deaths = h.Nums.SHELL[2]["from"]
	await _face()
	t.ok(h.hp == 6 and _whole() == [true, true, true, true, true, true], "穿着裹躯，满血六格：三滴墨，三块她缝的", _whole())
	_hurt()
	await t.ticks(3)
	t.ok(_whole() == [true, true, true, true, true, false], "挨一下，从右边撕起", _whole())
	_hurt(3)
	await t.ticks(3)
	t.ok(_whole() == [true, true, false, false, false, false], "撕完她缝的，才洒他自己的墨", _whole())
	m.home()
	await t.ticks(2)
	t.ok(h.hp == 6 and m.deaths == h.Nums.SHELL[2]["from"] and not hud.blood.visible, "按 Z 重来：满血，不算死，当场收掉", [h.hp, m.deaths])
	m.deaths = 0


## Esc 那一页一段一段点过去：当场缝上去给他看，看完收掉。
func _sew() -> void:
	m.home()
	for row: Dictionary in h.Nums.SHELL:
		m.set_deaths(int(row["from"]))
		await t.ticks(80)
		t.ok(h.hp == int(row["hp"]) and _whole().size() == h.hp and not _whole().has(false), "死过 %d 次，%d 格" % [row["from"], row["hp"]], _whole())
		t.ok(hud.blood.visible, "点了就看得到")
	await t.ticks(hud.blood.stay + hud.blood.OUT)
	t.ok(not hud.blood.visible, "看完自己收掉")
	m.set_deaths(0)
	await t.ticks(5)


## 死一次：黑屏里血条还亮着，缝回来，多一块；针脚收掉。换一段壳的那几回多黑一会儿，多的那几块全缝好了才亮；别的时候不多等。
func _death() -> void:
	await _face()
	_hurt(3)
	await t.ticks(m.DIE[0] + m.DIE[1] + 2)
	t.ok(m._black.color.a == 1.0 and hud.blood.shown == 1.0 and not hud.stitches.visible, "全黑的时候，屏幕上只剩血条", [m._black.color.a, hud.blood.shown])
	t.ok(h.dead and _whole() == [true, true, true, true] and not _tight(3), "还没醒，前头的先长回来，多的那块等一等再盖", hud.blood._cells.map(func(c: Dictionary) -> int: return c["t"]))
	await t.ticks(m._sew - hud.blood.REST)
	t.ok(m._black.color.a == 1.0 and h.dead and _tight(3), "多的那块三针都收紧了，还黑着", [m._black.color.a, hud.blood._cells[3]["t"]])
	await t.ticks(60)
	t.ok(m.deaths == 1 and h.hp == 4 and _whole() == [true, true, true, true], "回到门口，血条多了一块", [m.deaths, _whole()])
	await t.ticks(hud.blood.stay + hud.blood.OUT)
	t.ok(not hud.blood.visible, "回来没打起来，又收掉")
	for n: int in [1, 2, 3]:
		var from: int = h.Nums.SHELL[n]["from"]
		m.set_deaths(from - 1)
		await t.ticks(2)
		h.hp = 0
		h._die()
		await t.ticks(m.DIE[0] + m.DIE[1] + m._sew - 1)
		t.ok(m._sew > 0 and m._sew <= 90 and m._black.color.a == 1.0 and range(int(h.Nums.SHELL[n - 1]["hp"]), int(h.Nums.SHELL[n]["hp"])).all(_tight), "换上%s：多的几块全缝好了才亮，最多多黑一秒半" % h.Nums.SHELL[n]["name"], m._sew)
		await t.ticks(m.DIE[2] + m.DIE[3] + 4)
		t.ok(not h.dead and h.hp == h.full and h.full == int(h.Nums.SHELL[n]["hp"]) and m._black.color.a == 0.0, "亮了，满血", [h.hp, h.full])
	m.set_deaths(h.Nums.SHELL[1]["from"])
	await t.ticks(2)
	h.hp = 0
	h._die()
	t.ok(m._sew == 0 and m.falls() < 60, "壳没换，不多等，一秒之内又看得见", m.falls())
	await t.ticks(m.falls() + 4)
	m.deaths = 0


func _win() -> void:
	await _face()
	c.hp = 4.0
	c.executable = true
	c._play("kneel_hold", "kneel_hold")
	await t.ticks(60)
	_cut("颈")
	await t.ticks(30)
	t.ok(c.dead() and hud.stitches.left == 0, "斩了颈，剩下的一口气全拆完", hud.stitches.left)
	await t.ticks(300)
	t.ok(m.won > 0 and not hud.blood.visible and not hud.stitches.visible, "打赢了，都收掉")
	hud.help = false
	t.ok(hud.trying(), "单独试打的，打赢了写用了多久")
	m.args["title"] = ""
	t.ok(not hud.trying(), "从标题进来的，打赢了一个字没有")
	hud.help = true
	t.ok(hud.trying(), "他按 F2 叫回来，照旧写")
	m.args.erase("title")


## 木桩不是对手，不给针脚；练功房和停住的时候什么都不露。
func _others() -> void:
	m.enter_room("grey")
	await t.put(0.0)
	await t.ticks(20)
	t.ok(hud.stitches.foe == null and not hud.stitches.visible, "木桩没有针脚")
	m.lab.toggle()
	await t.ticks(2)
	t.ok(not hud.visible, "练功房开着，这些都让开")
	m.lab.toggle()
	await t.ticks(2)
	t.ok(hud.visible, "关了练功房又回来")
