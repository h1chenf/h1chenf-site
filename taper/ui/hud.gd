extends "res://ui/pen.gd"
## 屏幕左下角：镜头现在是哪一种，按什么出什么。练功房开着、镜头在看景的时候只留第一行。
## 键名从按键表里来，招名从招式表里来，这里不另外抄。

const Keys: GDScript = preload("res://core/keys.gd")
const LEFT: float = 48.0
const SMALL: float = 15.0            ## 窗口拖小了，字在屏幕上也不小于这么多像素

var main: Node3D
var _lines: PackedStringArray = []
var _cut_for: Vector2 = Vector2.ZERO # 上回折行的时候，窗口多宽、字多大


func _draw() -> void:
	var px: int = maxi(21, ceili(SMALL / get_viewport().get_final_transform().get_scale().y))
	if _cut_for != Vector2(size.x, px):
		_cut_for = Vector2(size.x, px)
		_lines = _wrap(_say(), px)
	var y: float = size.y - 92.0
	if not main.lab.on and main.cam.shot != main.cam.WIDE:
		y = size.y - 24.0 - _lines.size() * px * 1.5
		for i: int in _lines.size():
			write(Vector2(LEFT, y + i * px * 1.5), _lines[i], px, DIM)
		y -= px * 2.2
	var x: float = write(Vector2(LEFT, y), "镜头：", px + 5, DIM)
	x = write(Vector2(x, y), main.cam.SHOTS[main.cam.shot]["name"], px + 5)
	write(Vector2(x + 14.0, y + 5.0), "F1 换着看" if main.cam.force == main.cam.PLAY else "F1 按出来的，再按换下一种", px, DIM)


func _say() -> Array[PackedStringArray]:
	var k: Dictionary[String, String] = Keys.names()
	var moves: PackedStringArray = []
	for id: String in main.hero.moves.HOW:
		moves.append("%s %s" % [main.hero.moves.HOW[id].format(k), main.hero.moves.get_move(id)["title"]])
	var skills: PackedStringArray = []
	for id: String in main.hero.moves.SKILLS:
		skills.append("%s %s" % [k[id], main.hero.moves.get_move(id)["title"]])
	return [
		["{left} {right} 走，连按两下跑".format(k), "{jump} 跳".format(k), "{dodge} 闪".format(k), "{parry} 架".format(k), "E 让木桩抡一下"],
		moves, skills,
		["Tab 练功房（慢放、一格一格走）", "Z 摆回原位", "F11 全屏", "Esc 停住"],
	]


## 一组一行，太长就折下去。
func _wrap(groups: Array[PackedStringArray], px: int) -> PackedStringArray:
	var out: PackedStringArray = []
	for g: PackedStringArray in groups:
		var line: String = ""
		for s: String in g:
			var more: String = s if line == "" else line + "　" + s
			if line != "" and wide(more, px) > size.x - LEFT * 2.0:
				out.append(line)
				more = s
			line = more
		out.append(line)
	return out
