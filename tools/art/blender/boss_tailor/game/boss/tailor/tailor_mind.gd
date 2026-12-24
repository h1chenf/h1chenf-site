extends RefCounted
## 裁缝怎么想：什么时候逼上去、什么时候出手、这一刀打成什么样、下一刀接什么。tailor.gd 管照着做。
##
## 制作人 12-22：“行动逻辑和动作都太呆了，参考影之刃零的行动逻辑和战斗逻辑”。学到这里的是：
##   一串一串地打，不是打一招站一会儿：每招走到“能接”的那一格，先看上一刀的结果，再挑下一刀；
##     砍中了压上去，被架开了借力换一边，被闪到背后就回身劈，人退远了就追刺；
##   两串之间也不站着：近了往后绕，远了往前逼，剪口一直对着人；
##   攻防一体：这时候正面砍她，她挡得开，挡两三下就粘住反斩；
##   被架开三次、使完收不住的大招，才露出空子。
## 她只看得见他身子在哪、刀举没举，不看按键，也要过几格才反应过来。
## 每一步能选什么、远近、份量都在 fight_table.py 的 MIND 里；全是起步值。

var f: Node2D                                # tailor.gd
var rng: RandomNumberGenerator
var T: Dictionary = {}                       # 这一阶段的表
var calm: float = 40.0                       # 再踱几格就出手
var left: int = 0                            # 这一串还能接几招
var edge: float = 0.0                        # 势：-1 被压着，1 占上风
var got: String = ""                         # 上一组刀的结果：hit 砍中 / parry 被架住 / dodge 被闪过 / miss 够不着
var foiled: int = 0                          # 这一串里被架开几次了
var wards: int = 0                           # 连着挡了几刀
var _ward_all: int = 2                       # 挡到第几刀就反斩
var _used: Array[String] = []                # 最近出过的招，新的在后
var keen: float = 3.0                        # 这一幕还没露过的招，份量加几倍：每一幕很快就能看全她会什么
var _shown: Dictionary = {}                  # 这一幕已经露过的
var _cd: Dictionary = {}
var _gait_t: float = 0.0
var _behind: float = 0.0                     # 他在背后多久了
var _react: float = 12.0                     # 这一次要多久才反应过来
var _air: float = 0.0


func _init(foe: Node2D, r: RandomNumberGenerator) -> void:
	f = foe
	rng = r


func phase(t: Dictionary) -> void:
	T = t
	_cd.clear()
	_used.clear()
	_shown.clear()
	fresh(30.0)


## 一串打完（或者被打断了）：过这么多格再出手。
func fresh(wait: float = -1.0) -> void:
	left = 0
	foiled = 0
	wards = 0
	got = ""
	_behind = 0.0
	calm = wait
	if wait < 0.0:
		calm = lerpf(float(T["calm"][1]), float(T["calm"][0]), clampf(edge * 0.5 + 0.5 + rng.randf_range(-0.4, 0.4), 0.0, 1.0))


func tick(rate: float) -> void:
	for k: String in _cd:
		_cd[k] = float(_cd[k]) - rate
	edge = move_toward(edge, 0.0, rate / 900.0)


# ---------------- 踱步 ----------------

func step(rate: float) -> void:
	var p: Node2D = f.player
	if p == null or p.is_dead():
		return
	var d: float = f.ahead()
	if d < 0.0:
		_behind += rate
		if _behind >= _react and not (f.book != null and f.book.beckons()):      # 舞伴正冲过来，她先不回身砍，不然人一口气躲不开两下
			_about(d)
		return
	_behind = 0.0
	calm -= rate
	if f.book != null and f.book.beckons():      # 要叫舞伴冲了：站定，先别出手
		calm = maxf(calm, 6.0)
		f.pace(T["stand"], 1.0)
		return
	_air = _air + rate if d < 2.4 and (f.ground_y - p.position.y) > 20.0 else 0.0
	if _air > 6.0 and T.has("air") and _able(T["air"], d):
		_start(str(T["air"]["m"]))
		return
	if calm <= 0.0 and f.settled():
		var m: String = f.book.wants(d) if f.book != null else ""      # 场记点了名的先来
		if m == "":
			m = _pick(T["start"], d)
		if m != "":
			left = rng.randi_range(int(T["string"][0]), int(T["string"][1])) + int(edge > 0.4)
			foiled = 0
			_start(m)
			return
	_gait(d, rate)


## 脚下怎么走：远了逼上去，近了往后绕，不远不近就来回踱。
func _gait(d: float, rate: float) -> void:
	_gait_t -= rate
	var want: String = str(f.clip["name"])
	var k: float = 1.0
	if d > float(T["band"][1]):
		want = T["walk"]
		k = 1.35 if d > 4.2 else 1.15
	elif d < float(T["band"][0]) and f.room(-1) > 0.9:
		want = T["back"]
		k = 1.15
	elif _gait_t <= 0.0:
		_gait_t = rng.randf_range(24.0, 48.0)
		var r: float = rng.randf()
		want = T["stand"]
		if r < 0.45 and d > 2.1:
			want = T["walk"]
		elif r < 0.75 and d < 3.2 and f.room(-1) > 1.6:
			want = T["back"]
	f.pace(want, k)


# ---------------- 出手 ----------------

## 到了能接下一招的那一格：接哪一招。空的 = 这一串到头了，收势回去踱步。
func link(stance: String) -> String:
	var p: Node2D = f.player
	if p == null or p.is_dead():
		return ""
	var d: float = f.ahead()
	left -= 1
	if got == "hop" and f.book != null and f.book.lets_go():      # 往后跃开，让舞伴先上
		return ""
	if got == "hop":                             # 往后跃开，就是要扑回来
		left = maxi(left, 1)
		var back: String = f.book.wants(d) if f.book != null else ""
		return back if back != "" else _pick(T["leap"], d)
	if left <= 0:
		return ""
	if d < 0.0:
		return _turn_cut(stance, d)
	var m: String = f.book.wants(d) if f.book != null else ""
	if m != "":
		return m
	if got == "hit" and rng.randf() < 0.35:      # 砍中了：有时候不急着追，压着步子逼过去
		return ""
	return _pick(T[stance], d)


## 被架开了。返回 go 刀一磕接着往下走 / open 露空子 / 招名（借着弹开的那股劲换一招）。
func foil(stance: String) -> String:
	foiled += 1
	edge = maxf(edge - 0.22, -1.0)
	got = "parry"
	if foiled >= int(T["give"]):
		return "open"
	left = maxi(left, 2)
	var m: String = _pick(T["foil"].get(stance, []), f.ahead())
	return "go" if m == "" or rng.randf() < (0.50 if foiled == 1 else 0.30) else m


## 他闪到背后去了，刀还没抡完：过几格反应过来，回身就劈。返回招名，空的 = 先不管。
func behind(rate: float, stance: String) -> String:
	var d: float = f.ahead()
	_behind = _behind + rate if d < -0.35 else 0.0
	if _behind < _react or left <= 0:
		return ""
	return _turn_cut(stance, d)


func _turn_cut(stance: String, d: float) -> String:
	_behind = 0.0
	_react = rng.randf_range(9.0, 18.0)
	return _pick(T["behind"].get(stance, []), d)


## 踱着步，他到背后去了：近就回身劈，远就转过去。
func _about(d: float) -> void:
	var m: String = _turn_cut("N", d)
	if m != "" and rng.randf() < 0.55:
		left = maxi(left, 2)
		_start(m)
		return
	f.turn_round(str(T["turn"]))
	calm = minf(calm, 24.0)


## 挡开了一刀。
func warded() -> void:
	wards += 1
	edge = minf(edge + 0.06, 1.0)
	calm = maxf(calm, 10.0)


## 挡完这一下到了能接的那一格：反斩 / 空的 = 接着端着。
func after_ward(stance: String) -> String:
	if wards < _ward_all or stance != "N":
		return ""
	wards = 0
	_ward_all = rng.randi_range(int(T["ward"][0]), int(T["ward"][1]))
	left = maxi(left, 2)
	foiled = 0
	var d: float = f.ahead()
	if d < -0.2 or d > 3.0:
		return ""
	return T["riposte"]


## 连着挨了好几刀，或者刚从瘫倒、露空子里缓过来：不站着挨打，往后跃开再扑回来，或者当场抢一刀。
func pressed(stance: String) -> String:
	edge = maxf(edge - 0.3, -1.0)
	left = maxi(left, 2)
	foiled = 0
	var d: float = f.ahead()
	if d < 0.0:
		return _turn_cut(stance, d)
	if d > 3.4:
		return ""
	return _pick(T["press"].get(stance, []), d)


func hit_him() -> void:
	got = "hit"
	edge = minf(edge + 0.35, 1.0)


# ---------------- 挑 ----------------

func _start(m: String) -> void:
	note(m)
	f.strike(m)


func note(m: String) -> void:
	_shown[m] = true
	_used.append(m)
	if _used.size() > 3:
		_used.pop_front()
	for k: String in ["start", "leap", "A", "N"]:
		for q: Dictionary in T.get(k, []):
			if q["m"] == m and q.has("cd"):
				_cd[m] = float(q["cd"])
	if T.has("air") and T["air"]["m"] == m:
		_cd[m] = float(T["air"]["cd"])


## 这一招这会儿使得出来不（场记点名的时候问）。
func fits(m: String, d: float) -> bool:
	for q: Dictionary in T["start"]:
		if q["m"] == m:
			return _able(q, d)
	return false


func _able(q: Dictionary, d: float) -> bool:
	return d >= float(q["d"][0]) and d <= float(q["d"][1]) and float(_cd.get(q["m"], 0.0)) <= 0.0 \
		and f.room(1) >= float(q.get("room", 0.0)) and f.room(-1) >= float(q.get("back", 0.0)) and f.fair(str(q["m"]))


## 按份量挑一招：刚用过的少挑，这一幕还没露过的多挑。
func _pick(list: Array, d: float) -> String:
	var w: PackedFloat32Array = PackedFloat32Array()
	var all: float = 0.0
	for q: Dictionary in list:
		var k: float = float(q["w"]) if _able(q, d) else 0.0
		if not _used.is_empty() and _used[-1] == q["m"]:
			k *= 0.25
		elif _used.has(q["m"]):
			k *= 0.6
		if not _shown.has(q["m"]):
			k *= keen
		if bool(q.get("end", false)):            # 收尾的大招：越到后头越想用
			k *= 0.5 if left > 1 else 2.0
		w.append(k)
		all += k
	if all <= 0.0:
		return ""
	var x: float = rng.randf() * all
	for i: int in range(list.size()):
		x -= w[i]
		if x <= 0.0 and w[i] > 0.0:
			return list[i]["m"]
	return ""
