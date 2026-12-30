extends Camera3D
## 跟着人的镜头。长焦、正侧面，永远不转，只左右上下平移、推近拉远。人在屏幕上多大只靠它推拉，人和房间的尺寸不变，手感也不变。
##
## 用户定的：平时和打斗都正对侧面；平时是“中”；有特写就推近到“大”；要展现场景、有必要的时候才拉远到“小”。
## 每一格自己看该用哪个，不用谁来开关：主角、敌人、房间各自回答 moment()，说现在是哪个时刻，这里查 MOMENTS 决定推还是拉；
## 房间还能划几块看景的地方（room 的 sights），脚在里面就拉远。推近和拉远都占着，推近先。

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
var kick: Vector2 = Vector2.ZERO     ## 砍中时镜头顶一下，自己弹回来（米）
var _close: String = ""              # 正在为哪个时刻推近（或者忍着没推）
var _close_ok: bool = false
var _since: int = APART              # 上次推近收回来以后过了几格
var _view_v: float = 0.0
var _kick_a: Vector2 = Vector2.ZERO
var _kick_t: float = 9.0
var _at: Vector2                     # 跟到哪了：人的左右、脚下那块地的高低
var _lead: float = 0.0
var _floor_y: float = 0.0


func _init() -> void:
	fov = FOV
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
	_lead = 0.0
	_floor_y = target.position.y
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
	_zoom(SHOTS[shot].view, SHOTS[shot].pace, delta)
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
	return WIDE if wide else PLAY


## 推拉：慢起、慢停、不过头，半路改主意也不跳一下。
func _zoom(to: float, pace: float, delta: float) -> void:
	var off: float = view - to
	var j: float = (_view_v + pace * off) * delta
	var e: float = exp(-pace * delta)
	view = to + (off + j) * e
	_view_v = (_view_v - pace * j) * e


func _goal() -> Vector2:
	return Vector2(_inside(target.position.x + _lead), _floor_y)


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
	position = c + Vector3(0.0, sin(TILT), cos(TILT)) * dist
	rotation = Vector3(-TILT, 0.0, 0.0)
