extends RefCounted
## 标题、选档、设置：三个档各走各的；改键两个对调、不会有动作没了键；设置写盘再读回来一样；菜单开着游戏停着，关菜单那一下不算出招。
## 样子：标题的字不压在人身上，接着走以后镜头回到平时；她的影子跟着壳变淡；窗口多大字都不出屏幕、不叠在一起、每个字字体里都有。

const Lamps: GDScript = preload("res://world/lamps.gd")
const Save: GDScript = preload("res://core/save.gd")
const Settings: GDScript = preload("res://core/settings.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const Page: GDScript = preload("res://ui/page.gd")
const DIR: String = "user://自检菜单"
const LAPTOP: Vector2i = Vector2i(1152, 648)         ## 1080p 的笔记本，开出来的小窗口这么大

var t: Node
var m: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	_clean()
	var big: Vector2i = m.get_window().size
	m.get_window().size = Vector2i(1920, 1080)          # 不开窗口跑的时候，窗口只有 64 个点见方
	var was: String = Save.keep_in(DIR)
	m.settings.path = DIR + "/settings.json"
	m._slot = 0
	m.save.on = true
	m.take_slot(1)
	await _slots()
	await _title()
	await _fits()
	await _halt()
	await _fold()
	await _options()
	_keys()
	_kept()
	await _away()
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
	m.get_window().size = big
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
	var rows: Array[Button] = m.title.windows
	t.ok(rows.size() == 3 and "崖脚" in rows[0].text and rows[1].text == "空的" and rows[2].text == "空的", "三扇窗，走到哪、空不空，写得对", rows.map(func(b: Button) -> String: return b.text))
	t.ok(rows[0].has_focus(), "选中的是上回走的那个")
	rows[1].pressed.emit()
	rows[2].pressed.emit()
	await t.ticks(4)
	m._menu()
	t.ok(m.halted() and m.title.going == 1, "挑中了就过去，路上再点、按 Esc 都不算", m.title.going)
	await t.ticks(m.title.KINDLE + m.title.DARKEN + m.title.DRIFT)
	t.ok(not m.halted() and m.room_id == "shop" and m.deaths == 0 and m.settings.slot == 2 and m.hero.full == int(m.hero.Nums.shell(0)["hp"]), "换到空档，从头走，壳也是裸的", [m.room_id, m.deaths, m.settings.slot])
	var at: Vector2 = m.cam.unproject_position(m.room.find_child("lamp_0", true, false).global_position)
	t.ok(m.title._to.distance_to(at) < 60.0, "那点火停在她桌上那盏灯上", [m.title._to, at])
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
	await t.ticks(m.falls() + 10)
	t.ok(m.save.deaths == 2 and m.room_id == "cliff" and not m.hero.dead and m._black.color.a == 0.0 and not m.hero.pad.deaf and _disk(2).deaths == 1, "正碎着就回标题换档：不串档，也不会醒了又黑一回，碎的那次还在", [m.save.deaths, m._black.color.a, _disk(2).deaths])
	m.to_title()
	_button(m.title, "换一个档").pressed.emit()
	var wipes: Array[Button] = m.title.wipes
	m.title.windows[0].grab_focus()
	var walk: Array = []
	for go: String in ["right", "down", "up", "right", "right", "left"]:
		_go(go)
		walk.append(m.get_viewport().gui_get_focus_owner())
	t.ok(walk == [m.title.windows[1], wipes[1], m.title.windows[1], m.title.windows[2], m.title.windows[0], m.title.windows[2]], "键盘、手柄：左右挑窗，往下是清掉，往上回来，到头了绕回去", walk)
	var mouse: Array = []
	for c: Control in [m.title.windows[1], wipes[1], wipes[0], m.title.windows[2]]:
		_point(c)
		mouse.append(m.get_viewport().gui_get_focus_owner() == c)
	t.ok(mouse == [true, true, true, true], "鼠标指着哪扇窗、哪个清掉，就是哪个，不用先点", mouse)
	await t.ticks(40)
	t.ok(m.title._on[2] < 0.01 and m.title._on[0] > 0.2 and m.title._on[0] < 0.4 and m.title._cold[2] > 0.05, "指着空的那扇：灯不亮，里头看得见空着；别的暗下去", [m.title._on, m.title._cold])
	t.ok(wipes.size() == 3 and not wipes[1].disabled and wipes[2].disabled, "空档没有东西可清")
	wipes[1].grab_focus()
	wipes[1].pressed.emit()
	t.ok(_disk(2).deaths == 1 and _button(m.title, "算了").has_focus(), "清档先问一句，选中的是算了")
	m.get_window().size = Vector2i(1280, 720)
	await t.ticks(20)
	t.ok(not m.title.asking() and wipes[1].has_focus(), "正问着的时候拖了窗口：问话收了，还选着刚才那个清掉，键盘挪得动", m.get_viewport().gui_get_focus_owner())
	m.get_window().size = Vector2i(1920, 1080)
	await t.ticks(20)
	wipes[1].grab_focus()
	wipes[1].pressed.emit()
	_button(m.title, "清掉，不要了").pressed.emit()
	t.ok(_disk(2).fresh() and not _disk(1).fresh() and m.title.visible, "清的是那一个，别的不动")
	t.ok(m.title.windows[1].has_focus() and m.title.windows[1].text == "空的", "清完还指着那扇窗，写着空的", m.title.windows[1].text)
	m._menu()
	t.ok(m.title.visible and _button(m.title, "接着走") != null, "Esc 退回标题")
	m._menu()
	t.ok(m.title.visible, "标题上再按 Esc 不会掉进游戏")
	m.title.close()


## 标题：画面拉远了，字在他脚底下；接着走，镜头自己回到平时。碎得越多，窗里她的影子越淡。
func _title() -> void:
	for lamp: String in ["yakou", "yajiao", ""]:
		m.save.lamp = lamp
		m.save.home = false
		m.save.deaths = 0
		m.to_title()
		await t.ticks(2)
		var foot: float = m.cam.unproject_position(m.hero.position).y
		var words: Button = _button(m.title, "换一个档")
		t.ok(words.get_global_rect().position.y > foot, "字写在他脚底下的黑里，不压在人身上", [lamp, foot, words.get_global_rect().position.y])
		if lamp == "":
			t.ok(words.get_theme_constant("outline_size", "Button") > 0 and words.get_theme_constant("outline_size", "Label") > 0, "标题的字底下垫着一圈黑，灯在水边的那几处也看得清")
		var head: float = m.cam.unproject_position(m.hero.position + Vector3(0.0, 1.75, 0.0)).y
		if lamp != "":
			t.ok(m.cam.title == 1.0 and foot - head < 1080.0 * 1.75 / 10.5 * 0.9, "标题上镜头停得比平时远", [lamp, foot - head])
		m.title.close()
		t.ok(not m.halted(), "点了接着走，当场就能动")
		var last: float = m.cam.size
		var jump: float = 0.0
		for i: int in 240:
			await t.ticks(1)
			jump = maxf(jump, absf(log(m.cam.size / last)))
			last = m.cam.size
		var now: Array = [m.cam.position, m.cam.size, m.cam.frustum_offset]
		m.cam.snap()
		t.ok(m.cam.position.distance_to(now[0]) < 0.02 + absf(m.cam.LEAD) and absf(m.cam.size - now[1]) < 0.001 and m.cam.frustum_offset.distance_to(now[2]) < 0.001 and m.cam.title == 0.0, "过一会儿镜头跟平时一模一样", [lamp, now, m.cam.position])
		t.ok(jump < 0.05, "镜头是推回去的，中间不跳", [lamp, jump])
	m.save.lamp = "yajiao"
	var said: Array = []
	for n: int in [0, 1, 9, 17]:
		m.save.deaths = n
		m.title.open()
		m.title._turn(true)
		said.append([m.title._her[m.settings.slot - 1], m.title._less[m.settings.slot - 1]])
	t.ok(said[0] == [1.0, 0.0] and said[1] == [1.0, 1.0], "头一次碎了以后，窗里她的影子照样黑，只少一条", said)
	t.ok(said[2][0] < 0.7 and said[3][0] < 0.2 and said[2][1] == 1.0 and said[3][1] == 1.0, "再往后越来越淡，最重的那一段几乎看不见", said)
	_pane()
	m.title.close()
	await t.ticks(20)
	t.ok(m.title.get_parent().get_children().all(func(c: Node) -> bool: return c.get_script() == null or not c is Page.Bye), "关掉的那一页自己收拾干净")


## 窗里那张画：离火苗一百二十五个点以外没有颜色，火苗边上有；猫的影子落在台子上，不悬着。
func _pane() -> void:
	var one: Image = m.title.ROOM.get_image()
	var z: float = one.get_width() / (m.title.HALF * 2.0)
	var fire: Vector2 = (m.title.FIRE + Vector2(m.title.HALF, 0.0)) * z
	var odd: Array = []
	for y: int in range(4, one.get_height(), 24):
		for x: int in range(4, one.get_width(), 24):
			var c: Color = one.get_pixel(x, y)
			if c.s * c.v > 0.015 and fire.distance_to(Vector2(x, y)) > 125.0 * z:
				odd.append([x, y, c])
	var warm: float = one.get_pixelv(Vector2i(fire) + Vector2i(roundi(-30.0 * z), 0)).s
	t.ok(odd.is_empty() and warm > 0.15, "窗里只有火苗边上有颜色", [odd.slice(0, 3), warm])
	var shade: Image = m.title.SHADE.get_image()
	var cut: Rect2i = Rect2i()
	for y: int in shade.get_height():
		for x: int in shade.get_width():
			if shade.get_pixel(x, y).b > 0.5:
				cut = Rect2i(x, y, 1, 1) if cut.size == Vector2i.ZERO else cut.expand(Vector2i(x, y))
	var mid: int = cut.get_center().x
	var top: float = shade.get_pixel(mid, cut.position.y).r
	t.ok(cut.size.x in range(6, 16) and top < 0.3 and shade.get_pixel(mid, cut.position.y + 20).r > 0.9 and shade.get_pixel(mid, cut.end.y - 3).r > 0.3, "少掉的那一条从肩膀顶上切到台子，两头都切断了", [cut, top])
	var two: Image = m.title.SHADE.get_image()
	var foot: float = 0.0
	for x: int in two.get_width():
		foot = maxf(foot, two.get_pixel(x, 538).g)
	t.ok(foot > 0.8, "猫的影子一直到台子上", foot)


## 从标题进来的（main.args 里有 title）：停住那页只有菜单，试玩的开关收成一行，点了才摊开，再点收回去。
func _fold() -> void:
	var says: Callable = func() -> Array: return m.pause._spots().map(func(c: Control) -> String: return c.text)
	m.args["title"] = ""
	m.pause._ready()
	m.args.erase("title")
	m.pause.open()
	t.ok(says.call() == ["接着玩（Esc）", "设置", "回标题", "退出", "试玩开关"], "从标题进来，停住那页只有菜单", says.call())
	_button(m.pause, "试玩开关").pressed.emit()
	await t.ticks(2)
	t.ok(says.call().has("重来（Z）") and says.call().size() > 60 and _button(m.pause, "收起试玩开关").has_focus(), "点开，试玩的开关都在，还停在这一行上", says.call().size())
	_button(m.pause, "收起试玩开关").pressed.emit()
	await t.ticks(2)
	t.ok(says.call().size() == 5 and _button(m.pause, "试玩开关").has_focus(), "再点，收回去", says.call())
	await t.ticks(20)
	t.ok(m.pause._paper.material.get_shader_parameter("sheer") == 1.0, "就几个字的时候，隔着纸看得清那一幕")
	m.options.open_from(m.pause)
	t.ok(m.options._paper.material.get_shader_parameter("sheer") > 0.8, "换到设置，纸一点一点厚起来，不跳")
	await t.ticks(20)
	t.ok(m.options._paper.material.get_shader_parameter("sheer") == 0.0, "字多的页，纸是厚的")
	m.options.back()
	await t.ticks(2)
	m.pause.close()
	m.pause._ready()
	m.pause.open()
	t.ok(says.call().size() > 60, "走第一章.bat 那几个进来的，照旧摊着", says.call().size())
	m.pause.close()
	await t.ticks(20)


## 几种窗口：字都在屏幕里，能点的不叠在一起，屏幕上不小于 15 个点，字体里都有这个字。
func _fits() -> void:
	var w: Window = m.get_window()
	var song: FontFile = Page.song()
	for big: Vector2i in [Vector2i(1920, 1080), Vector2i(960, 540), Vector2i(900, 700), Vector2i(1200, 900), Vector2i(2560, 1080), LAPTOP]:
		w.size = big
		m.hud.dense = 1.5 if big == LAPTOP else 1.0
		await t.ticks(2)
		m.to_title()
		await _fit(m.title, "标题", big, song)
		m.title._turn(true)
		m.title.wipes[0].pressed.emit()
		await _fit(m.title, "选档", big, song)
		m.options.open_from(m.title)
		await _fit(m.options, "设置", big, song)
		m.options.close()
		m.pause.open()
		await _fit(m.pause, "停住", big, song)
		if big.x == 1200:                # 开着的时候拖窗口
			var spot: Control = m.pause._spots()[2]
			spot.grab_focus()
			w.size = Vector2i(960, 540)
			await t.ticks(20)
			t.ok(m.pause._spots()[2].has_focus() and m.pause._spots()[2] != spot, "开着的时候拖了窗口，照新的大小重搭，选着哪个还选哪个")
			await _fit(m.pause, "拖过的停住", Vector2i(960, 540), song)
		m.pause.close()
		m.pause.spread = false
		m.pause.open()
		await _fit(m.pause, "收着开关的停住", big, song)
		m.pause.close()
		m.pause.spread = true
	t.ok(m.hud.least(22) == 30, "屏幕缩放开到一倍半的笔记本，小字跟着大，大到排得下为止", m.hud.least(22))
	w.size = Vector2i(1920, 1080)
	m.hud.dense = 1.5
	await t.ticks(2)
	t.ok(m.hud.least(22) == 23 and m.hud.least(28) == 28, "全屏的时候本来就够大，不动", [m.hud.least(22), m.hud.least(28)])
	m.hud.dense = 1.0
	await t.ticks(2)


func _fit(page: Control, what: String, big: Vector2i, song: FontFile) -> void:
	await t.get_tree().process_frame
	await t.get_tree().process_frame
	var all: Rect2 = Rect2(Vector2.ZERO, m.get_viewport().get_visible_rect().size)
	var one: float = m.get_viewport().get_final_transform().get_scale().y
	var out: Array = []
	var small: Array = []
	var lost: Array = []
	var held: Array[Control] = []
	for c: Control in page.find_children("*", "Control", true, false):
		var says: String = c.text if c is Label or c is Button else ""
		if says.strip_edges() == "" and not c is Slider:
			continue
		if not all.encloses(c.get_global_rect()):
			out.append([says, c.get_global_rect()])
		if says != "":
			var kind: String = "Button" if c is Button else "Label"
			var f: Font = c.get_theme_font("font", kind)
			if c.get_theme_font_size("font_size", kind) * one < 14.9:
				small.append([says, c.get_theme_font_size("font_size", kind) * one])
			for ch: String in says:
				if not (f if f == Page.FANG else song).has_char(ch.unicode_at(0)):
					lost.append(ch)
		if c is Button or c is Slider:
			held.append(c)
	var over: Array = []
	for i: int in held.size():
		for j: int in i:
			if held[i].get_global_rect().grow(-1.0).intersects(held[j].get_global_rect().grow(-1.0)):
				over.append([held[i], held[j]])
	t.ok(out.is_empty() and small.is_empty() and over.is_empty() and lost.is_empty(), "%s，窗口 %d×%d：字都在屏幕里、不叠、够大、字体里都有" % [what, big.x, big.y], [out, small, over, lost])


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


## 他切到别的窗口、手柄断了：停住等他。切回来接着走；正打着的等他按下头一个键，那一下照算。
func _away() -> void:
	m.enter_room("grey")
	await t.put(0.0)
	var h: Node3D = m.hero
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	t.ok(not m.gone, "自检、拍图的时候没人坐在跟前，切不切窗口不管")
	m.wary = true
	t.hold("right")
	await t.ticks(20)
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await t.ticks(2)
	var x: float = h.position.x
	await t.ticks(20)
	t.ok(h.position.x == x and m.halted() and not m.paged() and m.hud.visible and m.sound.sheet, "切到别的窗口，当场停住，画面不盖东西，雨退远", [h.position.x - x, m.hud.visible, m.sound.sheet])
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	await t.ticks(20)
	t.ok(h.position.x > x + 0.3 and not m.gone and not m.sound.sheet, "切回来，接着走", h.position.x - x)
	t.release()
	m.pause.open()
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	m.pause.close()
	await t.ticks(2)
	t.ok(not m.halted(), "开着菜单切出去的，回来关掉菜单就走")
	m.enter_room("crane")
	var c: Node3D = m.foes()[0]
	h.reset(Vector2(c.position.x - 5.0, m.room.height(c.position.x - 5.0)), 1)
	var guard: int = 0
	while not m.fighting() and guard < 300:
		guard += 1
		await t.ticks(1)
	await t.ticks(30)
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await t.ticks(2)
	var was: Array = [c.position, c.state, h.position, m.tally["ticks"]]
	await t.ticks(60)
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)
	await t.ticks(60)
	t.ok(guard < 300 and m.gone and was == [c.position, c.state, h.position, m.tally["ticks"]], "正打着的，切回来还停着，等他手放稳", [guard, m.gone, was, m.tally["ticks"]])
	var e: InputEventKey = _event(Keys.row("dodge")[1][0])
	e.pressed = false
	m._input(e)
	t.ok(m.gone, "松开的那一下不算：切窗口的时候手上那个键总要松的")
	e.pressed = true
	await t.get_tree().process_frame
	m._input(e)
	t.hold("dodge")
	await t.ticks(3)
	t.ok(not m.gone and m.tally["ticks"] > was[3] and h.position != was[2], "按下头一个键就接着打，那一下照算", [m.tally["ticks"] - was[3], h.position - was[2]])
	t.release()
	m.enter_room("grey")
	await t.put(0.0)
	m.hud.teach.with_pad = false
	m._on_pad(Keys._held, false)
	t.ok(not m.pause.visible, "拿键盘玩着的，手柄断了不碍事")
	m.hud.teach.with_pad = true
	m._on_pad(Keys._held + 1, false)
	t.ok(not m.pause.visible, "断的是另一个手柄，不碍事")
	m._on_pad(Keys._held, false)
	var said: Button = _button(m.pause, m.pause.why) if m.pause.why != "" else null
	t.ok(m.pause.visible and said != null and said.disabled and m.get_viewport().gui_get_focus_owner() == m.pause._first, "正拿着的手柄断了，停住，写一句为什么，选着的还是接着玩", m.pause.why)
	m.pause.close()
	m.pause.open()
	t.ok(m.pause.why == "", "下回自己停的，没有这一句")
	m.pause.close()
	m.hud.teach.with_pad = false
	m.wary = false
	await t.ticks(4)


## 手柄上印的字各家不一样：认得出是哪家，键名就照那家的写，页开着的时候换手柄也当场换；认不出的照微软的写。
func _makers() -> void:
	for who: Array in [["PS5 Controller", "", ["圈", "R1", "L2", "创建键"]], ["Wireless Controller", "1356", ["圈", "R1", "L2", "SHARE"]], ["Nintendo Switch Pro Controller", "", ["A", "R", "ZL", "减号键"]],
			["Xbox Series X Controller", "1118", ["B", "RB", "LT", "Back"]], ["谁家的都不是", "", ["B", "RB", "LT", "Back"]]]:
		m._met_pad(Keys.meet(Keys.maker_of(who[0], who[1])))
		var said: Array = ["attack", "parry", "map", "use"].map(func(a: String) -> String: return m.options._cells[a][1].text)
		t.ok(said == who[2], "%s，键名照它那家印的写" % who[0], said)
	var lost: PackedStringArray = []
	for who: String in Keys.PRINTED:
		for ch: String in "".join(Keys.PRINTED[who].values()):
			if not Page.SONG.has_char(ch.unicode_at(0)):
				lost.append(ch)
	t.ok(lost.is_empty(), "各家的键名，每个字字体里都有", lost)


func _options() -> void:
	m.pause.open()
	_button(m.pause, "设置").grab_focus()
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
	_makers()
	m._menu()
	t.ok(m.pause.visible and not m.options.visible and m.get_viewport().gui_get_focus_owner() == _button(m.pause, "设置"), "退回去还是停住那页，还停在设置上", m.get_viewport().gui_get_focus_owner())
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


## 按一下方向，挪到哪儿算哪儿。
func _go(way: String) -> void:
	for down: bool in [true, false]:
		var e: InputEventAction = InputEventAction.new()
		e.action = "ui_" + way
		e.pressed = down
		m.get_viewport().push_input(e)


## 鼠标挪到它正中。
func _point(c: Control) -> void:
	var e: InputEventMouseMotion = InputEventMouseMotion.new()
	e.position = c.get_global_rect().get_center()
	e.global_position = e.position
	e.relative = Vector2(40.0, 0.0)          # 挪得够远，指针才出来，见 ui/pointer.gd
	m.get_viewport().push_input(e, true)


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
