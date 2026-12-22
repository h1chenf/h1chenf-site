extends RefCounted
## 主角的基础动作（12-22）：走、跑、停、转身、走跑互换、影穿、起跳、腾空、落地，一整套连续运动。按什么键接什么动作都在这里。
## 图和表在 loco/（仓库 tools/art/blender/anim/bake_loco.py 烘的，格式说明写在它开头）。“格” = 某一段动作的某个 tick。
##   step()        每个物理帧调一次，返回这一帧身子挪多少像素。平时正好走一格；慢镜时几帧才走一格
##   tick()        走一格：想做的事变了，就查表跳到最像现在这一格的地方接着放
##   enter()       从招式、受击出来：从剪影最像的那一格接起；fall() 一样，只是人在半空
##   dodge()       按了影穿：下一格就蹬出去
##   jump() / fly() / touch()    按了跳 / 半空里每个物理帧调一次 / 脚沾地的那个物理帧调一次
##   show_px() / show_oil() / draw_x()   把现在这一格画出来（像素房间 / 油画房间）
## 往哪边走、停下滑多远、转身要多久，全写在动作里，不另外算速度：踩着地的脚才不会滑。
## 跳多高、半空里走多快归 player.gd 管（和以前一样），这里只看正往上 / 往下多快来挑格子：两条带子（原地跳、跑着跨）的
## 第 k 格就是起跳后第 k 个 tick 该有的样子。快落地了就放快一点，脚沾地之前腿一定伸好。
## 半空里往回按：人在空中拧过去（八九格），不是一下子翻面；拧到一半又反悔，就倒着拧回来。
## 规则和仓库 loco_lib.py 的 Player 一样，loco_test.gd 拿那边的记录逐格对过。

const ArtCache: GDScript = preload("res://art_cache.gd")
const FigureShader: Shader = preload("res://oil/shaders/loco_figure.gdshader")
const DIR: String = "loco/"
const BOIL_TICKS: int = 12           # 油画的干笔边隔几个 tick 换一次
const TICK: float = 60.0
const GLIDE: PackedFloat32Array = [6.6, 5.9, 5.2, 4.5, 3.7, 3.0, 2.2, 1.5, 1.0, 0.6]    # 半空里影穿：前四个 tick 把人放平（走多少写在动作里），后面十个每个走几像素（一共 58）
const UP: float = 340.0 / 60.0               # 带子是按这个起跳、这个重力编的（像素 / tick）
const FALL: float = 980.0 / 3600.0
const TOP: float = 21.8                      # 带子的第几格是最高点
const REACH: float = 42.0                    # 第几格腿就伸好了：平地上起跳，正好放到这一格落地
enum { IDLE, WALK, RUN, BACKWALK, BACKRUN, DODGE, BACKDODGE }
const GOALS: PackedStringArray = ["idle", "walk", "run", "backwalk", "backrun", "dodge", "backdodge"]
const FROM: Dictionary = {"idle": ["idle", 0], "walk": ["起步走", 0], "run": ["起步跑", 0], "backwalk": ["站转", 0], "backrun": ["站转", 0],
	"dodge": ["影穿", 1], "backdodge": ["反身影穿前", 0], "walking": ["walk", 0], "running": ["run", 0], "hop": ["跳", 1], "leap": ["站跨", 1],
	"land_idle": ["跳落站", 1], "land_walk": ["跳落走", 1], "land_run": ["跳落跑", 1], "fall": ["跳", 30], "airdash": ["跳闪22", 1]}      # 没登记过的动作（新加的招）从这里接起

var ready: bool = false
var active: bool = false             # 现在身子归这一套管
var id: int = 0                      # 现在画着哪一格
var face: int = 1                    # 画出来朝哪边：转身转到一半才翻（玩法上的朝向是 player.facing，按下就翻）
var look: int = 1                    # 想朝哪边：点一下反方向，身子也会转过去
var ask: int = 0                     # 按了影穿、还没蹬出去：往哪边；0 = 没有
var flying: bool = false             # 起跳了 / 正往下掉，脚还没沾地（半空里影穿的那几格不算）
var lift: float = 0.0                # 起跳头几格：画的时候再往上抬几像素，踩着的脚才还在地上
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
var _oil_k: float = 6.0              # 油画图里一像素世界的像素是几像素
var _px: Array = []
var _jump: Array[PackedInt32Array] = []     # [跳, 跨, 往回跳, 往回跨][每格]
var _land: Array[PackedInt32Array] = []     # [站, 走, 跑][每格]
var _dash: Array[PackedInt32Array] = []     # [往前, 往身后][每格]
var _turn: PackedInt32Array = PackedInt32Array()
var _sky: Dictionary = {}            # 半空的段（第几段）→ [带子从第几格起, 带子几格, 差几格]
var _s: float = 0.0                  # 带子放到第几格了
var _spin: float = -1.0              # 半空掉头掉到第几格了；-1 = 没在掉
var _rose: bool = false              # 刚从地上蹬起来，还在起跳那几格里
var _px_up: int = 0                  # lift 在像素房间里抬几像素
var _glide: int = 0                  # 半空里影穿：人放平以后从这一格放起，放到快落地那一格为止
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
	for r: Array in d["jump"]:
		_jump.append(PackedInt32Array(r))
	for r: Array in d["land"]:
		_land.append(PackedInt32Array(r))
	for r: Array in d["dash"]:
		_dash.append(PackedInt32Array(r))
	_turn = PackedInt32Array(d["turn"])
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
		_oil_k = float(d["oil"]["px_per_m"]) * 1.75 / 60.0
	_glide = _after[_of[at("跳闪22", 0)]][0] >> 1
	_glide_to = at("影穿", int(clips[_of[_glide]][5]) - 1)
	for nm: String in d["sky"]:
		var strip: int = at(d["sky"][nm][0], 0)
		_sky[_of[at(nm, 0)]] = [strip, int(clips[_of[strip]][2]), int(d["sky"][nm][1])]
	ready = true


## 某一段的第几格 → 编号。
func at(clip: String, k: int) -> int:
	for c: Array in clips:
		if c[0] == clip:
			return int(c[1]) + k
	return 0


func clip() -> String:
	return clips[_of[id]][0]


## 归哪一类：idle / walk / run / dash / land / jump_up / jump_top / fall（actor.anim 用，别的脚本按这些名字认）
func kind() -> String:
	var k: String = clips[_of[id]][4]
	return k if k != "air" else ("jump_up" if _s < 13.0 else ("jump_top" if _s < 29.0 else "fall"))


## 半空里：跳着、掉着、影穿着。
func aloft() -> bool:
	return flying or _air >= 0


## 起跳头几格：身子已经往上走了，脚还踩着地。这时候按影穿，当贴着地闪。
func planted() -> bool:
	return active and flying and _rose and not is_nan(_foot[_img[id]])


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


func _reset(f: int) -> void:
	active = true
	flying = false
	face = f
	_plant = NAN
	_acc = 0.0
	_shares = 0
	_air = -1
	_spin = -1.0
	lift = 0.0
	_px_up = 0


## 别的动作的这一帧，想做 g：从哪一格接起。
func _pick(src: String, frame: int, g: String) -> int:
	var row: Array = (_enter.get(src, {}) as Dictionary).get(g, [])
	return int(_from[g]) if row.is_empty() else int(row[clampi(frame, 0, row.size() - 1)])


## 从别的动作出来。src / frame = 刚才画的是哪个动作的第几帧，f = 画出来朝哪边，landed = 刚从半空落到地上，air = 在半空（只有影穿会这么进来）。
func enter(src: String, frame: int, f: int, dir: int, run: bool, want_face: int, landed: bool, air: bool) -> void:
	_reset(f)
	look = dir if dir != 0 else want_face
	if ask != 0 and air:
		face = ask
		look = ask
		id = _pick(src, frame, "airdash") - 1
		ask = 0
		_air = 0
		return
	var g: String = GOALS[_want(dir, run, face)]
	if ask != 0:
		look = ask
		g = "dodge" if ask == face else "backdodge"
		ask = 0
	elif landed:
		face = look
		g = "land_idle" if dir == 0 else ("land_run" if run else "land_walk")
	id = _pick(src, frame, g)


# ---------------- 起跳、腾空、落地 ----------------

## 按了跳。leap = 跑着跳（跨出去），否则往上跳；f = 往哪边。身子要是正归别的动作管，src / frame / drawn = 刚才画的是哪个动作的第几帧、朝哪边。
## 往身后跳：先照现在的朝向蹬起来，到了半空再拧过去；正在转身、已经转得差不多的，直接按新朝向蹬。
func jump(leap: bool, f: int, src: String, frame: int, drawn: int) -> void:
	if active:
		var j: int = _jump[int(leap) + (0 if f == face else 2)][id]
		id = j >> 1
		if j & 1:
			face = f
	else:
		_reset(drawn)
		id = _pick(src, frame, "leap" if leap and drawn == f else "hop") - 1
	look = f
	ask = 0
	_air = -1
	_spin = -1.0
	flying = true
	_rose = true
	_s = float(id - int(clips[_of[id]][1]))


## 在半空里从别的动作出来（空中的招放完了、挨打缓过来了）。
func fall(src: String, frame: int, f: int) -> void:
	_reset(f)
	look = f
	id = _pick(src, frame, "fall")
	flying = true
	_rose = false
	_s = float(id - int(clips[_of[id]][1]))


## 半空里一个物理帧，挪完以后调。vy = 正往上（负）/ 往下多快，up = 起跳有多快，soon = 照这样再过几个 tick 脚沾地（还看不到 = -1）。
func fly(vy: float, up: float, soon: float, f: int, delta: float) -> void:
	var u: float = delta * TICK
	var k: float = u + (TOP - 1.0) * (vy + up) / up if vy < 0.0 else TOP - 1.0 + u + vy / (FALL * TICK)      # 照现在的快慢该是第几格
	if not flying:
		if _air >= 0 or gliding():
			id = at("掠落", 0)                    # 半空里影穿掠完了：人直起来，腿往下伸
			_s = float(_sky[_of[id]][2])
		else:                                       # 走着跑着从边上出去了
			id = at("跨" if kind() == "run" else "跳", 1)
			_s = k - u
		_air = -1
		_rose = false
		flying = true
		_plant = NAN
	look = f
	if _spin < 0.0 and face != look and (soon < 0.0 or soon >= 2.0):     # 往回按了：到了好拧的那一格就开始拧；地快到了就不等了，脚都要沾地了就落地时再转
		var t: int = _turn[id]
		if (t & 15) == 0 or (soon >= 0.0 and soon < 10.0):
			id = t >> 4
			_spin = 0.0
	if _spin >= 0.0:
		_twist(soon, u)
	else:
		var e: float = k - _s - u
		var r: float = clampf(1.0 + e * (0.25 if e > 0.0 else 0.1), 0.8, 2.5) if e > 0.0 or k > 6.0 else 1.0      # 落后了放快一点追上，抢跑了一两格慢慢等
		if soon >= 0.0:
			r = maxf(r, minf((REACH - _s) / maxf(soon, 1.0), 3.0))      # 地比平时来得早（跳上坡、贴着地闪）：腿赶紧伸下去
		_s += r * u
		var c: int = _of[id]
		var j: int = roundi(_s)
		var q: int = j - int(_sky[c][2])
		id = int(clips[c][1]) + maxi(q, 1) if q < int(clips[c][2]) else _strip(c, j)
	# 从起跳那段的第二、三格接进来的，图比真的早一两格：抬高一点，踩着的脚才还在地上；离地以后慢慢放下来
	_rose = _rose and _s <= 8.0 and _spin < 0.0
	if _rose:
		var h: float = _node(k)
		var planted: bool = not is_nan(_foot[_img[id]])
		lift = _node(roundf(_s) if planted else _s) - h
		_px_up = roundi(lift + h) - roundi(h) if planted else roundi(lift)
	else:
		lift = move_toward(lift, 0.0, 0.5 * u)
		_px_up = roundi(lift)


## 带子的第 j 格（c = 现在在哪一段，看它属于哪条带子）。
func _strip(c: int, j: int) -> int:
	return int(_sky[c][0]) + mini(j, int(_sky[c][1]) - 1)


## 半空掉头，走一个物理帧。拧完那一格 = 镜像的带子，直接换过去；又反悔了就倒着拧回来。地快到了就拧快一点（差最后两格落地看不出来）。
func _twist(soon: float, u: float) -> void:
	var c: int = _of[id]
	var n: float = float(clips[c][2])
	var to: float = n if face != look else 0.0
	_spin = move_toward(_spin, to, u * (clampf((absf(to - _spin) - 2.0) / maxf(soon, 1.0), 1.0, 3.0) if soon >= 0.0 else 1.0))
	_s = float(_sky[c][2]) + _spin
	if _spin > 0.0 and _spin < n - 0.01:
		id = int(clips[c][1]) + clampi(roundi(_spin), 1, int(n) - 1)
		return
	face = look
	_spin = -1.0
	id = _strip(c, roundi(_s))


## 按下跳以后第 t 个 tick，比起跳的地方高多少像素。
func _node(t: float) -> float:
	return UP * t - FALL * t * (t - 1.0) / 2.0


## 脚沾地了（就在这个物理帧里）：接上落地那一段，下一个物理帧起照常走 step()。f = 朝哪边。
func touch(dir: int, run: bool, f: int) -> void:
	var from: int = _strip(_of[id], roundi(_s)) if _spin >= 0.0 and f == face else id      # 掉头掉到一半又反悔的，按带子接
	var i: int = _land[0 if dir == 0 else (2 if run else 1)][from] + 1
	_reset(f)
	look = f
	id = i


## 一个物理帧。dir = 按着哪边（0 = 没按），run = 跑，delta = 这一帧的游戏时间，floor = 踩着地。返回身子在画面里挪几像素（右正左负）。
## 平时一帧一格。慢镜（完美影穿）时几帧才走一格：踩着地的格跟着图一起挪，脚不滑；腾空的格匀开来挪，掠过去是顺的。
func step(dir: int, run: bool, delta: float, floor: bool) -> float:
	if flying:                                  # 半空里按了影穿
		flying = false
		_spin = -1.0
		lift = 0.0
		_px_up = 0
		if not floor:
			var j: int = _dash[0 if ask == face else 1][id]
			id = j >> 1
			if j & 1:
				face = ask
			look = ask
			_air = 0 if ask == face else 1      # 往身后闪：边掠边拧，比往前多用一个 tick
			ask = 0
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
		var a: Array = clips[_of[id]]
		if int(a[5]) < 0:
			if id + 1 < int(a[1]) + int(a[2]):
				id += 1                             # 头几个 tick 先把人放平
				return float(face) * _adv[id]
			if _half[_of[id]] == 1:
				face = -face                        # 往身后闪：人拧过来了
		var n: int = GLIDE.size() - 1
		var q: int = mini(_air, n)
		_air += 1
		id = _glide + roundi(float(q) / float(n) * float(_glide_to - _glide))
		return float(face) * GLIDE[q]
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
	act.place(Rect2(_px_r[i], _px_r[i + 1], _px_r[i + 2], _px_r[i + 3]), Vector2(_px_r[i + 4], _px_r[i + 5] + _px_up))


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
	room.hero.offset = -org - Vector2(0.0, lift * _oil_k)
	room.hero_refl.region_rect = r
	room.hero_refl.offset = Vector2(-org.x, -(r.size.y - org.y) + lift * _oil_k)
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
