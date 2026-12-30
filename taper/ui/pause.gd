extends "res://ui/page.gd"
## 按 Esc 停住：接着玩、设置、回标题、退出。鼠标点，或者方向键选、回车定，手柄也行。
## 右边一大片是给用户试的：重来、换一间，镜头的开关，每招顺不顺手，点一下圈起来，当场生效、当场记下。中间还有一排是看血条的：不用真死那么多次，点一下就是死过那么多次的样子。
## 从标题进来的，这一片先收成一行“试玩开关”，点了才摊开；给没玩过的人试的时候（core/guest.gd）连这一行也没有。

const NAMES: Dictionary[String, String] = {"crane": "打濡墨鹤", "tailor": "打裁缝", "grey": "木桩和台子"}

const ASIDE: float = 0.36            ## 就几个字的时候，写在左边几成里的正中

var spread: bool = true              ## 给用户试的那一片摊着没有
var why: String = ""                 ## 不是他自己停的，写一句为什么。合上就没了
var _fold: Button                    # 收起、摊开那一片的那一行
var _note: Label
var _rows: Array[Dictionary] = []    # 每一排开关：{now: 问现在是哪个, buttons}


func _init() -> void:
	super()
	on_paper = true


func _ready() -> void:
	super()
	spread = not main.args.has("title")


func _build() -> void:
	_rows.clear()
	var px: int = main.hud.least(22)
	var col: VBoxContainer = _sheet(12, px)
	var two: HBoxContainer = _box(col, HBoxContainer.new(), px * 3)
	var menu: VBoxContainer = _box(two, VBoxContainer.new(), 10)
	menu.theme = _look(ceili(px * 1.4), INK, GREY, PALE)
	if why != "":                            # 跟下面几行一样写，只是点不了，才对得齐
		var say: Button = _button(menu, why, Callable())
		say.disabled = true
		say.focus_mode = Control.FOCUS_NONE
		say.add_theme_color_override("font_disabled_color", INK)
		_gap(menu, px * 0.5)
	_first = _button(menu, "接着玩（Esc）", close)
	_button(menu, "设置", func() -> void: main.options.open_from(self))
	_button(menu, "回标题", main.to_title)
	_button(menu, "退出", get_tree().quit)
	if main.guest == null:
		_gap(menu, px * 0.5)
		_fold = _button(menu, "收起试玩开关" if spread else "试玩开关", func() -> void:
			spread = not spread
			_build()
			_pick(_fold))
		_fold.add_theme_font_size_override("font_size", px)
	for b: Node in menu.find_children("*", "Button", true, false):
		(b as Button).alignment = HORIZONTAL_ALIGNMENT_LEFT
	var all: bool = spread and main.guest == null
	sheer = 0.0 if all else 1.0              # 就几个字的时候，隔着纸看得清他停在哪儿；字靠左边写
	if all:
		_tries(two, col)
	else:
		_words.set_anchor(SIDE_RIGHT, ASIDE, true)


func close(stay: bool = false) -> void:
	super(stay)
	why = ""


## 给用户试的那一片。
func _tries(two: Container, col: Container) -> void:
	var tries: VBoxContainer = _box(two, VBoxContainer.new(), 8)
	var top: HBoxContainer = _line_up(tries, 6)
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
	if main.room.kept:
		var ask: Callable = _ask(col, "清掉，从头走")
		_button(top, "从头走第一章", func() -> void:
			ask.call("从头走，点过的灯和进度都会清掉", func() -> void:
				main.start_over()
				close()))
	else:
		_button(top, "走第一章" if main.save.fresh() else "接着走第一章", func() -> void:
			main.carry_on()
			close())
	_label(tries, "镜头：点掉不想要的，回去打几下比比看", INK)
	var cams: GridContainer = _grid(tries, 4)
	for k: String in main.cam.on:
		_label(cams, main.picks.say_cam(k))
		_row(cams, ["要", "不要"], func() -> int: return 0 if main.cam.on[k] else 1,
			func(i: int) -> void: main.cam.on[k] = i == 0)
	var blood: HBoxContainer = _box(tries, HBoxContainer.new(), 14)
	_label(blood, "壳：当他死过几次，血、伤害、架刀跟着换", INK)
	var steps: Array = main.hero.Nums.SHELL.map(func(row: Dictionary) -> int: return row["from"])
	_row(blood, main.hero.Nums.SHELL.map(func(row: Dictionary) -> String: return "%d 次 %s" % [row["from"], row["name"]]), func() -> int: return steps.rfind_custom(func(n: int) -> bool: return main.deaths >= n),
		func(i: int) -> void: main.set_deaths(steps[i]))
	_label(tries, "招式：打着顺不顺手", INK)
	var moves: GridContainer = _grid(tries, 4)
	var keys: Dictionary[String, String] = main.hud.Keys.names()
	for id: String in main.hero.moves.known():
		var how: String = main.hero.moves.HOW[id].format(keys) if main.hero.moves.HOW.has(id) else keys[id]
		if id in main.hero.moves.SLASH:
			how += "，轮着出"
		_label(moves, "%s（%s）" % [main.hero.moves.get_move(id)["title"], how])
		_row(moves, main.picks.SAY, func() -> int: return main.picks.SAY.find(main.picks.moves.get(id, "")),
			func(i: int) -> void: main.picks.moves[id] = main.picks.SAY[i])
	_note = _label(tries, "")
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
