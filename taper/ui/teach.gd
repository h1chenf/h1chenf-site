extends "res://ui/pen.gd"
## 教学提示：一句话，写在脚底下那条黑里，写在用得着它的地方。窗底下写怎么翻出去，灯底下写怎么点，头一只怪前头那段路上写怎么砍、怎么躲、怎么架。
## 会了就不写：他自己按出来过的，一个字都不出，出来了的也沉下去，以后再也不写。会了哪几样跟着存档走（core/save.gd 的 knows）。
## 只有一句不是教按键的：打倒濡墨鹤，走到落石跟前，写第一章先到这儿。往后的路搭好了就拿掉。
## 说过几回（MOST）他还是不用，这一趟就不再说了。只有翻窗那句例外：不翻就出不去，顶着窗台走不动，会了的也再写一回。
## 打架的时候不写，屏幕上只有血条和针脚。不停住游戏，不挡路，不响。
## 键名照按键表，改过的键也对；手上正用键盘就写键盘的，正用手柄就写手柄的。
## 窗、石阶、灯在哪儿问房间；跟东西挨不着的几句写在 ROAD。只有第一章路上的房间有，单独试打的那几间没有。

const Page: GDScript = preload("res://ui/page.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")

## 哪一样 → [前头的话, 写哪几个动作的键, 后头的话]
const SAY: Dictionary[String, Array] = {
	"walk": ["", ["left", "right"], "走"],
	"vault": ["", ["jump"], "翻出去"],
	"run": ["", ["run"], "跑"],
	"up": ["", ["up"], "上石阶"],
	"down": ["", ["down"], "下石阶"],
	"light": ["", ["use"], "点灯"],
	"map": ["", ["map"], "看地图"],
	"attack": ["", ["attack"], "砍"],
	"dodge": ["", ["dodge"], "闪"],
	"parry": ["金光一亮", ["parry"], "架住"],
	"slip": ["没有金光", ["dodge"], "闪开"],
	"rest": ["", ["use"], "歇脚，回满血"],
	"end": ["第一章先到这儿", [], ""],
}
## 房间 → 路上的几句，地图上的左右。打架的那几句都在怪醒之前的路上：落壁影要走到 131 才醒，鹤要走到 166。
const ROAD: Dictionary[String, Array] = {
	"village": [["run", 24.0]],
	"cliff": [["attack", 114.6], ["dodge", 120.2], ["parry", 125.8]],
	"pavilion": [["parry", 156.4], ["slip", 162.0], ["end", 183.6]],
}
const COLD: String = "点灯，回满血"         ## 灯还没点着、他受着伤，歇脚那句换成这个
const PUSH: Dictionary[String, String] = {"up": "往上推，上石阶", "down": "往下推"}     ## 手柄上石阶靠推摇杆，后头的话换成这个。往下那句就写在石阶上，写长了出石阶的边
const FOE: PackedStringArray = ["attack", "dodge", "parry", "slip"]     ## 前头的怪倒下了就不用写的
## 到了跟前等几格才出来，没写的马上出来。走路那句等得最久：醒过来先跪着，再站起来
const WAIT: Dictionary[String, int] = {"walk": 170, "vault": 60, "map": 80}
const MOST: int = 4                  ## 一样最多说几回
const READ: int = 40                 ## 写在那儿这么多格，才算说过一回
const ENOUGH: int = 20               ## 走、跑要做够几格才算会，碰一下不算
const SHOVE: int = 45                ## 顶着窗台走了这么多格还没翻，就是忘了
const NEAR: float = 3.2              ## 东西跟前的几句，离多近写出来。灯那几句写着的时候，按下去就得管用：world/lamps.gd 的 REACH 不能比这个加 LINGER 小
const FAR: float = 5.0               ## 路上的几句：他多半跑着过去，早点写出来，跑着也看得完
const LINGER: float = 0.8            ## 写出来以后，再走远这么多才收，不在边上一闪一闪
const SIZE: int = 32                 ## 字多大。走着看的，比坐着看的菜单大一号
const TONE: Color = Color(0.78, 0.79, 0.795)      ## 字多亮，键名再亮一点
const DEEP: float = 1.15             ## 字的正中在地面底下多深。上半村的石阶口，正落在背着光的那三级石阶上（tools/taper/world/chapter1.py 的 stairs）
const RISE: float = 20.0             ## 慢慢出来用几格
const SINK: float = 30.0             ## 会了、走远了，沉下去用几格
const HUSH: float = 8.0              ## 打起来了，几格收干净

var main: Node3D
var with_pad: bool = false           ## 手上正用着手柄
var spots: Array[Dictionary] = []    ## 这间房里的几句：id 哪一样、x 在房间里的左右、far 离多近写、lamp 哪盏灯、cold 灯没点着、again 会了又忘了、fresh 刚从这儿进来、t 到跟前几格了、a 出来几成
var _did: Dictionary[String, int] = {}           # 走、跑做了几格
var _told: Dictionary[String, int] = {}          # 哪一样说过几回了。不存盘，下回打开游戏重新数
var _lamps: int = 0                              # 上一格点着几盏灯、他受着伤没有：手碰到灯的时候问，灯没多就是歇脚，受着伤就是回了血
var _hurt: bool = false
var _shove: int = 0                              # 顶着走不动有几格了，上一格站在哪儿
var _x: float = 0.0


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	Page.song()                              # 字体先读好，头一句出来的时候不顿
	main.hero.swung.connect(func(_id: String) -> void: know("attack"))
	main.hero.parried.connect(func(_at: Vector2) -> void: know("parry"))
	main.hero.grazed.connect(func() -> void: know("slip"))
	main.hero.touched.connect(func() -> void:
		if not main.fighting() and (_hurt or main.save.lit.size() == _lamps):
			know("rest"))
	main.map.visibility_changed.connect(_on_map)


func _input(e: InputEvent) -> void:
	if e is InputEventKey:
		with_pad = false
	elif e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5):
		with_pad = true


## 地图开了：合上回来的时候，那一句已经不在了。
func _on_map() -> void:
	if main.map.visible:
		know("map")
		for s: Dictionary in spots:
			s["a"] = 0.0 if s["id"] == "map" else s["a"]


func knows(id: String) -> bool:
	return id in main.save.knows


## 会了。不当场写盘，下回点灯、碎、走进新的一间，跟着一起存。
func know(id: String) -> void:
	if main.room != null and main.room.kept and SAY.has(id) and not knows(id):
		main.save.knows.append(id)


## 换了一间、重新站好：这间有哪几句。
func reset() -> void:
	spots.clear()
	_did.clear()
	if main.save.knows.is_empty():               # 从头开始的一个档
		_told.clear()
	queue_redraw()
	var r: Node3D = main.room
	if not r.kept:
		return
	_put("walk", main.hero.position.x)
	if r.sill.is_finite():
		_put("vault", r.sill.x - 0.6)
	for w: Dictionary in r.ways:
		if w.has("key") and not w.has("at"):         # 从街上翻回铺子里那一处不教：刚翻出来，用不着
			_put(w["key"], w["x"])
			spots[-1]["fresh"] = absf(main.hero.position.x - w["x"]) < NEAR
	for id: String in Lamps.ALL:
		if Lamps.ALL[id]["room"] == main.room_id:
			for what: String in ["light", "rest", "map"]:
				_put(what, Lamps.ALL[id]["x"] - r.origin.x)
				spots[-1]["lamp"] = id
	for s: Array in ROAD.get(main.room_id, []):
		_put(s[0], s[1] - r.origin.x)
		spots[-1]["far"] = FAR


func _put(id: String, x: float) -> void:
	spots.append({"id": id, "x": x, "far": NEAR, "lamp": "", "cold": false, "again": false, "fresh": false, "t": 0, "a": 0.0})


## 每个物理帧走一格。busy = 正打着。
func step(busy: bool) -> void:
	_watch()
	var hush: bool = busy or main.hero.dead or main.hero.pad.deaf
	for s: Dictionary in spots:
		var was: float = s["a"]
		if was <= 0.0:
			s["cold"] = not s["lamp"] in main.save.lit      # 出来的时候定，点着了、字正沉下去的时候不换字
		var near: bool = absf(main.hero.position.x - s["x"]) < s["far"] + (LINGER if was > 0.0 else 0.0)
		s["fresh"] = s["fresh"] and near
		s["again"] = near and main.hero.vault_t < 0 and (s["again"] or (s["id"] == "vault" and _shove > SHOVE))
		var want: bool = near and not hush and _due(s)
		s["t"] = s["t"] + 1 if want else 0
		var out: bool = want and s["t"] > WAIT.get(s["id"], 0)
		if s["t"] == WAIT.get(s["id"], 0) + READ and s["id"] != "end":
			_told[s["id"]] = _told.get(s["id"], 0) + 1
		s["a"] = move_toward(was, float(out), 1.0 / (RISE if out else (HUSH if hush else SINK)))
		if was > 0.0 or s["a"] > 0.0:
			queue_redraw()


## 该不该写这一句：还不会；路会走了才轮到别的；灯跟前，他受着伤先写能回血，没点写点灯，点着了写看地图；怪倒了就不写怎么打，写到头了。
func _due(s: Dictionary) -> bool:
	var id: String = s["id"]
	if not s["again"] and (knows(id) or s["fresh"] or (_told.get(id, 0) >= MOST and s["a"] <= 0.0)) or (id != "walk" and not knows("walk")):
		return false
	if s["lamp"] != "":
		var next: String = "rest" if main.hero.hp < main.hero.full and not knows("rest") else ("map" if s["lamp"] in main.save.lit else "light")
		return id == next and not main.hero.lighting()
	if id == "end":
		return main.room_id in main.save.beaten
	return not id in FOE or main.foes().any(func(f: Node3D) -> bool: return not f.dead())


## 看他自己做出来哪几样了。
func _watch() -> void:
	var h: CharacterBody3D = main.hero
	_lamps = main.save.lit.size()
	_hurt = h.hp < h.full
	_shove = _shove + 1 if h.pad.side() != 0 and h.is_on_floor() and is_equal_approx(h.position.x, _x) else 0
	_x = h.position.x
	if _lamps > 0:
		know("light")
	if h.vault_t >= 0:
		know("vault")
	if h.dodge_t >= 0:
		know("dodge")
	if h.pad.deaf:
		return
	for a: Array in [["walk", h.pad.side() != 0], ["run", h.running and h.pad.side() != 0]]:
		if a[1]:
			_did[a[0]] = _did.get(a[0], 0) + 1
			if _did[a[0]] >= ENOUGH:
				know(a[0])


## 这几个动作的键怎么写。一个键都没有的，这一句就不写。
func keys(acts: Array) -> PackedStringArray:
	var out: PackedStringArray = []
	if with_pad and not acts.is_empty():
		if Keys.walks(acts[0]):
			return ["左摇杆"]
		return [] if Keys.pad_of(acts[0]).is_empty() else [Keys.say_pad(acts[0])]
	for a: String in acts:
		if not Keys.row(a)[1].is_empty():
			out.append(Keys.say_key(Keys.row(a)[1][0]))
	return out


## 这一句怎么摆：rect 在屏幕上占哪块，bits 是 [[话, 离左边多远, 键外头那个圈], …]，不是键的没有圈。
func lay(s: Dictionary, px: int) -> Dictionary:
	var say: Array = SAY[s["id"]]
	var caps: PackedStringArray = keys(say[1])
	if caps.is_empty() and not say[1].is_empty():
		return {"bits": [], "rect": Rect2()}
	var after: String = PUSH.get(s["id"], say[2]) if with_pad else say[2]
	if s["id"] == "rest" and s["cold"]:
		after = COLD
	var tall: float = px * 1.62
	var bits: Array = []
	var x: float = 0.0
	if say[0] != "":
		bits.append([say[0], 0.0, Rect2()])
		x = _wide(say[0], px) + px * 0.42
	for k: String in caps:
		var w: float = _wide(k, px)
		var cap: float = maxf(w + px * 0.95, tall)
		bits.append([k, x + (cap - w) * 0.5, Rect2(x, -tall * 0.5, cap, tall)])
		x += cap + px * 0.18
	if after != "":
		x += px * 0.32
		bits.append([after, x, Rect2()])
		x += _wide(after, px)
	else:
		x -= px * 0.42
	var at: Vector2 = main.cam.unproject_position(Vector3(s["x"], main.room.height(s["x"]) - DEEP, 0.0))
	return {"bits": bits, "rect": Rect2(at - Vector2(x, tall) * 0.5, Vector2(x, tall))}


func _wide(t: String, px: int) -> float:
	return Page.song().get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x


func _draw() -> void:
	var px: int = main.hud.least(SIZE)
	var f: Font = Page.song()
	var base: float = (f.get_ascent(px) - f.get_descent(px)) * 0.5
	for s: Dictionary in spots:
		if s["a"] <= 0.0:
			continue
		var it: Dictionary = lay(s, px)
		var r: Rect2 = it["rect"]
		var a: float = smoothstep(0.0, 1.0, s["a"])
		draw_set_transform(r.position + Vector2(0.0, r.size.y * 0.5))       # 整句一起挪，字和字之间不会一格一格地跳
		for rim: Vector2 in RIM:             # 先把一整句的黑垫好，后一个字的黑不会压到前一个字上
			for b: Array in it["bits"]:
				draw_string_outline(f, Vector2(b[1], base), b[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px, roundi(rim.x * px), Color(0.0, 0.0, 0.0, rim.y * a))
				if b[2].has_area():
					for k: int in 8:             # 圈是一张图，没有描边，往八面各挪一点叠出来
						_ring(Rect2(b[2].position + Vector2.from_angle(TAU * k / 8.0) * rim.x * px * 0.5, b[2].size), Color(0.0, 0.0, 0.0, rim.y * 0.4 * a))
		for b: Array in it["bits"]:
			var cap: Rect2 = b[2]
			if cap.has_area():
				_ring(cap, Color(Page.LIGHT, 0.74 * a))
			draw_string(f, Vector2(b[1], base), b[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(Page.LIGHT if cap.has_area() else TONE, a))
		draw_set_transform(Vector2.ZERO)


## 键外头那个圈。键名长的，两头照原样，只拉中间一截，笔画不会一头粗一头细。
func _ring(r: Rect2, c: Color) -> void:
	var from: Rect2 = Page.STROKE["ring"]
	var half: float = minf(r.size.y / from.size.y * from.size.x * 0.5, r.size.x * 0.5)
	var mid: float = from.size.x * 0.5
	draw_texture_rect_region(Page.RINGS, Rect2(r.position, Vector2(half, r.size.y)), Rect2(from.position, Vector2(mid, from.size.y)), c)
	draw_texture_rect_region(Page.RINGS, Rect2(r.end.x - half, r.position.y, half, r.size.y), Rect2(from.position.x + mid, from.position.y, mid, from.size.y), c)
	if r.size.x > half * 2.0 + 0.01:
		draw_texture_rect_region(Page.RINGS, Rect2(r.position.x + half, r.position.y, r.size.x - half * 2.0, r.size.y), Rect2(from.position.x + mid - 0.5, from.position.y, 1.0, from.size.y), c)
