extends "res://foes/foe.gd"
## 濡墨鹤，残亭里的精英。打法照旧试玩版搬，一个数没改，只是秒换成了格、像素换成了米：
##   点墨      颈缩起来蓄力，喙尖亮一点金芒（架得住），平着刺约 3 米；被架住，喙就插进地里拔不出来，白打
##   拖笔      喙贴着地横扫，往前滑 1.5 米，架不住，跳过去
##   鹤步折返  三秒里腿上挨第三刀：连踢两下，往后滑，再 45° 斜啄，落地炸一圈墨
##   悬针      半血以后：跳上檐倒挂，藏进檐影，甩一滴墨标出落点，接着垂直啄下来；第三下扎进地里拔不出，大段白打
##   失衡      不显示：砍腿攒，快满了腿发抖；满了两腿跪折、垂下头，这时砍头颈翻倍；血不到两成再跪，砍头颈就是斩颈。
##             血掉光也是跪着等这一刀，不会站着死
## 在地上挑哪一招、歇多久、什么时候回头，交给所有 BOSS 共用的脑子（mind/mind.gd），表在 table.gd。
## 上檐、跪折、挨够三刀就连踢、他钻到喙底下就跨过去，是鹤自己的机关，写在这里，比脑子先来。

const Clips: GDScript = preload("res://foes/crane/clips.gd")
const Figure: GDScript = preload("res://foes/crane/figure.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const Table: GDScript = preload("res://foes/crane/table.gd")

const GROUND: PackedStringArray = ["dianmo", "tuobi", "hebu"]           ## 在地上出的三招
const NAMES: Dictionary[String, String] = {
	"idle": "站着", "idle_shaky": "站着，腿在抖", "walk": "往前走", "turn": "回身", "hit": "挨重刀", "dianmo": "点墨", "dianmo_stuck": "喙卡在地里",
	"tuobi": "拖笔", "hebu": "鹤步折返", "xuanzhen_up": "上檐", "hang": "倒挂", "hang_fwd": "倒挂，往前挪", "hang_back": "倒挂，往后挪",
	"strike": "悬针", "stuck": "悬针第三下", "struggle": "扎住了，拔不出来", "free": "拔出来，落地", "kneel": "跪折", "kneel_hold": "跪着",
	"getup": "站起来", "death": "斩颈",
}

const FULL: float = 24.0
const RED: float = 0.2               ## 血不到这么多，跪下就能斩颈
const SECOND: float = 0.5            ## 血不到这么多，进后半场：会上檐
const PER_LEG: float = 0.2           ## 砍一刀腿攒多少失衡，满是 1
const LEG_FADE: float = 0.001        ## 腿上 LEG_QUIET 格没挨刀，以后每格退多少
const LEG_QUIET: float = 150.0
const SHAKY: float = 0.6             ## 攒到这儿腿开始发抖，这是唯一的提示
const KNEEL: float = 132.0           ## 跪着垂头多久
const KNEEL_MULT: float = 2.0        ## 跪着的时候砍头颈，伤害乘几
const STEADY: float = 360.0          ## 站起来以后这么久不攒失衡
const LEGS_HIT: int = 3              ## LEGS_IN 格里腿上挨到第几刀就连踢
const LEGS_IN: float = 180.0
const XZ_CD: float = 960.0           ## 从檐上下来，隔多久再上去
const STRUGGLE: float = 192.0        ## 第三下扎住，挣扎多久
const WAKE: float = 6.2              ## 主角走到这么近就醒
const STEP: float = 1.072            ## 走一步多远
const DROP: float = 43.0             ## 檐口甩下来的那滴墨，几格落地。针比它晚 23 格
const MELT: float = 96.0             ## 化成墨用几格
const GIVE: int = 16                 ## 走到半步腿一软跪下去：两只脚还岔着，用这么多格收到跪的地方

var left: float = -2.8               ## 鹤脚能到的左右两头，放它的房间给
var right: float = 2.3
var passive: bool = false            ## 只站着，不开打（拍图、自检用）

var figure: Figure
var mind: Mind
var state: String = "wait"
var clip: String = "idle"
var t: float = 0.0                   ## 这段动作放到第几格
var phase: int = 1                   ## 1 前半场，2 后半场
var stagger: float = 0.0
var executable: bool = false
## 数一数，自检用
var stats: Dictionary[String, int] = {"parried": 0, "stuck": 0, "kneel": 0, "hebu": 0, "xuanzhen": 0, "strikes": 0, "hits": 0, "executed": 0}

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _act: int = 1                    # 脑子手里是第几半场的表
var _serial: int = 0                 # 放过几段动作，当“这一招”的记号
var _event: int = 0                  # 这一段的效果放到第几个了
var _state_t: float = 0.0            # 这个状态待了几格（和动作放到第几格是两回事）
var _clock: float = 0.0
var _wait: float = 0.0               # 站着，身子还要缓几格。缓完了什么时候出手，脑子定
var _wait_keep: float = 0.0          # 被打僵之前还要缓几格
var _turn_due: bool = false          # 脑子叫回头，身子还没缓过来：先记着
var _his_hp: int = 0
var _close: float = 0.0              # 他在喙底下赖了几格
var _legs: Array[float] = []         # 最近几刀砍腿的时候
var _leg_quiet: float = 9999.0
var _steady: float = 0.0
var _pend_kneel: bool = false
var _pend_hebu: bool = false
var _xz_ready: bool = false
var _xz_cd: float = 0.0
var _strikes: int = 0                # 这一趟上檐啄了几下
var _shuffles: int = 0
var _steps: int = 0                  # 还要走几步
var _aim_x: float = 0.0              # 这一啄开始时脚在哪、要挪多远
var _aim_dx: float = 0.0
var _flash: float = 0.0
var _melt: float = 0.0
var _trail: float = NAN              # 拖笔的墨痕画到哪了
var _skid: float = NAN               # 后滑的脚蹭到哪了，上回在那儿溅的水


func _init() -> void:
	super()
	Clips.read_once()
	full = FULL
	hp = FULL
	slow = [0.3, 42]
	body = Body.new("精英")
	body.own_break = true
	body.lean_most = deg_to_rad(1.6)
	figure = Figure.new()
	add_child(figure)
	_rng.randomize()
	mind = Mind.new(self, _rng)
	assert(Mind.check(self).is_empty(), "鹤的身子上缺脑子要的：%s" % str(Mind.check(self)))
	mind.phase(Table.ACTS[0])


func _ready() -> void:
	_show()


# ---------------- 和别的敌人一样的接口（见 foes/foe.gd） ----------------

func dead() -> bool:
	return state == "death" or state == "melt" or state == "gone"


func fighting() -> bool:
	return state != "wait" and not dead()


## 头、颈、腿、身子四块。倒挂着藏在檐影里的时候一块都砍不到，檐口以上的也砍不到。
func hurts() -> Dictionary[String, Rect2]:
	var out: Dictionary[String, Rect2] = {}
	if not _open():
		return out
	for p: String in Clips.parts():
		var r: Rect2 = Clips.part(_row(), p)
		r.size.y = minf(r.end.y, float(Clips.info["eave"])) - r.position.y
		if r.size.y >= 0.05:
			out[{"head": "头", "neck": "颈", "leg": "腿", "body": "身子"}[p]] = _place(r)
	return out


func _open() -> bool:
	match state:
		"death", "melt", "gone", "hang", "hang_fwd", "hang_back", "strike":
			return false
		"up":
			return t <= 45.0
		"stuck":
			return t >= 84.0
		"free":
			return t <= 21.0
	return true


func attacks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if dead():
		return out
	for h: Dictionary in Clips.clip(clip)["hits"]:
		var k: int = int(t) - int(h["t"])
		if k < 0 or k >= int(h["n"]):
			continue
		var b: Array = h["rects"][k]
		# from_x 是脚下这一点：喙够长，刺出去会越过主角站的地方，按框的中心算会把正面当成背后
		out.append({"id": "%d:%s" % [_serial, h["id"]], "rect": _place(Rect2(b[0], b[1], b[2] - b[0], b[3] - b[1])),
			"dmg": int(h["dmg"]), "heavy": h["heavy"], "from_x": position.x})
	return out


## 点墨被架住：喙歪进地里拔不出来。
func on_parried() -> void:
	if state != "dianmo":
		return
	stats["parried"] += 1
	mind.saw("parry", str(_serial))          # 向脑子报：他架住了这一下
	mind.foil("N")                           # 脑子记一笔“被架开了”（表里 give = 1：架开一次就露空子）
	_play("dianmo_stuck", "dianmo_stuck")


func on_dodged() -> void:
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	mind.saw_dodge(str(_serial))             # 向脑子报：他擦着刃影穿过去了（往背后穿还是闪开，脑子自己分）


func moment() -> String:
	match state:
		"wait":
			return "进门照面"
		"up", "hang", "hang_fwd", "hang_back", "strike":
			return "鹤上檐"
		"stuck":
			return "鹤上檐" if t < 84.0 else ""
		"death":
			return "鹤倒下"
	return ""


func turns() -> PackedFloat32Array:
	return [SECOND]


func bar() -> Dictionary:
	if state == "melt" or state == "gone":
		return {}
	var c: Dictionary = Clips.clip(clip)
	var hs: Array = c["hits"].map(func(h: Dictionary) -> Array: return [int(h["t"]), int(h["n"]), h["heavy"]])
	return {"name": NAMES[clip], "total": int(c["n"]), "at": int(t), "hits": hs,
		"note": "血 %s / %d　失衡 %d%%　%s%s" % [str(snappedf(hp, 0.1)), int(full), roundi(stagger * 100.0), "前半场" if phase == 1 else "后半场", "　能斩颈了" if executable else ""]}


func cue() -> Dictionary:
	if state == "melt" or state == "gone":
		return {"who": "crane", "clip": "melt", "t": _melt * MELT, "n": 0.0}
	return {"who": "crane", "clip": clip, "t": t, "n": float(Clips.clip(clip)["n"])}


func between(k: float) -> void:
	figure.between(k)


## 数据里的某个点现在在世界的哪儿。
func at(name_: String) -> Vector2:
	var p: Vector2 = Clips.point(_row(), name_)
	return Vector2(position.x - p.x * facing, ground_y + p.y)


func _row() -> int:
	return Clips.row(clip, int(t))


## 数据里的框（鹤朝左画的，相对脚下）→ 世界里的框。
func _place(r: Rect2) -> Rect2:
	var x: float = r.position.x if facing < 0 else -r.end.x
	return Rect2(position.x + x, ground_y + r.position.y, r.size.x, r.size.y)


# ---------------- 每一格 ----------------

func live(rate: float) -> void:
	if state == "gone":
		return
	_clock += rate
	_flash = maxf(_flash - 1.0, 0.0)
	if body.phase == "stun":                 # 站着挨了重刀：僵在挨打那段里，别的都等着
		t = lerpf(5.0, float(Clips.clip("hit")["n"]) - 1.0, body.k())
		if body.go(rate) == "end":
			_idle(12.0)
			_wait = minf(_wait, _wait_keep)
		_show()
		return
	_steady = maxf(_steady - rate, 0.0)
	_leg_quiet += rate
	_state_t += rate
	if _leg_quiet > LEG_QUIET and not state.begins_with("kneel"):
		stagger = maxf(stagger - LEG_FADE * rate, 0.0)
	if phase == 2 and not _xz_ready and not _aloft():
		_xz_cd -= rate
		_xz_ready = _xz_cd <= 0.0
	if state == "melt":
		_dissolve(rate)
		return
	mind.tick(rate)
	_advance(rate)
	if state == "strike" or state == "stuck":
		position.x = _aim_x + _aim_dx * smoothstep(6.0, 60.0, t)       # 缩进檐影那一段，顺手挪到落点正上方
	_think(rate)
	_look()
	position.x = clampf(position.x, left - 0.1, right + 0.1)
	_show()


## 在檐上：从起跳到落地。
func _aloft() -> bool:
	return state in ["up", "hang", "hang_fwd", "hang_back", "strike", "stuck", "struggle", "free"]


func _advance(rate: float) -> void:
	var c: Dictionary = Clips.clip(clip)
	var n: float = c["n"]
	t += rate
	_effects(c)
	if c["loop"]:
		if t >= n:
			t -= n
			_event = 0
			_commit(1.0)
			_on_loop()
	elif t >= n - 1.0:                       # 最后一格和下一段的头一格是同一个样子，不重复放
		t = n - 1.0
		_commit(1.0)
		_on_end()


## 动作里走掉的距离记到脚下。k = 这段走了几成。
func _commit(k: float) -> void:
	position.x -= float(Clips.clip(clip)["move"]) * k * facing


## slow = 从旧样子揉过去用几格，0 = 照平常那么快。
func _play(c: String, s: String, slow: int = 0) -> void:
	clip = c
	state = s
	t = 0.0
	_event = 0
	_serial += 1
	_state_t = 0.0
	_trail = NAN
	_skid = NAN
	figure.blend(slow)


## 下一段起头的时候脚不在现在这儿：鹤整个挪多少米，脚才留在原地，不贴着地滑过去。
func _planted(next: String) -> float:
	return (Clips.point(_row(), "ankF").x - Clips.point(Clips.row(next, 0), "ankF").x) * -facing


func _show() -> void:
	figure.show_row(_row(), position.x, facing)
	figure.position.x = body.jolt
	figure.rotation.z = -body.lean
	figure.flash(_flash > 0.0)


# ---------------- 想 ----------------

## 主角在面朝的那边多远，负数 = 在背后。
func _front() -> float:
	return (player.position.x - position.x) * facing if player != null else 99.0


func _ok() -> bool:
	return player != null and not player.dead


func _think(rate: float) -> void:
	if passive and (state == "wait" or state == "idle"):
		return
	match state:
		"wait":
			if _ok() and absf(_front()) < WAKE:
				_wake()
		"idle":
			if _pending() or not _ok():
				return
			if _act != phase:                # 换半场了：脑子换那半场的表
				_act = phase
				mind.phase(Table.ACTS[phase - 1])
			var f: float = _front()
			_close = _close + rate if f >= -0.3 and f < 1.1 else 0.0
			_wait -= rate
			if _turn_due and ahead() >= 0.0:
				_turn_due = false            # 他自己又绕回面前来了
			if _wait <= 0.0 and _turn_due:
				_turn_due = false
				_play("turn", "turn")
				return
			if _wait <= 0.0 and mind.calm <= 0.0 and _own_move():
				return
			mind.step(rate)                  # 别的全交给脑子：它会叫 strike()、pace()、turn_round()
		"walk":
			if _pend_kneel:
				_commit(t / float(Clips.clip(clip)["n"]))
				_pending()
		"hang":
			if _state_t >= 27.0:
				_aim()
		"struggle":
			if _state_t >= STRUGGLE:
				_play("free", "free")
		"kneel_hold":
			if not executable and _state_t >= KNEEL:
				_play("getup", "getup")


func _wake() -> void:
	_play("idle", "idle")
	_wait = 36.0
	mind.fresh(0.0)
	_his_hp = player.hp if player != null else 0


## 跪折、鹤步折返：能打断的时候马上来。
func _pending() -> bool:
	if _pend_kneel:
		_pend_kneel = false
		_pend_hebu = false
		stats["kneel"] += 1
		_play("kneel", "kneel", GIVE if clip == "walk" else 0)
		return true
	if _pend_hebu:
		if _front() < -0.3:
			_play("turn", "turn")            # 先回身再踢
			return true
		_pend_hebu = false
		mind.note("hebu")
		strike("hebu")
		return true
	return false


## 自己的机关这会儿有没有要做的。有的话脑子先别出手（settled() 说“还不能”），等歇够了这边先来。
func _own_due() -> bool:
	return (_xz_ready and phase == 2) or _close > 36.0


## 自己的机关，比脑子挑的招先来。做了返回 true。
func _own_move() -> bool:
	if _xz_ready and phase == 2:
		_xz_ready = false
		_strikes = 0
		stats["xuanzhen"] += 1
		position.x += _planted("xuanzhen_up")
		_play("xuanzhen_up", "up")
		return true
	if _close > 36.0:                        # 他钻到喙底下、两腿之间：跨过去两步再回身；到头了跨不过去就踢
		_close = 0.0
		if _can_walk():
			_steps = 2
			_play("walk", "walk")
		else:
			mind.note("hebu")
			strike("hebu")
		return true
	return false


func _can_walk() -> bool:
	var to: float = position.x + STEP * facing
	return to >= left and to <= right


## 回去站着，过 wait 格就能动：脑子本来想多歇的也不许超过它。
func _idle(wait: float) -> void:
	_play("idle_shaky" if stagger >= SHAKY else "idle", "idle")
	_wait = wait
	mind.calm = minf(mind.calm, wait)


## 一招打完了，或者从卡住、跪折、倒挂里缓过来了，重新开始。wait < 0：歇多久照表里的 calm，脑子定。
func _rest(wait: float = -1.0) -> void:
	mind.fresh(wait)
	_play("idle_shaky" if stagger >= SHAKY else "idle", "idle")
	_wait = 0.0


func _on_loop() -> void:
	if state == "walk":
		_steps -= 1
		if _steps <= 0 or not _can_walk() or _pend_kneel or _pend_hebu:
			_idle(15.0)
	elif state == "idle":
		var want: String = "idle_shaky" if stagger >= SHAKY else "idle"      # 腿抖不抖，在循环接缝上换
		if want != clip:
			_play(want, "idle")


func _on_end() -> void:
	match state:
		"turn":
			facing = -facing
			_idle(9.0)
		"dianmo", "tuobi", "hebu":
			var m: String = mind.link("N") if _ok() else ""      # 问脑子接不接下一招（现在的表里没有能接的）
			if m != "":
				mind.note(m)
				strike(m)
			else:
				_rest()
		"dianmo_stuck":
			_rest(21.0)
		"kneel":
			_play("kneel_hold", "kneel_hold")
		"getup":
			stagger = 0.0
			_steady = STEADY
			_rest(24.0)
		"up":
			_play("hang", "hang")
		"hang_fwd", "hang_back":
			_play("hang", "hang")
			_state_t = 27.0
		"strike":
			_play("hang", "hang")
			_state_t = 12.0
		"stuck":
			_play("struggle", "struggle")
		"free":
			_xz_cd = XZ_CD
			_rest(30.0)
		"death":
			state = "melt"


## 倒挂着往主角头顶挪，一步 0.8 米；对准了就甩一滴墨，啄下来；第三下扎住。
func _aim() -> void:
	var tip: float = float(Clips.info["tip"][0])                 # 倒挂时喙尖在脚前面这么远（朝左是负的）
	var want: float = (player.position.x if _ok() else position.x) + tip * facing
	want = clampf(want, left + 0.6, right - 0.6)                 # 留出拔出来往前落地的半米
	var d: float = (want - position.x) * facing
	if absf(d) > 0.45 and _shuffles < 3:
		_shuffles += 1
		_play("hang_fwd" if d > 0.0 else "hang_back", "hang_fwd" if d > 0.0 else "hang_back")
		return
	_shuffles = 0
	_strikes += 1
	_aim_x = position.x
	_aim_dx = clampf(want - position.x, -0.45, 0.45)
	if _strikes >= 3:
		stats["stuck"] += 1
		_play("stuck", "stuck")
	else:
		_play("strike", "strike")


# ---------------- 脑子要的：照它挑的去做（mind/说明.md） ----------------

## 主角在面前多远。鹤身子长：他站在两脚中间往后 0.3 米以内，还算在喙底下，不算背后。
func ahead() -> float:
	var f: float = _front()
	return maxf(f, 0.0) if f > -0.3 else f


func room(s: int) -> float:
	return right - position.x if facing * s > 0 else position.x - left


## 出一招。鹤的动作是定好的，起手拉不长，照原样出。
func strike(m: String) -> void:
	if m == "hebu":
		stats["hebu"] += 1
		_legs.clear()
	_play(m, m)
	mind.got = "miss"
	mind.sent(m, tell(m).x)


## 踱步。歇够了、他又在够不着的地方，才往前走一步；不然原地再等 18 格。
func pace(m: String, _k: float) -> void:
	if _wait > 0.0 or mind.calm > 0.0:
		return
	if m == str(mind.T["walk"]) and ahead() > float(mind.T["band"][1]) and _can_walk():
		_steps = 1
		_play("walk", "walk")
	else:
		_wait = 18.0


func gait() -> String:
	return "walk" if state == "walk" else "idle"


func settled() -> bool:
	return state == "idle" and _wait <= 0.0 and not _own_due()


func turn_round(_m: String) -> void:
	_turn_due = true


func fair(_m: String) -> bool:
	return true


## gold 架得住（点墨）、red 架不住（拖笔、连踢）、none 不伤人。
func kind_of(m: String) -> String:
	var hs: Array = Clips.clip(m)["hits"] if Clips.info["clips"].has(m) else []
	return "none" if hs.is_empty() else ("red" if hs[0]["heavy"] else "gold")


## 从起手到头一下碰到人要几格，最快和最慢。起手拉不长，两个数一样。
func tell(m: String) -> Vector2:
	var hs: Array = Clips.clip(m)["hits"] if Clips.info["clips"].has(m) else []
	return Vector2.ZERO if hs.is_empty() else Vector2.ONE * float(hs[0]["t"])


## 看着他，向脑子报：啄中了；这一下快到、正到的时候他影穿了；刃从他脚底下过去的时候他在空中。
func _look() -> void:
	if not _ok():
		return
	var mine: bool = state in GROUND
	if player.hp < _his_hp and mine:
		mind.hit_him()
	_his_hp = player.hp
	if not mine or absf(_front()) > 4.8:
		return
	var near: bool = Clips.clip(clip)["hits"].any(func(h: Dictionary) -> bool: return t >= float(h["t"]) - 12.0 and t < float(h["t"]) + float(h["n"]))
	if not near:
		return
	if mind.eyes.dodging():
		mind.got = "dodge"
		mind.saw_dodge(str(_serial))
	elif mind.eyes.in_air(ground_y):
		for a: Dictionary in attacks():
			var r: Rect2 = a["rect"]
			if player.position.x >= r.position.x - 0.23 and player.position.x <= r.end.x + 0.23:
				mind.saw("jump", str(_serial))


# ---------------- 挨打 ----------------

func wounded(hit: Dictionary) -> void:
	if dead():
		return
	stats["hits"] += 1
	if state == "wait" and not passive:
		_wake()
	var part: String = hit["part"]
	if (state == "kneel" or state == "kneel_hold") and (part == "头" or part == "颈"):
		if executable:
			_execute()
			return
		hit["dmg"] *= KNEEL_MULT
	hp = maxf(hp - float(hit["dmg"]), 0.0)
	mind.edge = maxf(mind.edge - 0.08, -1.0)     # 脑子：挨了一刀，势往下掉一点
	_flash = 3.0
	if phase == 1 and hp <= FULL * SECOND:
		phase = 2
		_xz_ready = true
	executable = executable or hp <= FULL * RED
	var down: bool = state == "kneel" or state == "kneel_hold"
	if hp <= 0.0 and not down:
		_pend_kneel = true
	if part == "腿" and not _aloft() and not down and state != "getup":
		_leg_quiet = 0.0
		_legs.append(_clock)
		_legs = _legs.filter(func(x: float) -> bool: return _clock - x <= LEGS_IN)
		if _steady <= 0.0:
			stagger = minf(stagger + PER_LEG * (1.5 if hit["crit"] else 1.0), 1.0)
		if stagger >= 1.0:
			_pend_kneel = true
		elif _legs.size() >= LEGS_HIT and state != "hebu":
			_pend_hebu = true
	if state == "idle" and _pending():
		return
	var wait: float = _wait if state == "idle" else 12.0
	if body.struck(hit, state != "idle" and state != "wait") == Body.STAGGER and not _pend_kneel:
		_play("hit", "hit")
		_wait_keep = maxf(wait, 0.0)


## 斩颈：头往上一抽、颈软下来、身子塌下去，最后化成墨。
func _execute() -> void:
	stats["executed"] += 1
	hp = 0.0
	executable = false
	body.phase = ""
	_play("death", "death")


func _dissolve(rate: float) -> void:
	if _melt == 0.0:                         # 塌下去的身子在哪，墨就在哪洇开：髋、喙尖、前脚的中间
		_say("stain", [(at("hips").x * 2.0 + at("tip").x + at("ankF").x) / 4.0, ground_y, 3.0, 1.6, 0.0, 0.25])
	_melt = minf(_melt + rate / MELT, 1.0)
	figure.melt(_melt, ground_y, ground_y + 1.6)
	if _melt >= 1.0:
		state = "gone"
		visible = false
		fell.emit()


# ---------------- 溅墨、震地 ----------------

func _say(what: String, a: Array) -> void:
	get_tree().callv("call_group", ["ink", what] + a)


func _thud(m: float) -> void:
	get_tree().call_group("cam", "push", Vector2.DOWN, m)


func _effects(c: Dictionary) -> void:
	var evs: Array = c["events"]
	while _event < evs.size() and float(evs[_event][0]) <= t:
		_effect(evs[_event][1])
		_event += 1
	if not is_nan(_trail) and absf(at("tip").x - _trail) > 0.12:       # 拖笔：喙尖划过的地方留一道墨
		_trail = at("tip").x
		_say("stain", [_trail, ground_y, 0.30, 0.3, 156.0])
	if not is_nan(_skid) and absf(at("toeB").x - _skid) > 0.10:        # 后滑：两只脚一路蹭，一路溅水
		_skid = at("toeB").x
		for foot: String in ["toeF", "toeB"]:
			_say("splash", [Vector2(at(foot).x, ground_y + 0.02), 3, 1.8, -float(facing), 0.5, 0.032])


func _effect(what: String) -> void:
	var tip: Vector2 = at("tip")
	var low: Vector2 = Vector2(tip.x, ground_y + 0.02)
	var feet: Vector2 = Vector2((at("ankF").x + at("ankB").x) * 0.5, ground_y + 0.02)
	match what:
		"glint":
			_say("glint", [at.bind("tip")])
		"stuck":
			_say("splash", [low, 8, 1.6, 0.0, 0.7])
		"pop":
			_say("splash", [Vector2(tip.x, maxf(tip.y, low.y)), 12, 2.2, facing * 0.3, 0.9])
		"dip":
			_say("splash", [low, 9, 1.4, 0.0, 0.8, 0.028])
		"flick":
			_say("splash", [tip, 14, 3.0, float(facing)])
		"trail_on":
			_trail = tip.x
		"trail_off":
			_trail = NAN
		"kick":
			_say("splash", [at("toeF"), 6, 1.6, float(facing), 0.5, 0.028])
		"slide":
			_skid = INF
		"slide_off":
			_skid = NAN
		"land":
			_say("splash", [feet, 14, 2.0, 0.0, 0.7, 0.03])
			_thud(2.5)
		"kneel":
			_say("splash", [Vector2((at("kneeF").x + at("kneeB").x) * 0.5, low.y), 14, 2.0, 0.0, 0.7, 0.03])
			_thud(2.0)
		"burst":
			_say("splash", [low, 26, 3.2, 0.0, 0.9, 0.044])
			_say("stain", [tip.x, ground_y, 1.7, 0.8, 360.0])
		"drop":
			# 悬针的预告：檐影里甩下一滴墨，正落在这一啄要扎的地方
			var y: float = float(Clips.info["eave"]) - 0.05
			var s: float = DROP / 60.0
			_say("drip", [Vector2(_aim_x + _aim_dx - float(Clips.info["tip"][0]) * facing, ground_y + y), -maxf((y - 4.9 * s * s) / s, 0.0), ground_y])
		"strike":
			stats["strikes"] += 1
			_say("splash", [low, 12, 2.4, 0.0, 0.8, 0.04])
			_say("stain", [tip.x, ground_y, 0.84, 0.44, 300.0])
			_thud(3.0)
		"neck_down":
			_say("splash", [low, 10, 1.6, 0.0, 0.6, 0.028])
