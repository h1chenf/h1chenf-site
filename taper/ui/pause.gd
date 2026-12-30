extends "res://ui/page.gd"
## 按 Esc 停住：接着玩、重来、换一间、退出；底下是要用户定的两样，镜头的开关和每招顺不顺手，点一下就当场生效、当场记下。
## 中间还有一排是看血条的：不用真死那么多次，点一下就是死过那么多次的样子。
## 鼠标点，或者方向键选、回车定，手柄也行。

const NAMES: Dictionary[String, String] = {"crane": "打濡墨鹤", "tailor": "打裁缝", "grey": "木桩和台子"}

var _note: Label
var _rows: Array[Dictionary] = []    # 每一排开关：{now: 问现在是哪个, buttons}


func _build() -> void:
	_rows.clear()
	var col: VBoxContainer = _sheet(0.86, 16)
	var top: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_first = _button(top, "接着玩（Esc）", close)
	_button(top, "重来（Z）", func() -> void:
		main.again()
		close())
	_button(top, "按键说明（F2）", func() -> void:
		main.hud.help = not main.hud.help
		close())
	for id: String in main.ROOMS:
		if id != main.room_id:
			_button(top, "去" + NAMES[id], func() -> void:
				main.enter_room(id)
				close())
	var more: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_button(more, "设置：音量、改键", func() -> void: main.options.open_from(self))
	_button(more, "回标题", main.to_title)
	_button(more, "退出", get_tree().quit)
	if main.room.kept:
		var ask: Callable = _ask(more, "清掉，从头走")
		_button(top, "从头走第一章", func() -> void:
			ask.call("从头走，点过的灯和进度都会清掉", func() -> void:
				main.start_over()
				close()))
	else:
		_button(top, "走第一章" if main.save.fresh() else "接着走第一章", func() -> void:
			main.carry_on()
			close())
	_label(col, "镜头：点掉不想要的，回去打几下比比看", PAPER)
	var cams: GridContainer = _grid(col, 4)
	for k: String in main.cam.on:
		_label(cams, main.picks.say_cam(k))
		_row(cams, ["要", "不要"], func() -> int: return 0 if main.cam.on[k] else 1,
			func(i: int) -> void: main.cam.on[k] = i == 0)
	var blood: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	_label(blood, "壳：当他死过几次，血、伤害、架刀跟着换", PAPER)
	var steps: Array = main.hero.Nums.SHELL.map(func(row: Dictionary) -> int: return row["from"])
	_row(blood, main.hero.Nums.SHELL.map(func(row: Dictionary) -> String: return "%d 次 %s" % [row["from"], row["name"]]), func() -> int: return steps.rfind_custom(func(n: int) -> bool: return main.deaths >= n),
		func(i: int) -> void: main.set_deaths(steps[i]))
	_label(col, "招式：打着顺不顺手", PAPER)
	var moves: GridContainer = _grid(col, 4)
	var keys: Dictionary[String, String] = main.hud.Keys.names()
	for id: String in main.hero.moves.known():
		var how: String = main.hero.moves.HOW[id].format(keys) if main.hero.moves.HOW.has(id) else keys[id]
		if id in main.hero.moves.SLASH:
			how += "，轮着出"
		_label(moves, "%s（%s）" % [main.hero.moves.get_move(id)["title"], how])
		_row(moves, main.picks.SAY, func() -> int: return main.picks.SAY.find(main.picks.moves.get(id, "")),
			func(i: int) -> void: main.picks.moves[id] = main.picks.SAY[i])
	_note = _label(col, "")
	_refresh()


## 一排里只能选一个。now 问现在选的是第几个（-1 = 还没选），pick 点了第几个。
func _row(to: Container, choices: PackedStringArray, now: Callable, pick: Callable) -> void:
	var line: HBoxContainer = _box(to, HBoxContainer.new(), 6)
	var all: Array[Button] = []
	for i: int in choices.size():
		var b: Button = _button(line, choices[i], func() -> void:
			pick.call(i)
			main.picks.save()
			_refresh())
		b.toggle_mode = true
		all.append(b)
	_rows.append({"now": now, "buttons": all})


func _refresh() -> void:
	for r: Dictionary in _rows:
		var now: int = r["now"].call()
		for i: int in r["buttons"].size():
			r["buttons"][i].set_pressed_no_signal(i == now)
	_note.text = "点了就记下来，写在 %s" % main.picks.where if main.picks.where != "" else "点了就当场记下来，不用另外告诉我。"
