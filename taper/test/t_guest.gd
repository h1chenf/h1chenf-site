extends RefCounted
## 给没玩过的人试：存档、设置另放一处，用户自己的一个字节不动；试玩用的键都不管用，停住那页没有开关；标题上写明了要记；流水记得对，写得出来。
## 打成包发给别人的那一种：关了再开还是同一个人，接着玩。

const Guest: GDScript = preload("res://core/guest.gd")
const Save: GDScript = preload("res://core/save.gd")
const Settings: GDScript = preload("res://core/settings.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const Page: GDScript = preload("res://ui/page.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const HIS: String = "user://自检别人/用户的"
const ROOT: String = "user://自检别人/试的"
const PACK: String = "user://自检别人/包旁边"

var t: Node
var m: Node3D
var g: Node


func run(test: Node) -> void:
	t = test
	m = t.main
	_wipe("user://自检别人")
	var big: Vector2i = m.get_window().size
	m.get_window().size = Vector2i(1920, 1080)
	var was: String = Save.keep_in(HIS)
	var kept: bool = m.picks.keep
	var count: Dictionary = m.picks.count.duplicate()
	var his: PackedStringArray = _his()
	_begin()
	await _title()
	await _dead_keys()
	await _play()
	await _end()
	await _packed()
	t.ok(_his() == his, "用户自己的档、设置，一个字节没动", _his())
	m.guest = null
	m.args.erase("title")
	m.picks.keep = kept
	m.picks.count.assign(count)
	Save.keep_in(was)
	Keys.reset()
	m.settings = Settings.new()
	m.settings.on = false
	m.save = Save.new()
	m.save.on = false
	m._slot = 0
	m.deaths = 0
	m._beaten.clear()
	m.title.close()
	m.pause.close()
	m.get_window().size = big
	_wipe("user://自检别人")
	m.enter_room("grey")
	await t.put(0.0)


## 用户自己的：一个走过的档，改过的设置。
func _his() -> PackedStringArray:
	if not DirAccess.dir_exists_absolute(HIS):
		var s: Save = Save.new()
		s.path = Save.file(1)
		s.deaths = 7
		s.rest("yakou")
		var f: FileAccess = FileAccess.open(HIS + "/settings.json", FileAccess.WRITE)
		f.store_string('{"v": 1, "loud": 3, "slot": 1}')
		f.close()
	var out: PackedStringArray = []
	for n: String in DirAccess.get_files_at(HIS):
		out.append("%s %s %d" % [n, FileAccess.get_md5(HIS.path_join(n)), FileAccess.get_modified_time(HIS.path_join(n))])
	return out


func _begin() -> void:
	m.settings = Settings.new()
	m.settings.path = HIS + "/settings.json"
	g = Guest.new()
	g.begin(m, true, ROOT)
	m.guest = g
	t.ok(g.home.begins_with(ROOT + "/") and Save.dir == g.home and m.settings.path.begins_with(g.home), "存档、设置都换到他自己的文件夹", [g.home, Save.dir, m.settings.path])
	var next: Node = Guest.new()
	next.begin(m, true, ROOT)
	t.ok(next.home != g.home and DirAccess.dir_exists_absolute(next.home), "下一个人又是一个新的文件夹", next.home)
	next.free()
	Save.keep_in(g.home)
	m.settings.path = g.home + "/settings.json"
	m.settings.fetch()
	m.save.on = true
	m._slot = 0
	m.picks.count["打赢"] = 5
	g.start()
	m.take_slot(m.settings.slot, false)
	m.hud.help = not m.args.has("title")
	m.to_title()
	t.ok(m.settings.loud == Settings.FULL and m.save.fresh() and m.deaths == 0, "音量是原来的，档是空的", [m.settings.loud, m.save.deaths])
	t.ok(not m.picks.keep and m.picks.count.is_empty(), "次数从零数，不写进用户挑的那一份")


## 标题上那句话：写明了要记，不出屏幕、不压着菜单、够大，每个字字体里都有。
func _title() -> void:
	await _tells(g.TELL, "标题上写着会记什么")
	g.loose = true
	await _tells(g.LOOSE, "没解压就打开的，标题上换成提醒他先解压")
	g.loose = false
	m.title.open()
	await t.ticks(2)
	t.ok(m.title._first.text == "开始", "空的档，写的是开始", m.title._first.text)
	var his: String = "C:\\Users\\某人\\AppData\\Local\\Temp"
	var zipped: Array = [[his + "\\Temp1_烛城_第一章试玩.zip\\烛城\\烛城.exe", his], ["C:/Users/某人/AppData/Local/Temp/Rar$EXa12.34/烛城/烛城.exe", "C:\\Users\\MOURE~1\\AppData\\Local\\Temp"], ["D:/临时/7zO4C2/烛城.exe", "D:\\临时\\"]]
	var fine: Array = [["C:/Users/某人/Desktop/烛城/烛城.exe", his], ["D:/temp/烛城/烛城.exe", his], ["D:/临时的/烛城/烛城.exe", "D:\\临时"], ["E:/烛城/烛城.exe", ""]]
	t.ok(zipped.all(func(a: Array) -> bool: return Guest.fleeting(a[0], a[1])) and not fine.any(func(a: Array) -> bool: return Guest.fleeting(a[0], a[1])), "在压缩包里直接双击的认得出来，解压好了的不误报")


func _tells(words: String, what: String) -> void:
	for w: Vector2i in [Vector2i(960, 540), Vector2i(900, 700), Vector2i(2560, 1080), Vector2i(1920, 1080)]:
		m.get_window().size = w
		await t.ticks(2)
		m.title.open()
		await t.get_tree().process_frame
		await t.get_tree().process_frame
		var all: Array[Node] = m.title.find_children("*", "Label", true, false).filter(func(l: Label) -> bool: return l.text == words)
		var r: Rect2 = all[0].get_global_rect() if all.size() == 1 else Rect2()
		var hit: bool = m.title._spots().any(func(c: Control) -> bool: return c.get_global_rect().intersects(r))
		var px: float = m.hud.least(20) * m.get_viewport().get_final_transform().get_scale().y
		t.ok(all.size() == 1 and Rect2(Vector2.ZERO, m.hud.size).encloses(r) and not hit and px >= 14.9, "窗口 %d×%d，%s" % [w.x, w.y, what], [r, hit, px])
	var lack: Array = Array(words.split("")).filter(func(c: String) -> bool: return not Page.SONG.has_char(c.unicode_at(0)))
	t.ok(lack.is_empty(), "那句话每个字字体里都有", lack)


func _press(k: Key) -> void:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = k
	e.pressed = true
	g._input(e)
	m._unhandled_input(e)


## 试玩用的键都不管用，记成按了没用的键；Esc 照样停住，停住那页只有菜单。
func _dead_keys() -> void:
	m.title.close()
	var h: CharacterBody3D = m.hero
	h.hp = 1
	var was: Array = [m.lab.on, m.cam.force, m.hud.help, h.hp, h.figure.now if "now" in h.figure else 0]
	for k: Key in [KEY_TAB, KEY_F1, KEY_F2, KEY_B, KEY_Z, KEY_Z, KEY_J, KEY_SPACE]:
		_press(k)
	t.ok([m.lab.on, m.cam.force, m.hud.help, h.hp, h.figure.now if "now" in h.figure else 0] == was, "Tab、F1、F2、B、Z 都不管用", was)
	t.ok(g._lost == {"Tab": 1, "F1": 1, "F2": 1, "B": 1, "Z": 2} and not m.hud.trying(), "没用的键数着，有用的不数", g._lost)
	h.hp = h.full
	await t.ticks(h.pad.SETTLE + 2)
	var hop: InputEventKey = InputEventKey.new()
	hop.physical_keycode = KEY_SPACE
	hop.ctrl_pressed = true
	m._input(hop)
	t.ok(g._taken == {"Ctrl 加空格": 1} and "没传过来（多半是输入法拿去切中英文了），游戏自己补上了：Ctrl 加空格 1 下" in g.text(), "输入法拿走了几下，也记", g._taken)
	h.pad.clear()
	m.wary = true
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await t.ticks(130)
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	await t.ticks(2)
	m.wary = false
	t.ok(_said("切到别的窗口 2 秒") and g._stay < 60, "切出去的那一会儿单记，不算他站在那儿发呆", [g.told, g._stay])
	_press(KEY_ESCAPE)
	var says: Array = m.pause._spots().map(func(c: Control) -> String: return c.text)
	t.ok(m.pause.visible and says == ["接着玩（Esc）", "设置", "回标题", "退出"], "停住那页只有菜单", says)
	m._menu()


func _log() -> String:
	return FileAccess.get_file_as_string(g.home.path_join(g.txt))


func _said(what: String) -> bool:
	return g.told.any(func(a: Array) -> bool: return what in a[2])


## 走一段：醒来、卡住、点灯、歇脚、打起来、碎了，都记得对。
func _play() -> void:
	var h: CharacterBody3D = m.hero
	await t.tap("use")
	await t.ticks(g.STUCK * 60 + 30)
	t.ok(g._dud == {"在修锁铺按“点灯、歇脚”": 1}, "旁边没有灯，按了没反应，记一笔", g._dud)
	t.ok(_said("在修锁铺醒来") and _said("看标题"), "记了在哪儿醒来、标题看了多久", g.told)
	m.enter_room("village")
	await t.ticks(2)
	t.ok(_said("在修锁铺（地图上") and g._stops.size() == 1, "站着不动二十秒往上，走开的时候记一笔", g._stops)
	var x: float = Lamps.ALL["yakou"]["x"] - 0.6
	h.reset(Vector2(x, m.room.height(x)))
	await t.ticks(20)
	t.ok(_said("走到崖边路"), "头一回走到哪，记一笔", g.told)
	await t.light()
	t.ok(_said("点着了崖边路的灯") and not _said("歇脚"), "点灯记一笔")
	await t.ticks(90)
	await t.light()
	t.ok(_said("在崖边路的灯跟前歇脚") and g._dud.size() == 1, "再来是歇脚；有反应的不记", [g.told, g._dud])
	await t.ticks(60)
	t.ok(FileAccess.file_exists(g.home + "/slot_1.json"), "他的档存在他自己的文件夹里")
	m.enter_room("cliff")
	h.reset(Vector2(130.0, m.room.height(130.0)))
	t.hold("right")
	for i: int in 800:
		if h.position.x > 135.5:
			t.release()
		if m.fighting():
			break
		await t.ticks(1)
	await t.ticks(30)
	t.ok(_said("跟落壁影打起来了，他有 %d 滴血" % h.full), "跟谁打起来，记一笔", g.told)
	h.hp = 1
	var foe: Node3D = m.foes()[0]
	for i: int in 200:
		if h.dead:
			break
		h._take_hit(foe.position.x, 3, true, foe)
		await t.ticks(1)
	t.ok(_said("碎了，第 1 回，在崖脚，跟落壁影打了") and g._died == {"崖脚，落壁影": 1}, "碎在哪、跟谁、打了多久", [g._died, g.told])
	await t.ticks(m.falls() + 10)


## 打赢了走到落石跟前，算到头；关掉的时候写最后一笔，文件是给人看的。
func _end() -> void:
	m.enter_room("pavilion")
	m._beaten["pavilion"] = true
	m._people()
	await t.ticks(2)
	t.ok(not g.over, "打赢了，还没走到头")
	m.hero.reset(Vector2(13.0, 0.0))
	await t.ticks(3)
	t.ok(g.over and _said("走到头了"), "走到落石跟前，算到头了")
	m.remove_child(g)
	var s: String = _log()
	t.ok(FileAccess.get_file_as_bytes(g.home.path_join(g.txt)).slice(0, 3) == PackedByteArray([0xEF, 0xBB, 0xBF]), "记事本认得出是 UTF-8")
	t.ok(["走到头了\r\n", "碎了 1 回：崖脚，落壁影 1 回", "站住最久的：修锁铺", "按了没用的键：Z 2 下", "按了没反应：在修锁铺按“点灯、歇脚” 1 下", "关掉了"].all(func(w: String) -> bool: return w in s), "写出来的文件里都有", s)
	var when: Array = Array(s.get_slice("从头到尾\r\n", 1).split("\r\n", false)).map(func(l: String) -> int: return int(l.strip_edges().get_slice(":", 0)) * 60 + int(l.get_slice(":", 1).left(2)))
	var sorted: Array = when.duplicate()
	sorted.sort()
	t.ok(when.size() == g.told.size() and when == sorted, "一件一件照先后排着", when)
	if OS.is_stdout_verbose() or m.args.has("say"):
		print(s)
	g.free()


## 打成包发出去的：一台电脑一个人，关了再开接着玩；每开一回添一份流水，上回会了的、点着的、碎的不重记。
func _packed() -> void:
	var logs: Array[String] = []
	for i: int in 2:
		m.settings = Settings.new()
		g = Guest.new()
		g.begin(m, true, PACK, true)
		m.guest = g
		m.settings.fetch()
		m.save = Save.new()
		m._slot = 0
		g.start()
		m.take_slot(m.settings.slot, false)
		m.to_title()
		await t.ticks(3)
		m.title.close()
		await t.ticks(3)
		logs.append(g.txt)
		if i == 0:
			t.ok(g.home == PACK and m.save.fresh() and not DirAccess.get_files_at(PACK).has(".gdignore"), "存在 exe 旁边那一个文件夹里，头一回是空的档", [g.home, DirAccess.get_files_at(PACK)])
			m.settings.loud = 4
			m.settings.write()
			m.save.knows = PackedStringArray(["walk", "run", "light", "rest"])
			m.save.deaths = 7
			m.save.rest("yakou")
		else:
			t.ok(m.settings.loud == 4 and m.save.deaths == 7 and m.room_id == "village", "关了再开，接着上回的玩", [m.settings.loud, m.save.deaths, m.room_id])
			t.ok(logs[0] != logs[1] and logs.all(func(n: String) -> bool: return FileAccess.file_exists(PACK.path_join(n))), "每开一回添一份流水，不盖掉上一份", logs)
			await t.ticks(60)
			await t.light()
			t.ok(not _said("会了") and _said("在崖边路的灯跟前歇脚"), "上回会了的、点着的，不算新的", g.told)
			g.say("看一眼")
			t.ok("碎了 0 回（从头算起 7 回）" in _log() and "把“试玩记录”这个文件夹整个发回去" in _log(), "这一回碎了几次、从头算几次，分得开；写着怎么发回去", _log())
		m.remove_child(g)
		g.free()


func _wipe(dir: String) -> void:
	if not DirAccess.dir_exists_absolute(dir):
		return
	for d: String in DirAccess.get_directories_at(dir):
		_wipe(dir.path_join(d))
	for f: String in DirAccess.get_files_at(dir) + (PackedStringArray([".gdignore"]) if FileAccess.file_exists(dir.path_join(".gdignore")) else PackedStringArray()):
		DirAccess.remove_absolute(dir.path_join(f))
	DirAccess.remove_absolute(dir)
