extends "res://ui/pen.gd"
## 练功房：慢放、一格一格走、判定框、自己和对手的招各走到第几格。从旧试玩版的 lab/ 搬来。Tab 开关。
##   1 原速　2 半速　3 四分之一　4 停住　句号键 走一格（按住连着走）
## 慢放不是把每一格切碎，是一格一格照原样放、隔几个物理帧才放一格：慢着看到的每一格和原速打的时候是同一格。
## 游戏每一格本来就由 main 一步步叫，这里只管回答“这个物理帧走不走”。
## 屏幕上的“第几格”从 1 数起；代码和数据里从 0 数起，差 1。

const SPEED: Array[Array] = [[1, "1 原速"], [2, "2 半速"], [4, "3 四分之一"], [0, "4 停住"]]
const KEEP: int = 3                          ## 最近几个动作留在屏幕上
enum { PLAIN, WIND, HIT, BETWEEN, BACK, GUARD, SAFE, PERFECT, STUN }
const SAY: PackedStringArray = ["", "前摇", "判定", "两刀之间", "后摇", "架得住", "砍不到你", "砍不到你，擦着刀算完美", "硬直"]
# 灰模里只有这块仪表有颜色：它是给调手感看的，不是游戏画面
const INK: Array[Color] = [Color(0.36, 0.37, 0.39), Color(0.45, 0.60, 0.80), Color(0.93, 0.33, 0.22), Color(0.29, 0.39, 0.53),
	Color(0.55, 0.54, 0.51), Color(1.0, 0.80, 0.33), Color(0.26, 0.68, 0.64), Color(0.62, 0.95, 0.88), Color(0.62, 0.42, 0.66)]
const FREE: Color = Color(0.55, 0.83, 0.42)
const THEM: Color = Color(0.40, 0.72, 1.0)

var main: Node3D
var on: bool = false
var speed: int = 1                           ## 每几个物理帧走一格；0 = 停住
var steps: int = 0                           ## 停住的时候还要走几格
var rows: Array[Dictionary] = []             ## 最近的动作，最新的在最前：{key, name, total, ph, free, at, hits, live}
var _beat: int = 0
var _k: float = 1.0                          # 窗口拖小了，字放大几倍


func _ready() -> void:
	visible = false


func toggle() -> void:
	on = not on
	visible = on
	speed = 1
	steps = 0
	rows.clear()


## 这个物理帧，游戏走不走一格。
func go() -> bool:
	if not on or speed == 1:
		return true
	if speed == 0:
		if steps <= 0:
			return false
		steps -= 1
		return true
	_beat += 1
	if _beat < speed:
		return false
	_beat = 0
	return true


func key(k: InputEventKey) -> bool:
	if k.physical_keycode == KEY_TAB and not k.echo:
		toggle()
		return true
	if not on:
		return false
	match k.physical_keycode:
		KEY_1:
			speed = 1
		KEY_2:
			speed = 2
		KEY_3:
			speed = 4
		KEY_4:
			speed = 0
		KEY_PERIOD:
			speed = 0
			steps += 1
		_:
			return false
	return true


# ---------------- 认出这一格 ----------------

## 游戏走完一格，看看主角在做什么。阶段都从 hero 真正在用的数里算，不另外抄一份。
func watch() -> void:
	if not on:
		return
	var h: CharacterBody3D = main.hero
	var now: Dictionary = {}
	if not h.mv.is_empty():
		now = _row("%s%s" % [h.mv["id"], h._caught], h.mv["title"], h._end(), h.mt)
		if now["new"]:
			_paint(h, now)
	elif h.dodge_t >= 0:
		now = _row("dodge", "影穿", h.Nums.DODGE_TICKS, h.dodge_t)
		for i: int in now["total"]:
			now["ph"][i] = PERFECT if i < h.Nums.PERFECT else SAFE
	elif h.hurt_t > 0:
		now = _row("hurt", "挨打", h.Nums.HURT_TICKS, h.Nums.HURT_TICKS - h.hurt_t)
		(now["ph"] as Array).fill(STUN)
	elif h.parry_pose > 0:
		now = _row("parry", "架刀", h.Nums.PARRY_POSE, h.parry_n)
		for i: int in now["total"]:
			now["ph"][i] = GUARD if i < int(h.shell["open"]) else BACK
	else:
		for r: Dictionary in rows:
			r["live"] = false
	if h.hits_log.size() > 0 and h.hits_log.back() != _last_hit():
		_note_hit(h.hits_log.back())
	queue_redraw()


var _hit_seen: Array = []


func _last_hit() -> Array:
	return _hit_seen


func _note_hit(x: Array) -> void:
	_hit_seen = x
	for r: Dictionary in rows:
		if String(r["key"]).begins_with(x[0]):
			if not int(x[1]) in (r["hits"] as Array):
				r["hits"].append(int(x[1]))
			return


func _row(id: String, name_: String, total: int, at: int) -> Dictionary:
	at = clampi(at, 0, total - 1)
	if not rows.is_empty() and rows[0]["live"] and rows[0]["key"] == id and at >= int(rows[0]["at"]):
		rows[0]["at"] = at
		rows[0]["new"] = false
		return rows[0]
	for r: Dictionary in rows:
		r["live"] = false
	var ph: Array[int] = []
	ph.resize(total)
	var free: Array[int] = []
	free.resize(total)
	rows.push_front({"key": id, "name": name_, "total": total, "ph": ph, "free": free, "at": at, "hits": [], "live": true, "new": true})
	if rows.size() > KEEP:
		rows.resize(KEEP)
	return rows[0]


func _paint(h: CharacterBody3D, r: Dictionary) -> void:
	var m: Dictionary = h.mv
	var hs: Array = m["hits"]
	var first: int = int(hs[0]["t"])
	var last: int = h._last_cut(m)
	var waiting: bool = m.has("guard") and not h._caught
	for t: int in r["total"]:
		var k: int = WIND if t < first else (BACK if t > last else BETWEEN)
		for x: Dictionary in hs:
			if t >= int(x["t"]) and t < int(x["t"]) + int(x["n"]):
				k = HIT
		if waiting:
			k = GUARD if t >= int(m["guard"]["from"]) and t < int(m["guard"]["to"]) else (WIND if t < int(m["guard"]["from"]) else BACK)
		r["ph"][t] = k
		r["free"][t] = 2 if t >= h._free() and not m["air"] else int(m.has("chain") and t >= int(m["chain"]))


# ---------------- 画 ----------------

func _px(p: Vector2) -> Vector2:
	return main.cam.unproject_position(Vector3(p.x, p.y, 0.0))


func _box(r: Rect2, c: Color, fill: float = 0.0) -> void:
	if not r.has_area():
		return
	var a: Vector2 = _px(Vector2(r.position.x, r.end.y))
	var b: Rect2 = Rect2(a, _px(Vector2(r.end.x, r.position.y)) - a)
	if fill > 0.0:
		draw_rect(b, Color(c, fill))
	draw_rect(b, c, false, 2.0)


func _draw() -> void:
	_k = maxf(1.0, main.hud.SMALL / (19.0 * get_viewport().get_final_transform().get_scale().y))
	var h: CharacterBody3D = main.hero
	_box(h.hurt_rect(), Color(0.45, 0.95, 0.50, 0.45 if h.safe() else 1.0))
	_box(h.cut_rect(), INK[HIT], 0.16)
	var foe: Dictionary = {}
	for f: Node3D in main.foes():
		var parts: Dictionary[String, Rect2] = f.hurts()
		for part: String in parts:
			_box(parts[part], THEM)
			if parts.size() > 1:
				_name(parts[part], part)
		for a: Dictionary in f.attacks():
			_box(a["rect"], INK[HIT] if a["heavy"] else INK[GUARD], 0.16)
		if foe.is_empty():
			foe = f.bar()
	_mine(h)
	var top: float = _legend()
	if not foe.is_empty():
		_foe_row(foe, top - 128.0 * _k)      # 对手那一排放在底下的黑地里：放上面会盖住檐上的鹤


## 这一块叫什么。框太小，写在里面会糊成一团，就写到框上面去。
func _name(r: Rect2, part: String) -> void:
	var a: Vector2 = _px(Vector2(r.position.x, r.end.y))
	var small: bool = _px(Vector2(r.end.x, r.position.y)).y - a.y < 40.0 * _k
	write(a + (Vector2(0.0, -25.0 * _k) if small else Vector2(4.0, 2.0)), part, _z(18), THEM)


## 字号、间距跟着窗口放大：19 号字在屏幕上不小于 15 个像素。
func _z(px: float) -> int:
	return roundi(px * _k)


## 上面那一块：快慢、怎么按、自己这一招和前两个动作。
func _mine(h: CharacterBody3D) -> void:
	var w: float = size.x
	draw_rect(Rect2(32, 24, w - 64, 214.0 * _k), PLATE)
	var y: float = 24.0 + 12.0 * _k
	var x: float = write(Vector2(56, y), "练功房", _z(24)) + 28.0
	for s: Array in SPEED:
		var here: bool = speed == int(s[0])
		if here:
			draw_rect(Rect2(x - 8, y, wide(s[1], _z(22)) + 16, 32.0 * _k), PAPER)
		x = write(Vector2(x, y + 1), s[1], _z(22), Color(0.05, 0.05, 0.06) if here else DIM) + 24.0
	var keys: String = "句号键 走一格（按住连走）　Z 重来　Tab 关"
	write(Vector2(w - 56 - wide(keys, _z(20)), y + 2), keys, _z(20), DIM)
	y += 42.0 * _k
	if rows.is_empty():
		write(Vector2(56, y + 6), "出一招，这里就会把它一格一格排开", _z(24), DIM)
		return
	var r: Dictionary = rows[0]
	x = write(Vector2(56, y), r["name"], _z(32), PAPER if r["live"] else DIM) + 26.0
	x = write(Vector2(x, y), "第 %d / %d 格" % [int(r["at"]) + 1, int(r["total"])], _z(32), PAPER if r["live"] else DIM) + 26.0
	if r["live"]:
		x = write(Vector2(x, y), SAY[r["ph"][int(r["at"])]], _z(32), INK[r["ph"][int(r["at"])]]) + 26.0
	if h.stop > 0:
		write(Vector2(x, y + 8.0 * _k), "砍中顿住，还剩 %d 格" % h.stop, _z(22), INK[GUARD])
	var left: float = 56.0 + 110.0 * _k
	var cell: float = 16.0
	for q: Dictionary in rows:
		cell = minf(cell, (w - 56.0 - left) / float(q["total"]))
	_bar(Vector2(left, y + 46.0 * _k), r, cell, 26.0 * _k, true)
	for i: int in range(1, rows.size()):
		var line: float = y + (104.0 + (i - 1) * 27.0) * _k
		write(Vector2(56, line - 5.0 * _k), rows[i]["name"], _z(19), DIM)
		_bar(Vector2(left, line), rows[i], cell, 12.0 * _k, false)


## 最底下：哪个颜色是什么意思。一行放不下就折行。返回这一块的顶在哪。
func _legend() -> float:
	var items: Array[Array] = []             # 颜色、画成什么（实的、空的、三角）、什么意思
	for i: int in [WIND, HIT, BETWEEN, BACK, GUARD, SAFE]:
		items.append([INK[i], "实", SAY[i]])
	items.append([Color(0.45, 0.95, 0.5), "空", "你挨打的框"])
	items.append([THEM, "空", "对手挨打的框"])
	items.append([FREE, "实", "能断（细的只能接下一刀）"])
	items.append([PAPER, "三角", "砍中"])
	var at: Array[Vector2] = []
	var x: float = 56.0
	var line: int = 0
	for q: Array in items:
		var long: float = 22.0 * _k + wide(q[2], _z(19))
		if x > 56.0 and x + long > size.x - 56.0:
			x = 56.0
			line += 1
		at.append(Vector2(x, line * 30.0 * _k))
		x += long + 20.0
	var top: float = size.y - 24.0 - (line * 30.0 + 40.0) * _k
	draw_rect(Rect2(32, top, size.x - 64, (line * 30.0 + 40.0) * _k), PLATE)
	for i: int in items.size():
		var p: Vector2 = Vector2(at[i].x, at[i].y + top + 8.0 * _k)
		var r: Rect2 = Rect2(p + Vector2(0.0, 4.0 * _k), Vector2.ONE * 16.0 * _k)
		if items[i][1] == "三角":
			draw_colored_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), Vector2(r.get_center().x, r.end.y)]), items[i][0])
		elif items[i][1] == "实":
			draw_rect(r, items[i][0])
		else:
			draw_rect(r, items[i][0], false, 2.0)
		write(p + Vector2(22.0 * _k, 0.0), items[i][2], _z(19), DIM)
	return top


## 对手这会儿在做什么：名字、第几格、砍不砍得到人，再排成一条。金的那几格架得住，红的架不住。
func _foe_row(b: Dictionary, y: float) -> void:
	draw_rect(Rect2(32, y, size.x - 64, 122.0 * _k), PLATE)
	y += 8.0 * _k
	var ph: Array[int] = []
	ph.resize(int(b["total"]))
	var hs: Array = b["hits"]
	for t: int in ph.size():
		if hs.is_empty():
			continue
		var last: Array = hs.reduce(func(m: Array, x: Array) -> Array: return x if int(x[0]) + int(x[1]) > int(m[0]) + int(m[1]) else m)
		ph[t] = WIND if t < int(hs[0][0]) else (BACK if t >= int(last[0]) + int(last[1]) else BETWEEN)
		for x: Array in hs:
			if t >= int(x[0]) and t < int(x[0]) + int(x[1]):
				ph[t] = HIT if x[2] else GUARD
	var at: int = clampi(int(b["at"]), 0, ph.size() - 1)
	var x: float = write(Vector2(56, y), "对手：" + str(b["name"]), _z(28)) + 22.0
	x = write(Vector2(x, y), "第 %d / %d 格" % [at + 1, ph.size()], _z(28)) + 22.0
	if not hs.is_empty():
		x = write(Vector2(x, y), {WIND: "前摇", BACK: "后摇", BETWEEN: "两下之间", GUARD: "判定，架得住", HIT: "判定，架不住"}[ph[at]], _z(28), INK[ph[at]]) + 22.0
	write(Vector2(x, y + 7.0 * _k), str(b.get("note", "")), _z(20), DIM)
	var free: Array[int] = []
	free.resize(ph.size())
	var left: float = 56.0 + 110.0 * _k
	_bar(Vector2(left, y + 46.0 * _k), {"total": ph.size(), "ph": ph, "free": free, "at": at, "hits": [], "live": true},
		minf(16.0, (size.x - 56.0 - left) / ph.size()), 26.0 * _k, true)


## 一招排成一条，一格就是 1/60 秒。放过的亮，没放到的暗，白框是现在这一格；小三角 = 这一格砍中了。
func _bar(at: Vector2, r: Dictionary, cell: float, tall: float, big: bool) -> void:
	var gap: float = 1.0 if cell > 5.0 else 0.0
	var every: int = 10                      # 每几格写一个数：排得太长，十格一个会叠在一起
	while cell * every < wide("000", _z(16)) * 1.3:
		every *= 2
	for i: int in int(r["total"]):
		draw_rect(Rect2(at.x + cell * i, at.y, cell - gap, tall), Color(INK[r["ph"][i]], 1.0 if i <= int(r["at"]) else 0.32))
		if big and r["free"][i] > 0:
			draw_rect(Rect2(at.x + cell * i, at.y + tall + 2, cell, 6.0 if r["free"][i] == 2 else 2.5), FREE)
		if big and (i + 1) % every == 0:
			var s: String = str(i + 1)
			write(Vector2(at.x + cell * (i + 0.5) - wide(s, _z(16)) * 0.5, at.y + tall + 6), s, _z(16), DIM)
	for i: int in r["hits"]:
		var m: Vector2 = Vector2(at.x + cell * (i + 0.5), at.y + 1)
		var t: float = 8.0 if big else 5.0
		draw_colored_polygon(PackedVector2Array([m, m + Vector2(-t, -t * 1.3), m + Vector2(t, -t * 1.3)]), PAPER)
	if r["live"]:
		draw_rect(Rect2(at.x + cell * int(r["at"]) - 1, at.y - 2, cell + 1, tall + 4), Color.WHITE, false, 2.0)
