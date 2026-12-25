extends RefCounted
## 脑子：所有 BOSS、精英共用的“怎么想”。什么时候逼上去、什么时候出手、这一刀打成什么样、下一刀接什么。
## 每个 BOSS 只填一张表（招、远近、份量、旋钮），加一个照着做的身子；这个文件不用动。怎么接见 mind/说明.md。
##
## 制作人 12-24：“我怕做出来的boss怪物都太傻了，我希望他们能智能点，就像影之刃零里面的，而不是单纯的背板”，
##   “这套逻辑要作为我们的资产，要求所有boss说用就能用上”。12-25 定了四件：要记性、要假动作、先教后变、能换题。
## 六块：
##   眼睛  只看得见他身子在哪、在不在空中、刀举没举、上一刀打成什么样；不看按键，过几格才反应过来（mind/eyes.gd）
##   记性  他最近几回是架、是穿到背后、是闪开；同一个办法用多了就针对它（mind/memory.gd）
##   打算  谁占上风（势 edge）：压上去 / 试探 / 守着等反击 / 拉开（mood）
##   出手  一串一串地打：每招走到“能接”的那一格，先看上一刀的结果，再挑下一刀；砍中了压上去，被架开借力换一边，
##         被闪到背后回身劈，人退远了追；料到的事反应更快；偶尔抬手是假的
##   裁判  每一刀到的时候他至少还有一条看得清的活路（mind/referee.gd）
##   性格表 每一幕一张：能选什么、远近、份量，和下面这排旋钮
## 先教后变：一幕的旋钮 vary = 0 时只打表里固定的几句（phrases），不针对、不用假动作；往后的幕再放开。
## 表里不写 dial 的那一幕，照 12-22 的老打法走，一个数都不变（老表不用改就能用）。

const Eyes: GDScript = preload("res://mind/eyes.gd")
const Memory: GDScript = preload("res://mind/memory.gd")
const Referee: GDScript = preload("res://mind/referee.gd")

## 旋钮的起步值。表里每一幕写 dial = {…}，只写要改的。
const DIAL: Dictionary = {
	"vary": 1.0,             # 先教后变：0 只打固定的几句，1 全看人变招，中间 = 一串里有几成是看人变招
	"aggro": 1.0,            # 攻击欲望：两串之间踱步的格数除以它
	"react": [9.0, 18.0],    # 没料到的事，过几格才反应过来（最少, 最多）
	"expect": [2.0, 4.0],    # 料到的事，过几格就动
	"memory": 6,             # 记他最近几回是怎么应付的；0 = 不记
	"memory_min": 3,         # 攒够几回才算数
	"forget": false,         # 进这一幕时把他忘掉
	"bar": 0.6,              # 同一个办法占到几成，才算他的习惯
	"read": 5.0,             # 专治他习惯的招，份量乘几倍；0 = 不针对
	"read_gap": 2,           # “料到了、抢先动”用过一次，隔她几招才再用
	"fair": "both",          # 平常的刀：both 架和闪都缓过来才到，one 至少留一条路
	"read_fair": "one",      # 冲着他习惯去的刀、假动作后面那一刀：留几条路
	"lead": 8.0,             # 活路要在刀到之前几格就已经在他手里
	"see": 20.0,             # 冲着他习惯去的刀，从抬手到碰到人至少几格，要让人看得清
	"feint": 0.0,            # 一串开头是假动作的机会；0 = 不用
	"hold": 0.0,             # 能憋的招多憋一会儿的机会；0 = 不憋
	"feint_gap": 1,          # 用过一次假的（假动作或者憋），隔几串才再用
}
## 表里没写 dial：12-22 的老打法。
const OLD: Dictionary = {"memory": 0, "read": 0.0, "hold": 0.4}
## 身子上必须有的函数（check() 照这个查）。可以有、没有也行的：tell(m)、feint(m, at)、变量 book。
const NEED: PackedStringArray = ["ahead", "room", "strike", "pace", "gait", "settled", "turn_round", "fair", "kind_of"]

var f: Node2D                                # 身子：这个 BOSS 自己的脚本，照脑子挑的去做
var rng: RandomNumberGenerator
var T: Dictionary = {}                       # 这一幕的表
var D: Dictionary = DIAL.duplicate(true)     # 这一幕的旋钮
var old: bool = true                         # 这一幕没写 dial：照老打法
var eyes: RefCounted
var mem: RefCounted
var ref: RefCounted
var trace: bool = false                      # 每挑一次印一行 [pick]（量“好不好猜”用）

var calm: float = 40.0                       # 再踱几格就出手
var left: int = 0                            # 这一串还能接几招
var edge: float = 0.0                        # 势：-1 被压着，1 占上风
var got: String = ""                         # 上一组刀的结果：hit 砍中 / parry 被架住 / dodge 被闪过 / miss 够不着 / hop 自己跃开了
var foiled: int = 0                          # 这一串里被架开几次了
var wards: int = 0                           # 连着挡了几刀
var keen: float = 3.0                        # 这一幕还没露过的招，份量加几倍：每一幕很快就能看全她会什么
var reading: String = ""                     # 正要出的这一招冲着他哪个习惯（feint = 假动作后面那一刀；空 = 平常的一刀）
var reads: Dictionary = {}                   # 数一数：习惯 → 针对了几回
var feints: int = 0                          # 用了几回假的（假动作、憋）

var _ward_all: int = 2                       # 挡到第几刀就反斩
var _used: Array[String] = []                # 最近出过的招，新的在后
var _shown: Dictionary = {}                  # 这一幕已经露过的
var _cd: Dictionary = {}
var _gait_t: float = 0.0
var _behind: float = 0.0                     # 他在背后多久了
var _wary: float = 0.0                       # 料到他要穿背：看见他往背后穿多久了
var _react: float = 12.0                     # 这一次要多久才反应过来
var _expect: float = 3.0                     # 料到了的话，这一次要多久
var _air: float = 0.0
var _script: bool = false                    # 这一串照句子打，不掷骰子
var _phrase: Array = []                      # 正在打的那一句
var _phrase_i: int = 0
var _ph_age: Dictionary = {}                 # 第几句 → 上次是第几回用的
var _ph_n: int = 0
var _read_wait: int = 0
var _feint_wait: int = 0
var _feinted: bool = false                   # 这一串已经用过假的了
var _fake_at: float = -1.0                   # 这一下是假动作：走到第几格收回来
var _fake_to: String = "N"                   # 收回来以后，从哪个架子接真的
var _picked: String = ""                     # 刚挑出来的那一招
var _picked_why: String = ""                 # 它冲着他哪个习惯


func _init(foe: Node2D, r: RandomNumberGenerator) -> void:
	f = foe
	rng = r
	eyes = Eyes.new(foe)
	mem = Memory.new()
	ref = Referee.new(eyes)
	mem.size = 0


## 身子上缺什么（空 = 齐了）。接新 BOSS 时先叫一下。
static func check(foe: Object) -> PackedStringArray:
	var miss: PackedStringArray = PackedStringArray()
	for m: String in NEED:
		if not foe.has_method(m):
			miss.append(m + "()")
	for v: String in ["player", "ground_y"]:
		if v not in foe:
			miss.append(v)
	return miss


## 换一幕的表。
func phase(t: Dictionary) -> void:
	T = t
	old = not t.has("dial")
	D = DIAL.duplicate(true)
	D.merge(OLD if old else (t["dial"] as Dictionary), true)
	if not old and (t["dial"] as Dictionary).has("keen"):
		keen = float(t["dial"]["keen"])
	mem.size = int(D["memory"])
	mem.need = int(D["memory_min"])
	if bool(D["forget"]):
		mem.forget()
	_cd.clear()
	_used.clear()
	_shown.clear()
	_ph_age.clear()
	_ph_n = 0
	fresh(30.0)


## 一串打完（或者被打断了）：过这么多格再出手。
func fresh(wait: float = -1.0) -> void:
	left = 0
	foiled = 0
	wards = 0
	got = ""
	_behind = 0.0
	_wary = 0.0
	_phrase = []
	_feinted = false
	_fake_at = -1.0
	reading = ""
	_picked = ""
	_feint_wait = maxi(_feint_wait - 1, 0)
	_script = false
	if not old and T.has("phrases"):
		var v: float = float(D["vary"])
		_script = v <= 0.0 or (v < 1.0 and rng.randf() >= v)
	calm = wait
	if wait < 0.0:
		if _script:
			calm = (float(T["calm"][0]) + float(T["calm"][1])) * 0.5
		else:
			calm = lerpf(float(T["calm"][1]), float(T["calm"][0]), clampf(edge * 0.5 + 0.5 + rng.randf_range(-0.4, 0.4), 0.0, 1.0))
		if not old:
			calm /= maxf(float(D["aggro"]), 0.1)


func tick(rate: float) -> void:
	for k: String in _cd:
		_cd[k] = float(_cd[k]) - rate
	edge = move_toward(edge, 0.0, rate / 900.0)


## 场记（可以没有）：身子上叫 book 的那个东西。它能点名下一招（wants）、叫她先别出手（beckons）、叫她让开（lets_go）。
func _book() -> Object:
	return f.get("book")


# ---------------- 记性、打算 ----------------

## 身子看见他怎么应付了这一刀：parry 架住 / through 穿到背后 / away 闪开 / jump 跳过去。挨了刀不算一种办法，不记。
## key = 这一刀的记号，同一刀只记一回。
func saw(what: String, key: String = "") -> void:
	mem.saw(what, key)


## 身子看见他从刃底下影穿过去了：是往背后穿，还是闪开，这里分。
func saw_dodge(key: String = "") -> void:
	saw("through" if f.ahead() <= 0.0 or eyes.coming(f.position.x) else "away", key)


## 这会儿料得到他要这么干（他老这么干，而且上一次抢先动已经隔够了）。
func expects(what: String) -> bool:
	return not old and float(D["read"]) > 0.0 and _read_wait <= 0 and mem.likes(what) >= float(D["bar"])


## 现在的心思：reset 被压着想拉开 / press 占上风压上去 / guard 正挡着等反击 / probe 试探。
func mood() -> String:
	if edge <= -0.5:
		return "reset"
	if edge >= 0.35:
		return "press"
	return "guard" if wards > 0 else "probe"


# ---------------- 踱步 ----------------

func step(rate: float) -> void:
	if not eyes.ok():
		return
	var d: float = f.ahead()
	var book: Object = _book()
	if d < 0.0:
		_behind += rate
		if _behind >= (_expect if expects("through") else _react) and not (book != null and book.beckons()):      # 舞伴正冲过来，她先不回身砍，不然人一口气躲不开两下
			_about(d)
		return
	_behind = 0.0
	calm -= rate
	if book != null and book.beckons():          # 要叫舞伴冲了：站定，先别出手
		calm = maxf(calm, 6.0)
		f.pace(T["stand"], 1.0)
		return
	_air = _air + rate if d < 2.4 and eyes.in_air(f.ground_y) else 0.0
	if _air > (2.0 if expects("jump") else 6.0) and T.has("air") and _able(T["air"], d):
		_start(str(T["air"]["m"]))
		return
	if calm <= 0.0 and f.settled():
		_picked = ""
		var m: String = book.wants(d) if book != null else ""      # 场记点了名的先来
		if m == "":
			m = _pick(T["start"], d) if old else _open(d)
		if m != "":
			if not _phrase.is_empty():
				left = _phrase.size()
			elif _script:
				left = int(T["string"][0])
			else:
				left = rng.randi_range(int(T["string"][0]), int(T["string"][1])) + int(edge > 0.4)
			foiled = 0
			_start(m)
			return
	_gait(d, rate)


## 脚下怎么走：远了逼上去，近了往后绕，不远不近就来回踱。
func _gait(d: float, rate: float) -> void:
	_gait_t -= rate
	var want: String = str(f.gait())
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


## 一串怎么开头：照句子打的，挑最久没说过的那一句；否则偶尔来个假动作，再不然按份量挑。
func _open(d: float) -> String:
	_phrase = []
	if _script:
		var best: int = -1
		var list: Array = T["phrases"]
		for i: int in range(list.size()):
			var q: Dictionary = _entry(T["start"], str(list[i][0]))
			if q.is_empty() or not _able(q, d) or not _in_time(str(q["m"]), false):
				continue
			if best < 0 or int(_ph_age.get(i, 0)) < int(_ph_age.get(best, 0)):
				best = i
		if best >= 0:
			_ph_n += 1
			_ph_age[best] = _ph_n
			_phrase = list[best]
			_phrase_i = 1
			_picked = str(_phrase[0])
			_picked_why = ""
			return _picked
	var m: String = _fake(d)
	return m if m != "" else _pick(T["start"], d)


## 这一串要不要拿假动作开头：抬起来像是要出 m，走到第 at 格收回去换真的。空的 = 不用。
func _fake(d: float) -> String:
	if _script or _feinted or _feint_wait > 0 or float(D["feint"]) <= 0.0 or not T.has("feint") or not f.has_method("feint"):
		return ""
	if rng.randf() >= float(D["feint"]):
		return ""
	var m: String = _pick(T["feint"], d)
	if m == "":
		return ""
	var q: Dictionary = _entry(T["feint"], m)
	_fake_at = rng.randf_range(float(q["at"][0]), float(q["at"][1]))
	_fake_to = str(q.get("to", "N"))
	_picked_why = ""
	_used_fake()
	return m


func _used_fake() -> void:
	_feinted = true
	_feint_wait = int(D["feint_gap"]) + 1      # 这一串打完那一下 fresh() 会先减掉 1
	feints += 1


# ---------------- 出手 ----------------

## 到了能接下一招的那一格：接哪一招。空的 = 这一串到头了，收势回去踱步。
func link(stance: String) -> String:
	if not eyes.ok():
		return ""
	var d: float = f.ahead()
	var book: Object = _book()
	_picked = ""
	left -= 1
	if got == "hop" and book != null and book.lets_go():      # 往后跃开，让舞伴先上
		return ""
	if got == "hop":                             # 往后跃开，就是要扑回来
		left = maxi(left, 1)
		var back: String = book.wants(d) if book != null else ""
		return back if back != "" else _pick(T["leap"], d)
	if left <= 0:
		return ""
	if d < 0.0:
		return _turn_cut(stance, d)
	var m: String = book.wants(d) if book != null else ""
	if m != "":
		return m
	if _script:
		return _say(stance, d)
	if got == "hit" and rng.randf() < 0.35:      # 砍中了：有时候不急着追，压着步子逼过去
		return ""
	return _pick(T[stance], d)


## 句子里的下一招。他走开了、接不上，这一句就断了，照这个架子上最顺手的一招接。
func _say(stance: String, d: float) -> String:
	if _phrase_i < _phrase.size():
		var m: String = str(_phrase[_phrase_i])
		_phrase_i += 1
		var q: Dictionary = _entry(T.get(stance, []), m)
		if not q.is_empty() and _able(q, d) and _in_time(m, false):
			_picked = m
			_picked_why = ""
			return m
		_phrase = []
	return _pick(T[stance], d)


## 被架开了。返回 go 刀一磕接着往下走 / open 露空子 / 招名（借着弹开的那股劲换一招）。
func foil(stance: String) -> String:
	foiled += 1
	edge = maxf(edge - 0.22, -1.0)
	got = "parry"
	if foiled >= int(T["give"]):
		return "open"
	if _script:
		return "go"                              # 教人的时候：磕一下照样把这一句打完
	left = maxi(left, 2)
	var m: String = _pick(T["foil"].get(stance, []), f.ahead())
	if m == "" or rng.randf() < (0.50 if foiled == 1 else 0.30):
		_picked = ""
		return "go"
	return m


## 他闪到背后去了，刀还没抡完：过几格反应过来，回身就劈。返回招名，空的 = 先不管。
## 他要是老往背后穿（记性里有），她是等着的：看见他往背后穿就动，挑的是专治穿背的那几招。
func behind(rate: float, stance: String) -> String:
	var d: float = f.ahead()
	_behind = _behind + rate if d < -0.35 else 0.0
	if expects("through"):
		var soon: bool = d < -0.35 or (eyes.dodging() and (d <= 0.0 or (d < eyes.DODGE_M and eyes.coming(f.position.x))))
		_wary = _wary + rate if soon else 0.0
		if _wary >= _expect:
			var sub: Array = (T["behind"].get(stance, []) as Array).filter(func(q: Dictionary) -> bool: return _beats(q).has("through"))
			var m: String = _pick(sub, minf(d - eyes.dodge_left(), -0.4))      # 照他穿完会落在背后多远来挑
			if m != "":
				_behind = 0.0
				_wary = 0.0
				_expect = rng.randf_range(float(D["expect"][0]), float(D["expect"][1]))
				_read_wait = int(D["read_gap"]) + 1
				left = maxi(left, 1)
				if trace:
					print("[read] 料到他穿背：他在 %.2f 米，影穿还剩 %.2f 米 -> %s" % [d, eyes.dodge_left(), m])
				return m
	if _behind < _react or left <= 0:
		return ""
	return _turn_cut(stance, d)


func _turn_cut(stance: String, d: float) -> String:
	_behind = 0.0
	_react = rng.randf_range(float(D["react"][0]), float(D["react"][1]))
	return _pick(T["behind"].get(stance, []), d)


## 踱着步，他到背后去了：近就回身劈，远就转过去。料到了的话，不犹豫。
func _about(d: float) -> void:
	var sure: bool = expects("through")
	var m: String = _turn_cut("N", d)
	if m != "" and (sure or rng.randf() < 0.55):
		if sure:
			_expect = rng.randf_range(float(D["expect"][0]), float(D["expect"][1]))
			_read_wait = int(D["read_gap"]) + 1
		left = maxi(left, 2)
		_start(m)
		return
	_picked = ""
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
	_picked = ""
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


## 她的刀砍中他了。
func hit_him() -> void:
	got = "hit"
	edge = minf(edge + 0.35, 1.0)
	ref.hit()


## 假动作收回来的那一格（身子走到 feint() 给的那一格时叫）：真招接什么。空的 = 收势回去。
func cut() -> String:
	if not eyes.ok():
		return ""
	var d: float = f.ahead()
	var m: String = _turn_cut(_fake_to, d) if d < 0.0 else _pick((T.get("cut", {}) as Dictionary).get(_fake_to, T.get(_fake_to, [])), d)
	if m != "":
		_picked_why = "feint"
	return m


## 这一招能憋的话，这回憋不憋（身子排起手的时候问）。
func holds() -> bool:
	if old:
		return rng.randf() < float(D["hold"])
	if _script or _feinted or _feint_wait > 0 or float(D["hold"]) <= 0.0:
		return false
	if rng.randf() >= float(D["hold"]):
		return false
	_used_fake()
	return true


# ---------------- 裁判那边要的 ----------------

## 这一招最早再过几格才许碰到人（身子照它把起手拉长）。
func wait_for(m: String) -> float:
	return ref.ready(str(f.kind_of(m)), str(D["read_fair"]) if reading != "" else str(D["fair"])) + float(D["lead"])


## 这一招从抬手到碰到人至少要几格（0 = 没要求）。
func tell_for(_m: String) -> float:
	return float(D["see"]) if reading != "" else 0.0


## 身子出手了：tell 格以后碰到人。记一笔。
func sent(m: String, tell: float) -> void:
	if trace:
		print("[sent] %s %s %.0f 格到；架刀还要 %.0f 格，影穿还要 %.0f 格" % [m, reading if reading != "" else "平常", tell, eyes.parry_in(), eyes.dodge_in()])
	ref.sent(m, str(f.kind_of(m)), reading, tell, tell_for(m))
	reading = ""


## 这一招这会儿出，来不来得及把路留出来：身子最多能把它拖到 tell(m).y 格才碰到人，够不够。
## aimed = 是冲着他习惯去的（照 read_fair 那条规矩，还得让人看得清）。身子上没有 tell() 就不查。
func _in_time(m: String, aimed: bool) -> bool:
	if old or not f.has_method("tell"):
		return true
	var kind: String = str(f.kind_of(m))
	if kind == "none":
		return true
	var most: float = (f.tell(m) as Vector2).y
	if most < ref.ready(kind, str(D["read_fair"]) if aimed else str(D["fair"])) + float(D["lead"]):
		return false
	return not aimed or most >= float(D["see"])


# ---------------- 挑 ----------------

func _start(m: String) -> void:
	note(m)
	if _fake_at >= 0.0:
		var at: float = _fake_at
		_fake_at = -1.0
		f.feint(m, at)
		return
	f.strike(m)


## 要出这一招了（身子自己接招的时候，出手前也叫一下）。
func note(m: String) -> void:
	reading = _picked_why if m == _picked else ""
	_picked = ""
	_picked_why = ""
	_read_wait = maxi(_read_wait - 1, 0)
	if reading != "" and reading != "feint":
		reads[reading] = int(reads.get(reading, 0)) + 1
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


func _entry(list: Array, m: String) -> Dictionary:
	for q: Dictionary in list:
		if q["m"] == m:
			return q
	return {}


func _able(q: Dictionary, d: float) -> bool:
	return d >= float(q["d"][0]) and d <= float(q["d"][1]) and float(_cd.get(q["m"], 0.0)) <= 0.0 \
		and f.room(1) >= float(q.get("room", 0.0)) and f.room(-1) >= float(q.get("back", 0.0)) and f.fair(str(q["m"]))


## 这一条专治他哪几种办法。表里写 beats；没写的，架不住的招（红光、投技）算专治“老是架”。
func _beats(q: Dictionary) -> Array:
	var b: Variant = q.get("beats", null)
	if b is Array:
		return b
	if b is String:
		return [b]
	var kind: String = str(f.kind_of(str(q["m"])))
	return ["parry"] if kind == "red" or kind == "grab" else []


## 这一条这会儿冲着他哪个习惯（空 = 不冲着谁）。
func _aims(q: Dictionary) -> String:
	if float(D["read"]) <= 0.0:
		return ""
	for h: String in _beats(q):
		if mem.likes(h) >= float(D["bar"]):
			return h
	return ""


## 照现在的心思，这一条的份量乘几倍（表里的 mood：心思 → 这一条的 tag → 倍数；不写就不变）。
func _mood_k(q: Dictionary) -> float:
	if not T.has("mood") or not q.has("tag"):
		return 1.0
	return float(((T["mood"] as Dictionary).get(mood(), {}) as Dictionary).get(str(q["tag"]), 1.0))


## 按份量挑一招：刚用过的少挑，这一幕还没露过的多挑，专治他习惯的多挑；来不及留路的不挑。
## 照句子打的时候不掷骰子，挑份量最大的。
func _pick(list: Array, d: float) -> String:
	var w: PackedFloat32Array = PackedFloat32Array()
	var why: PackedStringArray = PackedStringArray()
	var all: float = 0.0
	for q: Dictionary in list:
		var k: float = float(q["w"]) if _able(q, d) else 0.0
		if k > 0.0 and q.has("chance") and rng.randf() >= float(q["chance"]):
			k = 0.0                              # 表里写了 chance 的：这一条每回只有这么大的机会被考虑
		if not _used.is_empty() and _used[-1] == q["m"]:
			k *= 0.25
		elif _used.has(q["m"]):
			k *= 0.6
		if not _shown.has(q["m"]):
			k *= keen
		if bool(q.get("end", false)):            # 收尾的大招：越到后头越想用
			k *= 0.5 if left > 1 else 2.0
		var h: String = ""
		if not old and k > 0.0:
			h = "" if _script else _aims(q)
			if h != "" and not _in_time(str(q["m"]), true):
				h = ""                           # 当成冲着他去的来不及，就当平常的一刀出
			if not _in_time(str(q["m"]), h != ""):
				k = 0.0
			elif h != "":
				k *= float(D["read"])
			k *= _mood_k(q)
		why.append(h)
		w.append(k)
		all += k
	var at: int = -1
	if all > 0.0:
		if _script:
			for i: int in range(list.size()):
				if w[i] > 0.0 and (at < 0 or w[i] > w[at]):
					at = i
		else:
			var x: float = rng.randf() * all
			for i: int in range(list.size()):
				x -= w[i]
				if x <= 0.0 and w[i] > 0.0:
					at = i
					break
	if trace:
		_print(list, d, w, all, at)
	if at < 0:
		return ""
	_picked = list[at]["m"]
	_picked_why = why[at]
	return _picked


func _print(list: Array, d: float, w: PackedFloat32Array, all: float, at: int) -> void:
	var ctx: String = "?"
	for k: String in T:
		var v: Variant = T[k]
		if v is Array and is_same(v, list):
			ctx = k
		elif v is Dictionary:
			for st: Variant in v:
				if v[st] is Array and is_same(v[st], list):
					ctx = "%s.%s" % [k, st]
	var ok: int = 0
	var top: float = 0.0
	for k: float in w:
		if k > 0.0:
			ok += 1
		top = maxf(top, k)
	print("[pick] act=%d ctx=%s got=%s d=%.1f left=%d edge=%.2f n=%d ptop=%.2f last=%s -> %s" % [int(f.get("phase")) if "phase" in f else 0,
		ctx, got, d, left, edge, ok, (top / all if all > 0.0 else 0.0), (_used[-1] if not _used.is_empty() else "-"), str(list[at]["m"]) if at >= 0 else "-"])
