extends "res://ui/pen.gd"
## 屏幕上的字：左上角几滴血，左下角镜头现在是哪一种、按什么出什么。站到看景的地方，按键说明收起来；练功房开着就全收起来。
## 键名从按键表里来，招名从招式表里来，这里不另外抄。

const Keys: GDScript = preload("res://core/keys.gd")
const LEFT: float = 48.0
const SMALL: float = 15.0            ## 窗口拖小了，字在屏幕上也不小于这么多像素

var main: Node3D
var _lines: PackedStringArray = []
var _cut_for: Array = []             # 上回折行的时候：窗口多宽、字多大、在哪间


## 字在屏幕上不小于 SMALL 像素，要写多大。
func least(px: int) -> int:
	return maxi(px, ceili(SMALL / get_viewport().get_final_transform().get_scale().y))


func _draw() -> void:
	var px: int = least(21)
	if _cut_for != [size.x, px, main.room_id]:
		_cut_for = [size.x, px, main.room_id]
		_lines = _wrap(_say(), px)
	if main.lab.on:                          # 练功房要整个屏幕，这里的都收起来
		return
	_blood()
	if main.won > 40:
		_won(px + 9)
	var y: float = size.y - 92.0
	if not main.cam.sight:
		y = size.y - 24.0 - _lines.size() * px * 1.5
		for i: int in _lines.size():
			write(Vector2(LEFT, y + i * px * 1.5), _lines[i], px, DIM)
		y -= px * 2.2
	var x: float = write(Vector2(LEFT, y), "镜头：", px + 5, DIM)
	x = write(Vector2(x, y), main.cam.SHOTS[main.cam.shot]["name"], px + 5)
	x = write(Vector2(x + 14.0, y + 5.0), "F1 换着看" if main.cam.force == main.cam.PLAY else "F1 按出来的，再按换下一种", px, DIM)
	var looks: PackedStringArray = main.room.looks()
	if not looks.is_empty():
		x = write(Vector2(x + 40.0, y), "画法：", px + 5, DIM)
		x = write(Vector2(x, y), looks[main.room.look], px + 5)
		x += 14.0
		for i: int in looks.size():
			x = write(Vector2(x, y + 5.0), "%d %s" % [i + 1, looks[i]], px, DIM) + 14.0


## 还有几滴血：还在的是实的，没了的只剩一圈边。用纸白不用墨黑，黑的叠在黑墙上看着像空的。
func _blood() -> void:
	var r: float = least(21) * 0.62
	for i: int in main.hero.Nums.HP:
		var c: Vector2 = Vector2(LEFT + r + i * r * 3.0, 64.0)
		var drop: PackedVector2Array = [c + Vector2(0.0, -r * 2.1)]
		for k: int in 19:
			drop.append(c + Vector2.from_angle(lerpf(-0.55, PI + 0.55, k / 18.0)) * r)
		if i < main.hero.hp:
			draw_colored_polygon(drop, Color(PAPER, 0.85))
		drop.append(drop[0])
		draw_polyline(drop, Color(PAPER, 0.85 if i < main.hero.hp else 0.4), 2.0, true)


func _won(px: int) -> void:
	var s: int = int(main.tally["ticks"] / 60)
	var line: String = "打赢了　用了 %d 分 %02d 秒，挨了 %d 下　Z 再打一场" % [s / 60, s % 60, main.tally["hurt"]]
	write(Vector2((size.x - wide(line, px)) * 0.5, size.y * 0.16), line, px)


func _say() -> Array[PackedStringArray]:
	var k: Dictionary[String, String] = Keys.names()
	var moves: PackedStringArray = []
	for id: String in main.hero.moves.HOW:
		moves.append("%s %s" % [main.hero.moves.HOW[id].format(k), main.hero.moves.get_move(id)["title"]])
	var skills: PackedStringArray = []
	for id: String in main.hero.moves.SKILLS:
		skills.append("%s %s" % [k[id], main.hero.moves.get_move(id)["title"]])
	var walk: PackedStringArray = ["{left} {right} 走，连按两下跑".format(k), "{jump} 跳".format(k), "{dodge} 闪".format(k), "{parry} 架".format(k)]
	if main.room_id == "grey":
		walk.append("E 让木桩抡一下")
	return [walk, moves, skills, ["Tab 练功房（慢放、一格一格走、看判定框）", "Z 重来", "F11 全屏", "Esc 停住：镜头开关、每招顺不顺手、换一间"]]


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
