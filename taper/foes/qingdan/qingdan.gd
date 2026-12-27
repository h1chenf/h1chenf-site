extends "res://foes/foe.gd"
## 倾担，城外的精英：活过来的扁担，一头灌满墨的重囊拖着地，一头挑着灯笼。打法照旧试玩版搬，数没改，只是秒换成了格：
##   沉囊夯地   他在重的那头：重囊抡过肩停在高处，砸下来，再往前涌一道贴地的墨浪，架不住。贴进脚下半米内砸不着
##   轻笼抽鞭   他在轻的那头：灯笼往身后下方抽一道长弧，出手前灯笼底亮一点金芒，架得住
##   倾墨换秤   每两招换一回，半血以后每招都换：踮高、举平扁担，墨顺着担子从重头倒到轻头，新的重头砸地，空的那头翘扫上天。
##             举平倒墨那大半秒中脊空门大开：跳起来砍、往上挑，砍中中脊就打断它，整个歪倒 1.8 秒
## 它不会转身，要回头只能换秤；换完重头朝另一边，图里重头永远朝前，所以换完把整个身子翻过来。
## 出招的时候挨刀不断。挑哪一招、歇多久交给共用的脑子（mind/mind.gd），表在 table.gd；换秤是它自己的机关，写在这里，比脑子先来。

const Clips: GDScript = preload("res://foes/qingdan/clips.gd")
const Figure: GDScript = preload("res://foes/qingdan/figure.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const Table: GDScript = preload("res://foes/qingdan/table.gd")

const NAMES: Dictionary[String, String] = {
	"idle": "站着", "walk": "往前走", "hangnang": "沉囊夯地", "choubian": "轻笼抽鞭", "huancheng": "倾墨换秤", "break": "歪倒", "hit": "挨重刀", "death": "倒下",
}
const LIFT: PackedStringArray = ["jinghong", "tayun", "jingyun", "duanyue"]      ## 这几招站在地上使，也算往上挑
const FULL: float = 26.0
const SECOND: float = 0.5            ## 血不到这么多，每招都换秤
const WAKE: float = 4.5              ## 主角走到这么近就醒
const OPEN: Vector2 = Vector2(15.0, 54.0)        ## 换秤里第几格到第几格，中脊砍得断
const TUMBLE: float = 108.0          ## 换秤被打断，瘫多久
const FALLEN: float = 144.0          ## 失衡攒满，瘫多久
const SWAPPED: float = 36.0          ## 换秤过了这一格，墨已经倒过去大半
const MELT: float = 96.0             ## 化成墨用几格

var left: float = -4.0               ## 脚能到的左右两头，放它的房间给
var right: float = 4.0
var passive: bool = false            ## 只站着，不开打（拍图、自检用）

var figure: Figure
var mind: Mind
var state: String = "wait"
var clip: String = "idle"
var t: float = 0.0                   ## 这段动作放到第几格
var phase: int = 1                   ## 1 前半场，2 后半场
## 数一数，自检用
var stats: Dictionary[String, int] = {"hangnang": 0, "choubian": 0, "huancheng": 0, "parried": 0, "breaks": 0, "hits": 0}

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _act: int = 1                    # 脑子手里是第几半场的表
var _since: int = 0                  # 换秤以后出过几招
var _serial: int = 0                 # 放过几段动作，当“这一招”的记号
var _event: int = 0                  # 这一段的效果放到第几个了
var _wait: float = 0.0               # 站着，身子还要缓几格
var _rest: float = 0.0               # 打完一招要歇几格。脑子那份只在他站在前头的时候往下数，换秤得自己数
var _swap_due: bool = false          # 脑子叫回头
var _his_hp: int = 0
var _flash: float = 0.0
var _melt: float = 0.0


func _init() -> void:
	super()
	Clips.read_once()
	full = FULL
	hp = FULL
	body = Body.new("精英")
	body.lean_most = deg_to_rad(2.5)
	figure = Figure.new()
	add_child(figure)
	_rng.randomize()
	mind = Mind.new(self, _rng)
	assert(Mind.check(self).is_empty(), "倾担的身子上缺脑子要的：%s" % str(Mind.check(self)))
	mind.phase(Table.ACTS[0])


func _ready() -> void:
	_show()


# ---------------- 和别的敌人一样的接口（见 foes/foe.gd） ----------------

func dead() -> bool:
	return state == "death" or state == "melt" or state == "gone"


func fighting() -> bool:
	return state != "wait" and not dead()


## 中脊写在前面：换秤的时候砍到它就打断。
func hurts() -> Dictionary[String, Rect2]:
	if dead():
		return {}
	return {"中脊": _place(Clips.part(_row(), "spine")), "身子": _place(Clips.part(_row(), "body"))}


func attacks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if dead():
		return out
	for h: Dictionary in Clips.clip(clip)["hits"]:
		var k: int = int(t) - int(h["t"])
		if k < 0 or k >= int(h["n"]):
			continue
		var b: Array = h["rects"][k]
		out.append({"id": "%d:%s" % [_serial, h["id"]], "rect": _place(Rect2(b[0], b[1], b[2] - b[0], b[3] - b[1])),
			"dmg": int(h["dmg"]), "heavy": h["heavy"], "from_x": position.x})
	return out


func on_parried() -> void:
	stats["parried"] += 1
	mind.saw("parry", str(_serial))
	mind.foil("N")
	if body.parried(_away()) == Body.BREAK:
		_tumble(FALLEN)
	else:
		_play("hit", "hit")


func on_dodged() -> void:
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	mind.saw_dodge(str(_serial))


func bar() -> Dictionary:
	if state == "melt" or state == "gone":
		return {}
	var c: Dictionary = Clips.clip(clip)
	var hs: Array = c["hits"].map(func(h: Dictionary) -> Array: return [int(h["t"]), int(h["n"]), h["heavy"]])
	return {"name": NAMES[clip], "total": int(c["n"]), "at": int(t), "hits": hs,
		"note": "血 %s / %d　失衡 %d / %d　%s" % [str(snappedf(hp, 0.1)), int(full), int(body.posture), int(body.full()), "前半场" if phase == 1 else "后半场"]}


func between(k: float) -> void:
	figure.between(k)


## 数据里的某个点现在在世界的哪儿。
func at(name_: String) -> Vector2:
	var p: Vector2 = Clips.point(_row(), name_)
	return Vector2(position.x - p.x * facing, ground_y + p.y)


func _row() -> int:
	return Clips.row(clip, int(t))


## 数据里的框（重囊朝左画的，相对脚下）→ 世界里的框。
func _place(r: Rect2) -> Rect2:
	var x: float = r.position.x if facing < 0 else -r.end.x
	return Rect2(position.x + x, ground_y + r.position.y, r.size.x, r.size.y)


## 挨了打往哪边退：离主角远的那边。
func _away() -> int:
	return 1 if player == null or position.x >= player.position.x else -1


# ---------------- 每一格 ----------------

func live(rate: float) -> void:
	if state == "gone":
		return
	_flash = maxf(_flash - 1.0, 0.0)
	if state == "melt":
		_dissolve(rate)
		return
	mind.tick(rate)
	if state == "hit":                       # 挨了重刀、被架住：僵多久听 body 的
		t = lerpf(2.0, float(Clips.clip("hit")["n"]) - 1.0, body.k())
		if body.phase == "" or body.go(rate) == "end":
			_idle(12.0)
	else:
		_advance(rate)
	_think(rate)
	_look()
	position.x = clampf(position.x + body.move(rate), left - 0.1, right + 0.1)
	_show()


func _advance(rate: float) -> void:
	var c: Dictionary = Clips.clip(clip)
	var n: float = c["n"]
	t += rate
	if state == "walk":
		position.x -= float(c["move"]) / n * rate * facing
	_effects(c)
	if c["loop"]:
		if t >= n:
			t -= n
			_event = 0
	elif t >= n - 1.0:
		t = n - 1.0
		_on_end()


func _play(c: String, s: String) -> void:
	clip = c
	state = s
	t = 0.0
	_event = 0
	_serial += 1
	figure.blend()


func _show() -> void:
	figure.show_row(_row(), position.x, facing)
	figure.position.x = body.jolt
	figure.rotation.z = -body.lean
	figure.flash(_flash > 0.0)


# ---------------- 想 ----------------

func _ok() -> bool:
	return player != null and not player.dead


func _think(rate: float) -> void:
	if passive and state in ["wait", "idle"]:
		return
	match state:
		"wait":
			if _ok() and absf(ahead()) < WAKE:
				_wake()
		"idle":
			if not _ok():
				return
			if _act != phase:
				_act = phase
				mind.phase(Table.ACTS[phase - 1])
			_wait -= rate
			_rest -= rate
			if _own_due():                   # 轮到换秤了：歇够就换，脑子先别插手
				if _wait <= 0.0 and _rest <= 0.0:
					_swap_due = false
					mind.note("huancheng")
					strike("huancheng")
				return
			mind.step(rate)
		"walk":
			if not _ok() or ahead() < 0.0 or ahead() <= Table.FAR - 0.5 or not _can_walk():
				_idle(6.0)


func _wake() -> void:
	_play("idle", "idle")
	_wait = 24.0
	_rest = 0.0
	mind.fresh(0.0)
	_his_hp = player.hp if player != null else 0


## 自己的机关：这会儿该不该换秤。他离得远（被墨浪推开了）就先接着夯，免得换过去又得马上换回来。
func _own_due() -> bool:
	var d: float = ahead()
	var turn: bool = _since >= (1 if phase == 2 else 2)
	return _swap_due or (d >= 0.0 and d < Table.NEAR) or (turn and d <= Table.WHIP) or d < -Table.WHIP


func _can_walk() -> bool:
	return room(1) > 0.2


## 回去站着，过 wait 格就能动。
func _idle(wait: float) -> void:
	_play("idle", "idle")
	_wait = wait


func _on_end() -> void:
	match state:
		"huancheng":
			facing = -facing                 # 重头永远画在前头：换完整个翻过来
			_since = 0
			mind.fresh(0.0)
			_idle(21.0)
			figure.turned_over()             # 要在换动作以后叫：不然会从镜子里的样子揉过来，两头对着抡一圈
		"hangnang", "choubian":
			mind.fresh()
			_rest = mind.calm
			_idle(0.0)
		"break":
			mind.fresh(0.0)
			_idle(18.0)
		"death":
			state = "melt"


# ---------------- 脑子要的：照它挑的去做（mind/说明.md） ----------------

## 主角在重囊那边多远，负数 = 在灯笼那边。
func ahead() -> float:
	return (player.position.x - position.x) * facing if player != null else 99.0


func room(s: int) -> float:
	return right - position.x if facing * s > 0 else position.x - left


## 出一招。动作是定好的，起手拉不长，照原样出。
func strike(m: String) -> void:
	stats[m] += 1
	_since += 1
	_play(m, m)
	mind.got = "miss"
	mind.sent(m, tell(m).x)


func pace(m: String, _k: float) -> void:
	if _wait <= 0.0 and m == str(mind.T["walk"]) and ahead() > Table.FAR and _can_walk():
		_play("walk", "walk")


func gait() -> String:
	return "walk" if state == "walk" else "idle"


func settled() -> bool:
	return state == "idle" and _wait <= 0.0 and not _own_due()


## 脑子叫它回头。它回头就是换秤，太费事：他还在抽得着的地方，一半的时候不理，过一会儿再抽他。
func turn_round(_m: String) -> void:
	_swap_due = ahead() < -Table.WHIP or _rng.randf() < 0.5


func fair(_m: String) -> bool:
	return true


## gold 架得住（抽鞭）、red 架不住（夯地、换秤）、none 不伤人。
func kind_of(m: String) -> String:
	var hs: Array = Clips.clip(m)["hits"] if Clips.info["clips"].has(m) else []
	return "none" if hs.is_empty() else ("red" if hs[0]["heavy"] else "gold")


## 从起手到头一下碰到人要几格，最快和最慢。起手拉不长，两个数一样。
func tell(m: String) -> Vector2:
	var hs: Array = Clips.clip(m)["hits"] if Clips.info["clips"].has(m) else []
	return Vector2.ZERO if hs.is_empty() else Vector2.ONE * float(hs[0]["t"])


## 看着他，向脑子报：砍中了；这一下到的时候他影穿了、跳起来了。
func _look() -> void:
	if not _ok():
		return
	var hits: Array = Clips.clip(clip)["hits"] if not dead() else []
	if player.hp < _his_hp and not hits.is_empty():
		mind.hit_him()
	_his_hp = player.hp
	if not hits.any(func(h: Dictionary) -> bool: return t >= float(h["t"]) - 12.0 and t < float(h["t"]) + float(h["n"])):
		return
	if mind.eyes.dodging():
		mind.got = "dodge"
		mind.saw_dodge(str(_serial))
	elif mind.eyes.in_air(ground_y):
		mind.saw("jump", str(_serial))


# ---------------- 挨打 ----------------

func wounded(hit: Dictionary) -> void:
	if dead():
		return
	stats["hits"] += 1
	if state == "wait" and not passive:
		_wake()
	hp = maxf(hp - float(hit["dmg"]), 0.0)
	mind.edge = maxf(mind.edge - 0.08, -1.0)
	_flash = 3.0
	if hp <= 0.0:
		_die(int(hit["dir"]), hit["heavy"])
		return
	if phase == 1 and hp <= FULL * SECOND:
		phase = 2
		_since = 99                          # 进后半场：下一个动作先换秤
	if _cut_open(hit):
		body.struck(hit, true)
		_tumble(TUMBLE)
		return
	match body.struck(hit, not state in ["idle", "wait", "walk"]):
		Body.BREAK:
			_tumble(FALLEN)
		Body.STAGGER:
			_play("hit", "hit")


## 这一刀是不是跳起来、往上挑，砍中了正在倒墨的中脊。
func _cut_open(hit: Dictionary) -> bool:
	return state == "huancheng" and t >= OPEN.x and t <= OPEN.y and hit["part"] == "中脊" \
		and (LIFT.has(str(hit["move"])) or (player != null and mind.eyes.in_air(ground_y)))


## 歪担倒地，瘫 ticks 格，这段时间挨刀更疼。
func _tumble(ticks: float) -> void:
	stats["breaks"] += 1
	body.broken = ticks
	body.phase = ""
	_play("break", "break")


func _die(dir: int, heavy: bool) -> void:
	hp = 0.0
	var over: bool = state == "huancheng" and t >= SWAPPED
	body.knock_dead(dir, heavy)
	_play("death", "death")
	if over:
		facing = -facing                     # 墨已经倒过去大半：倒下的样子是重头朝前画的，翻过来，重囊才留在原来那一头
		figure.turned_over()


func _dissolve(rate: float) -> void:
	if _melt == 0.0:
		_say("stain", [(at("sack_f").x + at("hip").x) * 0.5, ground_y, 3.4, 1.5, 0.0, 0.25])
	_melt = minf(_melt + rate / MELT, 1.0)
	figure.melt(_melt, ground_y, ground_y + 1.6)
	if _melt >= 1.0:
		state = "gone"
		visible = false
		fell.emit()


# ---------------- 溅墨、震地 ----------------

func _say(what: String, a: Array) -> void:
	get_tree().callv("call_group", ["ink", what] + a)


func _effects(c: Dictionary) -> void:
	var evs: Array = c["events"]
	while _event < evs.size() and float(evs[_event][0]) <= t:
		var e: PackedStringArray = str(evs[_event][1]).split("@")
		_effect(e[0], e[1] if e.size() > 1 else "core")
		_event += 1


func _effect(what: String, where: String) -> void:
	var p: Vector2 = at(where)
	var low: Vector2 = Vector2(p.x, ground_y + 0.02)
	match what:
		"glint":
			_say("glint", [at.bind(where)])
		"drip":
			_say("drip", [p, 0.0, ground_y])
		"stamp":
			_say("splash", [low, 4, 0.9, 0.0, 0.5, 0.022])
		"sweep":
			_say("splash", [low, 8, 1.8, float(facing), 0.35, 0.03])
		"splash":
			_say("splash", [low, 10, 2.0, facing * 0.4, 0.7, 0.036])
		"spit":
			_say("splash", [p, 7, 1.8, 0.0, 0.5, 0.028])
		"slam":
			_say("splash", [low, 20, 3.0, 0.0, 0.8, 0.044])
			_say("stain", [p.x, ground_y, 1.5, 0.7, 300.0])
		"burst":
			_say("splash", [p, 20, 2.8, 0.0, 0.7, 0.044])
		"shake":
			get_tree().call_group("cam", "push", Vector2.DOWN, 3.5)
