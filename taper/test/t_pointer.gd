extends RefCounted
## 鼠标指针：玩的时候一直收着；开着菜单，动了鼠标才出来，按键盘、手柄又收起来。收着的时候指着什么都不算；出来了，指着哪个就选中哪个，亮着的只有一个。

var t: Node
var m: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	var big: Vector2i = m.get_window().size
	m.get_window().size = Vector2i(1920, 1080)          # 不开窗口跑的时候，窗口只有 64 个点见方
	m.enter_room("grey")
	await t.put(0.0)
	var fold: bool = m.pause.spread
	m.pause.spread = false
	await _playing()
	await _paused()
	await _click()
	await _settings()
	await _windows()
	await _tries()
	await _settling()
	m.pause.spread = fold
	m.hud.teach.with_pad = false                        # 上头推过摇杆，不还回去，后头的自检以为他拿着手柄
	m.get_window().size = big
	m.enter_room("grey")
	await t.put(0.0)


func _playing() -> void:
	_move(Vector2(300, 300), 200.0)
	_press(Vector2(300, 300))
	t.ok(not m.pointer.out, "玩着的时候，挪鼠标、点鼠标，指针都不出来")
	m.enter_room("cliff")
	await t.ticks(2)
	m.map.open()
	_move(Vector2(500, 500), 200.0)
	t.ok(m.map.visible and not m.pointer.out, "地图上没有能点的，指针也不出来")
	m.map.close()
	await t.ticks(4)


func _paused() -> void:
	_move(_mid_of(null), 0.0)
	m.pause.open()
	await t.ticks(2)
	var quit: Button = _button("退出")
	_move(_mid_of(quit), 1.0)
	t.ok(not m.pointer.out and _lit() == [_button("接着玩")], "停住了没动鼠标，指针不出来，搁在哪一行上都不算，亮着的只有接着玩", _lit())
	for i: int in 30:
		_move(_mid_of(quit) + Vector2(i % 2, 0.0), 1.0)
		await t.ticks(4)
	t.ok(not m.pointer.out, "鼠标自己抖一两个点，不算动了")
	_move(_mid_of(quit), 40.0)
	t.ok(m.pointer.out and _lit() == [quit], "动了就出来，正指着哪一行，当场就选中哪一行", _lit())
	_move(_mid_of(_button("回标题")), 40.0)
	t.ok(_lit() == [_button("回标题")], "挪到别的行上，选中的跟着走，不会两行一起亮", _lit())
	_go("up")
	t.ok(not m.pointer.out and _lit() == [_button("设置")], "拿键盘一挪，指针收起来，刚才指着的那一行不再亮", _lit())
	var stick: InputEventJoypadMotion = InputEventJoypadMotion.new()
	stick.axis = JOY_AXIS_LEFT_Y
	for v: Array in [[0.2, true], [0.9, false]]:
		_move(_mid_of(quit), 40.0)
		stick.axis_value = v[0]
		m.get_viewport().push_input(stick)
		t.ok(m.pointer.out == v[1], "手柄的摇杆推到 %.1f，指针%s" % [v[0], "不动" if v[1] else "收起来"])


## 看不见的时候点的那一下不算：先让他看见指着哪儿，再点才是点。
func _click() -> void:
	var at: Vector2 = _mid_of(_button("设置"))
	_go("down")
	_press(at)
	t.ok(m.pointer.out and m.pause.visible and not m.options.visible, "指针收着的时候点一下，只是让它出来，不会误点")
	_press(at)
	t.ok(m.options.visible, "看见了再点，才算")
	m.options.back()
	await t.ticks(2)
	_move(_mid_of(_button("接着玩")), 40.0)
	_press(_mid_of(_button("接着玩")))
	await t.ticks(2)
	t.ok(not m.halted() and not m.pointer.out, "点了接着玩，指针马上收起来")


func _settings() -> void:
	m.options.open_from(m.pause)
	await t.ticks(2)
	var all: Array[Node] = m.options._spots()
	_move(_mid_of(all[1]), 40.0)
	t.ok(_lit() == [all[1]], "设置里的拖条也一样，指着哪条选中哪条", _lit())
	m.options._wait("jump", "key")
	var cell: Button = m.options._cells["jump"][0]
	cell.grab_focus()
	_move(_mid_of(m.options._cells["attack"][0]), 40.0)
	t.ok(m.get_viewport().gui_get_focus_owner() == cell, "正等他按一个键，鼠标扫过别的格子不会抢走")
	m.options._stop("没改")
	m.options.close()
	m.pause.close()
	await t.ticks(2)


func _windows() -> void:
	m.to_title()
	m.title._turn(true)
	await t.ticks(2)
	_move(_mid_of(m.title.windows[2]), 40.0)
	t.ok(_lit() == [m.title.windows[2]], "选档那三扇窗，指着哪扇选中哪扇", _lit())
	m.title.windows[1].pressed.emit()
	await t.ticks(2)
	t.ok(m.title.going == 1 and not m.pointer.out, "挑中了，那一幕亮起来的时候指针已经收了")
	m.title.close()
	await t.ticks(2)


## 给用户试的那一大片开关：扫过去只变个颜色，不抢，也不响一串。
func _tries() -> void:
	m.pause.spread = true
	m.pause.open()
	await t.ticks(2)
	var one: Button = m.pause._rows[0]["buttons"][0]
	_move(_mid_of(one), 40.0)
	t.ok(m.pointer.out and m.get_viewport().gui_get_focus_owner() == m.pause._first and one.is_hovered(), "试玩的开关，鼠标扫过去不抢选中的")
	m.pause.close()
	await t.ticks(2)


# ---------------- 工具 ----------------

## 这会儿亮着的：选中的那个，加上鼠标指着的。
func _lit() -> Array:
	var out: Array = [m.get_viewport().gui_get_focus_owner()]
	var over: Control = m.get_viewport().gui_get_hovered_control()
	if over is Button and not over in out:
		out.append(over)
	return out


func _button(says: String) -> Button:
	for b: Button in m.pause.find_children("*", "Button", true, false):
		if b.text.begins_with(says) and b.is_visible_in_tree():
			return b
	return null


func _mid_of(c: Control) -> Vector2:
	return Vector2(4.0, 4.0) if c == null else c.get_global_rect().get_center()


## 鼠标挪到这儿，这一下挪了多远。
## 游戏一开就把窗口改成屏幕六成大、挪到正中：鼠标没动，Windows 也报一回“挪了一大截”，那一下不算。
func _settling() -> void:
	m.pause.open()
	m.get_window().size = Vector2i(1600, 900)
	await t.ticks(3)
	_move(_mid_of(_button("退出")), 120.0)
	t.ok(not m.pointer.out and _lit() == [_button("接着玩")], "窗口自己换了大小，跟着报的那一下不算他动了鼠标，指针不出来，也不选中压着的那一行", _lit())
	await t.ticks(45)
	_move(_mid_of(_button("退出")), 40.0)
	t.ok(m.pointer.out and _lit() == [_button("退出")], "窗口定下来以后，动了鼠标照样出来", _lit())
	m.pause.close()
	m.get_window().size = Vector2i(1920, 1080)
	await t.ticks(4)


func _move(at: Vector2, far: float) -> void:
	var e: InputEventMouseMotion = InputEventMouseMotion.new()
	e.position = at
	e.global_position = at
	e.relative = Vector2(far, 0.0)
	m.get_viewport().push_input(e, true)


func _press(at: Vector2) -> void:
	for down: bool in [true, false]:
		var e: InputEventMouseButton = InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = at
		e.global_position = at
		m.get_viewport().push_input(e, true)


func _go(way: String) -> void:
	for down: bool in [true, false]:
		var e: InputEventAction = InputEventAction.new()
		e.action = "ui_" + way
		e.pressed = down
		m.get_viewport().push_input(e)
