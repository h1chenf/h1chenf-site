extends "res://ui/page.gd"
## 标题：接着走、换一个档、设置、退出。底下是他醒来的那个地方，停着，雨照样下。
## 样子先用跟停住那页一样的字，等 UI 设计师画。每个档走到哪、碎过几次、什么时候存的，问 main.slot(第几个)。
## 碎过几次不写给他看：越死越重要他自己发现。

const Lamps: GDScript = preload("res://world/lamps.gd")
const NUM: PackedStringArray = ["一", "二", "三"]

var picking: bool = false            ## 在挑档那一层


func _init() -> void:
	super()                              # 不叫它，这一页就没有大小，字全缩在左上角
	_quiet = true                        # 一开游戏就是这一页，先只有雨声


func open() -> void:
	picking = false
	super()


func back() -> void:
	if picking:
		main.sound.menu("back")
		_turn(false)


func _turn(to_slots: bool) -> void:
	picking = to_slots
	_build()
	_pick(_first)


func _build() -> void:
	var col: VBoxContainer = _sheet(0.72, 18)
	var name_: Label = _label(col, "烛城", PAPER)
	name_.add_theme_font_size_override("font_size", main.hud.least(24) * 4)
	name_.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	if picking:
		_slots(col)
	else:
		_top(col)


func _top(col: VBoxContainer) -> void:
	_first = _button(col, "开始" if main.save.fresh() else "接着走　" + where(main.save), close)
	_button(col, "换一个档", _turn.bind(true))
	_button(col, "设置", func() -> void: main.options.open_from(self))
	_button(col, "退出", get_tree().quit)


func _slots(col: VBoxContainer) -> void:
	var rows: GridContainer = _grid(col, 2)
	var wipes: Array[Button] = []
	for i: int in main.save.SLOTS:
		var s: RefCounted = main.slot(i + 1)
		var b: Button = _button(rows, "%s　%s" % [NUM[i], "空的" if s.fresh() else where(s) + _day(s.when())], func() -> void:
			main.take_slot(i + 1)
			close())
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		if i + 1 == main.settings.slot:
			_first = b
		var w: Button = _button(rows, "清掉", Callable())
		w.disabled = s.fresh()
		w.focus_mode = Control.FOCUS_NONE if w.disabled else Control.FOCUS_ALL
		wipes.append(w)
	var ask: Callable = _ask(col, "清掉，不要了")
	for i: int in wipes.size():
		wipes[i].pressed.connect(func() -> void:
			ask.call("第%s个档，点过的灯和进度都会清掉" % NUM[i], func() -> void:
				main.wipe_slot(i + 1)
				_turn(true)))
	_button(col, "回去（Esc）", back)


## 这个档醒来在哪儿。
static func where(s: RefCounted) -> String:
	return Lamps.HOME_SAY if s.home or not Lamps.ALL.has(s.lamp) else Lamps.ALL[s.lamp]["say"]


func _day(at: int) -> String:
	if at == 0:
		return ""
	var d: Dictionary = Time.get_datetime_dict_from_unix_time(at)
	return "　%d 月 %d 日 %02d:%02d" % [d["month"], d["day"], d["hour"], d["minute"]]
