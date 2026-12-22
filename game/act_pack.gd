extends RefCounted
## 动作包（12-22）：acts/<招>/ 里的一段动作。数据 act.json + 像素房间三张图 + 油画房间两张图，
## 仓库 tools/art/blender/anim/bake3.py 烘的（格式说明在它开头）。
##   像素房间   show_px(actor, i)    actor = hero_actor.gd（平时用 actor.show_pack(包, i)）
##   油画房间   show_oil(room, i)    room = oil/oil_room.gd（照抄像素主角时自己会调）
## 每帧有自己大小的格子（腾空、横着飞也不浪费显存），所以不放进 hero_sprites.json 那张大图集。
## 循环动作（act.json 里 loop = true）：frame_at() / adv_at() 直接给“从头到现在一共几个 tick”，圈数在里面算。

const ArtCache: GDScript = preload("res://art_cache.gd")
const FigureShader: Shader = preload("res://oil/shaders/act_figure.gdshader")
const DIR: String = "acts/"
const BOIL_TICKS: int = 12           # 油画的干笔边隔几个 tick 换一次

var name: String = ""
var d: Dictionary = {}
var n: int = 0                       # 几帧
var total: int = 0                   # 一共几个 tick
var start: Array[int] = []           # 每帧从第几个 tick 起
var _at: PackedInt32Array = PackedInt32Array()     # 第几个 tick → 第几帧
var _px: Array = []                  # 颜色、法线、遮罩（第一次放时读，之后留着）


## 读一个包；没有或者坏了返回 null（控制台里说缺哪个）。
static func open(id: String) -> RefCounted:
	var path: String = "res://" + DIR + id + "/act.json"
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	if not v is Dictionary:
		push_error("动作包读不了：%s" % path)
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


## 放完第 tick 个 tick 时，身子一共往前走了多少像素（循环动作一圈一圈往上加）。
func adv_at(tick: int) -> float:
	var t: int = posmod(tick, total) if loops() else clampi(tick, 0, total - 1)
	var i: int = _at[t]
	var prev: float = float(d["adv"][i - 1]) if i > 0 else 0.0
	var k: float = float(t - start[i] + 1) / maxf(float(d["ticks"][i]), 1.0)
	var out: float = lerpf(prev, float(d["adv"][i]), k)
	if loops():
		out += floorf(float(tick) / float(total)) * float(d.get("cycle", 0.0))
	return out


## 第 i 帧里的一个点（hilt 刀柄、tip 刀尖、shoulder 右肩），相对脚底，朝右时的坐标。
func pt(what: String, i: int) -> Vector2:
	var a: Array = d["pts"][what][clampi(i, 0, n - 1)]
	return Vector2(float(a[0]), float(a[1]))


func _cell(s: Dictionary, i: int) -> Array:
	var r: Array = s["rects"][clampi(i, 0, n - 1)]
	return [Rect2(r[0], r[1], r[2], r[3]), Vector2(r[4], r[5])]


# ---------------- 像素房间 ----------------

func load_px() -> void:
	if not _px.is_empty():
		return
	for f: String in ["px_color", "px_normal", "px_mask"]:
		var img: Image = Image.load_from_file("res://" + DIR + name + "/" + f + ".png")
		if img == null:
			push_error("动作包缺图：acts/%s/%s.png" % [name, f])
		_px.append(ImageTexture.create_from_image(img) if img != null else null)


func show_px(act: Node2D, i: int) -> void:
	load_px()
	if act.sprite.texture != _px[0]:
		act.use_sheet(_px, float(d["px"]["sheet"][1]))
	var c: Array = _cell(d["px"], i)
	act.place(c[0], c[1])


# ---------------- 油画房间 ----------------

## 油画那套要先在后台解好的图（oil_room.art_list 用）。
static func oil_names(id: String) -> PackedStringArray:
	return PackedStringArray([DIR + id + "/oil", DIR + id + "/oil_keep"])


func show_oil(room: Node, i: int) -> void:
	var t: Texture2D = ArtCache.tex(DIR + name + "/oil")
	if room.hero.texture != t:
		room.hero.texture = t
		room.hero_refl.texture = t
		room.hero.material = _oil_mat(room)
		room.slash.texture = null
	room.slash.visible = false
	var c: Array = _cell(d["oil"], i)
	var r: Rect2 = c[0]
	var org: Vector2 = c[1]
	room.hero.region_rect = r
	room.hero.offset = -org
	room.hero_refl.region_rect = r
	room.hero_refl.offset = Vector2(-org.x, -(r.size.y - org.y))
	var m: ShaderMaterial = room.hero.material
	m.set_shader_parameter("foot_px", r.position + org)
	m.set_shader_parameter("boil", float(start[clampi(i, 0, n - 1)] / BOIL_TICKS))


func _oil_mat(room: Node) -> ShaderMaterial:
	var key: String = "act:" + name
	if not room.hero_mats.has(key):
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FigureShader
		m.set_shader_parameter("keep_tex", ArtCache.tex(DIR + name + "/oil_keep"))
		m.set_shader_parameter("noise_tex", room._noise)
		m.set_shader_parameter("edge_range", float(d["oil"]["edge_px"]))
		m.set_shader_parameter("edge_eat", 4.8)
		m.set_shader_parameter("rim_px", 6.0)
		m.set_shader_parameter("noise_scale", 0.005)
		room.hero_mats[key] = m
	return room.hero_mats[key]
