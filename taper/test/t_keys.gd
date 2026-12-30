extends RefCounted
## 按键：开着中文输入法的 Windows 会把 Ctrl、Shift 加空格的“按下”拿走，只传“抬起”。跑着按跳，那一跳要补得上；平时按一下只跳一下。

var t: Node
var m: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	m.enter_room("grey")
	await t.put(0.0)
	await t.ticks(m.hero.pad.SETTLE + 2)
	t.hold("right")
	t.hold("run")
	await t.ticks(30)
	_space(false, false, true)
	await t.ticks(2)
	t.ok(m.hero._jumping and not m.hero.is_on_floor(), "跑着，只见空格抬起、没见按下：补上这一跳")
	t.release()
	await _land()
	_space(true)
	await t.ticks(2)
	t.ok(m.hero._jumping, "平时按一下就跳")
	_space(true, true)
	_space(false)
	await _land()
	await t.ticks(m.hero.Nums.JUMP_BUFFER + 4)
	t.ok(m.hero.is_on_floor() and not m.hero._jumping, "按住不放、再抬起来，不会多跳一下")
	_space(true, true, true)
	await t.ticks(2)
	t.ok(m.hero._jumping, "Ctrl 先松开，空格还按着：看见重复的那一下就补上，不等抬起")
	await _land()
	_space(false)
	await t.ticks(4)
	t.ok(not m.hero._jumping, "补过了，抬起来不再补")
	m._notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	await t.ticks(4)
	_space(false)
	await t.ticks(4)
	t.ok(not m.hero._jumping, "刚切回来，抬起的是在别处按下的，不补")
	await t.ticks(m.hero.pad.SETTLE)
	m.pause.open()
	await t.ticks(2)
	_space(false)
	await t.ticks(2)
	m.pause.close()
	await t.ticks(4)
	t.ok(not m.hero._jumping, "菜单开着的时候抬起来的，不算")
	_key(KEY_J, false)
	t.ok(m.hero.pad.pressed.is_empty(), "别的键系统不拿，也就不补", m.hero.pad.pressed)


func _land() -> void:
	for i: int in 120:
		await t.ticks(1)
		if m.hero.is_on_floor() and not m.hero._jumping:
			return


func _space(down: bool, again: bool = false, ctrl: bool = false) -> void:
	_key(KEY_SPACE, down, again, ctrl)


func _key(k: Key, down: bool, again: bool = false, ctrl: bool = false) -> void:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = k
	e.keycode = k
	e.pressed = down
	e.echo = again
	e.ctrl_pressed = ctrl
	Input.parse_input_event(e)
	Input.flush_buffered_events()
