extends RefCounted
## 主角的基础动作：走、跑、停、转身、影穿、起跳、腾空、落地，一整套连续运动。从旧试玩版的 hero_loco.gd 搬来，数换成了米。
## “格” = 动作数据里 loco 那一段的第几格。查表的规矩和数据写在 data/loco.json（tools/art/blender/anim/taper_loco.py 出的）。
##   step()        每走一格调一次，返回身子往右挪几米
##   enter()       从招式、受击出来，接到指定的那一格；fall() 一样，只是人在半空
##   dodge()       按了影穿：下一格就蹬出去
##   jump() / fly() / touch()    按了跳 / 半空里每格调一次 / 脚沾地的那一格调一次
## 往哪边走、停下滑多远、转身要多久，全写在动作里，不另外算速度：踩着地的脚才不会滑。
## 跳多高、半空里走多快归 hero.gd 管，这里只看正往上、往下多快来挑格子。

const Nums: GDScript = preload("res://hero/nums.gd")
const DATA: String = "res://hero/data/loco.json"
const M: float = 1.75 / 60.0
## 半空里影穿：前四格把人放平（走多少写在动作里），后面十格每格走几米
const GLIDE: Array[float] = [6.6 * M, 5.9 * M, 5.2 * M, 4.5 * M, 3.7 * M, 3.0 * M, 2.2 * M, 1.5 * M, 1.0 * M, 0.6 * M]
const TOP: float = 21.8              ## 起跳那条带子的第几格是最高点
const REACH: float = 42.0            ## 第几格腿就伸好了：平地上起跳，正好放到这一格落地
const BUMP: float = 4.0              ## 起跳那几格里，照往上的快慢该放的比正放着的一下多出这么多格：头碰着顶了
const SPARSE: int = 30               ## 站着轻轻晃的那一圈有几百格，前后差得很少，找姿势最像的时候隔这么多格看一格
enum { IDLE, WALK, RUN, BACKWALK, BACKRUN, DODGE, BACKDODGE }
const GOALS: PackedStringArray = ["idle", "walk", "run", "backwalk", "backrun", "dodge", "backdodge"]
const FROM: Dictionary[String, Array] = {"idle": ["idle", 0], "walk": ["起步走", 0], "run": ["起步跑", 0], "backwalk": ["站转", 0],
	"backrun": ["站转", 0], "dodge": ["影穿", 1], "backdodge": ["反身影穿前", 0], "hop": ["跳", 1], "leap": ["站跨", 1],
	"land_idle": ["跳落站", 1], "land_walk": ["跳落走", 1], "land_run": ["跳落跑", 1], "fall": ["跳", 30], "airdash": ["跳闪22", 1]}

var active: bool = false             ## 现在身子归这一套管
var id: int = 0                      ## 现在放着哪一格
var face: int = 1                    ## 画出来朝哪边：转身转到一半才翻
var look: int = 1                    ## 想朝哪边
var ask: int = 0                     ## 按了影穿、还没蹬出去：往哪边；0 = 没有
var flying: bool = false             ## 起跳了或正往下掉，脚还没沾地
var lift: float = 0.0                ## 起跳头几格：画的时候再往上抬几米，踩着的脚才还在地上
var pace: float = 1.0                ## 一直走着、跑着的时候，一格放几格的动作。石阶上放快：人走多快不变，步子就迈得小、迈得密
var part: float = 0.0                ## 放快了就会落在两格中间：从 id 往下一格走了几成
var clips: Array = []

var _of: PackedInt32Array = []       # 每格属于哪一段
var _adv: PackedFloat32Array = []
var _foot: PackedFloat32Array = []
var _go: Array[PackedInt32Array] = []
var _after: Array[PackedInt32Array] = []
var _half: PackedByteArray = []      # 这一段播完正好转到一半
var _from: Dictionary[String, int] = {}
var _jump: Array[PackedInt32Array] = []
var _land: Array[PackedInt32Array] = []
var _dash: Array[PackedInt32Array] = []
var _turn: PackedInt32Array = []
var _sky: Dictionary[int, Array] = {}
var _s: float = 0.0                  # 带子放到第几格了
var _spin: float = -1.0              # 半空掉头掉到第几格了；-1 = 没在掉
var _rose: bool = false              # 刚从地上蹬起来，还在起跳那几格里
var _glide: int = 0
var _glide_to: int = 0
var _air: int = -1                   # 半空里影穿走了几格；-1 = 不是


func _init() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	clips = d["clips"]
	_adv = PackedFloat32Array(d["adv"])
	for f: Variant in d["foot"]:
		_foot.append(NAN if f == null else float(f))
	for g: String in GOALS:
		_go.append(PackedInt32Array(d["go"][g]))
	for r: Array in d["jump"]:
		_jump.append(PackedInt32Array(r))
	for r: Array in d["land"]:
		_land.append(PackedInt32Array(r))
	for r: Array in d["dash"]:
		_dash.append(PackedInt32Array(r))
	_turn = PackedInt32Array(d["turn"])
	_of.resize(_adv.size())
	for i: int in clips.size():
		var c: Array = clips[i]
		c[1] = int(c[1])
		c[2] = int(c[2])
		c[5] = int(c[5])
		for k: int in int(c[2]):
			_of[int(c[1]) + k] = i
		_after.append(PackedInt32Array(d["after"][i]))
		_half.append(1 if not bool(c[3]) and (_after[i][0] & 1) == 1 else 0)
	for k: String in FROM:
		_from[k] = at(FROM[k][0], FROM[k][1])
	_glide = _after[_of[at("跳闪22", 0)]][0] >> 1
	_glide_to = at("影穿", int(clips[_of[_glide]][5]) - 1)
	for nm: String in d["sky"]:
		var strip: int = at(d["sky"][nm][0], 0)
		_sky[_of[at(nm, 0)]] = [strip, int(clips[_of[strip]][2]), int(d["sky"][nm][1])]


func size() -> int:
	return _adv.size()


## 某一段的第几格 → 编号。
func at(clip_name: String, k: int) -> int:
	for c: Array in clips:
		if c[0] == clip_name:
			return int(c[1]) + k
	push_error("走跑跳的表里没有「%s」" % clip_name)
	return 0


func clip() -> Array:
	return clips[_of[id]]


## 站着轻轻晃的那一圈，正晃到第几格；没站着 = -1。
func sway() -> int:
	var k: int = id - _from["idle"]
	return k if k >= 0 and k < int(clips[_of[_from["idle"]]][2]) else -1


## 一直走着、跑着的那一圈里，再过 n 格是第几格。
func after(n: int) -> int:
	var c: Array = clips[_of[id]]
	return int(c[1]) + (id - int(c[1]) + n) % int(c[2])


## 这一格往前走几米，照平地算。
func stride() -> float:
	return _adv[id]


## 这一段放完就是一直走着（跑着）的那一圈：再过几格到那儿、往前走几米。已经在那一圈里 = 0，不接着走的 = INF。
func rest() -> Vector2:
	var i: int = _of[id]
	var c: Array = clips[i]
	if c[4] != "walk" and c[4] != "run":
		return Vector2.INF
	if bool(c[3]):
		return Vector2.ZERO
	var to: int = _after[i][WALK if c[4] == "walk" else RUN] >> 1
	if _half[i] == 1 or not bool(clips[_of[to]][3]):
		return Vector2.INF
	var out: Vector2 = Vector2(int(c[1]) + int(c[2]) - id, _adv[to])
	for k: int in range(id + 1, int(c[1]) + int(c[2])):
		out.y += _adv[k]
	return out


## 第 was 格完了放这一格，是跳到别处去了，不是一段里接着往下放。
func jumped(was: int) -> bool:
	return _of[was] != _of[id] or absi(id - was) > 3


## 第 k 格和它的下一格在一段里。
func together(k: int) -> bool:
	return k >= 0 and k + 1 < _of.size() and _of[k] == _of[k + 1]


## 正转着身：这一段放完，画的就左右翻过来，连这一格在内还有几格。没在转 = 99。
func turning() -> int:
	var c: Array = clips[_of[id]]
	return int(c[1]) + int(c[2]) - id if _half[_of[id]] == 1 else 99


## 正在半空里掉头，还没转完。
func twisting() -> bool:
	return flying and _spin > 0.0


## 归哪一类：idle、walk、run、dash、land、air。
func kind() -> String:
	return clips[_of[id]][4]


func aloft() -> bool:
	return flying or _air >= 0


## 这一格踩着地的那只脚在身前多远，往脸朝的那边算；NAN = 脚都不在地上。
func foot() -> float:
	return _foot[id]


## 起跳头几格：身子已经往上走了，脚还踩着地。这时候按影穿，当贴着地闪。
func planted() -> bool:
	return active and flying and _rose and not is_nan(_foot[id])


func gliding() -> bool:
	var c: Array = clips[_of[id]]
	return c[4] == "dash" and (int(c[5]) < 0 or id - int(c[1]) < int(c[5]))


## 影穿正掠着，脚底下没有地也接得上往下落的那一段。
func hovering() -> bool:
	return _air >= 0 or gliding()


## 从招式里出来想做某件事，能从哪些格接起。hero 在里面挑姿势最像现在的那一格。
func doors(goal: int) -> PackedInt32Array:
	var out: PackedInt32Array = []
	var want: String = GOALS[goal]
	for i: int in clips.size():
		var c: Array = clips[i]
		if c[4] != want or _half[i] == 1 or "转" in String(c[0]):
			continue
		for k: int in range(0, int(c[2]), SPARSE if want == "idle" and bool(c[3]) else 1):
			out.append(int(c[1]) + k)
	return out


func want(dir: int, run: bool, f: int) -> int:
	if dir == 0:
		return IDLE if look == f else BACKWALK
	return (RUN if run else WALK) if dir == f else (BACKRUN if run else BACKWALK)


func dodge(dir: int) -> void:
	ask = dir


func _reset(f: int) -> void:
	active = true
	part = 0.0
	flying = false
	face = f
	_air = -1
	_spin = -1.0
	lift = 0.0


## 从别的动作出来。f = 画出来朝哪边，landed = 刚从半空落到地上，air = 在半空（只有影穿会这么进来），
## pick(格子们) = 挑姿势最像现在的那一格。
func enter(f: int, dir: int, run: bool, want_face: int, landed: bool, air: bool, pick: Callable) -> void:
	_reset(f)
	look = dir if dir != 0 else want_face
	if ask != 0 and air:
		face = ask
		look = ask
		id = _from["airdash"] - 1
		ask = 0
		_air = 0
		return
	if ask != 0:
		look = ask
		id = _from["dodge"] - 1 if ask == face else _from["backdodge"]      # 往身后闪：先照反身那一段转过去。它从第 0 格起，再往前一格就是别的段了
		ask = 0
		return
	if landed:
		face = look
		id = _from["land_idle" if dir == 0 else ("land_run" if run else "land_walk")]
		return
	var g: int = want(dir, run, face)
	id = _from[GOALS[g]] if g >= BACKWALK else int(pick.call(doors(g)))


## 按了跳。leap = 跑着跳，f = 往哪边。
func jump(leap: bool, f: int, drawn: int) -> void:
	if active:
		var j: int = _jump[int(leap) + (0 if f == face else 2)][id]
		id = j >> 1
		if j & 1:
			face = f
	else:
		_reset(drawn)
		id = _from["leap" if leap and drawn == f else "hop"] - 1
	look = f
	ask = 0
	part = 0.0
	_air = -1
	_spin = -1.0
	flying = true
	_rose = true
	_s = float(id - int(clips[_of[id]][1]))


## 在半空里从别的动作出来。
func fall(f: int) -> void:
	_reset(f)
	look = f
	id = _from["fall"]
	flying = true
	_rose = false
	_s = float(id - int(clips[_of[id]][1]))


## 半空里走一格，挪完以后调。vy = 往上多快（往下是负的），soon = 照这样再过几格脚沾地（还看不到 = -1）。
func fly(vy: float, soon: float, f: int) -> void:
	var k: float = 1.0 + (TOP - 1.0) * (Nums.JUMP - vy) / Nums.JUMP if vy > 0.0 else TOP - vy / (Nums.GRAVITY / 60.0)
	if not flying:
		var glid: bool = hovering()
		part = 0.0
		_air = -1
		_rose = false
		flying = true
		if glid:                                    # 半空里影穿掠完了：人直起来，腿往下伸。这一格 step() 已经走过了，先停在它的头一格上，下一格再往下放
			id = at("掠落", 0)
			_s = float(_sky[_of[id]][2])
			look = f
			return
		id = at("跨" if kind() == "run" else "跳", 1)          # 走着跑着从边上出去了
		_s = k - 1.0
	look = f
	if _spin < 0.0 and face != look and (soon < 0.0 or soon >= 2.0):
		var t: int = _turn[id]
		if (t & 15) == 0 or (soon >= 0.0 and soon < 10.0):
			id = t >> 4
			_spin = 0.0
	if _spin >= 0.0:
		_twist(soon)
	else:
		var e: float = k - _s - 1.0
		if _rose and e > BUMP:                      # 刚蹬起来头就碰着顶：接下来是往下掉，直接换到最高点那一格
			_rose = false
			lift = 0.0
			_s = k - 1.0
			e = 0.0
		var r: float = clampf(1.0 + e * (0.25 if e > 0.0 else 0.1), 0.8, 2.5) if e > 0.0 or k > 6.0 else 1.0
		if soon >= 0.0:
			r = maxf(r, minf((REACH - _s) / maxf(soon, 1.0), 3.0))
		_s += r
		var c: int = _of[id]
		var j: int = roundi(_s)
		var q: int = j - int(_sky[c][2])
		id = int(clips[c][1]) + maxi(q, 1) if q < int(clips[c][2]) else _strip(c, j)
	_rose = _rose and _s <= 8.0 and _spin < 0.0
	if _rose:
		lift = _node(roundf(_s) if not is_nan(_foot[id]) else _s) - _node(k)
	else:
		lift = move_toward(lift, 0.0, 0.5 * M)


func _strip(c: int, j: int) -> int:
	return int(_sky[c][0]) + mini(j, int(_sky[c][1]) - 1)


## 半空掉头，走一格。拧完那一格 = 镜像的带子，直接换过去；又反悔了就倒着拧回来。
func _twist(soon: float) -> void:
	var c: int = _of[id]
	var n: float = float(clips[c][2])
	var to: float = n if face != look else 0.0
	_spin = move_toward(_spin, to, clampf((absf(to - _spin) - 2.0) / maxf(soon, 1.0), 1.0, 3.0) if soon >= 0.0 else 1.0)
	_s = float(_sky[c][2]) + _spin
	if _spin > 0.0 and _spin < n - 0.01:
		id = int(clips[c][1]) + clampi(roundi(_spin), 1, int(n) - 1)
		return
	face = look
	_spin = -1.0
	id = _strip(c, roundi(_s))


## 按下跳以后第 t 格，比起跳的地方高多少米。
func _node(t: float) -> float:
	return Nums.JUMP / 60.0 * t - Nums.GRAVITY / 3600.0 * t * (t - 1.0) / 2.0


## 脚沾地了：接上落地那一段，下一格起照常走 step()。
func touch(dir: int, run: bool, f: int) -> void:
	var from: int = _strip(_of[id], roundi(_s)) if _spin >= 0.0 and f == face else id
	var i: int = _land[0 if dir == 0 else (2 if run else 1)][from] + 1
	_reset(f)
	look = f
	id = i


## 走一格。dir = 按着哪边，floor = 踩着地。返回身子往右挪几米。
func step(dir: int, run: bool, floor: bool) -> float:
	if flying:                                  # 半空里按了影穿
		flying = false
		_spin = -1.0
		lift = 0.0
		if not floor:
			var j: int = _dash[0 if ask == face else 1][id]
			id = j >> 1
			if j & 1:
				face = ask
			look = ask
			_air = 0 if ask == face else 1
			ask = 0
	if _air >= 0 and floor:
		_air = -1
	return _tick(dir, run)


func _tick(dir: int, run: bool) -> float:
	if _air >= 0:
		var a: Array = clips[_of[id]]
		if int(a[5]) < 0:
			if id + 1 < int(a[1]) + int(a[2]):
				id += 1
				return float(face) * _adv[id]
			if _half[_of[id]] == 1:
				face = -face
		var n: int = GLIDE.size() - 1
		var q: int = mini(_air, n)
		_air += 1
		id = _glide + roundi(float(q) / float(n) * float(_glide_to - _glide))
		return float(face) * GLIDE[q]
	if dir != 0:
		look = dir
	var w: int = want(dir, run, face)
	if ask != 0:
		look = ask
		w = DODGE if ask == face else BACKDODGE
	var g: int = _go[w][id]
	if g >= 0 and ((g >> 1) & 15) == 0:
		id = g >> 5
		ask = 0
		if g & 1:
			face = -face
	var c: Array = clips[_of[id]]
	if bool(c[3]) and c[4] != "idle":
		part = maxf(part - 0.1, 0.0) if pace == 1.0 else part + pace - 1.0
		id = after(1 + int(part))
		part = fmod(part, 1.0)
		return float(face) * _adv[id]
	part = 0.0
	if id + 1 < int(c[1]) + int(c[2]):
		id += 1
	elif bool(c[3]):
		id = int(c[1])
	else:
		if _half[_of[id]] == 1:                 # 正好转到一半：画的换成镜像，按新朝向接着走
			w = want(dir, run, -face)
			w = IDLE if w >= BACKWALK else w
		else:
			w = IDLE if ask != 0 else w
		var e: int = _after[_of[id]][w]
		id = e >> 1
		if e & 1:
			face = -face
	return float(face) * _adv[id]
