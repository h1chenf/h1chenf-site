extends Camera3D
## 跟着人的镜头。长焦、正侧面，永远不转，只左右上下平移、推近拉远。人在屏幕上多大只靠它推拉，人和房间的尺寸不变，手感也不变。
##
## 用户定的：平时和打斗都正对侧面；平时是“中”；有特写就推近到“大”；要展现场景、有必要的时候才拉远到“小”。
## 每一格自己看该用哪个，不用谁来开关：主角、敌人、房间各自回答 moment()，说现在是哪个时刻，这里查 MOMENTS 决定推还是拉；
## 房间还能划几块看景的地方（room 的 sights），脚在里面就拉远。推近和拉远都占着，推近先。
## 小屋子里平时就用近的那一档（room 的 near）。
## 另有一处见塔（room 的 vista）：镜头还是不转、不退，只把取景框往上放大，看得见整座塔。

enum { PLAY, CLOSE, WIDE }
## view = 一屏竖着装下多少米，人高 1.75 米；pace 越大推拉越快。
const SHOTS: Array[Dictionary] = [
	{"name": "平时", "view": 10.5, "pace": 7.0},      # 人高占屏幕六分之一
	{"name": "特写", "view": 7.875, "pace": 15.0},    # 四分半之一
	{"name": "看景", "view": 14.0, "pace": 3.2},      # 八分之一
]
## 哪些时刻推近、哪些拉远。留哪几样还没定，先都做成开关给用户试（Esc 那一页），最多六个。
const MOMENTS: Dictionary[String, int] = {
	"一闪砍中": CLOSE,
	"回针架住还手": CLOSE,
	"鹤倒下": CLOSE,
	"鹤上檐": WIDE,
	"进门照面": WIDE,
}
const SPARSE: String = "推近别太密"  ## 第六个开关：两次推近至少隔 APART 格，BIG 里的不受管
const APART: int = 600
const BIG: PackedStringArray = ["鹤倒下"]
## 见塔：取景框底下、顶上各看到镜头正前方的几度；脚落在从下往上几成；往前多看几米；pace 越小越慢。数是主美和关卡试出来的，等用户点。
const VISTA: Dictionary[String, float] = {"low": -9.0, "high": 43.6, "foot": 0.093, "ahead": 8.0, "pace": 1.7}
## 标题那一页：他停在醒来的那盏灯边（world/lamps.gd 的名字），画面留满，人沉到底下，字写在他脚下那条黑里。没写的灯、修锁铺屋里，就是平时那么远。
## 别的数意思跟 VISTA 一样，view 照 SHOTS。按了接着走，镜头自己推回平时，中间不切。
const TITLE: Dictionary[String, Dictionary] = {
	"yakou": {"view": 14.0, "low": -13.6, "high": 44.5, "foot": 0.14, "ahead": 14.0},       # 整座塔都在里面：远处塔上一团火，跟前灯上一团火
	"yajiao": {"view": 14.0, "low": -10.0, "high": 10.0, "foot": 0.30, "ahead": 0.0},       # 看景那么远。塔照不全，不往上放
}
const TITLE_PACE: float = 3.8
const FOV: float = 20.0
const FOOT_AT: float = 0.30          ## 脚站在屏幕从下往上三成的地方，推拉的时候也在那儿
const TILT: float = 0.055            ## 镜头比画面中心高一点往下看，看得见一窄条地面
const FOLLOW: float = 6.0
const LEAD: float = 0.55             ## 往脸朝的那边多看多少米
const SIGHT_SLACK: float = 1.0       ## 走出看景的地方这么远才收回来，站在边上不会来回拉

var target: Node3D
var room: Node3D
var on: Dictionary[String, bool] = {}            ## 开关：MOMENTS 里的五样，加上 SPARSE
var shot: int = PLAY
var sight: bool = false              ## 人正站在房间里看景的地方
var force: int = PLAY                ## 按 F1 硬要看的那一种；PLAY = 不硬要，自己看着办
var view: float = SHOTS[PLAY].view   ## 眼下一屏装下多少米
var open: float = 0.0                ## 见塔的框放开了几成，0 = 平时，1 = 整座塔都在里面
var title: float = 0.0               ## 标题那一页的框还留着几成，1 = 正停在标题上，0 = 平时
var kick: Vector2 = Vector2.ZERO     ## 砍中时镜头顶一下，自己弹回来（米）
var _close: String = ""              # 正在为哪个时刻推近（或者忍着没推）
var _close_ok: bool = false
var _since: int = APART              # 上次推近收回来以后过了几格
var _view_v: float = 0.0
var _open_v: float = 0.0
var _title: Dictionary = TITLE["yajiao"]
var _title_v: float = 0.0
var _kick_a: Vector2 = Vector2.ZERO
var _kick_t: float = 9.0
var _at: Vector2                     # 跟到哪了：人的左右、脚下那块地的高低
var _lead: float = 0.0
var _floor_y: float = 0.0


func _init() -> void:
	projection = PROJECTION_FRUSTUM
	keep_aspect = Camera3D.KEEP_HEIGHT
	near = 1.0
	far = 400.0
	for m: String in MOMENTS:
		on[m] = true
	on[SPARSE] = true


## 一下子到位，不慢慢过去。
func snap() -> void:
	far = room.far
	_close = ""
	_since = APART
	shot = _which()
	view = SHOTS[shot].view
	_view_v = 0.0
	open = float(_sees_tower())
	_open_v = 0.0
	title = 0.0
	_title_v = 0.0
	_lead = 0.0
	_floor_y = target.position.y
	_at = _goal()
	_place()


## 停在标题那一页的样子上。游戏停着，镜头也停着；一接着走，step() 就把它推回平时。
func hold_title(lamp: String) -> void:
	snap()
	if not TITLE.has(lamp):
		return
	_title = TITLE[lamp]
	title = 1.0
	view = _title["view"]
	_at = _goal()
	_place()


## 顺着刀顶一下再弹回来，不是乱抖。amount 是旧版的像素数（一屏高 360），按现在一屏多高折成米。
func push(dir: Vector2, amount: float) -> void:
	var m: float = amount / 360.0 * view
	if m > kick.length():
		_kick_a = dir.normalized() * m
		_kick_t = 0.0


## 每一格走一下。由 main 按顺序叫，这样练功房停住时镜头也停。
func step(delta: float) -> void:
	shot = _which()
	_since = 0 if shot == CLOSE else _since + 1
	var v: Vector2 = _glide(Vector2(view, _view_v), SHOTS[shot].view, SHOTS[shot].pace, delta)
	view = v.x
	_view_v = v.y
	v = _glide(Vector2(open, _open_v), float(_sees_tower()), VISTA["pace"], delta)
	open = v.x
	_open_v = v.y
	v = _glide(Vector2(title, _title_v), 0.0, TITLE_PACE, delta) if title > 0.0005 else Vector2.ZERO
	title = v.x
	_title_v = v.y
	_lead = lerpf(_lead, float(target.facing) * LEAD, 1.0 - exp(-3.0 * delta))
	if target.is_on_floor():
		_floor_y = target.position.y
	else:
		# 跳起来镜头先不动，跳得太高或者掉下去了才跟
		_floor_y = clampf(_floor_y, target.position.y - view * 0.32, maxf(target.position.y, room.floor_min))
	_at = _at.lerp(_goal(), 1.0 - exp(-FOLLOW * delta))
	_kick_t += delta
	kick = _kick_a * exp(-_kick_t * 13.0) * cos(_kick_t * 41.0) if _kick_t < 0.35 else Vector2.ZERO
	_place()


## 画面比平时放开了几成：0 = 平时或者更近，1 = 整座塔都在里面。四周的声音照它退远（core/sound.gd 的 away）。
func opened() -> float:
	var most: float = SHOTS[WIDE].view / SHOTS[PLAY].view * _times(VISTA)
	var now: float = view / SHOTS[PLAY].view * pow(_times(VISTA), open) * pow(_times(_title), title)
	return clampf(log(now) / log(most), 0.0, 1.0)


func _which() -> int:
	sight = room.in_sight(Vector2(target.position.x, target.position.y), SIGHT_SLACK if sight else 0.0)
	if force != PLAY:
		return force
	var close: String = ""
	var wide: bool = sight
	for who: Node in [target, room] + get_tree().get_nodes_in_group("foe"):
		var m: String = who.moment()
		if m == "" or not on[m]:
			continue
		if MOMENTS[m] == WIDE:
			wide = true
		elif close == "" or m in BIG:
			close = m
	if close != _close:                 # 推不推在开头定，定了就管到这一刻过完，不会半截才推上去
		_close = close
		_close_ok = close in BIG or not on[SPARSE] or _since >= APART
	if close != "" and _close_ok:
		return CLOSE
	return WIDE if wide else (CLOSE if room.near else PLAY)


func _sees_tower() -> bool:
	return shot == WIDE and force == PLAY and room.in_vista(Vector2(target.position.x, target.position.y), SIGHT_SLACK if open > 0.5 else 0.0)


## 推拉：慢起、慢停、不过头，半路改主意也不跳一下。now = 现在在哪、多快。
func _glide(now: Vector2, to: float, pace: float, delta: float) -> Vector2:
	var off: float = now.x - to
	var j: float = (now.y + pace * off) * delta
	var e: float = exp(-pace * delta)
	return Vector2(to + (off + j) * e, (now.y - pace * j) * e)


func _goal() -> Vector2:
	return Vector2(_inside(target.position.x + _lead), _floor_y)


## 房间里靠后的 p，从镜头里看着落在他那一层的哪儿。伸手去碰挂在路后头的灯，碰的是看着的那个地方。照镜头停稳了算。
func seen(p: Vector3) -> Vector2:
	var back: float = view * 0.5 / tan(deg_to_rad(FOV) * 0.5)
	var eye: Vector3 = Vector3(_inside(p.x), target.position.y + view * (0.5 - FOOT_AT), 0.0) + Vector3(0.0, sin(TILT), cos(TILT)) * back
	var q: Vector3 = eye.lerp(p, eye.z / (eye.z - p.z))
	return Vector2(q.x, q.y)


## 镜头的左右收在房间里，两头照不到外面。
func _inside(x: float) -> float:
	var half: float = view * 0.5 * _aspect()
	var lo: float = room.left + half
	var hi: float = room.right - half
	return clampf(x, lo, hi) if lo < hi else (room.left + room.right) * 0.5


func _aspect() -> float:
	var s: Vector2 = get_viewport().get_visible_rect().size if is_inside_tree() else Vector2(1920, 1080)
	return s.x / s.y


func _place() -> void:
	var dist: float = view * 0.5 / tan(deg_to_rad(FOV) * 0.5)
	var c: Vector3 = Vector3(_inside(_at.x) + kick.x, _at.y + view * (0.5 - FOOT_AT) + kick.y, 0.0)
	position = c + Vector3(VISTA["ahead"] * open + _title["ahead"] * title, sin(TILT), cos(TILT)) * Vector3(1.0, dist, dist)
	rotation = Vector3(-TILT, 0.0, 0.0)
	_frame()


## 取景框。平时上下各 10 度，见塔时往上放大；脚在画面里的高低跟着一起匀着变，所以看着是人慢慢沉下去、天慢慢打开。
func _frame() -> void:
	var half: float = tan(deg_to_rad(FOV) * 0.5)
	var tall: float = 2.0 * half * pow(_times(VISTA), open) * pow(_times(_title), title)
	var foot: float = (2.0 * FOOT_AT - 1.0) * half                    # 脚在镜头正前方往下多少
	var bottom: float = foot - lerpf(lerpf(FOOT_AT, VISTA["foot"], open), _title["foot"], title) * tall
	size = tall * near
	frustum_offset = Vector2(0.0, (bottom + tall * 0.5) * near)


## 这个框比平时高几倍。
func _times(box: Dictionary) -> float:
	return (tan(deg_to_rad(box["high"])) - tan(deg_to_rad(box["low"]))) / (2.0 * tan(deg_to_rad(FOV) * 0.5))
