extends CanvasLayer
## 练功房的画面（12-24）：人身上的框、上面那条招式条。画在窗口原尺寸上（screen.gd 那一层），
## 不在 640×360 的画布里：字和线不糊，截图（--capture）里也不会有。
## 每一格是什么由 lab.gd 算好，这里只管画。

const WIND: Color = Color(0.45, 0.60, 0.80)
const HIT: Color = Color(0.93, 0.33, 0.22)
const BETWEEN: Color = Color(0.29, 0.39, 0.53)
const BACK: Color = Color(0.55, 0.54, 0.51)
const GOLD: Color = Color(1.0, 0.80, 0.33)
const SAFE: Color = Color(0.26, 0.68, 0.64)
const PERFECT: Color = Color(0.62, 0.95, 0.88)
const HURT: Color = Color(0.62, 0.42, 0.66)
const FREE: Color = Color(0.55, 0.83, 0.42)
const PLAIN: Color = Color(0.36, 0.37, 0.39)
const INK: Color = Color(0.93, 0.92, 0.88)
const DIM: Color = Color(0.66, 0.66, 0.63)
const PHASE: Array = [PLAIN, WIND, HIT, BETWEEN, BACK, GOLD, SAFE, PERFECT, HURT]       # 顺序 = lab.gd 的 enum
const PHASE_NAME: Array = ["", "前摇", "判定", "两刀之间", "后摇", "架得住", "砍不到你", "砍不到你，擦着刀算完美", "硬直"]
## 框：[线的颜色, 里面填多浓, 说明]
const BOX: Dictionary = {
	"me": [Color(0.45, 0.95, 0.50), 0.0, "你挨打的框"],
	"me_safe": [Color(0.45, 0.95, 0.50, 0.45), 0.0, ""],
	"foe": [Color(0.40, 0.72, 1.0), 0.0, "它挨打的框"],
	"cut": [HIT, 0.13, "你的攻击框"],
	"light": [GOLD, 0.13, "它出手，能架"],
	"heavy": [Color(1.0, 0.25, 0.55), 0.13, "它出手，架不住"],
}
const SPEED: Array = [[1, "1 原速"], [2, "2 半速"], [4, "3 四分之一"], [0, "4 停住"]]

var lab: Node = null
var _c: Control
var _font: SystemFont
var _u: float = 1.0                         # 画面比 1080 高小多少


func _ready() -> void:
	layer = 50
	process_mode = Node.PROCESS_MODE_ALWAYS
	_font = SystemFont.new()
	_font.font_names = PackedStringArray(["Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Zen Hei", "SimHei"])
	_c = Control.new()
	_c.set_anchors_preset(Control.PRESET_FULL_RECT)
	_c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_c.draw.connect(_draw)
	add_child(_c)


func _process(_delta: float) -> void:
	if visible:
		_c.queue_redraw()


# ---------------- 小工具 ----------------

## 画面在窗口里的那块地方。
func _frame() -> Rect2:
	return Rect2(lab.main.view_canvas().get_parent().fit_rect())


## 像素世界的一点 → 窗口上的一点。
func to_window(w: Vector2) -> Vector2:
	var main: Node = lab.main
	var on_canvas: Vector2 = main.room.oil._w2s(w) if main.oil_mode else main.world.position + w
	var f: Rect2 = _frame()
	return f.position + on_canvas / Vector2(main.view_size()) * f.size


func _size(px: float) -> int:
	return maxi(roundi(px * _u), 11)


func _wide(s: String, px: float) -> float:
	return _font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, _size(px)).x


## 写一行字（at = 左上角），返回写到哪儿了。
func _text(at: Vector2, s: String, px: float, c: Color) -> float:
	var n: int = _size(px)
	_c.draw_string(_font, at + Vector2(0.0, _font.get_ascent(n)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, c)
	return at.x + _wide(s, px)


# ---------------- 画 ----------------

func _draw() -> void:
	if lab == null or lab.main.room == null:
		return
	var f: Rect2 = _frame()
	_u = f.size.y / 1080.0
	if lab.main.state == "play":
		_draw_boxes()
	_draw_panel(f)


func _draw_boxes() -> void:
	var w: float = maxf(2.0 * _u, 1.0)
	for b: Array in lab.boxes:
		var st: Array = BOX[b[0]]
		var a: Vector2 = to_window((b[1] as Rect2).position)
		var r: Rect2 = Rect2(a, to_window((b[1] as Rect2).end) - a)
		if float(st[1]) > 0.0:
			_c.draw_rect(r, Color(st[0], st[1]))
		_c.draw_rect(r, st[0], false, w)
	if not lab.blade.is_empty():
		_c.draw_line(to_window(lab.blade[0]), to_window(lab.blade[1]), HIT, w * 1.5, true)


func _draw_panel(f: Rect2) -> void:
	var x0: float = f.position.x + 40.0 * _u
	var x1: float = f.end.x - 40.0 * _u
	var y: float = f.position.y + 28.0 * _u
	var pad: float = 16.0 * _u
	# 高矮固定：一招接一招的时候底板不跳
	var lines: float = 40.0 + 58.0 + 62.0 + 28.0 * float(lab.KEEP - 1) + 26.0
	var plate: Color = Color(0.04, 0.045, 0.055, 0.74)
	_c.draw_rect(Rect2(x0 - pad, y - pad, x1 - x0 + pad * 2.0, lines * _u + pad * 2.0), plate)

	# 第一行：现在多快，有哪些键（最左边让给血）
	var x: float = _text(Vector2(x0 + 126.0 * _u, y), "练功房", 22, INK) + 24.0 * _u
	for s: Array in SPEED:
		var here: bool = lab.speed == int(s[0])
		if here:
			_c.draw_rect(Rect2(x - 8.0 * _u, y - 2.0 * _u, _wide(s[1], 22) + 16.0 * _u, 32.0 * _u), Color(INK, 0.9))
		x = _text(Vector2(x, y), s[1], 22, Color(0.05, 0.05, 0.06) if here else DIM) + 24.0 * _u
	var keys: String = "句号键 走一格（按住连走）　T %s　E %s　Z 摆回原位　Tab 关" % ["换对手" if lab.foe != null else "找个对手", "让它站着" if lab.fight else "让它出手"]
	_text(Vector2(maxf(x, x1 - _wide(keys, 20)), y), keys, 20, DIM)
	y += 40.0 * _u

	# 第二行：第几格、哪一段
	var r: Dictionary = lab.rows[0] if not lab.rows.is_empty() else {}
	var live: bool = not r.is_empty() and bool(r["live"])
	if live:
		var k: int = r["ph"][mini(int(r["at"]), int(r["total"]) - 1)]
		x = _text(Vector2(x0, y), "%s　第 %d / %d 格" % [r["name"], int(r["at"]) + 1, int(r["total"])], 38, INK) + 28.0 * _u
		x = _text(Vector2(x, y), PHASE_NAME[k], 38, PHASE[k]) + 28.0 * _u
		if str(r["pic"]) != "":
			x = _text(Vector2(x, y + 14.0 * _u), r["pic"], 22, DIM) + 28.0 * _u
	else:
		x = _text(Vector2(x0, y), lab.line if lab.line != "" else "　", 38, INK) + 28.0 * _u
	for t: String in lab.tags:
		x = _text(Vector2(x, y + 14.0 * _u), t, 22, GOLD) + 28.0 * _u
	y += 58.0 * _u

	# 招式条：现在这一招画大的，前面两招画小的
	var label_w: float = 210.0 * _u
	var cell: float = 16.0 * _u
	for q: Dictionary in lab.rows + ([lab.foe_row] if not lab.foe_row.is_empty() else []):
		if int(q["total"]) > 0:
			cell = minf(cell, (x1 - x0 - label_w) / float(q["total"]))
	if r.is_empty():
		_text(Vector2(x0, y + 8.0 * _u), "出一招，这里就会把它一格一格排开", 22, DIM)
	else:
		_text(Vector2(x0, y), str(r["name"]), 24, INK if live else DIM)
		_bar(Vector2(x0 + label_w, y), r, cell, 28.0 * _u, live, true)
	y += 62.0 * _u
	for i: int in range(1, lab.rows.size()):
		var q: Dictionary = lab.rows[i]
		_text(Vector2(x0, y - 4.0 * _u), "%s 到第 %d 格" % [q["name"], int(q["at"]) + 1], 18, DIM)
		_bar(Vector2(x0 + label_w, y), q, cell, 12.0 * _u, false, false)
		y += 28.0 * _u
	y += 28.0 * _u * float(lab.KEEP - maxi(lab.rows.size(), 1))
	if not lab.foe_row.is_empty():
		var q: Dictionary = lab.foe_row
		_text(Vector2(x0, y), "%s　%s" % [q["name"], q["what"]], 20, INK)
		if int(q["total"]) > 0:
			_bar(Vector2(x0 + label_w, y + 5.0 * _u), q, cell, 14.0 * _u, true, false)

	# 下面贴着画面底：现在按什么有用、颜色是什么意思。放在脚下那块石头上，不挡人
	y = f.end.y - 78.0 * _u
	_c.draw_rect(Rect2(x0 - pad, y - pad * 0.5, x1 - x0 + pad * 2.0, 78.0 * _u), plate)
	x = _text(Vector2(x0, y), "这一格能按：", 22, DIM) + 6.0 * _u
	for c: Array in lab.can:
		var s: String = "%s %s" % [c[0], c[1]]
		if bool(c[2]):
			_c.draw_rect(Rect2(x - 6.0 * _u, y - 1.0 * _u, _wide(s, 22) + 12.0 * _u, 30.0 * _u), Color(FREE, 0.22))
		x = _text(Vector2(x, y), s, 22, FREE if bool(c[2]) else Color(DIM, 0.45)) + 24.0 * _u
	y += 36.0 * _u

	# 颜色说明
	x = x0
	for g: Array in [[WIND, "前摇"], [HIT, "判定"], [BETWEEN, "两刀之间"], [BACK, "后摇"], [FREE, "底下绿线：能断（细的只能接下一刀）"]]:
		_c.draw_rect(Rect2(x, y + 5.0 * _u, 14.0 * _u, 14.0 * _u), g[0])
		x = _text(Vector2(x + 20.0 * _u, y), g[1], 18, DIM) + 18.0 * _u
	x += 14.0 * _u
	for b: String in BOX:
		if str(BOX[b][2]) == "":
			continue
		_c.draw_rect(Rect2(x, y + 5.0 * _u, 14.0 * _u, 14.0 * _u), BOX[b][0], false, maxf(2.0 * _u, 1.0))
		x = _text(Vector2(x + 20.0 * _u, y), BOX[b][2], 18, DIM) + 18.0 * _u


## 一招排成一条，一格就是 1/60 秒。放过的亮，没放到的暗，白框是现在这一格；小三角 = 这一格砍中（架住）了。
func _bar(at: Vector2, r: Dictionary, cell: float, h: float, live: bool, big: bool) -> void:
	var ph: PackedByteArray = r["ph"]
	var free: PackedByteArray = r.get("free", PackedByteArray())
	var now: int = int(r["at"])
	var gap: float = 1.0 if cell > 5.0 else 0.0
	for i: int in range(ph.size()):
		var c: Color = PHASE[ph[i]]
		_c.draw_rect(Rect2(at.x + cell * i, at.y, cell - gap, h), Color(c, 1.0 if i <= now else 0.32))
		if big and i < free.size() and free[i] > 0:
			_c.draw_rect(Rect2(at.x + cell * i, at.y + h + 2.0 * _u, cell, (6.0 if free[i] == 2 else 2.5) * _u), FREE)
		if big and (i + 1) % 10 == 0:
			var s: String = str(i + 1)
			_text(Vector2(at.x + cell * (i + 0.5) - _wide(s, 16) * 0.5, at.y + h + 9.0 * _u), s, 16, DIM)
	for i: int in r.get("hits", []):
		var m: Vector2 = Vector2(at.x + cell * (i + 0.5), at.y + 1.0)
		var t: float = (8.0 if big else 5.0) * _u
		_c.draw_colored_polygon(PackedVector2Array([m, m + Vector2(-t, -t * 1.3), m + Vector2(t, -t * 1.3)]), INK)
	if live and ph.size() > 0:
		_c.draw_rect(Rect2(at.x + cell * now - 1.0, at.y - 2.0, cell + 1.0, h + 4.0), Color.WHITE, false, maxf(2.0 * _u, 1.0))
