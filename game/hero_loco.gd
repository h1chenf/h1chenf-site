extends RefCounted
## 主角的基础动作（12-22）：走、跑、停、转身、走跑互换、影穿，一整套连续运动。按什么键接什么动作都在这里。
## 图和表在 loco/（仓库 tools/art/blender/anim/bake_loco.py 烘的，格式说明写在它开头）。“格” = 某一段动作的某个 tick。
##   step()        每个物理帧调一次，返回这一帧身子挪多少像素。平时正好走一格；慢镜时几帧才走一格
##   tick()        走一格：想做的事变了，就查表跳到最像现在这一格的地方接着放
##   enter()       从招式、落地、受击出来：从剪影最像的那一格接起
##   dodge()       按了影穿：下一格就蹬出去
##   show_px() / show_oil() / draw_x()   把现在这一格画出来（像素房间 / 油画房间）
## 往哪边走、停下滑多远、转身要多久，全写在动作里，不另外算速度：踩着地的脚才不会滑。
## 规则和仓库 loco_lib.py 的 Player 一样，loco_test.gd 拿那边的记录逐格对过。

const ArtCache: GDScript = preload("res://art_cache.gd")
const FigureShader: Shader = preload("res://oil/shaders/loco_figure.gdshader")
const DIR: String = "loco/"
const BOIL_TICKS: int = 12           # 油画的干笔边隔几个 tick 换一次
const TICK: float = 60.0
const GLIDE: Vector2 = Vector2(6.8, 1.5)     # 半空里影穿：没地可蹬、也没地可落，一共 14 个 tick，头一个走几像素、最后一个走几像素（一共 58）
const GLIDE_N: int = 14
enum { IDLE, WALK, RUN, BACKWALK, BACKRUN, DODGE, BACKDODGE }
const GOALS: PackedStringArray = ["idle", "walk", "run", "backwalk", "backrun", "dodge", "backdodge"]
const FROM: Dictionary = {"idle": ["idle", 0], "walk": ["起步走", 0], "run": ["起步跑", 0], "backwalk": ["站转", 0], "backrun": ["站转", 0],
	"dodge": ["影穿", 1], "backdodge": ["反身影穿前", 0], "walking": ["walk", 0], "running": ["run", 0]}      # 没登记过的动作（新加的招）从这里接起

var ready: bool = false
var active: bool = false             # 现在身子归这一套管
var id: int = 0                      # 现在画着哪一格
var face: int = 1                    # 画出来朝哪边：转身转到一半才翻（玩法上的朝向是 player.facing，按下就翻）
var look: int = 1                    # 想朝哪边：点一下反方向，身子也会转过去
var ask: int = 0                     # 按了影穿、还没蹬出去：往哪边；0 = 没有
var log: Array = []                  # 自检用：最近的跳转 [从哪一格, 到哪一格]
var clips: Array = []                # [名字, 从第几格起, 几格, 循环?, 归哪类, 影穿落地是第几格]

var _of: PackedInt32Array = PackedInt32Array()      # 每格属于哪一段
var _img: PackedInt32Array = PackedInt32Array()
var _adv: PackedFloat32Array = PackedFloat32Array()
var _go: Array[PackedInt32Array] = []
var _after: Array[PackedInt32Array] = []
var _half: PackedByteArray = PackedByteArray()      # 这一段播完正好转到一半
var _enter: Dictionary = {}
var _from: Dictionary = {}
var _foot: PackedFloat32Array = PackedFloat32Array()
var _px_r: PackedInt32Array = PackedInt32Array()
var _oil_r: PackedInt32Array = PackedInt32Array()
var _px_h: float = 1.0
var _deep: float = 12.0
var _px: Array = []
var _glide: int = 0                  # 半空里影穿从掠出去那一格放起，放到快落地那一格为止
var _glide_to: int = 0
var _air: int = -1                   # 半空里影穿走了几个 tick；-1 = 不是
var _acc: float = 0.0                # 离下一格还差多少（慢镜时用）
var _share: float = 0.0              # 慢镜时腾空的这一格分几个物理帧挪：每帧挪多少、还剩几帧
var _shares: int = 0
var _plant: float = NAN              # 像素房间：踩着的脚钉在哪一列


func _init() -> void:
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://" + DIR + "loco.json"))
	if not v is Dictionary:
		push_error("缺 loco/loco.json（主角走、跑、影穿的动作表），请检查工程是否完整")
		return
	var d: Dictionary = v
	clips = d["clips"]
	_img = PackedInt32Array(d["img"])
	_adv = PackedFloat32Array(d["adv"])
	for g: String in GOALS:
		_go.append(PackedInt32Array(d["go"][g]))
	_of.resize(_img.size())
	for i: int in range(clips.size()):
		var c: Array = clips[i]
		for k: int in range(int(c[2])):
			_of[int(c[1]) + k] = i
		_after.append(PackedInt32Array(d["after"][i]))
		_half.append(1 if not bool(c[3]) and (_after[i][0] & 1) == 1 else 0)
		c[1] = int(c[1])
		c[2] = int(c[2])
		c[5] = int(c[5])
	for k: String in FROM:
		_from[k] = at(FROM[k][0], FROM[k][1])
	_enter = d["enter"]
	for f: Variant in d["foot"]:
		_foot.append(NAN if f == null else float(f))
	for r: Array in d["px"]["rects"]:
		_px_r.append_array(PackedInt32Array(r))
	_px_h = float(d["px"]["sheet"][1])
	if d.has("oil"):
		for r: Array in d["oil"]["rects"]:
			_oil_r.append_array(PackedInt32Array(r))
		_deep = float(d["oil"]["edge_px"])
	_glide = at("影穿", 0)
	_glide_to = _glide + int(clips[_of[_glide]][5]) - 1
	while not is_nan(_foot[_img[_glide]]):
		_glide += 1                              # 后脚刚离地那一格
	ready = true


## 某一段的第几格 → 编号。
func at(clip: String, k: int) -> int:
	for c: Array in clips:
		if c[0] == clip:
			return int(c[1]) + k
	return 0


func clip() -> String:
	return clips[_of[id]][0]


## 归哪一类：idle / walk / run / dash（actor.anim 用，别的脚本按这四个名字认）
func kind() -> String:
	return clips[_of[id]][4]


## 影穿蹬出去了、还没落地。
func gliding() -> bool:
	var c: Array = clips[_of[id]]
	return c[4] == "dash" and (int(c[5]) < 0 or id - int(c[1]) < int(c[5]))


# ---------------- 接动作 ----------------

func _want(dir: int, run: bool, f: int) -> int:
	if dir == 0:
		return IDLE if look == f else BACKWALK
	return (RUN if run else WALK) if dir == f else (BACKRUN if run else BACKWALK)


## 按了影穿：往 dir 那边。
func dodge(dir: int) -> void:
	ask = dir


## 从别的动作出来。src / frame = 刚才画的是哪个动作的第几帧，f = 画出来朝哪边，moving = 带着走跑的速度（落地），air = 在半空。
func enter(src: String, frame: int, f: int, dir: int, run: bool, want_face: int, moving: bool, air: bool) -> void:
	active = true
	face = f
	look = dir if dir != 0 else want_face
	_plant = NAN
	_acc = 0.0
	_shares = 0
	_air = -1
	if ask != 0 and air:
		face = ask
		look = ask
		id = _glide
		ask = 0
		_air = 0
		return
	var g: String = GOALS[_want(dir, run, face)]
	if ask != 0:
		look = ask
		g = "dodge" if ask == face else "backdodge"
		ask = 0
	elif moving and g in ["walk", "run"]:
		g = "running" if run else "walking"
	var row: Array = (_enter.get(src, {}) as Dictionary).get(g, [])
	id = int(_from[g]) if row.is_empty() else int(row[clampi(frame, 0, row.size() - 1)])


## 一个物理帧。dir = 按着哪边（0 = 没按），run = 跑，delta = 这一帧的游戏时间，floor = 踩着地。返回身子在画面里挪几像素（右正左负）。
## 平时一帧一格。慢镜（完美影穿）时几帧才走一格：踩着地的格跟着图一起挪，脚不滑；腾空的格匀开来挪，掠过去是顺的。
func step(dir: int, run: bool, delta: float, floor: bool) -> float:
	if _air >= 0 and floor:
		_air = -1                               # 半空里影穿，掠到地上了：接着落地、刹住
	var u: float = delta * TICK
	if absf(u - 1.0) < 0.001:
		u = 1.0
	_acc += u
	var dx: float = 0.0
	while _acc > 0.999:
		_acc = maxf(_acc - 1.0, 0.0)
		dx += _share * float(_shares)
		_shares = 1
		_share = tick(dir, run)
		if u < 0.999 and is_nan(_foot[_img[id]]):
			_shares = maxi(ceili((0.999 - _acc) / u), 1)
			_share /= float(_shares)
	if _shares > 0:
		dx += _share
		_shares -= 1
	return dx


## 走一格，返回这一格身子挪几像素。
func tick(dir: int, run: bool) -> float:
	if _air >= 0:
		var k: float = float(_air) / float(GLIDE_N - 1)
		id = _glide + mini(roundi(k * float(_glide_to - _glide)), _glide_to - _glide)
		_air = mini(_air + 1, GLIDE_N - 1)
		return float(face) * lerpf(GLIDE.x, GLIDE.y, k)
	if dir != 0:
		look = dir
	var w: int = _want(dir, run, face)
	if ask != 0:
		look = ask
		w = DODGE if ask == face else BACKDODGE
	var g: int = _go[w][id]
	if g >= 0 and ((g >> 1) & 15) == 0:
		log.append([id, g >> 5])
		if log.size() > 64:
			log.pop_front()
		id = g >> 5
		ask = 0
		if g & 1:
			face = -face
	var c: Array = clips[_of[id]]
	if id + 1 < int(c[1]) + int(c[2]):
		id += 1
	elif bool(c[3]):
		id = int(c[1])
	else:
		if _half[_of[id]] == 1:                 # 正好转到一半：画的换成镜像，按新朝向接着走；还得再转回去的，先站住
			w = _want(dir, run, -face)
			w = IDLE if w >= BACKWALK else w
		else:
			w = IDLE if ask != 0 else w
		var e: int = _after[_of[id]][w]
		id = e >> 1
		if e & 1:
			face = -face
	return float(face) * _adv[id]


# ---------------- 画 ----------------

## 像素房间：身子画在哪一列。踩着地的那只脚钉死在同一列像素上，身子跟着它走；离真实位置差不到一格。
func draw_x(x: float) -> float:
	var f: float = _foot[_img[id]]
	if is_nan(f):
		_plant = NAN
		return roundf(x)
	var p: float = x + float(face) * f
	if is_nan(_plant) or absf(p - _plant) > 0.75:
		_plant = roundf(p)
	return _plant - float(face) * floorf(f + 0.5)


func load_px() -> void:
	if not _px.is_empty():
		return
	for f: String in ["px_color", "px_normal", "px_mask"]:
		var img: Image = Image.load_from_file("res://" + DIR + f + ".png")
		if img == null:
			push_error("缺图 loco/%s.png，请检查工程是否完整" % f)
		_px.append(ImageTexture.create_from_image(img) if img != null else null)


func show_px(act: Node2D) -> void:
	load_px()
	if act.sprite.texture != _px[0]:
		act.use_sheet(_px, _px_h)
	var i: int = _img[id] * 6
	act.place(Rect2(_px_r[i], _px_r[i + 1], _px_r[i + 2], _px_r[i + 3]), Vector2(_px_r[i + 4], _px_r[i + 5]))


## 油画房间进门前要先在后台解好的图（oil_room.art_list 用）。
static func oil_names() -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	var p: int = 0
	while FileAccess.file_exists("res://" + DIR + "oil_%d.png" % p):
		out.append(DIR + "oil_%d" % p)
		out.append(DIR + "oil_%d_n" % p)
		p += 1
	return out


func show_oil(room: Node) -> void:
	var i: int = _img[id] * 7
	var page: int = _oil_r[i]
	var t: Texture2D = ArtCache.tex(DIR + "oil_%d" % page)
	if room.hero.texture != t:
		room.hero.texture = t
		room.hero_refl.texture = t
		room.hero.material = _oil_mat(room, page)
		room.slash.texture = null
	room.slash.visible = false
	var r: Rect2 = Rect2(_oil_r[i + 1], _oil_r[i + 2], _oil_r[i + 3], _oil_r[i + 4])
	var org: Vector2 = Vector2(_oil_r[i + 5], _oil_r[i + 6])
	room.hero.region_rect = r
	room.hero.offset = -org
	room.hero_refl.region_rect = r
	room.hero_refl.offset = Vector2(-org.x, -(r.size.y - org.y))
	var m: ShaderMaterial = room.hero.material
	m.set_shader_parameter("foot_px", r.position + org)
	m.set_shader_parameter("boil", float((Engine.get_physics_frames() / BOIL_TICKS) % 97))


func _oil_mat(room: Node, page: int) -> ShaderMaterial:
	var key: String = "loco:%d" % page
	if not room.hero_mats.has(key):
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = FigureShader
		m.set_shader_parameter("nrm_tex", ArtCache.tex(DIR + "oil_%d_n" % page))
		m.set_shader_parameter("noise_tex", room._noise)
		m.set_shader_parameter("deep", _deep)
		m.set_shader_parameter("edge_eat", 4.8)
		m.set_shader_parameter("rim_px", 6.0)
		m.set_shader_parameter("noise_scale", 0.005)
		room.hero_mats[key] = m
	return room.hero_mats[key]
