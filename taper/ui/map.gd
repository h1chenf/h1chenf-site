extends "res://ui/pen.gd"
## 地图。按一下，眼前这一幕往后退，雾变成白蜡纸：走过的房间是站在纸上的黑影，没走过的是洇过来的墨，空白的纸是那边没东西。他站的那一格是当场从游戏里拍的，只有那儿在下雨。
## 再按一下看整张图，第三下回游戏；Esc、手柄 B 随时直接回去。整张图上左右挑一个去过的地区，砍、跳、点灯那几个键都是凑近看。
## 打着、倒着、换着房间打不开。开着的时候游戏停着，由 main 一格一格叫 step()。
##
## 影子和墨是先画好、算好的（tools/taper/map/draw/，出来的图和表在 ui/map/）。加一间房：那边画好，这里 PLACES 添一行。

const Keys: GDScript = preload("res://core/keys.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const DIR: String = "res://ui/map/"
const TEX: Array[String] = ["paper", "noise", "things", "ink_v0", "ink_v1", "ink_v2", "ink_w0", "ink_w1", "ink_w2", "ink_k0", "ink_k2"]

## 三张画共用一张大纸，坐标就是整张图的：摊满一屏是 WHOLE 这么大。地区画是凑近了看，大纸 = Vector2(x, 644) + Q × (地区画 - Vector2(0, 868))。word 名字在整张图上写哪儿。
const WHOLE: Rect2 = Rect2(-111.11, 0.0, 2222.22, 1250.0)
const Q: float = 0.396
const METRE: float = 15.2            ## 地区画上一米是多少
const ROOMY: float = 20.8            ## 屋里那一格画得大一点，一米是多少
const PAGES: Dictionary[String, Dictionary] = {
	"v": {"x": 0.24, "name": "坡地村落", "word": Vector2(98.0, 710.0)},
	"k": {"x": 551.3, "name": "喀斯特荒径", "word": Vector2(668.0, 716.0)},
}
## 图上的房间，编号照 tools/taper/map/map.json。slot 左右占哪儿、ground 地在多高、word 名字头一个字的左下角，都是地区画自己的坐标；
## room、walk 游戏里是哪间、从哪儿走到哪儿（房间自己的左右）。
const PLACES: Dictionary[String, Dictionary] = {
	"V1": {"page": "v", "name": "出城门洞", "slot": Vector2(60, 328), "ground": 850.0, "word": Vector2(112, 908), "room": "village", "walk": Vector2(-38.2, 0.0)},
	"V2": {"page": "v", "name": "修锁铺", "slot": Vector2(340, 560), "ground": 850.0, "word": Vector2(391, 908), "room": "village", "walk": Vector2(0.0, 13.4)},
	"V3": {"page": "v", "name": "寄居巷", "slot": Vector2(575, 787), "ground": 850.0, "word": Vector2(621, 908), "room": "village", "walk": Vector2(13.4, 48.9)},
	"V4": {"page": "v", "name": "村街", "slot": Vector2(805, 1164), "ground": 838.0, "word": Vector2(944, 898), "room": "village", "walk": Vector2(48.9, 86.4)},
	"V5": {"page": "v", "name": "晒坪", "slot": Vector2(542, 833), "ground": 671.0, "word": Vector2(648, 584), "room": "upper", "walk": Vector2(0.0, 29.0)},
	"V6": {"page": "v", "name": "风雨廊桥", "slot": Vector2(858, 1186), "ground": 671.0, "word": Vector2(942, 541), "room": "upper", "walk": Vector2(29.0, 73.0)},
	"V7": {"page": "v", "name": "崖边路", "slot": Vector2(1181, 1545), "ground": 830.0, "word": Vector2(1303, 892), "room": "village", "walk": Vector2(86.4, 112.6)},
	"K1": {"page": "k", "name": "崖脚", "slot": Vector2(184, 452), "ground": 868.0, "word": Vector2(306, 922), "room": "cliff", "walk": Vector2(111.8, 152.3)},
	"K2": {"page": "k", "name": "残亭", "slot": Vector2(476, 780), "ground": 868.0, "word": Vector2(594, 954), "room": "pavilion", "walk": Vector2(-19.3, 15.4)},
}
const INDOORS: Dictionary[String, String] = {"shop": "V2"}                       ## 屋里的房间在图上是哪一间
const ROAD: PackedStringArray = ["V2", "V3", "V4", "V7", "K1", "K2"]             ## 大路，照先后
## 屋里那一格：在地区画上占哪儿；它的左上角在游戏里离房间原点往左、往上几米；桌上那盏灯在哪儿
const SHOP: Dictionary[String, Variant] = {"box": Rect2(352.0, 785.0, 200.0, 65.4), "from": Vector2(-4.767, 2.907), "lamp": Vector2(445.6, 819.8)}
## 点着的灯：[哪间, 灯笼正中在地区画上哪儿]
const LANTERNS: Dictionary[String, Array] = {"yakou": ["V7", Vector2(1466.4, 785.6)], "yajiao": ["K1", Vector2(437.0, 835.0)]}
const FLAME: Color = Color(1.0, 0.86, 0.58)
const TICK: float = 1.0 / 60.0
const WAIT: int = 40                 ## 在半空、刀没收完就按了，等他站稳，最多等几格
const TALL: float = 46.0             ## 他在地区画上画多高，比房间的大小大一截，好找
const TALL_FAR: float = 21.0         ## 整张图上多高
const DULL: float = 0.5              ## 整张图上，没挑中的那个名字淡成几成
const BIT: int = 1 << 9              ## 他单独一层，拍周围的时候不带他

var main: Node3D
var z: float = 0.0                   ## 镜头退到哪了：0 游戏画面，1 一个地区，2 整张图
var to: int = 0                      ## 正往哪儿去
var page: String = "v"               ## 这会儿的地区画是哪张
var here: String = ""                ## 他在图上的哪一间
var _from: float = 0.0
var _t: float = 0.0
var _long: float = 1.0
var _grow: Vector2 = Vector2.ZERO    # 墨洇到几成：地区那张、整张图那张
var _hold: float = 0.0               # 从整张图一口气回到游戏，路过地区画时墨不撤，不闪白
var _clock: float = 0.0
var _until: int = -1                 # 按了还没打开：等他站稳，最晚等到第几格
var _asked: String = ""              # 在哪间按的，换了房间就不算
var _was: Vector2                    # 拍的时候画布多大，窗口一变就重拍
var _bright: Dictionary[String, float] = {}                 # 整张图上，挑中的那个名字黑，别的淡
var _seen: PackedStringArray = []    # 这回打开时去过哪几间
var _old: PackedStringArray = []     # 上回打开时去过哪几间：多出来的，墨当着他的面让开
var _home: String = "v"
var _him: Vector2                    # 他脚下在大纸上哪儿
var _per: float = METRE * Q          # 他那一格，一米是大纸上多少
var _game: Vector3                   # 游戏画面摆在大纸上，屏幕占的那一块：左、上、宽
var _cell_at: Rect2                  # 他站的那一格，大纸上
var _body: Rect2                     # 单拍他的那张：离他脚下几米、多大
var _near_at: Rect2
var _pic: Texture2D                  # 单拍他的那张
var _info: Dictionary = {}
var _tex: Dictionary[String, Texture2D] = {}
var _shots: Array[SubViewport] = []
var _copy: BackBufferCopy
var _paper: ColorRect
var _under: Node2D
var _things: Node2D
var _cell: ColorRect
var _over: Node2D
var _frame: ColorRect
var _ink: ColorRect
var _names: Node2D
var _man: Node2D
var _say: Node2D


## 图先在后头读着，读好了就把这一页搭出来，头一次打开不卡。
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	for n: String in TEX:
		ResourceLoader.load_threaded_request(_file(n))
	while TEX.any(_loading):
		await get_tree().process_frame
	_build()
	_warm()


func _file(n: String) -> String:
	return DIR + n + (".png" if n == "things" else ".webp")


func _loading(n: String) -> bool:
	return ResourceLoader.load_threaded_get_status(_file(n)) == ResourceLoader.THREAD_LOAD_IN_PROGRESS


# ---------------- 走到哪儿了 ----------------

## 游戏里这一点在图上是哪一间。
static func place_at(room: String, x: float) -> String:
	if INDOORS.has(room):
		return INDOORS[room]
	var best: String = ""
	var off: float = INF
	for id: String in PLACES:
		var p: Dictionary = PLACES[id]
		var w: Vector2 = p["walk"]
		var d: float = maxf(w.x - x, x - w.y)
		if p["room"] == room and (d < 0.0 or d < off):
			best = id
			off = d
			if d < 0.0:
				break
	return best


## 走过哪几间。老存档没记过房间，照点过的灯、打赢过的补上：到得了那儿，一路上的大路就都走过。
func known() -> PackedStringArray:
	var out: PackedStringArray = main.save.seen.duplicate()
	var far: int = 0
	for id: String in main.save.lit:
		if Lamps.ALL.has(id):
			far = maxi(far, ROAD.find(place_at(Lamps.ALL[id]["room"], Lamps.ALL[id]["x"])))
	for room: String in main.save.beaten:
		far = maxi(far, ROAD.find(place_at(room, 0.0)))
	for i: int in far + 1:
		if not ROAD[i] in out:
			out.append(ROAD[i])
	return out


## 游戏每走一格叫一次：走进哪间记哪间；他要看图，等他站稳了打开。
func watch() -> void:
	if not main.room.kept:
		return
	here = place_at(main.room_id, main.hero.position.x)
	main.save.see(here)
	if main.hero.pad.hit("map") and not main.fighting():
		_until = Engine.get_physics_frames() + WAIT
		_asked = main.room_id
	if Engine.get_physics_frames() <= _until and _asked == main.room_id and _still():
		open()


func _still() -> bool:
	var h: CharacterBody3D = main.hero
	return not h.dead and h.is_on_floor() and not h.busy() and h.mv.is_empty() and not main.fighting()


# ---------------- 开、合 ----------------

func open() -> void:
	_until = -1
	if _info.is_empty():
		_build()
	here = place_at(main.room_id, main.hero.position.x)
	_home = PLACES[here]["page"]
	page = _home
	_old = _seen
	_seen = known()
	if _old.is_empty() or Array(_old).any(func(id: String) -> bool: return not id in _seen):          # 头一回打开，或者换了一个档
		_old = _seen
	z = 0.0
	to = 0
	_grow = Vector2.ZERO
	_hold = 0.0
	for r: String in PAGES:
		_bright[r] = 1.0 if r == page else DULL
	visible = true
	_go(1)
	_take.call_deferred()                    # 这一格镜头还要再走一步，走完了再拍


## 退出去：不管停在哪一页，直接回游戏。
func back() -> void:
	_go(0)


## 当场收掉，不退着走。换档、回标题的时候用。
func close() -> void:
	if not visible:
		return
	visible = false
	z = 0.0
	to = 0
	main.cam.cull_mask = 0xFFFFF
	_drop()


func _drop() -> void:
	_pic = null
	for s: SubViewport in _shots:
		s.queue_free()
	_shots.clear()


## 照这会儿的画面摆好、拍好。
func _take() -> void:
	if not visible:
		return
	_was = get_viewport_rect().size
	_drop()
	_lay()
	_shoot()
	_pose()


func _go(n: int) -> void:
	if n == to:
		return
	_ping("back" if n == 0 else "move" if n == 2 else "press" if to == 2 else "open")
	to = n
	_from = z
	_t = 0.0
	_long = 0.74 * pow(absf(to - _from), 0.45)


## 开、翻、凑近、合上，跟菜单用同一套声音。
func _ping(k: String) -> void:
	if main.sound.has_method("menu"):
		main.sound.menu(k)


## 开着的时候每一格叫一次。
func step() -> void:
	_clock += TICK
	if get_viewport_rect().size != _was:
		_take()
	var p: RefCounted = main.hero.pad
	if p.hit("map"):
		_go(to + 1 if to < 2 else 0)
	elif to == 2:
		var on: PackedStringArray = _regions()
		if z > 1.9 and (p.hit("left") or p.hit("right")):
			var next: String = on[clampi(on.find(page) + (1 if p.hit("right") else -1), 0, on.size() - 1)]
			if next != page:
				_ping("move")
			page = next
		elif z > 1.9 and (p.hit("attack") or p.hit("jump") or p.hit("use")):
			_go(1)
	_t += TICK
	var a: float = 1.0 - pow(1.0 - clampf(_t / _long, 0.0, 1.0), 3.0)
	var k: float = clampf(_t / _long, 0.0, 1.0)
	z = lerpf(_from, to, a * (0.72 + 0.28 * k * (2.0 - k)))
	if k >= 1.0:
		z = to
	# 墨比镜头慢半拍：镜头先退，墨跟着从远处漫过来，到走过的地方停住
	if to >= 1 and z > 0.02:
		_grow.x = minf(1.0, _grow.x + TICK / 0.92)
	elif to == 0:
		_grow.x = minf(_grow.x, maxf(0.0, (z - 0.10) / 0.6))
	if to == 2 and z > 0.55:
		_grow.y = minf(1.0, _grow.y + TICK / 0.92)
	elif to == 1:
		_grow.y = minf(_grow.y, maxf(0.0, (z - 1.1) / 0.6))
	elif to == 0:
		_grow.y = minf(_grow.y, maxf(0.0, (z - 0.3) / 0.5))
	for r: String in _bright:
		_bright[r] = move_toward(_bright[r], 1.0 if r == page else DULL, TICK / 0.12)
	if to == 2 or to == 0 and page != _home:
		_hold = minf(1.0, _hold + TICK / 0.2)
	elif to == 1:
		_hold = maxf(0.0, _hold - TICK / 0.25)
	elif z <= 0.05:
		_hold = 0.0
	if to == 0 and z <= 0.0:
		close()
		return
	_pose()


## 去过的地区，从左到右。
func _regions() -> PackedStringArray:
	var out: PackedStringArray = []
	for r: String in PAGES:
		if _seen_in(r):
			out.append(r)
	return out


func _seen_in(r: String) -> bool:
	for id: String in _seen:
		if PLACES[id]["page"] == r:
			return true
	return false


# ---------------- 摆 ----------------

static func sheet(r: String, at: Vector2) -> Vector2:
	return Vector2(PAGES[r]["x"], 644.0) + (at - Vector2(0.0, 868.0)) * Q


## 他站在图上哪儿，游戏画面摆在大纸上哪儿。
func _lay() -> void:
	var h: CharacterBody3D = main.hero
	var p: Dictionary = PLACES[here]
	var inside: bool = INDOORS.has(main.room_id)
	if inside:
		var b: Rect2 = SHOP["box"]
		_per = ROOMY * Q
		_him = sheet(_home, b.position + Vector2(h.position.x - SHOP["from"].x, SHOP["from"].y - h.position.y) * ROOMY)
		_cell_at = Rect2(sheet(_home, b.position), b.size * Q)
	else:
		_per = METRE * Q
		var s: Vector2 = p["slot"]
		var w: Vector2 = p["walk"]
		var at: Vector2 = Vector2(lerpf(s.x + 58.0, s.y - 58.0, clampf(inverse_lerp(w.x, w.y, h.position.x), 0.0, 1.0)), p["ground"])
		_him = sheet(_home, at)
		var l: float = maxf(s.x - 12.0, at.x - 167.0)
		_cell_at = Rect2(sheet(_home, Vector2(l, at.y - 146.0)), Vector2(minf(s.y + 12.0, at.x + 167.0) - l, 168.0) * Q)
	var foot: Vector2 = main.cam.unproject_position(h.global_position)
	var one: float = main.cam.unproject_position(h.global_position + Vector3(1.0, 0.0, 0.0)).x - foot.x
	var full: Vector2 = get_viewport_rect().size
	_game = Vector3(_him.x - foot.x / one * _per, _him.y - foot.y / one * _per, full.x / one * _per)
	_shot_setup(foot, one, full)


## 从 z 这会儿屏幕上是大纸的哪一块。一路匀着放大缩小，绕着同一个点。
func window() -> Vector3:
	var a: Vector3 = _game if z < 1.0 else _whole_of(page)
	var b: Vector3 = _whole_of(page) if z < 1.0 else _whole_of("")
	var e: float = z if z < 1.0 else z - 1.0
	var f: Vector2 = (Vector2(a.x, a.y) / a.z - Vector2(b.x, b.y) / b.z) / (1.0 / a.z - 1.0 / b.z)
	var w: float = a.z * pow(b.z / a.z, e)
	var o: Vector2 = f - (f - Vector2(a.x, a.y)) * w / a.z
	return Vector3(o.x, o.y, w)


## 这一页摊满一屏是大纸的哪一块。窗口不是 16:9 的，画摆正中，多出来的是纸。
func _whole_of(r: String) -> Vector3:
	var s: Rect2 = WHOLE if r == "" else Rect2(sheet(r, WHOLE.position), WHOLE.size * Q)
	var wide: float = size.x / size.y
	var w: float = maxf(s.size.x, s.size.y * wide)
	return Vector3(s.get_center().x - w * 0.5, s.get_center().y - w / wide * 0.5, w)


func _pose() -> void:
	var w: Vector3 = window()
	var k: float = size.x / w.z
	var q: float = clampf(z - 1.0, 0.0, 1.0)
	var near_: float = minf(z, 1.0)
	for c: Node2D in [_under, _things, _cell.get_parent(), _over, _names, _man]:
		c.position = -Vector2(w.x, w.y) * k
		c.scale = Vector2(k, k)
	var home: bool = z >= 1.0
	main.cam.cull_mask = 0 if home else 0xFFFFF & ~BIT           # 整屏都是纸了，底下的房间就不画了，省着点
	_copy.visible = not home
	_frame.visible = not home
	for m: ShaderMaterial in [_paper.material, _ink.material, _frame.material, _cell.material]:
		m.set_shader_parameter("win", w)
		m.set_shader_parameter("screen", get_viewport_rect().size * get_viewport().get_final_transform().get_scale().x)
		m.set_shader_parameter("clock", _clock)
	_frame.material.set_shader_parameter("z", near_)
	_cell.material.set_shader_parameter("wet", smoothstep(0.15, 0.6, near_))
	_cell.material.set_shader_parameter("coarse", maxf(1.0, w.z / _whole_of(page).z))
	_man.material.set_shader_parameter("black", smoothstep(0.04, 0.78, near_))
	var mine: float = 1.0 if page == _home else 1.0 - smoothstep(0.55, 0.9, near_) * (1.0 - smoothstep(0.08, 0.32, q))          # 凑近看别的地区，他不在那张上
	_man.material.set_shader_parameter("shown", mine)
	_cell.material.set_shader_parameter("shown", mine)
	var i: ShaderMaterial = _ink.material
	i.set_shader_parameter("a_grow", 1.13 * (1.0 - pow(1.0 - _grow.x, 4.6)) - 0.52 * smoothstep(0.03, 0.42, q) if _grow.x > 0.0 else 0.0)
	i.set_shader_parameter("a_much", 1.0 - smoothstep(0.24, 0.50, q))
	i.set_shader_parameter("b_grow", 0.46 + 0.67 * (1.0 - pow(1.0 - _grow.y, 3.4)) if _grow.y > 0.0 else 0.0)
	i.set_shader_parameter("b_much", maxf(smoothstep(0.0, 0.22, q), _hold * smoothstep(0.34, 0.80, near_)))
	var a_at: Vector2 = sheet(page, Vector2.ZERO)
	i.set_shader_parameter("a_at", Vector4(a_at.x, a_at.y, Q, smoothstep(0.0, 0.12, q)))
	var wide: float = size.x / size.y / (WHOLE.size.x / WHOLE.size.y)
	i.set_shader_parameter("loose", Vector2(smoothstep(1.0, 1.06, wide), smoothstep(1.0, 1.06, 1.0 / wide)))
	_masks(i, "a", page)
	_masks(i, "b", "w")
	for c: CanvasItem in [_under, _things, _over, _names, _man, _say]:
		c.queue_redraw()


## 哪几格有墨：没去过的有；上回看图以后新去过的，墨慢慢让开。
func _masks(m: ShaderMaterial, tag: String, r: String) -> void:
	var p: Dictionary = _info["pages"][r]
	var wash: float = 1.0 - smoothstep(0.55, 1.0, _grow.x if tag == "a" else maxf(_grow.x, _grow.y))
	var on: PackedVector2Array = []
	for who: Array in p["who"]:
		var two: PackedFloat32Array = []
		for o: String in who:
			var v: float = 1.0
			for id: String in o.split("+"):
				if id in _seen:
					v = minf(v, 0.0 if id in _old or id == here else wash)
			two.append(v)
		on.append(Vector2(two[0], two[-1]))
	while on.size() < 7:
		on.append(Vector2.ZERO)
	var boxes: PackedVector4Array = []
	for id: String in p["box"]:
		if id in _seen:
			var b: Array = p["box"][id]
			boxes.append(Vector4(b[0], b[1], b[2], b[3]))
	m.set_shader_parameter(tag + "_n", boxes.size())
	boxes.resize(9)
	m.set_shader_parameter(tag + "_on", on)
	m.set_shader_parameter(tag + "_box", boxes)
	m.set_shader_parameter(tag + "_split", PackedFloat32Array(p["split"]))
	if tag == "a":
		for n: int in 3:
			m.set_shader_parameter("a%d" % n, _tex.get("ink_%s%d" % [r, n], _tex["ink_none"]))


# ---------------- 当场拍 ----------------

func _shot_setup(foot: Vector2, one: float, full: Vector2) -> void:
	var dot: float = get_viewport().get_final_transform().get_scale().x                # 画布上一个单位是屏幕上几个点
	var a: Vector2 = ((foot - Vector2(2.4, 3.0) * one) * dot).floor()
	var b: Vector2 = ((foot + Vector2(2.4, 0.4) * one) * dot).ceil()
	_body = Rect2((a / dot - foot) / one, (b - a) / dot / one)
	_near_at = Rect2(-30.0, -22.0, 60.0, 33.75)


## 拍两张：近处那一层（远山、塔、雾海、天都不要），和他自己。只画一次，关掉地图就扔。
func _shoot() -> void:
	for v: Node in main.hero.find_children("*", "VisualInstance3D", true, false):
		(v as VisualInstance3D).layers = BIT
	var c: Camera3D = main.cam
	var full: Vector2 = get_viewport_rect().size
	var foot: Vector2 = c.unproject_position(main.hero.global_position)
	var one: float = c.unproject_position(main.hero.global_position + Vector3(1.0, 0.0, 0.0)).x - foot.x
	var dot: float = get_viewport().get_final_transform().get_scale().x
	var glows: Array[Node] = main.lamps()
	for l: Node in glows:
		(l as VisualInstance3D).layers = 1 << 10                 # 灯的光晕地图自己画，别印一团灰
	var near_: SubViewport = _shot(Rect2(foot + _near_at.position * one, _near_at.size * one), Vector2i(1680, 945), 1, c.position.z + 12.0)
	var him: SubViewport = _shot(Rect2(foot + _body.position * one, _body.size * one), Vector2i((_body.size * one * dot).round()), BIT, c.far)
	var m: ShaderMaterial = _cell.material
	var at: Vector4 = Vector4(_him.x + _near_at.position.x * _per, _him.y + _near_at.position.y * _per, _near_at.size.x * _per, _near_at.size.y * _per)
	for s: ShaderMaterial in [_cell.material, _frame.material]:
		s.set_shader_parameter("shot", near_.get_texture())
		s.set_shader_parameter("shot_at", at)
		s.set_shader_parameter("indoor", float(INDOORS.has(main.room_id)))
	_cell.position = _cell_at.position
	_cell.size = _cell_at.size
	m.set_shader_parameter("cell", Vector4(_cell_at.position.x, _cell_at.position.y, _cell_at.size.x, _cell_at.size.y))
	m.set_shader_parameter("him", _him)
	m.set_shader_parameter("per", _per)
	m.set_shader_parameter("ground", _ground())
	var f: ShaderMaterial = _frame.material
	var g: Rect2 = Rect2(_game.x, _game.y, _game.z, _game.z * full.y / full.x)
	f.set_shader_parameter("game", Vector4(g.position.x, g.position.y, g.size.x, g.size.y))
	var mid: Vector2 = _cell_at.get_center()
	var half: Vector2 = _cell_at.size * 0.5 - Vector2(8.0, 8.0)
	f.set_shader_parameter("core", Vector4(mid.x, mid.y, half.x, half.y))
	var far: float = 0.0
	for p: Vector2 in [g.position, g.end, Vector2(g.position.x, g.end.y), Vector2(g.end.x, g.position.y)]:
		far = maxf(far, ((p - mid).abs() - half).max(Vector2.ZERO).length())
	f.set_shader_parameter("far_", far + 84.0)
	var room: Node3D = main.room
	var ends: Vector4
	ends.x = _him.x + (room.left - main.hero.position.x) * _per
	ends.y = _him.y - (room.height(room.left) - main.hero.position.y) * _per
	ends.z = _him.x + (room.right - main.hero.position.x) * _per
	ends.w = _him.y - (room.height(room.right) - main.hero.position.y) * _per
	f.set_shader_parameter("ends", ends)
	_pic = him.get_texture()


## 用游戏的镜头，只取画面上（或者画面外头）那一块。镜头不动，改的是取景框，所以跟游戏画面严丝合缝。
func _shot(r: Rect2, px: Vector2i, layers: int, deep: float) -> SubViewport:
	var c: Camera3D = main.cam
	var full: Vector2 = get_viewport_rect().size
	var s: SubViewport = SubViewport.new()
	s.size = px.max(Vector2i(2, 2))
	s.transparent_bg = true
	s.msaa_3d = Viewport.MSAA_4X
	s.render_target_update_mode = SubViewport.UPDATE_ONCE
	var k: Camera3D = Camera3D.new()
	k.projection = Camera3D.PROJECTION_FRUSTUM
	k.keep_aspect = Camera3D.KEEP_HEIGHT
	k.near = c.near
	k.far = deep
	k.cull_mask = layers
	var per: float = c.size / full.y                            # 近面上，画布一个单位多大
	k.size = r.size.y * per
	k.frustum_offset = c.frustum_offset + Vector2(r.get_center().x - full.x * 0.5, full.y * 0.5 - r.get_center().y) * per
	s.add_child(k)
	add_child(s)
	k.global_transform = c.global_transform
	k.current = true
	_shots.append(s)
	return s


## 他左右各 12 米，地面比他脚下高几米。
func _ground() -> ImageTexture:
	var row: PackedFloat32Array = []
	var h: Vector3 = main.hero.position
	for i: int in 96:
		row.append(main.room.height(h.x + (i + 0.5) / 4.0 - 12.0) - h.y)
	return ImageTexture.create_from_image(Image.create_from_data(96, 1, false, Image.FORMAT_RF, row.to_byte_array()))


# ---------------- 画 ----------------

func _build() -> void:
	if not _info.is_empty():
		return
	_info = JSON.parse_string(FileAccess.get_file_as_string(DIR + "pics.json"))
	for n: String in TEX:
		_tex[n] = ResourceLoader.load_threaded_get(_file(n))
	var white: Image = Image.create_empty(4, 4, false, Image.FORMAT_RGB8)
	white.fill(Color.WHITE)
	_tex["ink_none"] = ImageTexture.create_from_image(white)
	_copy = BackBufferCopy.new()
	_copy.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT          # 先把游戏画面留一份，后头铺了纸还要用
	add_child(_copy)
	_paper = _full("paper")
	_under = _pen(_draw_under, "glow")
	_things = _pen(_draw_things)
	var holder: Node2D = _pen(Callable())
	_cell = ColorRect.new()
	_cell.material = _paint("cell")
	_cell.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.add_child(_cell)
	_over = _pen(_draw_over, "glow")
	_frame = _full("frame")
	_ink = _full("ink")
	_names = _pen(_draw_names)
	_man = _pen(_draw_man, "man")
	_say = _pen(_draw_say)
	var i: ShaderMaterial = _ink.material
	for n: int in 3:
		i.set_shader_parameter("b%d" % n, _tex["ink_w%d" % n])


## 显卡头一回画一种材质，要现编着色器，那一格会卡一下（look/warm.gd 说的那件事）。搭好就在一张两个点大的画上都画一遍，先编好。
func _warm() -> void:
	var s: SubViewport = SubViewport.new()
	s.size = Vector2i(2, 2)
	s.render_target_update_mode = SubViewport.UPDATE_ONCE
	for c: CanvasItem in [_paper, _cell, _frame, _ink, _man]:
		var r: ColorRect = ColorRect.new()
		r.size = Vector2(2.0, 2.0)
		r.material = c.material
		s.add_child(r)
	var g: Polygon2D = Polygon2D.new()                          # 光晕画的是多边形，编的跟方块不是同一份
	g.polygon = PackedVector2Array([Vector2.ZERO, Vector2(2.0, 0.0), Vector2(2.0, 2.0)])
	g.material = _under.material
	s.add_child(g)
	add_child(s)
	for i: int in 2:
		await RenderingServer.frame_post_draw
	s.queue_free()


func _paint(id: String) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load(DIR + id + ".gdshader")
	m.set_shader_parameter("paper", _tex["paper"])
	m.set_shader_parameter("noise", _tex["noise"])
	return m


func _full(id: String) -> ColorRect:
	var r: ColorRect = ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.material = _paint(id)
	add_child(r)
	return r


## 画东西的一层。用 Node2D：Control 只看自己那个框在不在屏幕里，框在外头的整层都不画。
func _pen(how: Callable, id: String = "") -> Node2D:
	var c: Node2D = Node2D.new()
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	if id != "":
		c.material = _paint(id)
	if how.is_valid():
		c.draw.connect(how)
	add_child(c)
	return c


## 贴一样。at = 往哪儿挪，k = 放大几倍；名字的框是从头一个字的左下角算的。
func _put(c: Node2D, id: String, a: float, at: Vector2 = Vector2.ZERO, k: float = 1.0) -> void:
	var p: Dictionary = _info["pics"][id]
	var b: Array = p["box"]
	var s: Array = p["at"]
	c.draw_texture_rect_region(_tex["things"], Rect2(at + Vector2(b[0], b[1]) * k, Vector2(b[2], b[3]) * k), Rect2(s[0], s[1], s[2], s[3]), Color(0.83, 0.83, 0.83, a))


## 从这一句往后，写的是这张地区画自己的坐标。
func _on_page(c: Node2D, r: String) -> void:
	c.draw_set_transform(sheet(r, Vector2.ZERO), 0.0, Vector2(Q, Q))


## 地区画、整张图那两套影子各显几成。刚打开时等游戏画面让开了再出来，两边的房子不叠在一起；
## 退到整张图的路上，新的先叠上来，旧的再撤，黑的地方不会淡一下。
func _mix() -> Vector2:
	var q: float = clampf(z - 1.0, 0.0, 1.0)
	return Vector2(smoothstep(0.34, 0.66, z) * (1.0 - smoothstep(0.30, 0.55, q)), smoothstep(0.08, 0.32, q))


func _draw_things() -> void:
	var a: Vector2 = _mix()
	var inside: bool = INDOORS.has(main.room_id)
	if a.x > 0.0:
		_on_page(_things, page)
		for id: String in _seen:
			if PLACES[id]["page"] == page:
				_put(_things, "%s/%sg" % [page, id], a.x)
				if id != here or inside:
					_put(_things, "%s/%s" % [page, id], a.x)
		if page == "v" and "K1" in _seen:
			_put(_things, "v/next", a.x)
		_fires(_things, page, a.x, false)
		_things.draw_set_transform(Vector2.ZERO)
	if a.y > 0.0:
		for id: String in _seen:
			var w: String = "w" + PLACES[id]["page"]
			_put(_things, "%s/%sg" % [w, id], a.y)
			if id != here or inside:
				_put(_things, "%s/%s" % [w, id], a.y)
		for r: String in PAGES:
			_on_page(_things, r)
			_fires(_things, r, a.y, true)
		_things.draw_set_transform(Vector2.ZERO)


## 点着的灯，灯笼里那点火。他那一格里的那盏是印出来的，本来就亮着。
func _fires(c: Node2D, r: String, a: float, far: bool) -> void:
	for l: Array in _lit(r):
		if l[2]:
			continue
		var k: float = 1.45 if far else 1.0
		var s: Vector2 = Vector2(3.0, 4.4) * k
		c.draw_colored_polygon(PackedVector2Array([l[0] - s, l[0] + Vector2(s.x, -s.y), l[0] + s, l[0] + Vector2(-s.x, s.y)]), Color(FLAME, a * l[1]))


## 这张画上哪几盏灯点着：[在哪儿, 多亮, 是不是在他那一格里]。他跟前那盏最亮，别的暗一半。
func _lit(r: String) -> Array[Array]:
	var out: Array[Array] = []
	for l: Node3D in main.lamps():
		if l.lit and l.id in main.save.lit and (l as MeshInstance3D).mesh != null and _home == r and not INDOORS.has(main.room_id):
			var at: Vector3 = l.to_global((l as MeshInstance3D).mesh.get_aabb().get_center()) - main.hero.global_position
			var p: Vector2 = (_him - sheet(r, Vector2.ZERO)) / Q + Vector2(at.x, -at.y) * METRE
			var s: Rect2 = Rect2((_cell_at.position - sheet(r, Vector2.ZERO)) / Q, _cell_at.size / Q)
			if s.has_point(p):
				out.append([p, 0.9, true])
	for id: String in main.save.lit:
		if LANTERNS.has(id) and LANTERNS[id][0] != here and LANTERNS[id][0] in _seen and PLACES[LANTERNS[id][0]]["page"] == r:
			out.append([LANTERNS[id][1], 0.45, false])
	return out


## 别的房间的灯，照在纸上的晕，垫在黑影底下。
func _draw_under() -> void:
	var a: Vector2 = _mix()
	for r: String in PAGES:
		var k: float = maxf(a.y, a.x if r == page else 0.0)
		if k <= 0.0:
			continue
		_on_page(_under, r)
		for l: Array in _lit(r):
			if not l[2]:
				_glow(_under, l[0], 19.0, l[1] * k)
	_under.draw_set_transform(Vector2.ZERO)


## 压在印好的画上头的光：他跟前那盏灯；修锁铺桌上那盏，只照亮屋里那一格。
func _draw_over() -> void:
	var a: Vector2 = _mix()
	for r: String in PAGES:
		var k: float = maxf(a.y, a.x if r == page else 0.0)
		if k <= 0.0:
			continue
		_on_page(_over, r)
		for l: Array in _lit(r):
			if l[2]:
				_glow(_over, l[0], 34.0, l[1] * k)
		if r == "v" and "V2" in _seen and (here != "V2" or INDOORS.has(main.room_id)):
			_glow(_over, SHOP["lamp"], 46.0, 0.52 * k, SHOP["box"])
	_over.draw_set_transform(Vector2.ZERO)


## 一团光：big 多大，much 多亮，clip 只照这一块。
func _glow(c: Node2D, at: Vector2, big: float, much: float, clip: Rect2 = Rect2()) -> void:
	var r: Rect2 = Rect2(at - Vector2.ONE * big / 0.16, Vector2.ONE * big / 0.08)
	var s: Rect2 = r.intersection(clip) if clip.has_area() else r
	var uv: Callable = func(p: Vector2) -> Vector2: return (p - r.position) / r.size
	var pts: PackedVector2Array = [s.position, Vector2(s.end.x, s.position.y), s.end, Vector2(s.position.x, s.end.y)]
	var uvs: PackedVector2Array = [uv.call(pts[0]), uv.call(pts[1]), uv.call(pts[2]), uv.call(pts[3])]
	var col: Color = Color(0.16, 0.0, 0.0, much)
	c.draw_polygon(pts, PackedColorArray([col, col, col, col]), uvs)


func _draw_names() -> void:
	var q: float = clampf(z - 1.0, 0.0, 1.0)
	var a: float = smoothstep(0.58, 0.92, minf(z, 1.0)) * (1.0 - smoothstep(0.0, 0.30, q)) * (1.0 - _hold)
	if a > 0.0:
		_on_page(_names, page)
		for id: String in _seen:
			if PLACES[id]["page"] == page:
				_put(_names, "names/" + PLACES[id]["name"], a, PLACES[id]["word"])
		if page == "k":
			_put(_names, "names/坡地村落", a, Vector2(-79.0, 848.0), 0.85)
		elif "K1" in _seen:
			_put(_names, "names/喀斯特荒径", a, Vector2(1722.0, 880.0), 0.85)
		_names.draw_set_transform(Vector2.ZERO)
	a = smoothstep(0.58, 0.92, q)
	if a > 0.0:
		for r: String in _regions():
			_put(_names, "names/" + PAGES[r]["name"], a * _bright[r], PAGES[r]["word"])


func _draw_man() -> void:
	if _pic == null:
		return
	var near_: float = minf(z, 1.0)
	var q: float = clampf(z - 1.0, 0.0, 1.0)
	var big: float = lerpf(lerpf(1.0, TALL * Q / 1.75 / _per * (0.88 if INDOORS.has(main.room_id) else 1.0), smoothstep(0.15, 1.0, near_)), TALL_FAR / 1.75 / _per, smoothstep(0.0, 1.0, q))
	_man.draw_texture_rect(_pic, Rect2(_him + _body.position * _per * big, _body.size * _per * big), false)


## 按键说明只给试玩看，跟别的说明一起收（F2）。
func _draw_say() -> void:
	if not main.hud.help or z < 0.98 or z != to:
		return
	var k: Dictionary[String, String] = Keys.names()
	var s: String = "{map} 看整张图　Esc 回去".format(k) if to == 1 else ("{map}、Esc 回去　{attack} 凑近看" + ("　{left} {right} 换一处" if _regions().size() > 1 else "")).format(k)
	var px: int = main.hud.least(21)
	var at: Vector2 = Vector2(48.0, size.y - px * 1.5 - 28.0)
	_say.draw_string_outline(font(), at + Vector2(0.0, font().get_ascent(px)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, 6, Color(PLATE, 0.55))
	_say.draw_string(font(), at + Vector2(0.0, font().get_ascent(px)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, DIM)
