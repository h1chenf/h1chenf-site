extends RefCounted
## 动作包（12-22）：acts/<招>/ 里的一段动作。数据 act.json + 像素房间三张图 + 油画房间几页图，
## 仓库 tools/art/blender/anim/bake3.py 烘的（格式说明在它开头）。
##   像素房间   show_px(actor, i)    actor = hero_actor.gd（平时用 actor.show_pack(包, i)）
##   油画房间   show_oil(room, i)    room = oil/oil_room.gd（照抄像素主角时自己会调）
## 每帧有自己大小的格子（腾空、横着飞也不浪费显存），所以不放进 hero_sprites.json 那张大图集。
## 刀脱手的招（飞梭）：飞在外面的刀是同一张图集里的另一格（act.json 的 fly），挂在主角精灵下面跟着放。
## 循环动作（act.json 里 loop = true）：frame_at() 直接给“从头到现在一共几个 tick”，圈数在里面算。

const ArtCache: GDScript = preload("res://art_cache.gd")
const DIR: String = "acts/"
const BOIL_TICKS: int = 12           # 油画的干笔边隔几个 tick 换一次
const PX_PER_M: float = 34.285714

var name: String = ""
var d: Dictionary = {}
var n: int = 0                       # 几帧
var total: int = 0                   # 一共几个 tick
var start: Array[int] = []           # 每帧从第几个 tick 起
var _at: PackedInt32Array = PackedInt32Array()     # 第几个 tick → 第几帧
var _px: Array = []                  # 颜色、法线、遮罩（第一次放时读，之后留着）
var fly_off: Vector2 = Vector2.ZERO  # 飞在外面的刀比图里多飞了多少（像素，朝前、往下为正；skill_book 的 toss 管着）


## 一招的数据（acts/<招>/act.json）；没有或者坏了返回空表。
static func read(id: String) -> Dictionary:
	return ArtCache.table("res://" + DIR + id + "/act.json")


## 读一个包；没有或者坏了返回 null（控制台里说缺哪个）。
static func open(id: String) -> RefCounted:
	var v: Dictionary = read(id)
	if v.is_empty():
		push_error("动作包读不了：%s%s/act.json" % [DIR, id])
		return null
	if v.has("oil") and not (v["oil"] as Dictionary).has("pages"):
		push_error("动作包 %s 是老格式的图，先用仓库 tools/art/blender/anim/oil_pages.py 转一下" % id)
		return null
	var a: RefCounted = new()
	a.name = id
	a.d = v
	a.n = (v["ticks"] as Array).size()
	for i: int in range(a.n):
		a.start.append(a.total)
		for k: int in range(int(v["ticks"][i])):
			a._at.append(i)
		a.total += int(v["ticks"][i])
	return a


func loops() -> bool:
	return bool(d.get("loop", false))


## 第几个 tick 放第几帧。
func frame_at(tick: int) -> int:
	if loops():
		return _at[posmod(tick, total)]
	return _at[clampi(tick, 0, total - 1)]


## 第 i 帧里的一个点（hilt 刀柄、tip 刀尖、shoulder 右肩），相对脚底，朝右时的坐标。
func pt(what: String, i: int) -> Vector2:
	var a: Array = d["pts"][what][clampi(i, 0, n - 1)]
	return Vector2(float(a[0]), float(a[1]))


## 飞在外面的那把刀：这一帧有就摆上（和主角同一张图、同一个材质），刀在手里就收起来。f = [x, y, w, h, ox, oy, 在身子前面?]，null = 没飞。
## 招被打断时由技能册统一收（组 act_fly）。k = 这一套图一个像素房间的像素有多大。
func _show_fly(host: Sprite2D, f: Variant, k: float) -> void:
	var b: Sprite2D = host.get_node_or_null("fly")
	if f == null:
		if b != null:
			b.visible = false
		return
	if b == null:
		b = Sprite2D.new()
		b.name = "fly"
		b.centered = false
		b.region_enabled = true
		b.use_parent_material = true
		b.add_to_group("act_fly")
		host.add_child(b)
	b.texture = host.texture
	b.region_rect = Rect2(f[0], f[1], f[2], f[3])
	b.offset = -Vector2(f[4], f[5])
	b.position = fly_off.round() if k == 1.0 else fly_off * k
	b.show_behind_parent = int(f[6]) == 0
	b.visible = true


func _fly_at(s: Dictionary, i: int) -> Variant:
	return s["fly"][clampi(i, 0, n - 1)] if s.has("fly") else null


# ---------------- 像素房间 ----------------

static func px_names(id: String) -> PackedStringArray:
	return PackedStringArray([DIR + id + "/px_color", DIR + id + "/px_normal", DIR + id + "/px_mask"])


func load_px() -> void:
	if _px.is_empty():
		for f: String in px_names(name):
			_px.append(ArtCache.tex(f))


func show_px(act: Node2D, i: int) -> void:
	load_px()
	if act.sprite.texture != _px[0]:
		act.use_sheet(_px, float(d["px"]["sheet"][1]))
	var r: Array = d["px"]["rects"][clampi(i, 0, n - 1)]
	act.place(Rect2(r[0], r[1], r[2], r[3]), Vector2(r[4], r[5]))
	_show_fly(act.sprite, _fly_at(d["px"], i), 1.0)


# ---------------- 油画房间 ----------------

## 油画那套要先备好的图（oil_room.art_list 用）。
static func oil_names(id: String) -> PackedStringArray:
	return ArtCache.paged(DIR + id + "/oil", read(id).get("oil", {}))


func show_oil(room: Node, i: int) -> void:
	var o: Dictionary = d["oil"]
	var k: int = clampi(i, 0, n - 1)
	var r: Array = o["rects"][k]
	room.show_cell(DIR + name + "/oil", int(r[0]), Rect2(r[1], r[2], r[3], r[4]), Vector2(r[5], r[6]), float(o["edge_px"]), float(start[k] / BOIL_TICKS))
	var f: Variant = _fly_at(o, i)
	_show_fly(room.hero, (f as Array).slice(1) if f != null else null, float(o["px_per_m"]) / PX_PER_M)       # 刀和身子一定在同一页（oil_pages.py 排的）
