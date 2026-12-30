extends RefCounted
## 敌人挨打的身体：停顿里发颤、被推开、飞起来、倒地、爬起来、失衡瘫倒。哪一级怎么反应在 tiers.gd。
## 照旧试玩版的 feel/body.gd 重写，时间一律按格。foe.gd 已经接好了，新敌人一般只看 phase、k() 和画面照着偏的那几个数。

const Tiers: GDScript = preload("res://foes/tiers.gd")

enum { NONE, SHIVER, STAGGER, LAUNCH, BREAK }        ## 挨了这一下的结果
const G: float = 20.0 / 3600.0       ## 米每格每格。比真的快一倍，落得干脆才有分量
const PUSH: float = 7.0              ## 退那一小步用几格

var rule: Dictionary = {}
var phase: String = ""               ## 空 = 没事；stun 僵着；air 飞着；down 倒地；rise 爬起来
var t: float = 0.0                   ## 这一次要僵、要瘫多少格
var at: float = 0.0                  ## 这一段放了几格

# 画面照着偏的量
var jolt: float = 0.0                ## 左右颤多少米
var lean: float = 0.0                ## 被打歪多少弧度，往右歪是正
var tilt: float = 0.0                ## 飞着、倒地时整个转过去多少弧度，往右是正
var lift: float = 0.0                ## 离地多高

# 每只怪自己的，不改就是这些
var air_ticks: float = 25.0          ## 飞多久落地
var up_ticks: float = 17.0           ## 爬起来用多久
var spin: float = 0.0                ## 飞的时候往后翻多少弧度
var lean_most: float = 0.10          ## 轻刀把身子打歪多少弧度
var own_break: bool = false          ## 自己另有一套失衡（濡墨鹤砍腿跪折），不攒这里的

var posture: float = 0.0             ## 失衡攒了多少
var breaks: int = 0                  ## 瘫过几次
var broken: float = 0.0              ## 还要瘫多少格

var _stop: float = 0.0
var _stop_all: float = 1.0
var _amp: float = 0.0
var _rest: float = 0.0               # 顿完以后的余颤
var _flip: float = 1.0
var _lean_a: float = 0.0
var _lean_t: float = 99.0
var _vx: float = 0.0
var _ax: float = 0.0
var _vy: float = 0.0
var _air: bool = false
var _slide: float = 0.0
var _down: float = 48.0
var _tilt_v: float = 0.0
var _tilt_to: float = 0.0
var _tilt_from: float = 0.0
var _quiet: int = 999


func _init(tier: String) -> void:
	rule = Tiers.RULES[tier]


# ---------------- 挨刀、被架住 ----------------

## 挨了一刀。hit 是 foe.gd 的 take_hit 收到的那一包；busy 它正出着招；front 砍在硬的那一面。
func struck(hit: Dictionary, busy: bool = false, front: bool = false) -> int:
	var dir: int = hit["dir"]
	var heavy: bool = hit["heavy"]
	_quiet = 0
	if broken > 0.0:
		_sway(dir, heavy)
		return SHIVER
	if _gain("crit" if hit["crit"] else ("heavy" if heavy else "light")):
		_sway(dir, true)
		return BREAK
	var r: Dictionary = _which(heavy, busy, front)
	match int(r["do"]):
		Tiers.LAUNCH:
			_launch(dir, float(hit.get("far", maxf(r["far"], hit["push"]))), r["down"], air_ticks, spin)
			return LAUNCH
		Tiers.STAGGER:
			if phase == "air":                  # 半空里又挨一下：再颠起来一点
				_vy = maxf(_vy, 0.04)
				_vx = dir * 0.0133
				return SHIVER
			if phase == "down" or phase == "rise":
				_push(dir, 0.15)                # 躺着挨轻刀：蹭着地滑一点，该爬起来照样爬
				return SHIVER
			if hit["kind"] == "挑":
				_launch(dir, hit["push"] if hit["push"] >= 0.0 else 0.3, 18.0, 37.0, spin)       # 往上挑：原地离地，好接空中的刀
				return LAUNCH
			_sway(dir, heavy)
			_push(dir, r["back"] if front or big() or hit["push"] < 0.0 else hit["push"])
			t = maxf(r["n"], t - at if phase == "stun" else 0.0)
			phase = "stun"
			at = 0.0
			return STAGGER
	_sway(dir, heavy)
	return SHIVER


## 亮金芒的招被架住了。dir = 往哪边退；keep = 僵足了的几成，主角的壳越厚越长（nums.gd 的 daze）。
func parried(dir: int, keep: float) -> int:
	_quiet = 0
	if broken <= 0.0 and _gain("parried"):
		_sway(dir, true)
		return BREAK
	t = float(rule["parried"]) * keep
	phase = "stun"
	at = 0.0
	_sway(dir, true)
	if not big():
		_push(dir, 0.2)
	return STAGGER


## 砍死的那一刀带着它飞出去。精英、BOSS 不飞。
func knock_dead(dir: int, heavy: bool) -> void:
	broken = 0.0
	if big():
		_sway(dir, true)
	elif heavy or absf(tilt) > 0.1:
		_launch(dir, float(rule["heavy"]["far"]) * (1.2 if heavy else 0.3), 0.0, maxf(air_ticks, 27.0) if heavy else 16.0, 0.0)
	else:
		_push(dir, 0.6, 18.0)
	phase = ""


func _which(heavy: bool, busy: bool, front: bool) -> Dictionary:
	var side: String = "front_heavy" if heavy else "front_light"
	if front and rule.has(side):
		return rule[side]
	return rule["busy"] if heavy and busy and rule.has("busy") else rule["heavy" if heavy else "light"]


# ---------------- 失衡 ----------------

## 精英和 BOSS：打不飞、不后退。
func big() -> bool:
	return rule.has("full")


func full() -> float:
	return 0.0 if own_break or not big() else float(rule["full"]) * (1.0 + float(rule["more"]) * breaks)


func _gain(what: String) -> bool:
	if full() <= 0.0:
		return false
	posture += Tiers.GAIN[what]
	if posture < full():
		return false
	posture = 0.0
	breaks += 1
	t = rule["fall"]
	broken = t
	phase = ""
	return true


## BOSS 换一幕：失衡从头攒。
func new_phase() -> void:
	posture = 0.0
	breaks = 0


## 伤害要乘几倍。hp = 它写着几滴血。
func hurts_more(hp: float) -> float:
	return (float(rule["hurt"]) if broken > 0.0 else 1.0) * (hp / float(rule["tough"]) if rule.has("tough") else 1.0)


# ---------------- 顿、颤、推、飞 ----------------

func freeze(ticks: float, amp: float) -> void:
	_stop = maxf(_stop, ticks)
	_stop_all = maxf(_stop, 0.001)
	_amp = amp
	_rest = amp * 0.5


func airborne() -> bool:
	return _air


## 还要几格才落地。
func to_ground() -> float:
	return (_vy + sqrt(maxf(_vy * _vy + 2.0 * G * lift, 0.0))) / G if _air else 0.0


func _sway(dir: int, heavy: bool) -> void:
	_lean_a = dir * lean_most * (1.6 if heavy else 1.0)
	_lean_t = 0.0


func _push(dir: int, far: float, n: float = PUSH) -> void:
	if far > 0.0:
		_vx = dir * 2.0 * far / n        # 一开始最快，匀着减到停，正好退这么远
		_ax = absf(_vx) / n


func _launch(dir: int, far: float, down: float, n: float, roll: float) -> void:
	phase = "air"
	at = 0.0
	_air = true
	_down = down
	_slide = far * 0.18
	_vx = dir * (far - _slide) / n
	_vy = (0.5 * G * n * n - lift) / n   # 从现在的高度算，正好 n 格后落地
	_tilt_to = dir * roll
	_tilt_v = (_tilt_to - tilt) / n
	_lean_a = 0.0
	t = n


## 每格先叫它：返回这一格还在不在停顿里。
func tick() -> bool:
	_flip = -_flip
	if _stop > 0.0:
		_stop -= 1.0
		jolt = _amp * _flip * clampf(_stop / _stop_all, 0.0, 1.0) if _stop > 0.0 else 0.0
		lean = _lean_a
		return true
	_rest *= exp(-14.0 / 60.0)
	jolt = _rest * _flip if _rest > 0.004 else 0.0
	_lean_t += 1.0 / 60.0
	lean = _lean_a * exp(-_lean_t * 9.0) * cos(_lean_t * 16.0) if _lean_t < 0.6 else 0.0
	broken = maxf(broken - 1.0, 0.0)
	_quiet += 1
	if posture > 0.0 and _quiet > Tiers.GAIN_QUIET:
		posture = maxf(posture - Tiers.GAIN_FADE, 0.0)
	return false


## 走 rate 格（停顿里不到一格）：返回这一格被推开了几米，往右为正。飞多高、翻多少也在这里走。
func move(rate: float) -> float:
	var dx: float = _vx * rate
	if _air:
		lift += _vy * rate - 0.5 * G * rate * rate
		_vy -= G * rate
		tilt += _tilt_v * rate
		if (_tilt_to - tilt) * _tilt_v <= 0.0:
			tilt = _tilt_to
		if lift <= 0.0 and _vy < 0.0:
			lift = 0.0
			tilt = _tilt_to
			_air = false
			_ax = _vx * _vx / maxf(2.0 * _slide, 0.02)       # 落地以后再滑一小段
	elif _vx != 0.0:
		_vx = move_toward(_vx, 0.0, _ax * rate)
	return dx


## 这一段走到几成了，画面按它挑第几格。
func k() -> float:
	var all: float = {"stun": t, "air": t, "down": _down, "rise": up_ticks}.get(phase, 1.0)
	return clampf(at / maxf(all, 0.001), 0.0, 0.999)


## 往前放 rate 格。返回发生了什么：land 落地、rise 开始爬、end 能动了，没事是空的。
func go(rate: float) -> String:
	at += rate
	match phase:
		"stun":
			if at >= t:
				phase = ""
				return "end"
		"air":
			if not _air:
				phase = "down"
				at = 0.0
				return "land"
		"down":
			if at >= _down:
				phase = "rise"
				at = 0.0
				_tilt_from = tilt
				return "rise"
		"rise":
			tilt = lerpf(_tilt_from, 0.0, smoothstep(0.0, 1.0, at / up_ticks))
			if at >= up_ticks:
				tilt = 0.0
				phase = ""
				return "end"
	return ""
