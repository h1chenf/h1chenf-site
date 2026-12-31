extends "res://ui/pen.gd"
## 打架的时候屏幕上只有两样：左下角他的血（blood.gd），正中间底下一排针脚，是 BOSS 的命（stitches.gd）。不打就全收掉。
## 不打的时候，还不会的那几样写在脚底下那条黑里（teach.gd）。
## 按键说明是给试玩看的，不算游戏里的：进门的时候在最上面，头一次打起来就收掉，F2 叫回来、再按收掉。从标题进来的一开始就收着。
## 键名从按键表里来，招名从招式表里来，这里不另外抄。

const Keys: GDScript = preload("res://core/keys.gd")
const Blood: GDScript = preload("res://ui/blood.gd")
const Stitches: GDScript = preload("res://ui/stitches.gd")
const Teach: GDScript = preload("res://ui/teach.gd")
const LEFT: float = 48.0
const SMALL: float = 15.0            ## 窗口拖小了，字在屏幕上也不小于这么多像素
const ROOM: int = 30                 ## 笔记本的屏幕点密，缩放多半开到 125%、150%，字跟着大些；大到这儿为止，再大菜单一页排不下
const FLASH: int = 90                ## 闪一下的字亮几格

var main: Node3D
var blood: Blood = Blood.new()
var stitches: Stitches = Stitches.new()
var teach: Teach = Teach.new()
var help: bool = true                ## 按键说明亮着没有
var dense: float = clampf(DisplayServer.screen_get_dpi() / 96.0, 1.0, 2.0)       ## 屏幕缩放开到几倍
var _met: bool = false               # 打起来过没有
var _flash: String = ""               # 正中间闪一下的字：按 B 换成了哪个主角。还亮几格
var _flash_t: int = 0
var _lines: PackedStringArray = []
var _cut_for: Array = []             # 上回折行的时候：窗口多宽、字多大、在哪间、走到哪儿了


func _ready() -> void:
	for c: Control in [teach, stitches, blood]:
		c.main = main
		add_child(c)


## 重来、换一间。mend = 刚死过：血条在黑屏里就亮着，一格一格缝回来。
func reset(mend: bool) -> void:
	stitches.reset()
	blood.reset(mend)
	teach.reset()


## 碎了换一段壳：全黑，只剩血条，先照醒来以后的样子缝。full = 一共几格。
func sew(full: int) -> void:
	stitches.reset()
	blood.sew(full)


## 每个物理帧走一格，慢镜里照原速走。
func step() -> void:
	var busy: bool = not main.hero.dead and main.fighting()
	if busy and not _met:
		_met = true
		help = false
	blood.step(busy)
	stitches.step()
	teach.step(busy)
	_flash_t = maxi(_flash_t - 1, 0)


## 闪一行字，一秒半就没。
func flash(s: String) -> void:
	_flash = s
	_flash_t = FLASH


## 键改了，按键说明重写一遍。
func reword() -> void:
	_cut_for = []


## 字在屏幕上不小于 SMALL 像素，要写多大。
func least(px: int) -> int:
	var per: float = get_viewport().get_final_transform().get_scale().y
	return maxi(maxi(px, ceili(SMALL / per)), mini(ceili(SMALL * dense / per), ROOM))


func _draw() -> void:
	var px: int = least(21)
	var at: String = main.room.place(main.hero.position.x)
	if _cut_for != [size.x, px, main.room_id, at]:
		_cut_for = [size.x, px, main.room_id, at]
		_lines = _wrap(_say(), px)
	var cam: Camera3D = main.cam
	var lines: PackedStringArray = []
	if (help and not cam.sight) or cam.force != cam.PLAY:         # F1 按出来的镜头，得写着是哪一种
		lines.append("镜头：%s　%s" % [cam.SHOTS[cam.shot]["name"], "F1 换着看" if cam.force == cam.PLAY else "F1 按出来的，再按换下一种"])
	if help and not cam.sight:
		lines.append_array(_lines)
	var y: float = 24.0
	if not lines.is_empty():
		draw_rect(Rect2(LEFT - 16.0, y, size.x - (LEFT - 16.0) * 2.0, lines.size() * px * 1.5 + 20.0), PLATE)
		for i: int in lines.size():
			write(Vector2(LEFT, y + 10.0 + i * px * 1.5), lines[i], px, PAPER if i == 0 else DIM)
		y += lines.size() * px * 1.5 + 44.0
	if main.won > 40 and trying():
		_won(px + 9, maxf(size.y * 0.16, y))
	if _flash_t > 0:
		write(Vector2((size.x - wide(_flash, px + 9)) * 0.5, maxf(size.y * 0.08, y)), _flash, px + 9)


## 试玩用的字还写不写。从标题进来的是给玩家的样子，不写，按 F2 才写。
func trying() -> bool:
	return help or not main.args.has("title")


func _won(px: int, y: float) -> void:
	var s: int = int(main.tally["ticks"] / 60)
	var line: String = "打赢了　用了 %d 分 %02d 秒，挨了 %d 下　Z 再打一场" % [s / 60, s % 60, main.tally["hurt"]]
	write(Vector2((size.x - wide(line, px)) * 0.5, y), line, px)


func _say() -> Array[PackedStringArray]:
	var k: Dictionary[String, String] = Keys.names()
	var moves: PackedStringArray = []
	var plain: PackedStringArray = []
	for id: String in main.hero.moves.HOW:
		var title: String = main.hero.moves.get_move(id)["title"]
		if id in main.hero.moves.SLASH:
			plain.append(title)
		else:
			moves.append("%s %s" % [main.hero.moves.HOW[id].format(k), title])
	moves.insert(0, "%s 平砍（%s轮着出）" % [k["attack"], "、".join(plain)])
	var skills: PackedStringArray = []
	for id: String in main.hero.moves.SKILLS:
		skills.append("%s %s" % [k[id], main.hero.moves.get_move(id)["title"]])
	var walk: PackedStringArray = ["{left} {right} 走，连按两下跑".format(k), "{jump} 跳".format(k), "{dodge} 闪".format(k), "{parry} 架".format(k)]
	if main.room_id == "grey":
		walk.append("{use} 让木桩抡一下".format(k))
	if main.room.kept:
		walk.append("{map} 看地图".format(k))
	var here: PackedStringArray = []
	var at: String = main.room.place(main.hero.position.x)
	if at != "":
		here.append("这儿是" + at)
	for s: String in main.room.hint:
		here.append(s.format(k))
	var out: Array[PackedStringArray] = [walk, moves, skills, ["Tab 练功房（慢放、一格一格走、看判定框）", "Z 重来", "B 换着看新老主角", "F11 全屏", "F2 收掉、叫回这几行", "Esc 停住：镜头开关、血条、每招顺不顺手、换一间"]]
	if not here.is_empty():
		out.push_front(here)
	return out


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
