extends RefCounted
## 敌人挨打的身体（12-22 新手感）：停顿时发颤、被推开、飞起来、倒地、爬起来、失衡瘫倒。
## 杂兵、精英、BOSS 都用这一个；哪一级怎么反应写在 feel/分级表.json 的「级别」里，这里只照表办。
##
## 新敌人 / BOSS 的脚本这样接（接口还是原来那几个，take_hit 的参数没变）：
##
##   const Body: GDScript = preload("res://feel/body.gd")
##   var body: RefCounted = Body.new("BOSS")            # 级别名，和分级表里一样
##
##   func feel_body() -> RefCounted:                     # 有这一句，砍中时它才会跟着停顿
##       return body
##
##   func take_hit(dmg: float, dir: int, crit: bool) -> void:
##       hp -= dmg * body.mult()                         # 瘫着的时候伤害更高
##       if body.struck(dir, 正在出招) == Body.BREAK:     # 失衡攒满了
##           放“瘫”那段动作，一共放 body.t 秒             # 其余情况不用管：发颤在 body.jolt / body.lean 里，画面照着偏
##
##   func on_parried(by: Node) -> void:                  # 金芒招被架住
##       if body.parried(by, 往哪边退) == Body.BREAK: 放“瘫”
##       else: 停下这一招，放“被架开”，放 body.t 秒
##
##   func _physics_process(delta: float) -> void:
##       if body.tick(delta):                            # 停顿里：招式、计时都不走，画面跟着 body.jolt 颤
##           return
##
##   换阶段时调 body.new_phase()（失衡清零，多攒的那四分之一也从头算）。
##   画的时候：位置左右加 body.jolt 米，整个身子绕脚底转 body.lean 弧度。

const Feel = preload("res://feel/feel.gd")

## struck / parried 的回答
const NONE: int = 0
const SHIVER: int = 1         # 颤一下，该干嘛干嘛
const STAGGER: int = 2        # 僵直 t 秒，招断了
const LAUNCH: int = 3         # 飞出去（只有小怪和从背后打的重甲小怪）
const BREAK: int = 4          # 失衡攒满：瘫 t 秒

const G: float = 20.0         # 米/秒²。比真实快一倍，落得干脆才有分量
const PUSH_TIME: float = 0.12 # 退那一小步用多久

var tier: String = "小怪"
var t: float = 0.0            # 这次要僵 / 瘫多久（秒）
var phase: String = ""        # "" 没事；stun 僵直；air 飞着；down 倒地；rise 爬起来
var pt: float = 0.0           # 这一段过了多久

# ---- 画面照着偏的量 ----
var jolt: float = 0.0         # 左右颤（米）
var lean: float = 0.0         # 被打歪（弧度，屏幕上顺时针为正）
var tilt: float = 0.0         # 飞着、倒地时整个转过去的角度（弧度，顺时针为正）
var lift: float = 0.0         # 最低的地方离地多高（米）

# ---- 每只怪自己的（敌人脚本里改，不改就是这些） ----
var air_time: float = 0.42    # 飞多久落地
var up_time: float = 0.28     # 爬起来用多久
var spin: float = 0.0         # 飞的时候往后翻多少（弧度），落地时正好翻到
var roll_up: bool = false     # 爬起来时接着往同一边翻过去（躺平的木头），还是原路翻回来
var lean_max: float = 0.10    # 轻刀把身子打歪多少（弧度）
var own_break: bool = false   # 自己另有一套失衡（濡墨鹤砍腿跪折）：不攒表里那条

# ---- 失衡（精英、BOSS） ----
var posture: float = 0.0
var breaks: int = 0           # 瘫过几次
var broken: float = 0.0       # 还要瘫多久

var _stop: float = 0.0        # 停顿还剩多久
var _stop_all: float = 1.0
var _amp: float = 0.0
var _rest: float = 0.0        # 停顿过后的余颤
var _flip: float = 1.0
var _lean_a: float = 0.0
var _lean_t: float = 99.0
var _vx: float = 0.0
var _ax: float = 0.0
var _vz: float = 0.0
var _air: bool = false
var _air_t: float = 0.0       # 这一次飞了多久、一共要飞多久
var _air_all: float = 1.0
var _slide: float = 0.0       # 落地以后还往前滑多远
var _down_t: float = 0.8
var _tilt_v: float = 0.0
var _tilt_to: float = 0.0
var _tilt_from: float = 0.0
var _quiet: float = 99.0      # 多久没挨刀了


func _init(tier_: String = "小怪") -> void:
	tier = tier_


# ---------------- 挨刀、被架住 ----------------

## 挨了一刀，它该怎么反应。dir：往哪边打（+1 右）；acting：它正在出招；front：砍在它硬的那一面（重甲小怪的箱面）。
func struck(dir: int, acting: bool = false, front: bool = false) -> int:
	var h: Dictionary = Feel.hit
	var heavy: bool = bool(h.get("heavy", false))
	var kind: String = str(h.get("kind", "轻"))
	_quiet = 0.0
	if broken > 0.0:
		_sway(dir, heavy)
		return SHIVER
	if _gain("暴击" if bool(h.get("crit", false)) else ("重刀" if heavy else "轻刀")):
		_sway(dir, true)
		return BREAK
	var r: Dictionary = _rule(heavy, acting, front)
	match str(r.get("反应", "颤")):
		"击飞":
			_launch(dir, float(h.get("far", maxf(float(r.get("飞", 2.0)), float(h.get("push", 0.0))))), float(r.get("倒地", 0.8)), air_time, spin)
			return LAUNCH
		"僵直":
			if phase == "air":
				_vz = maxf(_vz, 2.4)                 # 在空中再挨一下：又被颠起来一点
				_vx = float(dir) * 0.8
				return SHIVER
			if phase == "down" or phase == "rise":
				_push(dir, 0.15)                     # 躺着挨轻刀：蹭着地滑一点，该爬起来照样爬起来
				return SHIVER
			if kind == "挑":
				_launch(dir, float(h.get("push", 0.3)), 0.3, 0.62, spin)   # 上撩：原地挑起来，好接空中的刀
				return LAUNCH
			_sway(dir, heavy)
			_push(dir, float(r.get("退", 0.0)) if front or big() else float(h.get("push", r.get("退", 0.0))))
			t = maxf(float(r.get("多久", 0.25)), t - pt if phase == "stun" else 0.0)
			phase = "stun"
			pt = 0.0
			return STAGGER
		"颤":
			_sway(dir, heavy)
			return SHIVER
	return NONE


## 亮金芒的招被架住了。dir：往哪边退（+1 右）。
func parried(by: Node, dir: int) -> int:
	_quiet = 0.0
	if broken <= 0.0 and _gain("架住"):
		_sway(dir, true)
		return BREAK
	var k: float = 1.0
	if by != null and by.get("stage") != null and by.get("STAGE_NAMES") != null:
		var names: Array = by.get("STAGE_NAMES")
		k = Feel.num("被架住按壳打折/" + str(names[clampi(int(by.get("stage")), 0, names.size() - 1)]), 1.0)
	t = float(Feel.rules(tier).get("被架住", 0.3)) * k
	phase = "stun"
	pt = 0.0
	_sway(dir, true)
	if not big():
		_push(dir, 0.2)
	return STAGGER


## 死的那一刀带着它飞出去（只有会被击飞的那几级；精英、BOSS 不动）。
func knock_dead(dir: int, heavy: bool) -> void:
	phase = ""
	broken = 0.0
	if big():
		_sway(dir, true)
		return
	if heavy or absf(tilt) > 0.1:
		var far: float = float(Feel.rules(tier).get("重刀", {}).get("飞", 2.0)) * (1.2 if heavy else 0.3)
		_launch(dir, float(Feel.hit.get("far", far)), 0.0, maxf(air_time, 0.46) if heavy else 0.26, 0.0)
	else:
		_push(dir, 0.6, 0.3)
	phase = ""                                       # 飞是飞，动作交给死的那一段


func _rule(heavy: bool, acting: bool, front: bool) -> Dictionary:
	var r: Dictionary = Feel.rules(tier)
	var side: String = "正面重刀" if heavy else "正面轻刀"
	if front and r.has(side):
		return r[side]
	if heavy and acting and r.has("出招时重刀"):
		return r["出招时重刀"]
	return r.get("重刀" if heavy else "轻刀", {})


# ---------------- 失衡 ----------------

## 精英和 BOSS：打不飞、不后退，靠失衡瘫倒。
func big() -> bool:
	return Feel.rules(tier).has("失衡满")


## 失衡满是多少（0 = 没有失衡）。BOSS 每瘫一次，下一次要多攒一截。
func posture_max() -> float:
	if own_break:
		return 0.0
	var r: Dictionary = Feel.rules(tier)
	return float(r.get("失衡满", 0.0)) * (1.0 + float(r.get("每瘫一次多攒", 0.0)) * float(breaks))


func posture_k() -> float:
	var m: float = posture_max()
	return posture / m if m > 0.0 else 0.0


func _gain(what: String) -> bool:
	var m: float = posture_max()
	if m <= 0.0:
		return false
	posture += Feel.num("失衡/" + what, 1.0)
	if posture < m:
		return false
	posture = 0.0
	breaks += 1
	t = float(Feel.rules(tier).get("瘫", 2.0))
	broken = t
	phase = ""
	return true


## BOSS 换阶段：失衡清零。
func new_phase() -> void:
	posture = 0.0
	breaks = 0


## 伤害要乘几倍：瘫着的时候更疼。
func mult() -> float:
	return float(Feel.rules(tier).get("瘫时伤害", 1.0)) if broken > 0.0 else 1.0


## 杂兵按“挨几点伤害死”折算：不管它原来几滴血，都是一套三连刚好砍死。
func toughness(max_hp: float) -> float:
	var n: float = float(Feel.rules(tier).get("挨几点伤害死", 0.0))
	return max_hp / n if n > 0.0 else 1.0


# ---------------- 停顿、发颤、推、飞 ----------------

## 砍中那一下：定住几格（1/60 秒），边定边左右颤，越颤越小。
func freeze(ticks: float, amp: float) -> void:
	_stop = maxf(_stop, ticks / Feel.TICK)
	_stop_all = maxf(_stop, 0.001)
	_amp = amp
	_rest = amp * 0.5


func frozen() -> bool:
	return _stop > 0.0


func _sway(dir: int, heavy: bool) -> void:
	_lean_a = float(dir) * lean_max * (1.6 if heavy else 1.0)
	_lean_t = 0.0


func _push(dir: int, far: float, time: float = PUSH_TIME) -> void:
	if far <= 0.0:
		return
	_vx = float(dir) * 2.0 * far / time               # 一开始最快，匀减速到停，正好退这么远
	_ax = absf(_vx) / time


func _launch(dir: int, far: float, down: float, air: float, roll: float) -> void:
	phase = "air"
	pt = 0.0
	_air = true
	_air_t = 0.0
	_air_all = maxf(air, 0.001)
	_down_t = down
	_slide = far * 0.18
	_vx = float(dir) * (far - _slide) / air
	_vz = (0.5 * G * air * air - lift) / air          # 从现在的高度算，正好 air 秒后落地
	_tilt_to = float(dir) * roll
	_tilt_v = (_tilt_to - tilt) / air
	_lean_a = 0.0


## 停顿里还按几成的速度走：刀卡在身上往前拖，被砍的跟着慢慢离地，不是两个人定住摆姿势。
static func crawl() -> float:
	return Feel.num("停顿/还走几成", 0.35)


## 每个物理帧先调它。返回 true = 停顿里，这一帧动作和想法都不走（会被击飞的，再按 crawl() 慢慢推）。
func tick(delta: float) -> bool:
	_flip = -_flip
	if _stop > 0.0:
		_stop -= delta
		jolt = _amp * _flip * clampf(_stop / _stop_all, 0.0, 1.0) if _stop > 0.0 else 0.0
		lean = _lean_a
		return true
	_rest *= exp(-delta * 14.0)
	jolt = _rest * _flip if _rest > 0.004 else 0.0
	_lean_t += delta
	lean = _lean_a * exp(-_lean_t * 9.0) * cos(_lean_t * 16.0) if _lean_t < 0.6 else 0.0
	broken = maxf(broken - delta, 0.0)
	_quiet += delta
	if posture > 0.0 and _quiet > Feel.num("失衡/停手几秒后回落", 3.0):
		posture = maxf(posture - Feel.num("失衡/每秒回落", 3.0) * delta, 0.0)
	return false


## 这一帧被推了多少米（往右为正）；飞的高度、翻的角度也在这里走。
func move(delta: float) -> float:
	var dx: float = _vx * delta
	if _air:
		_air_t += delta
		lift += _vz * delta - 0.5 * G * delta * delta
		_vz -= G * delta
		tilt += _tilt_v * delta
		if (_tilt_to - tilt) * _tilt_v <= 0.0:
			tilt = _tilt_to
		if lift <= 0.0 and _vz < 0.0:
			lift = 0.0
			tilt = _tilt_to
			_air = false
			_ax = _vx * _vx / maxf(2.0 * _slide, 0.02)     # 落地以后滑 _slide 米停下
	elif _vx != 0.0:
		_vx = move_toward(_vx, 0.0, _ax * delta)
	return dx


func airborne() -> bool:
	return _air


## 从打飞到落地走了几成（在空中又被颠起来的，走满以后停在 1）。
func fall() -> float:
	return clampf(_air_t / _air_all, 0.0, 1.0)


## 原地缓过来以后接着爬起来（浮在空中的怪在地上挨了一刀）。
func get_up() -> void:
	phase = "rise"
	pt = 0.0
	_tilt_from = tilt
	_tilt_to = 0.0


## 现在这一段（僵直 / 飞 / 倒地 / 爬起来）走到几成了，画面按它挑第几张图。
func k() -> float:
	var all: float = {"stun": t, "air": air_time, "down": _down_t, "rise": up_time}.get(phase, 1.0)
	return clampf(pt / maxf(all, 0.001), 0.0, 0.999)


## 推进僵直 / 飞 / 倒地 / 爬起来。返回这一帧发生了什么："land" 落地、"rise" 开始爬、"end" 能动了，没事是 ""。
func step(delta: float) -> String:
	pt += delta
	match phase:
		"stun":
			if pt >= t:
				phase = ""
				return "end"
		"air":
			if not _air:
				phase = "down"
				pt = 0.0
				return "land"
		"down":
			if pt >= _down_t:
				phase = "rise"
				pt = 0.0
				_tilt_from = tilt
				_tilt_to = signf(tilt) * TAU if roll_up else 0.0
				return "rise"
		"rise":
			var u: float = clampf(pt / up_time, 0.0, 1.0)
			tilt = lerpf(_tilt_from, _tilt_to, u * u * (3.0 - 2.0 * u))
			if u >= 1.0:
				tilt = 0.0
				phase = ""
				return "end"
	return ""


## 回到没事的样子（重来、切回旧手感时）。
func reset() -> void:
	phase = ""
	pt = 0.0
	t = 0.0
	jolt = 0.0
	lean = 0.0
	tilt = 0.0
	lift = 0.0
	posture = 0.0
	breaks = 0
	broken = 0.0
	_stop = 0.0
	_rest = 0.0
	_lean_a = 0.0
	_vx = 0.0
	_vz = 0.0
	_air = false
