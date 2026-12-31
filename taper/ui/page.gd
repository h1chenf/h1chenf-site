extends "res://ui/pen.gd"
## 一整页菜单的底子：标题（title.gd）、停住（pause.gd）、设置（options.gd）都从它长出来。开着的时候游戏停着，见 main.gd 的 halted()。
## 每次打开重新搭；开着的时候窗口拖大拖小了，也照新的大小重搭（_fit），字一直不小于 15 个点。鼠标点，或者方向键选、回车定，手柄也行；Esc、手柄 B 退回去。
## 停住、设置写在一张白蜡纸上（_sheet），跟地图是同一张纸，眼前这一幕隔着纸还隐隐看得见；标题、选档的字写在黑里（_dark）。
## 关掉的那一下马上就能玩，纸和字自己淡下去（Bye），不拦着他。
## 声音也在这儿：open() 摊开一声，按钮按下去一声，他自己挪到别的按钮上一声，back() 合上一声。按钮用 _button() 摆、替他选用 _pick()，就都有了。
##
## 字体、笔画、窗是 tools/taper/menu/ 做的，出来的在 ui/menu/，别手改。

const SONG: FontFile = preload("res://ui/menu/song.woff2")       ## 写所有的话。里头没有的字，用系统的字顶上
const FANG: FontFile = preload("res://ui/menu/fang.woff2")       ## 只写名字和页头，里头就那几个字，加字改 type.py 的 HEAD
const STROKES: Texture2D = preload("res://ui/menu/strokes.png")  ## 几笔长条的墨，颜色在这儿染
const RINGS: Texture2D = preload("res://ui/menu/rings.png")      ## 圈、墨点
const STROKE: Dictionary[String, Rect2] = {
	"under": Rect2(0, 0, 256, 16), "track": Rect2(0, 16, 256, 24), "fill": Rect2(0, 40, 256, 24),
	"ring": Rect2(0, 0, 160, 96), "dot": Rect2(168, 0, 32, 32), "dot_on": Rect2(208, 0, 44, 44),
}
const NOISE: Texture2D = preload("res://ui/map/noise.webp")
const SHEET: Texture2D = preload("res://ui/map/paper.webp")
const INK: Color = Color(0.10, 0.10, 0.105)          ## 纸上的字：选中的、要紧的
const GREY: Color = Color(0.25, 0.254, 0.26)         ## 纸上别的字
const PALE: Color = Color(0.37, 0.375, 0.38)         ## 纸上点不了的
const LIGHT: Color = Color(0.87, 0.875, 0.865)       ## 黑里的字：选中的
const DUSK: Color = Color(0.54, 0.55, 0.565)         ## 黑里别的字
const GONE: Color = Color(0.30, 0.31, 0.32)          ## 黑里点不了的
const SIDE: float = 0.55             ## 能点的字左右各空出几个字宽
const LAY: float = 16.0              ## 纸盖上来用几格
const LIFT: float = 10.0             ## 纸撤走用几格

var main: Node3D
var on_paper: bool = false           ## 这一页写在纸上：从一页纸换到另一页，纸不动，只换字
var sheer: float = 0.0               ## 这一页的纸有多透：0 底下那一幕只隐隐看得见，1 看得清楚。字少的页才用
var _first: Control                  ## 打开时选中哪个
var _quiet: bool = false             ## 打开时不出声
var _picking: bool = false           # 正替他选，不是他自己挪过去的
var _paper: ColorRect                # 那张纸，没有就是空的
var _words: Control                  # 这一页的字
var _t: float = 0.0                  # 打开以后过了几格
var _laid: bool = false              # 打开的时候纸已经在了
var _sure: Button                    # 问话里点了就真清掉的那一格
var _forget: Callable                # 不问了，回到问之前选着的那个
var _warmer: SubViewport             # 先编好着色器用的，编完就扔
var _cut_for: Array = []             # 照多大的窗口搭的
var _still: int = 0                  # 窗口有几格没再变了

static var _face: FontFile
static var _thin: float = 0.0        # 这会儿的纸有多透。从一页换到另一页，慢慢变过去


## 写字用的那份字体。
static func song() -> FontFile:
	if _face == null:
		_face = SONG
		_face.fallbacks = [font()]
	return _face


func _init() -> void:
	super()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	_warm([_paint("sheet")])


## laid = 从另一页纸换过来的，纸已经在了。
func open(laid: bool = false) -> void:
	if not _quiet:
		main.sound.menu("open")
	_laid = laid
	_t = 0.0
	_cut_for = [size, get_viewport().get_final_transform().get_scale()]
	_build()
	_thin = _thin if laid else sheer
	visible = true
	_step()
	if _first != null:
		_pick(_first)


## stay = 接着还是一页纸，纸留着，只有字淡掉。
func close(stay: bool = false) -> void:
	if not visible:
		return
	visible = false
	if _words != null:
		var bye: Bye = Bye.new()
		get_parent().add_child(bye)
		get_parent().move_child(bye, get_index() + 1)
		bye.take(self, null if stay else _paper, _words)
		_paper = null
		_words = null


## 按 Esc、手柄 B：退一层。
func back() -> void:
	main.sound.menu("back")
	close()


func _physics_process(_delta: float) -> void:
	if visible:
		_t += 1.0
		_fit()
		_step()


## 窗口拖大拖小了：等他拖完，照新的大小重搭一遍，选着哪个还选哪个。
func _fit() -> void:
	var now: Array = [size, get_viewport().get_final_transform().get_scale()]
	if _cut_for == now or _words == null:
		_still = 0
		return
	_still += 1
	if _still < 8:
		return
	if asking():
		_forget.call()                   # 重搭出来的是没在问的样子
	var at: int = _spots().find(get_viewport().gui_get_focus_owner())
	_build()
	_cut_for = now
	var all: Array[Node] = _spots()
	_pick(all[at] if at >= 0 and at < all.size() else _first)          # 一个都不选，键盘就挪不动了


## 这一页上选得着的，从头到尾。
func _spots() -> Array[Node]:
	return find_children("*", "Control", true, false).filter(func(c: Control) -> bool: return c.focus_mode == Control.FOCUS_ALL)


## 每一格走一下：纸盖上来，字跟着出来。
func _step() -> void:
	if _paper != null:
		_thin = move_toward(_thin, sheer, 1.0 / LAY)
		(_paper.material as ShaderMaterial).set_shader_parameter("sheer", smoothstep(0.0, 1.0, _thin))
		_wet(_paper.material, _t, 1.0 if _laid else _t / LAY)
	if _words != null:
		_words.modulate.a = smoothstep(0.0, 8.0, _t) if _laid else smoothstep(LAY * 0.4, LAY, _t)


## 替他选中这一个，不出声。
func _pick(c: Control) -> void:
	_picking = true
	c.grab_focus()
	_picking = false


## 他自己挪到这一个上，响一声。鼠标指着哪个，就是选中哪个，亮着的一直只有一个。
func _heed(c: Control) -> void:
	c.focus_entered.connect(func() -> void:
		if not _picking:
			main.sound.menu("move"))
	c.mouse_entered.connect(func() -> void:
		if c.focus_mode == Control.FOCUS_ALL and _open_to(c):
			c.grab_focus())


## 这会儿鼠标指着它，算不算选中它。给用户试的那一大片开关不算，只变个颜色，不然扫过去响一串。
func _open_to(c: Control) -> bool:
	return not (c is Button and c.toggle_mode)


func _build() -> void:
	pass


## 正问着一句，等他答。
func asking() -> bool:
	return _sure != null and not _sure.disabled


func _clear() -> void:
	for c: Node in get_children():
		if c != _warmer:
			remove_child(c)
			c.queue_free()
	_paper = null
	_words = null
	_sure = null


## 铺一张纸，正中放一列，返回那一列。
func _sheet(gap: int, px: int) -> VBoxContainer:
	_clear()
	theme = _look(px, INK, GREY, PALE)
	_paper = _full(_paint("sheet"))
	var mid: CenterContainer = CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	_words = mid
	return _box(mid, VBoxContainer.new(), gap)


## 黑里写字的那种：不铺纸，返回一整屏的一层，字自己摆。
func _dark(px: int) -> Control:
	_clear()
	theme = _look(px, LIGHT, DUSK, GONE)
	_words = Control.new()
	_words.set_anchors_preset(Control.PRESET_FULL_RECT)
	_words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_words)
	return _words


## 会清掉东西的，先问一句。问话占的那一行一直留着，点了以后别的按钮不挪地方，连点两下、想点退出都不会误点成确定。
## 返回一个 func(words, act)：叫它就问出来，点了确定才做 act。
func _ask(col: Container, yes: String) -> Callable:
	var line: HBoxContainer = _box(col, HBoxContainer.new(), 14)
	var words: Label = _label(line, " ", theme.get_color("font_focus_color", "Button"))
	var todo: Array[Callable] = [Callable()]
	var from: Array[Control] = [null]
	var sure: Button = _button(line, yes, func() -> void: todo[0].call())
	var no: Button = _button(line, "算了", Callable())
	_sure = sure
	var show_it: Callable = func(on: bool) -> void:
		line.modulate.a = float(on)
		for b: Button in [sure, no]:
			b.disabled = not on
			b.focus_mode = Control.FOCUS_ALL if on else Control.FOCUS_NONE
	show_it.call(false)
	_forget = func() -> void:
		show_it.call(false)
		_pick(from[0] if is_instance_valid(from[0]) else _first)
	no.pressed.connect(_forget)
	return func(say: String, act: Callable) -> void:
		words.text = say
		todo[0] = act
		from[0] = get_viewport().gui_get_focus_owner()
		show_it.call(true)
		_pick(no)                        # 拿键盘、手柄选的，再按一下是算了


## 字的样子：平时灰，指着、选中了就黑（黑底上就亮）；选中的底下有一笔，挑定了的圈起来。没有框。
func _look(px: int, strong: Color, plain: Color, off: Color) -> Theme:
	var t: Theme = Theme.new()
	t.default_font = song()
	t.default_font_size = px
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		var b: StyleBox = StyleBoxEmpty.new()
		if "pressed" in state:
			b = _stroke("ring", strong)
		elif state == "focus":
			b = _stroke("under", Color(strong, 0.92 if strong.v < 0.5 else 0.62))
			(b as StyleBoxTexture).texture_margin_bottom = 16.0
			(b as StyleBoxTexture).draw_center = false       # 只要底下那一笔，不然窄的字后头会蒙上一块灰
			(b as StyleBoxTexture).expand_margin_bottom = 5.0
		b.content_margin_left = px * SIDE
		b.content_margin_right = px * SIDE
		b.content_margin_top = 4.0
		b.content_margin_bottom = 6.0
		t.set_stylebox(state, "Button", b)
	t.set_color("font_color", "Button", plain)
	t.set_color("font_disabled_color", "Button", off)
	if strong.v > 0.5:                   # 写在黑里的，底下垫一圈黑：灯在水边的那几处，标题那行字底下是映着天的水
		for kind: String in ["Button", "Label"]:
			t.set_constant("outline_size", kind, roundi(px * 0.30))
			t.set_color("font_outline_color", kind, Color(0.0, 0.0, 0.0, 0.50))
	for c: String in ["font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(c, "Button", strong)
	for s: Array in [["slider", "track", plain], ["grabber_area", "fill", plain], ["grabber_area_highlight", "fill", strong]]:
		var b: StyleBoxTexture = _stroke(s[1], s[2])
		b.content_margin_top = 12.0
		b.content_margin_bottom = 12.0
		t.set_stylebox(s[0], "HSlider", b)
	t.set_icon("grabber", "HSlider", _drop("dot"))
	t.set_icon("grabber_highlight", "HSlider", _drop("dot_on"))
	return t


func _stroke(id: String, c: Color) -> StyleBoxTexture:
	var b: StyleBoxTexture = StyleBoxTexture.new()
	b.texture = RINGS if id == "ring" else STROKES
	b.region_rect = STROKE[id]
	b.modulate_color = c
	return b


func _drop(id: String) -> AtlasTexture:
	var a: AtlasTexture = AtlasTexture.new()
	a.atlas = RINGS
	a.region = STROKE[id]
	return a


func _box(to: Node, b: BoxContainer, gap: int) -> BoxContainer:
	b.add_theme_constant_override("separation", gap)
	to.add_child(b)
	return b


## 一排能点的字，头一个跟上下的字左边对齐。
func _line_up(to: Container, gap: int) -> HBoxContainer:
	var m: MarginContainer = MarginContainer.new()
	m.add_theme_constant_override("margin_left", -int(theme.default_font_size * SIDE))
	to.add_child(m)
	return _box(m, HBoxContainer.new(), gap)


func _grid(to: Container, columns: int, across: int = 26) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = columns
	g.add_theme_constant_override("h_separation", across)
	g.add_theme_constant_override("v_separation", 6)
	to.add_child(g)
	return g


## 空一截。
func _gap(to: Container, tall: float) -> void:
	var g: Control = Control.new()
	g.custom_minimum_size.y = tall
	to.add_child(g)


func _label(to: Node, s: String, c: Color = GREY) -> Label:
	var l: Label = Label.new()
	l.text = s
	l.add_theme_color_override("font_color", c)
	to.add_child(l)
	return l


## 页头、名字：换一套字，大一号。
func _head(to: Node, s: String, px: int, c: Color) -> Label:
	var l: Label = _label(to, s, c)
	l.add_theme_font_override("font", FANG)
	l.add_theme_font_size_override("font_size", px)
	return l


func _button(to: Node, s: String, act: Callable) -> Button:
	var b: Button = Button.new()
	b.text = s
	_heed(b)
	b.pressed.connect(main.sound.menu.bind("press"))         # 先响再办事：办的事自己有声音的，顶掉这一声
	if act.is_valid():
		b.pressed.connect(act)
	to.add_child(b)
	return b


# ---------------- 纸、窗的料子 ----------------

static func _paint(id: String) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load("res://ui/menu/%s.gdshader" % id)
	m.set_shader_parameter("paper", SHEET)
	m.set_shader_parameter("noise", NOISE)
	return m


## 铺满一屏的一层。
func _full(m: ShaderMaterial) -> ColorRect:
	var r: ColorRect = ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.material = m
	add_child(r)
	return r


## 纸这会儿盖上来几成（on），颗粒走到哪了（t）。
func _wet(m: ShaderMaterial, t: float, on: float) -> void:
	_facts(self, m, t)
	m.set_shader_parameter("on", clampf(on, 0.0, 1.0))


static func _facts(c: Control, m: ShaderMaterial, t: float) -> void:
	var view: Viewport = c.get_viewport()
	m.set_shader_parameter("win", Vector3(0.0, 0.0, 1920.0))
	m.set_shader_parameter("screen", view.get_visible_rect().size * view.get_final_transform().get_scale().x)
	m.set_shader_parameter("clock", t / 60.0)


## 显卡头一回画一种材质，要现编着色器，那一格会卡一下（look/warm.gd 说的那件事）。进游戏时先在一张两个点大的画上画一遍。
func _warm(all: Array[ShaderMaterial]) -> void:
	_warmer = SubViewport.new()
	_warmer.size = Vector2i(2, 2)
	_warmer.render_target_update_mode = SubViewport.UPDATE_ONCE
	for m: ShaderMaterial in all:
		var r: ColorRect = ColorRect.new()
		r.size = Vector2(2.0, 2.0)
		r.material = m
		_warmer.add_child(r)
	add_child(_warmer)
	for i: int in 2:
		await RenderingServer.frame_post_draw
	_warmer.queue_free()


## 关掉的那一页剩下的纸和字：自己淡下去，淡完就没了。点不着，也不拦按键。
class Bye extends Control:
	var _sheet: ColorRect
	var _said: Control
	var _t: float = 0.0
	var _from: float = 1.0           # 还没盖满就关了的，从那儿退

	func _init() -> void:
		set_anchors_preset(Control.PRESET_FULL_RECT)          # 要在放上去以前写，放上去再写就没有大小了
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func take(page: Control, paper: ColorRect, words: Control) -> void:
		texture_filter = page.texture_filter
		theme = page.theme
		_sheet = paper
		_said = words
		_from = words.modulate.a
		for c: Control in [paper, words]:
			if c != null:
				c.reparent(self, false)
		for c: Node in words.find_children("*", "Control", true, false) + [words]:
			(c as Control).mouse_filter = Control.MOUSE_FILTER_IGNORE
			(c as Control).focus_mode = Control.FOCUS_NONE

	func _physics_process(_delta: float) -> void:
		_t += 1.0
		_said.modulate.a = _from * (1.0 - smoothstep(0.0, LIFT * 0.6, _t))
		if _sheet != null:
			(_sheet.material as ShaderMaterial).set_shader_parameter("on", (1.0 - _t / LIFT) * maxf(_from, 0.5))
		if _t >= LIFT:
			queue_free()
