extends RefCounted
## 标题、选档、设置：三个档各走各的；改键两个对调、不会有动作没了键；设置写盘再读回来一样；菜单开着游戏停着，关菜单那一下不算出招。

const Lamps: GDScript = preload("res://world/lamps.gd")
const Save: GDScript = preload("res://core/save.gd")
const Settings: GDScript = preload("res://core/settings.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const DIR: String = "user://自检菜单"

var t: Node
var m: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	_clean()
	var was: String = Save.keep_in(DIR)
	m.settings.path = DIR + "/settings.json"
	m._slot = 0
	m.save.on = true
	m.take_slot(1)
	await _slots()
	await _halt()
	await _options()
	_keys()
	_kept()
	_clean()
	Save.keep_in(was)
	Keys.reset()
	m.settings = Settings.new()
	m.settings.on = false
	m.set_loud()
	m.save = Save.new()
	m.save.on = false
	m.deaths = 0
	m._beaten.clear()
	m.enter_room("grey")
	await t.put(0.0)


func _slots() -> void:
	m.to_title()
	t.ok(m.title.visible and m.room_id == "shop" and _button(m.title, "开始") != null, "没走过的档，标题上写开始，底下是修锁铺", m.room_id)
	var whole: Vector2 = m.get_viewport().get_visible_rect().size
	for p: Control in [m.title, m.pause, m.options, m.map]:
		t.ok(p.size == whole and p.position == Vector2.ZERO, "这一页铺满整屏，字不会缩到角上去", [p.get_script().resource_path.get_file(), p.size, whole])
	_button(m.title, "开始").pressed.emit()
	await t.ticks(4)
	t.ok(not m.halted(), "点开始就走")
	m.save.rest("yajiao")
	m.save.die()
	m.save.die()
	m.to_title()
	var on_: Button = _button(m.title, "接着走")
	t.ok(on_ != null and "崖脚" in on_.text and m.room_id == "cliff", "走过的写接着走、在哪盏灯边，底下就是那儿", on_.text if on_ != null else "")
	t.ok(not m.title.find_children("*", "Button", true, false).any(func(b: Button) -> bool: return "2" in b.text or "二" in b.text), "碎过几次不写在标题上")
	_button(m.title, "换一个档").pressed.emit()
	var rows: Array = [_button(m.title, "一　"), _button(m.title, "二　"), _button(m.title, "三　")]
	t.ok(rows.all(func(b: Button) -> bool: return b != null) and "崖脚" in rows[0].text and "空的" in rows[1].text and "空的" in rows[2].text, "三个档，走到哪、空不空，写得对", rows.map(func(b: Button) -> String: return b.text if b != null else ""))
	t.ok(rows[0].has_focus(), "选中的是上回走的那个")
	rows[1].pressed.emit()
	await t.ticks(4)
	t.ok(not m.halted() and m.room_id == "shop" and m.deaths == 0 and m.settings.slot == 2 and m.hero.full == int(m.hero.Nums.shell(0)["hp"]), "换到空档，从头走，壳也是裸的", [m.room_id, m.deaths, m.settings.slot])
	m.save.rest("yakou")
	t.ok(_disk(1).lamp == "yajiao" and _disk(1).deaths == 2 and _disk(2).lamp == "yakou" and _disk(2).deaths == 0, "两个档各写各的", [_disk(1).lamp, _disk(2).lamp])
	m.enter_room("cliff")
	await t.ticks(4)
	m.hero.hp = 0
	m.hero._die()
	t.ok(_disk(2).deaths == 1, "碎的那一刻写进正走着的这个档")
	await t.ticks(3)
	m.to_title()
	m.take_slot(1)
	m.title.close()
	await t.ticks(m.DIE[0] + m.DIE[1] + m.DIE[2] + m.DIE[3] + 10)
	t.ok(m.save.deaths == 2 and m.room_id == "cliff" and not m.hero.dead and m._black.color.a == 0.0 and not m.hero.pad.deaf and _disk(2).deaths == 1, "正碎着就回标题换档：不串档，也不会醒了又黑一回，碎的那次还在", [m.save.deaths, m._black.color.a, _disk(2).deaths])
	m.to_title()
	_button(m.title, "换一个档").pressed.emit()
	var wipes: Array = m.title.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b.text == "清掉")
	t.ok(wipes.size() == 3 and not wipes[1].disabled and wipes[2].disabled, "空档没有东西可清")
	wipes[1].pressed.emit()
	t.ok(_disk(2).deaths == 1 and _button(m.title, "算了").has_focus(), "清档先问一句，选中的是算了")
	_button(m.title, "清掉，不要了").pressed.emit()
	t.ok(_disk(2).fresh() and not _disk(1).fresh() and m.title.visible, "清的是那一个，别的不动")
	m._menu()
	t.ok(m.title.visible and _button(m.title, "接着走") != null, "Esc 退回标题")
	m._menu()
	t.ok(m.title.visible, "标题上再按 Esc 不会掉进游戏")
	m.title.close()


func _halt() -> void:
	await t.ticks(4)
	m.to_title()
	await t.ticks(2)
	var x: float = m.hero.position.x
	t.hold("right")
	await t.ticks(20)
	t.ok(m.hero.position.x == x, "标题开着，人不动", m.hero.position.x - x)
	t.release()
	await t.ticks(2)
	await t.get_tree().process_frame         # 真的按键是在两格当中进来的
	t.hold("attack")
	m.title.close()
	await t.ticks(3)
	t.ok(m.hero.mv.is_empty(), "关菜单的那一下不会砍出去")
	t.release()
	await t.ticks(3)
	await t.tap("attack")
	t.ok(not m.hero.mv.is_empty(), "后来按的照旧算")
	await t.ticks(60)


func _options() -> void:
	m.pause.open()
	_button(m.pause, "设置").pressed.emit()
	t.ok(m.options.visible and not m.pause.visible and m.halted(), "停住那页能进设置")
	var bars: Array[Node] = m.options.find_children("*", "HSlider", true, false)
	bars[0].value = 5
	bars[1].value = 0
	t.ok(absf(AudioServer.get_bus_volume_db(0) - linear_to_db(0.25)) < 0.01 and m.sound.rain_db <= -79.0, "拖到一半就小一截，雨能关掉", [AudioServer.get_bus_volume_db(0), m.sound.rain_db])
	await t.ticks(2)
	t.ok(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("雨")) <= -79.0, "雨真的没声了，走一格也不会被盖回去")
	bars[0].value = 0
	t.ok(AudioServer.is_bus_mute(0), "拖到底就是没声音")
	bars[0].value = 10
	bars[1].value = 10
	t.ok(not AudioServer.is_bus_mute(0) and AudioServer.get_bus_volume_db(0) == 0.0 and m.sound.rain_db == 0.0, "拖到头就是对好的那么大")
	var cell: Array = m.options._cells["attack"]
	cell[0].pressed.emit()
	_key(KEY_TAB)
	t.ok(not m.options.waiting.is_empty() and cell[0].text == "按一个键", "留着有别的用的键不收，接着等")
	_key(KEY_G)
	t.ok(m.options.waiting.is_empty() and cell[0].text == "G" and InputMap.action_has_event("attack", _event(KEY_G)) and not InputMap.action_has_event("attack", _event(KEY_J)), "按下去就换了，当场生效", cell[0].text)
	cell[0].pressed.emit()
	_key(KEY_ESCAPE)
	t.ok(m.options.visible and m.options.waiting.is_empty() and cell[0].text == "G", "等着的时候按 Esc 是不改了，不会退出去")
	cell[1].pressed.emit()
	var b: InputEventJoypadButton = InputEventJoypadButton.new()
	b.button_index = JOY_BUTTON_B
	b.pressed = true
	m.options._input(b)
	t.ok(Keys.say_pad("attack") == "B" and Keys.say_pad("dodge") == "X" and m.options._cells["dodge"][1].text == "X", "手柄也能改，两个对调", [Keys.say_pad("attack"), Keys.say_pad("dodge")])
	t.ok(m.options._cells["left"][1].disabled, "手柄上的方向不能改")
	m._menu()
	t.ok(m.pause.visible and not m.options.visible, "退回去还是停住那页")
	t.ok(m.pause.find_children("*", "Label", true, false).any(func(l: Label) -> bool: return "G" in l.text), "停住那页的招式跟着写新的键")
	m._menu()
	t.ok(not m.halted(), "再退就接着玩")
	Keys.reset()


func _keys() -> void:
	Keys.rebind("jump", KEY_K)
	t.ok(Keys.names()["jump"] == "K" and Keys.names()["dodge"] == "空格", "键盘上撞了就对调", [Keys.names()["jump"], Keys.names()["dodge"]])
	Keys.rebind("jump", KEY_SHIFT)
	t.ok(Keys.names()["jump"] == "Shift" and Keys.row("dodge")[1] == [KEY_SPACE], "占了别人的备用键，那边留着头一个", Keys.row("dodge"))
	Keys.reset()
	Keys.rebind("left", KEY_LEFT)
	t.ok(Keys.row("left")[1] == [KEY_LEFT, KEY_A], "自己的备用键提到前头，原来的还能用")
	Keys.reset()
	seed(7)
	var some: Array = [KEY_A, KEY_B, KEY_C, KEY_G, KEY_J, KEY_K, KEY_L, KEY_Q, KEY_SHIFT, KEY_CTRL, KEY_UP, KEY_1, KEY_SPACE]
	var pads: Array = [["b", 0], ["b", 1], ["b", 2], ["b", 9], ["a", JOY_AXIS_TRIGGER_LEFT], ["a", JOY_AXIS_TRIGGER_RIGHT], ["b", 7]]
	var acts: PackedStringArray = Keys.actions()
	for i: int in 300:
		Keys.rebind(acts[randi() % acts.size()], some.pick_random())
		Keys.rebind_pad(acts[randi() % acts.size()], pads.pick_random())
	var used: Array = []
	var held: Array = []
	for r: Array in Keys.now:
		used.append_array(r[1])
		if not Keys.pad_of(r[0]).is_empty() and not Keys.walks(r[0]):
			held.append(Keys.pad_of(r[0]))
	var twice: Array = used.filter(func(k: int) -> bool: return used.count(k) > 1) + held.filter(func(a: Array) -> bool: return held.count(a) > 1)
	t.ok(Keys.now.all(func(r: Array) -> bool: return not r[1].is_empty()) and twice.is_empty(), "乱改三百回：没有哪个动作没了键，也没有一个键管两样", twice)
	var mess: Array = Keys.now.duplicate(true)
	var js: Variant = JSON.parse_string(JSON.stringify(Keys.edited()))
	Keys.restore(js)
	t.ok(Keys.now == mess, "存了再读回来，一格不差")
	Keys.restore({"attack": {"keys": [KEY_K], "pad": ["b", 1]}})
	t.ok(Keys.names()["attack"] == "K" and not KEY_K in Keys.row("dodge")[1] and Keys.names()["dodge"] == "Shift" and Keys.say_pad("dodge") == "没有", "存的键跟原来的撞了，听他的")
	for odd: Variant in [{"attack": 5}, {"attack": {"keys": ["x"], "pad": ["b", 99]}}, {"attack": {"keys": [KEY_ESCAPE], "pad": []}}, {"没有的招": {"keys": [70], "pad": []}}]:
		Keys.restore(odd)
		t.ok(Keys.now == Keys.TABLE, "怪样子的存法，当没改过", odd)
	Keys.reset()


func _kept() -> void:
	var s: Settings = Settings.new()
	s.path = DIR + "/settings.json"
	s.loud = 3
	s.rain = 0
	s.slot = 3
	Keys.rebind("attack", KEY_G)
	s.write()
	Keys.reset()
	var got: Settings = Settings.new()
	got.path = s.path
	got.fetch()
	t.ok([got.loud, got.rain, got.slot] == [3, 0, 3] and Keys.names()["attack"] == "G", "设置关了再开还在", [got.loud, got.rain, got.slot])
	for odd: String in ["", "[]", "{\"loud\": \"x\", \"slot\": 99, \"keys\": 3}"]:
		var f: FileAccess = FileAccess.open(s.path, FileAccess.WRITE)
		f.store_string(odd)
		f.close()
		got.fetch()
		t.ok(got.loud == 10 and got.slot in [1, 3] and Keys.now == Keys.TABLE, "设置写坏了，用原来的", odd)


func _disk(n: int) -> Save:
	var s: Save = Save.new()
	s.path = Save.file(n)
	s.fetch()
	return s


func _event(k: Key) -> InputEventKey:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = k
	return e


func _key(k: Key) -> void:
	var e: InputEventKey = _event(k)
	e.pressed = true
	m.options._input(e)


func _button(page: Control, has: String) -> Button:
	for b: Node in page.find_children("*", "Button", true, false):
		if has in (b as Button).text:
			return b
	return null


func _clean() -> void:
	if not DirAccess.dir_exists_absolute(DIR):
		DirAccess.make_dir_recursive_absolute(DIR)
		return
	for f: String in DirAccess.get_files_at(DIR):
		DirAccess.remove_absolute(DIR + "/" + f)
	DirAccess.remove_absolute(DIR)
