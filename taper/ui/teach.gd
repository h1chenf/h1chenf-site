extends "res://ui/pen.gd"
## 教学提示：一句话，写在脚底下那条黑里，写在用得着它的地方。窗底下写怎么翻出去，灯底下写怎么点，头一只怪前头那段路上写怎么砍、怎么躲、怎么架。
## 会了就不写：他自己按出来过的，一个字都不出，出来了的也沉下去，以后再也不写。会了哪几样跟着存档走（core/save.gd 的 knows）。
## 说过几回（MOST）他还是不用，这一趟就不再说了。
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
}
## 房间 → 路上的几句，地图上的左右。打架的那几句都在怪醒之前的路上：落壁影要走到 131 才醒，鹤要走到 166。
const ROAD: Dictionary[String, Array] = {
	"village": [["run", 24.0]],
	"cliff": [["attack", 114.6], ["dodge", 120.2], ["parry", 125.8]],
	"pavilion": [["parry", 156.4], ["slip", 162.0]],
}
const PUSH: Dictionary[String, String] = {"up": "往上推，", "down": "往下推，"}      ## 手柄上石阶靠推摇杆，多写半句
const PALE: PackedStringArray = ["down"]          ## 底下不是黑的，是雾和石阶：字后头垫一汪黑
const FOE: PackedStringArray = ["attack", "dodge", "parry", "slip"]     ## 前头的怪倒下了就不用写的
## 到了跟前等几格才出来，没写的马上出来。走路那句等得最久：醒过来先跪着，再站起来
const WAIT: Dictionary[String, int] = {"walk": 170, "vault": 60, "map": 80}
const MOST: int = 4                  ## 一样最多说几回
const READ: int = 40                 ## 写在那儿这么多格，才算说过一回
const ENOUGH: int = 20               ## 走、跑要做够几格才算会，碰一下不算
const NEAR: float = 3.2              ## 东西跟前的几句，离多近写出来
const FAR: float = 5.0               ## 路上的几句：他多半跑着过去，早点写出来，跑着也看得完
const LINGER: float = 0.8            ## 写出来以后，再走远这么多才收，不在边上一闪一闪
const DEEP: float = 1.15             ## 字的正中在地面底下多深
const RISE: float = 20.0             ## 慢慢出来用几格
const SINK: float = 30.0             ## 会了、走远了，沉下去用几格
const HUSH: float = 8.0              ## 打起来了，几格收干净

var main: Node3D
var with_pad: bool = false           ## 手上正用着手柄
var spots: Array[Dictionary] = []    ## 这间房里的几句：id 哪一样、x 在房间里的左右、far 离多近写、lamp 哪盏灯、fresh 刚从这儿进来、t 到跟前几格了、a 出来几成
var _did: Dictionary[String, int] = {}           # 走、跑做了几格
var _told: Dictionary[String, int] = {}          # 哪一样说过几回了。不存盘，下回打开游戏重新数
var _pool: GradientTexture2D = GradientTexture2D.new()      # 字底下垫的一汪黑，边上化开


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var g: Gradient = Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.35, 0.7, 1.0])
	g.colors = PackedColorArray([Color(PLATE, 0.90), Color(PLATE, 0.72), Color(PLATE, 0.22), Color(PLATE, 0.0)])
	_pool.gradient = g
	_pool.width = 128
	_pool.height = 128
	_pool.fill = GradientTexture2D.FILL_RADIAL
	_pool.fill_from = Vector2(0.5, 0.5)
	_pool.fill_to = Vector2(1.0, 0.5)
	Page.song()                              # 字体先读好，头一句出来的时候不顿
	main.hero.swung.connect(func(_id: String) -> void: know("attack"))
	main.hero.parried.connect(func(_at: Vector2) -> void: know("parry"))
	main.hero.grazed.connect(func() -> void: know("slip"))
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
			for what: String in ["light", "map"]:
				_put(what, Lamps.ALL[id]["x"] - r.origin.x)
				spots[-1]["lamp"] = id
	for s: Array in ROAD.get(main.room_id, []):
		_put(s[0], s[1] - r.origin.x)
		spots[-1]["far"] = FAR


func _put(id: String, x: float) -> void:
	spots.append({"id": id, "x": x, "far": NEAR, "lamp": "", "fresh": false, "t": 0, "a": 0.0})


## 每个物理帧走一格。busy = 正打着。
func step(busy: bool) -> void:
	_watch()
	var hush: bool = busy or main.hero.dead or main.hero.pad.deaf
	for s: Dictionary in spots:
		var was: float = s["a"]
		var near: bool = absf(main.hero.position.x - s["x"]) < s["far"] + (LINGER if was > 0.0 else 0.0)
		s["fresh"] = s["fresh"] and near
		var want: bool = near and not hush and _due(s)
		s["t"] = s["t"] + 1 if want else 0
		var out: bool = want and s["t"] > WAIT.get(s["id"], 0)
		if s["t"] == WAIT.get(s["id"], 0) + READ:
			_told[s["id"]] = _told.get(s["id"], 0) + 1
		s["a"] = move_toward(was, float(out), 1.0 / (RISE if out else (HUSH if hush else SINK)))
		if was > 0.0 or s["a"] > 0.0:
			queue_redraw()


## 该不该写这一句：还不会；路会走了才轮到别的；灯没点写点灯，点着了写看地图；怪倒了就不写怎么打。
func _due(s: Dictionary) -> bool:
	var id: String = s["id"]
	if knows(id) or s["fresh"] or (id != "walk" and not knows("walk")) or (_told.get(id, 0) >= MOST and s["a"] <= 0.0):
		return false
	if s["lamp"] != "":
		return (s["lamp"] in main.save.lit) == (id == "map") and not main.hero.lighting()
	return not id in FOE or main.foes().any(func(f: Node3D) -> bool: return not f.dead())


## 看他自己做出来哪几样了。
func _watch() -> void:
	var h: CharacterBody3D = main.hero
	if not main.save.lit.is_empty():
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
	if with_pad:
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
	if caps.is_empty():
		return {"bits": [], "rect": Rect2()}
	var after: String = (PUSH.get(s["id"], "") if with_pad else "") + say[2]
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
	x += px * 0.32
	bits.append([after, x, Rect2()])
	x += _wide(after, px)
	var at: Vector2 = main.cam.unproject_position(Vector3(s["x"], main.room.height(s["x"]) - DEEP, 0.0))
	return {"bits": bits, "rect": Rect2(at - Vector2(x, tall) * 0.5, Vector2(x, tall))}


func _wide(t: String, px: int) -> float:
	return Page.song().get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x


func _draw() -> void:
	var px: int = main.hud.least(28)
	var f: Font = Page.song()
	var base: float = (f.get_ascent(px) - f.get_descent(px)) * 0.5
	for s: Dictionary in spots:
		if s["a"] <= 0.0:
			continue
		var it: Dictionary = lay(s, px)
		var r: Rect2 = it["rect"]
		var a: float = smoothstep(0.0, 1.0, s["a"])
		if s["id"] in PALE:
			draw_texture_rect(_pool, r.grow_individual(px * 2.4, px * 1.3, px * 2.4, px * 1.3), false, Color(1, 1, 1, a))
		draw_set_transform(r.position + Vector2(0.0, r.size.y * 0.5))       # 整句一起挪，字和字之间不会一格一格地跳
		for b: Array in it["bits"]:
			var cap: Rect2 = b[2]
			if cap.has_area():
				_ring(cap, Color(Page.LIGHT, 0.70 * a))
			draw_string(f, Vector2(b[1], base), b[0], HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(Page.LIGHT if cap.has_area() else Color(0.70, 0.71, 0.715), a))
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
