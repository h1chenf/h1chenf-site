extends Control
## 台球的字和小图：该打几号、轮到谁、打点盘、蓄力条、提示。只画，不管规则。平时尽量少，头一回打开才把按键摊开。

const Stage: GDScript = preload("res://billiards/look/stage.gd")

const PALE: Color = Color(0.82, 0.80, 0.74)
const DIM: Color = Color(0.52, 0.51, 0.48)
const WARM: Color = Color(0.90, 0.74, 0.46)
const RED: Color = Color(0.78, 0.36, 0.30)

const Menu: GDScript = preload("res://billiards/play/menu.gd")

var font: Font
var view: Dictionary = {}                      # 主场景每帧填的：画什么
var _k: float = 1.0


func _draw() -> void:
	if view.is_empty() or size.y < 200.0:
		return
	_k = size.y / 1080.0
	_score()
	if view.get("keys", false):
		_all_keys()
	_dial()
	_message()
	if view.has("hint"):
		_text(Vector2(size.x * 0.5, size.y - 26 * _k), view.hint, 20, DIM, HORIZONTAL_ALIGNMENT_CENTER)
	if view.has("power"):
		_power(view.power)
	if view.has("frames"):
		_text(Vector2(size.x - 40 * _k, 50 * _k), view.frames, 20, DIM, HORIZONTAL_ALIGNMENT_RIGHT)
	if view.has("gauge"):
		_gauge()


func _text(at: Vector2, s: String, px: float, col: Color, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> void:
	var n: int = int(px * _k)
	var w: float = font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, n).x
	var x: float = at.x - (w * 0.5 if align == HORIZONTAL_ALIGNMENT_CENTER else (w if align == HORIZONTAL_ALIGNMENT_RIGHT else 0.0))
	draw_string(font, Vector2(x + 1.0, at.y + 1.5), s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, Color(0, 0, 0, 0.75 * col.a))
	draw_string(font, Vector2(x, at.y), s, HORIZONTAL_ALIGNMENT_LEFT, -1, n, col)


func _ball(at: Vector2, id: int, r: float, a: float) -> void:
	var c: Color = Stage.PAINT[id]
	draw_circle(at, r, Color(c, a), true, -1.0, true)
	if id == 9:
		for s: float in [-1.0, 1.0]:
			var cap: PackedVector2Array = PackedVector2Array()
			for k: int in 13:
				cap.append(at + Vector2.from_angle(lerpf(0.62, PI - 0.62, k / 12.0)) * r * Vector2(1, s))
			draw_colored_polygon(cap, Color(Stage.PAINT[0], a))
	draw_circle(at, r * 0.56, Color(0.80, 0.77, 0.69, a), true, -1.0, true)
	var n: int = int(r * 0.98)
	var w: float = font.get_string_size(str(id), HORIZONTAL_ALIGNMENT_LEFT, -1, n).x
	draw_string(font, at + Vector2(-w * 0.5, n * 0.36), str(id), HORIZONTAL_ALIGNMENT_LEFT, -1, n, Color(0.07, 0.065, 0.07, a))


func _score() -> void:
	var x: float = 40 * _k
	var y: float = 56 * _k
	_text(Vector2(x, y), view.title, 26, PALE)
	var two: bool = view.players == 2
	if two:
		for p: int in 2:
			var mine: bool = view.turn == p and view.winner < 0
			var at: Vector2 = Vector2(x, y + (42 + 34 * p) * _k)
			if mine:
				draw_circle(at + Vector2(6, -8) * _k, 5 * _k, WARM, true, -1.0, true)
			_text(at + Vector2(24 * _k, 0), "玩家%s" % ["一", "二"][p] + ("  赢 %d 局" % view.wins[p] if view.wins[0] + view.wins[1] > 0 else ""), 22, PALE if mine else DIM)
	var row: float = y + (126 if two else 52) * _k
	if view.next > 0:
		_text(Vector2(x, row), "先碰", 20, DIM)
		_ball(Vector2(x + 72 * _k, row - 7 * _k), view.next, 17 * _k, 1.0)
	# 还剩哪几颗：上边一排小球
	var gap: float = 34 * _k
	for id: int in range(1, 10):
		_ball(Vector2(size.x * 0.5 + (id - 5) * gap, 40 * _k), id, 12.5 * _k, 0.95 if view.on.has(id) else 0.13)


## 右下角：母球的剖面，红点是打点；按住 E 时放大
func _dial() -> void:
	var big: float = view.dial
	var r: float = lerpf(44.0, 120.0, big) * _k
	var at: Vector2 = Vector2(size.x - 74 * _k, size.y - 92 * _k).lerp(Vector2(size.x - 190 * _k, size.y - 230 * _k), big)
	draw_circle(at, r + 3 * _k, Color(0, 0, 0, 0.45), true, -1.0, true)
	draw_circle(at, r, Color(0.50, 0.49, 0.45, 0.90), true, -1.0, true)
	draw_arc(at, r * 0.5, 0, TAU, 48, Color(0.16, 0.15, 0.14, 0.75), 1.2 * _k, true)
	draw_line(at - Vector2(r * 0.5, 0), at + Vector2(r * 0.5, 0), Color(0.16, 0.15, 0.14, 0.5), 1.0 * _k, true)
	draw_line(at - Vector2(0, r * 0.5), at + Vector2(0, r * 0.5), Color(0.16, 0.15, 0.14, 0.5), 1.0 * _k, true)
	var p: Vector2 = Vector2(-view.side, -view.up) * r
	draw_circle(at + p, maxf(r * 0.22, 5 * _k), Color(0.23, 0.29, 0.33, 0.55), true, -1.0, true)
	draw_circle(at + p, maxf(r * 0.055, 2.6 * _k), Color(0.60, 0.16, 0.13), true, -1.0, true)
	if view.tilt > 0.05:
		_text(at + Vector2(0, -r - 14 * _k), "抬尾 %.0f°" % view.tilt, 19, PALE, HORIZONTAL_ALIGNMENT_CENTER)
	if view.has("last_speed"):
		_text(at + Vector2(0, r + 32 * _k), "出杆 %.1f 米/秒" % view.last_speed, 18, DIM, HORIZONTAL_ALIGNMENT_CENTER)


func _message() -> void:
	var a: float = view.say_a
	if a > 0.01:
		_text(Vector2(size.x * 0.5, 118 * _k), view.say, 30, Color(RED if view.say_bad else PALE, a), HORIZONTAL_ALIGNMENT_CENTER)
	if view.toast_a > 0.01:
		_text(Vector2(size.x * 0.5, size.y - 74 * _k), view.toast, 22, Color(WARM, view.toast_a), HORIZONTAL_ALIGNMENT_CENTER)
	if view.winner >= 0:
		_text(Vector2(size.x * 0.5, size.y * 0.30), "玩家%s赢了这一局" % ["一", "二"][view.winner], 46, WARM, HORIZONTAL_ALIGNMENT_CENTER)
		_text(Vector2(size.x * 0.5, size.y * 0.30 + 46 * _k), "点左键再来一局", 24, PALE, HORIZONTAL_ALIGNMENT_CENTER)


func _power(p: float) -> void:
	var w: float = 420 * _k
	var at: Vector2 = Vector2(size.x * 0.5 - w * 0.5, size.y - 128 * _k)
	draw_rect(Rect2(at - Vector2.ONE * 3 * _k, Vector2(w, 12 * _k) + Vector2.ONE * 6 * _k), Color(0, 0, 0, 0.5))
	draw_rect(Rect2(at, Vector2(w, 12 * _k)), Color(0.20, 0.20, 0.205))
	draw_rect(Rect2(at, Vector2(w * p, 12 * _k)), WARM.lerp(RED, smoothstep(0.65, 1.0, p)))


## 量力气：三根柱子，推得越快越高
func _gauge() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.02, 0.02, 0.024, 0.72))
	var hits: PackedFloat64Array = view.gauge[0]
	var mid: Vector2 = size * Vector2(0.5, 0.5)
	_text(mid + Vector2(0, -250 * _k), "先量一下你的力气", 44, PALE, HORIZONTAL_ALIGNMENT_CENTER)
	_text(mid + Vector2(0, -194 * _k), "按住左键，鼠标往后拉，再像开球那样往前猛推一下。推 %d 下" % view.gauge[2], 26, PALE, HORIZONTAL_ALIGNMENT_CENTER)
	_text(mid + Vector2(0, -156 * _k), "每个人的鼠标快慢不一样，量完，你最猛的一推正好是满力开球", 21, DIM, HORIZONTAL_ALIGNMENT_CENTER)
	var top: float = 30000.0
	for h: float in hits:
		top = maxf(top, h)
	top = maxf(top, view.gauge[1])
	for k: int in int(view.gauge[2]):
		var v: float = hits[k] if k < hits.size() else (float(view.gauge[1]) if k == hits.size() else 0.0)
		var at: Vector2 = mid + Vector2((k - 1) * 110.0 - 32.0, 180.0) * _k
		draw_rect(Rect2(at - Vector2(0, 260 * _k), Vector2(64, 260) * _k), Color(1, 1, 1, 0.06))
		var h: float = 260.0 * _k * clampf(v / top, 0.0, 1.0)
		draw_rect(Rect2(at - Vector2(0, h), Vector2(64 * _k, h)), WARM if k < hits.size() else Color(WARM, 0.55))
	_text(mid + Vector2(0, 250 * _k), "Esc 先跳过", 21, DIM, HORIZONTAL_ALIGNMENT_CENTER)


func _all_keys() -> void:
	var how: Array = Menu.HOW
	var line: float = 40 * _k
	var h: float = how.size() * line + 34 * _k
	var at: Vector2 = Vector2(size.x - 716 * _k, size.y - h - 176 * _k)        # 靠右：不挡开球线，也不挡瞄准线
	draw_rect(Rect2(at, Vector2(676 * _k, h)), Color(0.04, 0.041, 0.046, 0.84))
	for k: int in how.size():
		var y: float = at.y + 44 * _k + k * line
		_text(Vector2(at.x + 26 * _k, y), how[k][0], 22, WARM)
		_text(Vector2(at.x + 150 * _k, y), how[k][1], 22, PALE)
