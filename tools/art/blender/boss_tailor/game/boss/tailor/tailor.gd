extends Node2D
## 裁缝（BOSS 3，银发版）怎么打架：脚下走位、出招、伤害框、挡刀、被架开、失衡、投技、封能力、转阶段、落败。
## 什么时候出手、下一刀接什么归脑子（tailor_mind.gd，用的是所有 BOSS 共用的 game/mind/mind.gd）；这里是她的身子，照脑子挑的去做。
## 她长什么样归 tailor_view.gd 照这里的“哪段动作、第几格、朝向、位置”去画，画风换了这里一个字不用动。
##
## 打法（制作人 12-22：“行动逻辑和动作都太呆了，参考影之刃零的行动逻辑和战斗逻辑”）：
##   一招接一招：每招走到“能接”的那一格（flow 的 link）就看上一刀的结果接下一招，不先回去站好；
##   攻防一体：踱着步、收势的时候，正面来的刀她都挡得开（只攒失衡，不掉血），挡两三下就粘住反斩。
##     背后、暴击、她起手的时候、使完收不住的时候、被架开三次露出的空子、瘫倒，才真伤得到她；
##   快慢刀：碰到人之前那 8 格永远一样快，起手能拉长。躲和架认的都是最后那一下，不会被骗。
## 规矩（制作人定的）：
##   台词一句没有；普攻打不断、推不动、打不飞她，只会颤；她的伤害出在刃碰到人的那一格，不停下来摆姿势。
##   金芒架得住，红光架不住、要闪；每一招都躲得开，0 死也打得赢：
##     一口气抡出来的几刀算一组，架住头一刀，后面几刀只磕火星；闪过头一刀，后面几刀也不追；
##     下一组碰到人之前，主角至少还有一条看得清的活路（不够就把起手拉长；拉不到的招脑子不挑）。留几条路、
##     要让人看清多少格，归 game/mind/referee.gd 算；老表（不写 dial 的幕）照旧是“架刀和影穿都已经能再用了”。
##   挨刀、被架住、失衡用全游戏共用的 feel/body.gd（级别 BOSS），她自己不另写一套。
## 拍子：主题曲一拍分三份（13.3 格），差得不多的时候，头一刀落在“份”上。
## 整场四幕：血剩四分之三、一半、四分之一，她剪掉身上一根线，进下一幕，打法换一张表。剪线、见面礼、裙子、白幕、灯这些
##   归场记 stage/tailor_show.gd 排，它叫 perform() 让她演；没有场记的场地（没搭戏台）就只换打法。
## 数字都在 data/tailor.json 的 fight 和 clips 里（仓库 fight_table.py 烘出来的），全是起步值。
##
## 坐标：像素世界 34.29px = 1 米；px 是她的胯，ground_y 是地面。动作数据里 x 朝她面前为正。

signal risen
signal defeated

const PX_PER_M: float = 34.285714
const Data: GDScript = preload("res://boss/tailor/tailor_data.gd")
const Mind: GDScript = preload("res://boss/tailor/tailor_mind.gd")
const Feel = preload("res://feel/feel.gd")
const Body: GDScript = preload("res://feel/body.gd")
const Palette: GDScript = preload("res://palette.gd")
const RECOIL: Array[String] = ["", "jia", "jia", "jia2", "jia"]          # 第几幕用哪一段：第三幕是两手攥着大剪
const BROKEN: Array[String] = ["", "tan", "tan", "tan2", "tan"]
const SEALS: Array[String] = ["dodge", "parry", "skill"]      # 影穿、架刀、技能
const CLOSE: float = 0.75                    # 往前走时最多贴到离主角这么近（米），不从他身子里穿过去
const FAST: float = 8.0                      # 碰到人之前这么多格不拉长

@export var wake_dist: float = 6.5           # 主角走到这么近开打（米）
@export var arena_min_m: float = -8.0
@export var arena_max_m: float = 8.0

var player: Node2D = null                    # main.gd 给
var fx: Node = null
var passive: bool = false                    # 截图用：只站着
var X0_PX: float = 4700.0
var ground_y: float = 330.0

var fight: Dictionary = {}
var mind: RefCounted = null
var max_hp: float = 60.0
var hp: float = 60.0
var phase: int = 1                           # 第几幕
var state: String = "wait"                   # wait 等人来 / step 踱步 / act 出招 / guard 挡刀、转身 / hold 抓着人 / open 露空子 / tan 瘫 / turn 演给人看 / bai 落败 / gone
var book: Node = null                        # 场记（stage/tailor_show.gd）；没有就是 null
var bare: bool = false                       # 正演着，但是砍得着
var held: bool = false                       # 停在这一格，由场记一格一格地摆
var loose_x: bool = false                    # 演的时候可以走出场地
var pace_k: float = 1.0                      # 演的时候快慢
var depth: float = 0.0                       # 站在台口往里多少米（打的时候一直是 0）
var floor_z: float = 0.0                     # 脚下比台面高多少
var clip: Dictionary = {}
var tf: float = 0.0                          # 这段动作放到第几格
var px: float = 0.0
var facing: int = -1
var body: RefCounted = Body.new("BOSS")
var flash: float = 0.0
var melt: float = 0.0
var fxq: Array = []                          # 给画面的事件，画面取走
var cuts: Array = []                         # 换动作：[左右翻不翻, 几格接过去]，画面取走
var went: float = 0.0                        # 画面上次画过以后，动作又走了几格；画面取走
var since: float = 0.0                       # 换到这段动作以后过了几格
var nudge: float = 0.0                       # 刃被架住，整个人往回一晃，1 → 0
var flinch: float = 0.0                      # 挨了刀，身子一缩（手和刃不动），1 → 0
var sealed: String = ""                      # 现在封着主角哪一项
var aim: float = 0.0                         # 粉线和飞着的剪子往前挪了多少米（见 fight_table.py 的 aim）
var stats: Dictionary = {"strikes": {}, "parried": 0, "hits": 0, "warded": 0, "clash": 0, "grabs": 0, "breaks": 0, "seals": 0, "opens": 0}

var _x0: float = 0.0                         # 这段动作的起点（像素）
var _k: float = 1.0                          # 根位移放大几倍（旧招）
var _s: float = -1.0                         # 根位移放大几倍（连打的招，每格照主角在哪重算）；-1 = 还没算
var _gait_k: float = 1.0                     # 踱步放快几倍
var _draw_k: float = 1.0                     # 起手放慢几倍，到第 _draw_to 格为止
var _draw_to: float = 0.0
var _linked: bool = false
var _eyes: int = 1                           # -1 = 正转着身，眼睛已经看着后面了
var _clash: bool = false                     # 头一刀被架住了，后面几刀接着抡完，只磕火星
var _last_front: bool = false                # 刚才那一刀砍在她架起来的刃上（feel/impact.gd 照它放闷响）
var _his_hp: int = 0
var _serial: int = 0
var _beat: float = 0.0                       # 曲子走到第几格（一拍 40 格），停顿里照走
var _t_from: int = 0                         # 这一帧从动作的第几格走到现在这一格：放快了会一次走两格，两格的刃都要算
var _done: Dictionary = {}                   # 这一招里已经了结的那几组
var _sore: Array[float] = []                 # 最近几刀真挨上的时刻
var _clock: float = 0.0
var _seal_t: float = 0.0
var _seal_hits: int = 0
var _fake: float = -1.0                      # 这一下是假动作：走到第几格收回去换真的
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func setup(x0_px: float, gy: float, at_m: float) -> void:
	X0_PX = x0_px
	ground_y = gy
	px = _m2px(at_m)
	if not Data.ready():
		return
	fight = Data.J["fight"]
	max_hp = float(fight["hp"])
	hp = max_hp
	mind = Mind.new(self, _rng)
	mind.phase(fight["mind"][0])
	clip = Data.J["clips"][mind.T["stand"]]
	_x0 = px


func _ready() -> void:
	add_to_group("enemy")
	_rng.randomize()
	position = Vector2(px, ground_y)


# ---------------- 给主角、main、房间用的接口（和别的敌人一样） ----------------

func is_dead() -> bool:
	return hp <= 0.0


func is_combat() -> bool:
	return state != "wait" and not is_dead()


func is_hittable() -> bool:
	return not is_dead() and (state != "turn" or bare) and not clip.is_empty() and absf(depth) < 0.6


func feel_body() -> RefCounted:
	return body


func hurt_rect() -> Rect2:
	var h: Array = clip["hurt"][_tick()]
	return _rect(h, px)


func oil_x() -> float:
	return _px2m(px)


## 这一格里会伤人的框。几个框共用一个 id：先碰到哪个算哪个，同一组只伤一次。
func active_attacks() -> Array:
	var out: Array = book.blows() if book != null else []       # 台上别的东西（飞过来的裙子、幕上的影子）打人，也算她的
	var h: Dictionary = _live()
	if h.is_empty():
		return out
	var id: String = "caifeng-%d-%s" % [_serial, h["id"]]
	var at: float = _x0 + float(facing) * aim * PX_PER_M if bool(h.get("abs", false)) else px
	for t: int in range(maxi(_t_from, int(h["win"][0])), _tick() + 1):
		for b: Array in h["box"][t - int(h["win"][0])]:
			out.append({"id": id, "rect": _rect(b, at), "heavy": h["kind"] != "gold", "grab": h["kind"] == "grab",
				"dmg": int(h["dmg"]), "from_x": _side_of(h)})
	return out


func take_hit(dmg: float, dir: int, crit: bool) -> void:
	if not is_hittable():
		return
	if state == "wait":
		if book != null:
			book.poke()                      # 她还在等人就挨了一刀：这就开场
			return
		_wake()
	var old: bool = Feel.hit.is_empty()
	if old:                                      # F3 切回旧手感时没人填这张单子，自己按伤害填
		Feel.hit = {"heavy": crit or dmg >= 1.5, "crit": crit, "kind": "重" if dmg >= 1.5 else "轻"}
	_last_front = not crit and _guarding() and _front()
	if _last_front:
		_ward()
	else:
		stats["hits"] += 1
		hp -= dmg * body.mult()
		flash = 0.055
		flinch = maxf(flinch, 0.55)
		_sore.append(_clock)
		mind.edge = maxf(mind.edge - 0.08, -1.0)
		if sealed != "":
			_seal_hits += 1
			if _seal_hits >= int(fight["seal"]["hits"]):
				_unseal()
	var r: int = body.struck(dir, state == "act")
	if old:
		Feel.hit = {}
	var next: float = max_hp * float(fight["acts"][phase - 1]) if phase <= (fight["acts"] as Array).size() else 0.0
	if next > 0.0:
		hp = maxf(hp, next - 2.0)            # 一刀再重，也不会跳过一整幕
	if hp < 0.01:
		hp = 0.0
		_fall()
	elif hp <= next and state != "hold" and (book == null or book.cue == "fight" or book.cue == "bow"):
		_cut()
	elif r == Body.BREAK:
		_collapse()


## 金芒那一刀被架住。
func on_parried(by: Node) -> void:
	var h: Dictionary = _live()
	stats["parried"] += 1
	if book != null and book.parried(by):       # 架开的是裙子或者影子，不是她手里的刃
		return
	if h.is_empty():
		return
	_done[h["id"]] = true
	mind.saw("parry", "%d-%s" % [_serial, h["id"]])
	if body.parried(by, 1 if px >= (by as Node2D).position.x else -1) == Body.BREAK:
		_collapse()
		return
	nudge = 1.0
	var more: bool = float(clip["hits"][-1]["win"][0]) > tf
	match str(h.get("parry", "flow")):
		"flow":
			var m: String = mind.foil(str(clip["flow"]["b"]) if clip.has("flow") else "N")
			if bool(clip.get("flip", false)) and m != "open":
				m = "go"                         # 正拧着身子，先把这一圈拧完
			match m:
				"go":
					_clash = more
				"open":
					_reel()
				_:
					strike(m, false, 6.0)
		"go":
			pass                                 # 晃一下，拍子照走
		"drop":                                  # 飞着的刃被打落：等线把它拽回来才能再出手
			mind.note(str(clip["name"]))
			_fxq("drop", 0.0, 0.0)
			_idle()
			mind.fresh(66.0)
		_:                                       # open、spin：这一招就断了
			mind.foil("N")
			_reel()


## 刀光擦着他过去：这一组不算他的了。
func on_perfect_dodged() -> void:
	if book != null and book.dodged():
		return
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	for h: Dictionary in clip["hits"]:
		if tf >= float(h["win"][0]) - 6.0 and tf < float(h["win"][1]):
			_done[h["id"]] = true
			mind.saw_dodge("%d-%s" % [_serial, h["id"]])


## 投技抓着人了（player.gd 碰到 grab 的框时调）。
func on_grab(p: Node2D) -> void:
	var h: Dictionary = _live()
	if h.is_empty() or not p.has_method("held_by"):
		return
	stats["grabs"] += 1
	facing = 1 if p.position.x >= px else -1
	_go("yaowu_zhong", "hold", 8.0)
	p.held_by(self)


# ---------------- 每一格 ----------------

func _physics_process(delta: float) -> void:
	if clip.is_empty() or fight.is_empty():
		return
	var real: float = delta * 60.0
	var rate: float = real * float(fight["bpm"]) * float(fight["beat"]) / 3600.0
	_beat += rate
	rate *= pace_k if state == "turn" or state == "bai" else float(fight["fast"][phase - 1])
	if state == "open" or state == "tan":
		rate = real                              # 瘫多久是全游戏一张表定的，不跟曲子走
	if body.tick(delta):
		rate *= Body.crawl()                     # 停顿里动作还慢慢往前走，不定格
	if body.phase != "":
		body.step(delta)
	flash = maxf(flash - delta, 0.0)
	nudge = maxf(nudge - rate / 14.0, 0.0)
	flinch = maxf(flinch - rate / 14.0, 0.0)
	_clock += real
	if sealed != "":
		_seal_t -= real
		if _seal_t <= 0.0 or player == null or player.is_dead():
			_unseal()
	if state == "wait" and book == null:
		if player != null and not passive and not player.is_dead() and absf(player.position.x - px) < wake_dist * PX_PER_M:
			_wake()
	mind.tick(rate)
	if not held:
		_walk(rate)
	if player != null and not passive:
		_look(rate)
		if state == "step":
			mind.step(rate)
	position = Vector2(px, ground_y)


## 动作往前放：脚下跟着走、到点亮预警、到能接的那一格挑下一招、放完回去踱步。
func _walk(rate: float) -> void:
	var f0: float = tf
	var t0: int = _tick()
	_t_from = t0
	var go: float = rate * _gait_k * (_draw_k if tf < _draw_to else 1.0)
	tf += go
	went += go
	since += rate
	var n: int = int(clip["n"])
	if bool(clip["loop"]):
		_shift(_root(tf) - _root(f0))
		tf = fposmod(tf, float(n))
		return
	var t1: int = _tick()
	_t_from = mini(t0 + 1, t1)
	if clip.has("flow") and not bool(clip["flow"].get("fixed", false)):
		_shift((_root(tf) - _root(f0)) * _stretch(f0), bool(clip["flow"].get("pass", false)))
	else:
		if clip.has("track") and t1 >= int(clip["track"][0]) and t1 < int(clip["track"][1]) and player != null and not passive:
			var land: float = _x0 + float(facing) * _root(float(clip["hits"][0]["win"][0])) * _k * PX_PER_M
			_x0 += move_toward(land, player.position.x, float(clip["track"][2]) * PX_PER_M * rate) - land
		var want: float = _x0 + float(facing) * _root(tf) * _k * PX_PER_M
		px = want if loose_x else clampf(want, _m2px(arena_min_m), _m2px(arena_max_m))
		_x0 += px - want                         # 到边上了：原地把动作做完，不穿墙
	var id: int = _serial
	for t: int in range(t0 + 1, t1 + 1):
		_on_tick(t)
		if _serial != id:
			return
	if _fake >= 0.0 and state == "act" and tf >= _fake:      # 假动作抬到这儿：收回去，换真的
		var real: String = mind.cut() if player != null and not passive else ""
		if real != "":
			mind.note(real)
			strike(real, false, 7.0)
		else:
			_end()
		return
	if state != "turn" and clip.has("flow") and not _linked and tf >= float(clip["flow"]["link"]):
		_linked = true
		if _link():
			return
	if tf >= float(clip.get("out", n)):
		_end()


## 往面前走 m 米（负的 = 往后），不出场地；除了滑过去的那一招（through），也不从主角身子里穿过去。
func _shift(m: float, through: bool = false) -> void:
	if loose_x:
		px += float(facing) * m * PX_PER_M
		return
	if player != null and not player.is_dead() and not through:
		var d: float = ahead()
		if m > 0.0 and d > 0.0:
			m = clampf(d - CLOSE, 0.0, m)
		elif m < 0.0 and d < 0.0:
			m = clampf(d + CLOSE, m, 0.0)
	px = clampf(px + float(facing) * m * PX_PER_M, _m2px(arena_min_m), _m2px(arena_max_m))


## 连打的招，脚下跨多大步：照主角这会儿在哪，让刃到跟前那一格他正好在刃底下。最后 6 格、他正影穿的时候不追。
func _stretch(f0: float) -> float:
	var q: Dictionary = clip["flow"]
	var c: float = -1.0
	for t: float in q["c"]:
		if t > f0:
			c = t
			break
	var g: Array = q.get("glide", [0, 9999])
	if c < 0.0 or player == null or passive:
		_s = 1.0 if _s < 0.0 else lerpf(_s, 1.0, 0.25)
	elif _s < 0.0 or (c - f0 > 6.0 and player._dodge_t < 0.0):
		var a: float = clampf(f0, float(g[0]), float(g[1]))
		var b: float = minf(c, float(g[1]))
		var can: float = _root(b) - _root(a)
		if absf(can) > 0.04:
			var fix: float = _root(c) - _root(f0) - can
			var want: float = clampf((ahead() - float(q["arm"]) - fix) / can, float(q["lo"]), float(q["hi"]))
			_s = want if _s < 0.0 else lerpf(_s, want, 0.3)
		elif _s < 0.0:
			_s = 1.0
	return _s if f0 >= float(g[0]) and f0 < float(g[1]) else 1.0


func _on_tick(t: int) -> void:
	if clip.has("aim") and t == int(clip["aim"][0]) and player != null and not passive:
		aim = clampf((player.position.x - _x0) * float(facing) / PX_PER_M - float(clip["aim"][1]), float(clip["aim"][2]), float(clip["aim"][3]))
	for h: Dictionary in clip["hits"]:
		if h["glint"] != null and t == int(h["glint"][0]):
			_fxat("glint", h)
		if t == int(h["win"][0]) and state == "act":
			var key: String = "%s-%s" % [clip["name"], h["id"]]
			stats["strikes"][key] = int(stats["strikes"].get(key, 0)) + 1
	if _clash and (clip["flow"]["c"] as Array).has(float(t)):
		_ring()
	if state == "hold":
		_holding(t)


## 到了能接下一招的那一格。
func _link() -> bool:
	var at: String = clip["flow"]["b"]
	if player == null or passive:
		return false
	_eyes = -1 if bool(clip.get("flip", false)) else 1      # 这一招走完人已经转过来了，远近前后都照转过来以后算
	var m: String = mind.after_ward(at) if state == "guard" else (mind.pressed(at) if _beaten() else mind.link(at))
	_eyes = 1
	if m == "":
		return false
	mind.note(m)
	strike(m, bool(clip.get("flip", false)))
	return true


func _end() -> void:
	match state:
		"bai", "gone":
			state = "gone"
			tf = float(int(clip["n"]) - 1)
			return
		"turn":
			if book != null and book.done(str(clip["name"])):
				return
	var after: String = state
	if (after == "open" or after == "tan") and player != null and not player.is_dead() and not passive:
		var m: String = mind.pressed("N")        # 缓过来了：先抢回主动
		if m != "":
			mind.note(m)
			strike(m)
			return
	_idle(bool(clip.get("flip", false)))
	if after == "turn":
		mind.fresh(20.0)
	elif after != "guard":
		mind.fresh()


# ---------------- 看着他 ----------------

func _look(rate: float) -> void:
	if player.hp < _his_hp and state == "act":
		mind.hit_him()
	_his_hp = player.hp
	if state == "act":
		if not _live().is_empty() and mind.eyes.in_air(ground_y):      # 刃过来的时候他在空中：记他一回“跳”
			mind.saw("jump", "%d-%s" % [_serial, _live()["id"]])
		if player._dodge_t >= 0.0:               # 他从刃底下闪过去了：这一组后面的刀不再算他的
			for a: Dictionary in active_attacks():
				if (a["rect"] as Rect2).grow(4.0).intersects(player.hurt_rect()):
					_done[str(a["id"]).get_slice("-", 2)] = true
					mind.got = "dodge"
					mind.saw_dodge(str(a["id"]).trim_prefix("caifeng-"))
					break
		if clip.has("flow") and not bool(clip.get("flip", false)) and not _linked and not (clip["flow"]["c"] as Array).is_empty():
			var soon: float = 0.0 if mind.expects("through") else 4.0      # 料到他要往背后穿：刃一到就留神，不等这一刀抡完
			var m: String = mind.behind(rate, str(clip["flow"]["b"])) if tf >= float(clip["flow"]["c"][0]) + soon and not _stuck() and _fake < 0.0 else ""
			if m != "":
				mind.note(m)
				strike(m)
				return
	if _guarding() and _front() and absf(ahead()) < 2.4:
		var eta: float = _his_cut()
		if eta >= 0.0 and eta <= 5.0 and not (state == "guard" and tf < 6.0):
			_raise(4.0 - eta)


## 他手里这一刀还有几格砍到人；-1 = 没在砍，或者已经砍过了。她只看得见刀举起来了。
func _his_cut() -> float:
	if not player.swinging or self in player._swing_hit or not player._mv.has(player._move):
		return -1.0
	if (px - player.position.x) * float(player.facing) < 0.0:
		return -1.0
	for w: Array in player._mv[player._move]["hit"]:
		if int(w[0]) > int(player._mv_tick):
			return maxf(float(int(w[0]) - int(player._mv_tick)) - 1.0, 0.0)
	return -1.0


## 她这会儿抬得起手来挡：踱着步、正挡着、一招收完势。
func _guarding() -> bool:
	if body.broken > 0.0 or passive:
		return false
	match state:
		"step", "guard":
			return true
		"act":
			return clip.has("flow") and tf >= float(clip["flow"].get("free", 9999))
	return false


## 两秒里真挨了三刀以上。
func _beaten() -> bool:
	_sore = _sore.filter(func(t: float) -> bool: return _clock - t < 120.0)
	return _sore.size() >= 3


func _stuck() -> bool:
	return clip.has("stuck") and tf >= float(clip["stuck"][0]) and tf < float(clip["stuck"][1])


## 他在她正面（转身转到一半，看身子已经朝了哪边）。
func _front() -> bool:
	return player != null and (player.position.x - px) * float(-facing if _turned() else facing) > -4.0


## 抬手：从第 from 格放起，第 4 格两把刀碰上。
func _raise(from: float) -> void:
	var list: Array = mind.T["guard"]["N"]
	var m: String = list[0]
	if str(clip["name"]) == m or (str(clip["name"]) != str(list[-1]) and _rng.randf() < 0.5):
		m = list[-1]
	_go(m, "guard", 4.0, _turned(), clampf(from, 0.0, 3.0))


## 挡开了：火星、主角的刀弹回去一点；她不掉血，只攒失衡。
func _ward() -> void:
	stats["warded"] += 1
	if state != "guard" or tf > 8.0:
		_raise(3.0)                              # 没来得及抬手：当场合上
	mind.warded()
	var at: Vector2 = Vector2(px + signf(player.position.x - px) * clampf(absf(ahead()) - 0.45, 0.4, 1.0) * PX_PER_M, player.position.y - 1.2 * PX_PER_M)
	player._burst(at, Palette.c("vfx_parry_gold"), 7, 85.0)
	player._push_v = -float(player.facing) * 80.0


## 头一刀被架住以后，后面几刀接着抡在他刀上：火星，人往后蹭。
func _ring() -> void:
	var d: float = ahead()
	if d < -0.1 or d > 2.3 or player._dodge_t >= 0.0 or player.swinging or not player.is_on_floor() or not player.has_method("clash"):
		return
	stats["clash"] += 1
	body.freeze(3.0, 0.03)
	flinch = maxf(flinch, 0.6)
	player.clash(self)


# ---------------- 换动作 ----------------

func _go(m: String, st: String, blend: float, flip: bool = false, from: float = 0.0) -> void:
	if flip:
		facing = -facing
	clip = Data.J["clips"][m]
	state = st
	tf = from
	_t_from = _tick()
	_serial += 1
	bare = false
	held = false
	loose_x = false
	pace_k = 1.0
	_done.clear()
	_linked = false
	_clash = false
	aim = 0.0
	_k = 1.0
	_s = -1.0
	_gait_k = 1.0
	_draw_k = 1.0
	_draw_to = 0.0
	_fake = -1.0
	_x0 = px - float(facing) * _root(tf) * PX_PER_M
	since = 0.0
	cuts.append([flip, blend])


## 出一招（mind 挑好了叫它）。
func strike(m: String, flip: bool = false, blend: float = 9.0) -> void:
	_go(m, "act", blend, flip or _turned(), float(Data.J["clips"][m].get("skip", 0)))
	if book != null:
		book.struck(m)
	mind.got = "hop" if m == str(mind.T.get("hop", "")) or m == str(mind.T.get("flee", "")) else "miss"
	if clip.has("scale"):
		_k = _reach()
		_x0 = px - float(facing) * _root(tf) * _k * PX_PER_M
	_time_it()


## 假动作（脑子叫）：抬起来像是要出 m，走到第 at 格收回去，换真的。起手照原速，不拉长，也不叫舞伴。
func feint(m: String, at: float) -> void:
	_go(m, "act", 9.0, _turned(), float(Data.J["clips"][m].get("skip", 0)))
	mind.got = "miss"
	_fake = at


## 起手该拉多长：等到裁判说的那一格（主角的活路已经在手里了），再凑到曲子的一份上。碰到人之前那几格不动。
func _time_it() -> void:
	if (clip["hits"] as Array).is_empty() or passive:
		return
	var m: String = str(clip["name"])
	var fast: float = float(fight["fast"][phase - 1])
	var c: float = float(clip["hits"][0]["win"][0])
	if clip.has("flow") and not (clip["flow"]["c"] as Array).is_empty():
		c = float(clip["flow"]["c"][0])
	var all: float = c - tf
	var span: float = all - FAST
	var early: float = maxf(c - float(clip["hits"][0]["win"][0]), 0.0)      # 刃最早能比 c 早几格蹭到人
	if span < 4.0:
		mind.sent(m, (all - early) / fast)
		return
	var need: float = mind.wait_for(m) * fast + early
	var see: float = mind.tell_for(m)
	if see > 0.0:
		need = maxf(need, see * fast + early)    # 冲着他习惯去的招：抬手到碰到人不少于这么多格
	var t: float = maxf(all, need)
	var hold: Array = clip.get("hold", [])       # 这一招可以憋一会儿再放
	if not hold.is_empty() and mind.holds():
		t += _rng.randf_range(float(hold[0]), float(hold[1]))
	var g: float = float(fight["beat"]) / 3.0
	var late: float = fposmod(_beat + t, g)
	if g - late <= 7.0:
		t += g - late
	elif t - late >= need and late <= 3.0:
		t -= late
	_draw_k = clampf(span / maxf(t - FAST, 1.0), 0.35, 1.25)
	_draw_to = c - FAST
	mind.sent(m, _reach_in(all, early, _draw_k) / fast)


## 起手放慢 k 倍的话，头一刀要过多少格（动作的格）才蹭到人。all = 到 c 还有几格，early = 刃比 c 早几格。
func _reach_in(all: float, early: float, k: float) -> float:
	var span: float = all - FAST
	if span < 4.0:
		return all - early
	return span / k + FAST - early if early <= FAST else (all - early) / k


## 脑子要的：这一招从现在起手，头一刀最快、最慢要过几格（真的格数）才碰到人。
func tell(m: String) -> Vector2:
	var q: Dictionary = Data.J["clips"][m]
	if (q["hits"] as Array).is_empty():
		return Vector2.ZERO
	var c: float = float(q["hits"][0]["win"][0])
	if q.has("flow") and not (q["flow"]["c"] as Array).is_empty():
		c = float(q["flow"]["c"][0])
	var all: float = c - float(q.get("skip", 0))
	var early: float = maxf(c - float(q["hits"][0]["win"][0]), 0.0)
	var fast: float = float(fight["fast"][phase - 1])
	return Vector2(_reach_in(all, early, 1.25), _reach_in(all, early, 0.35)) / fast


## 脑子要的：这一招头一刀是哪种。gold 架得住 / red 架不住 / grab 投技 / none 不伤人。
func kind_of(m: String) -> String:
	var hits: Array = Data.J["clips"][m]["hits"]
	return "none" if hits.is_empty() else str(hits[0]["kind"])


## 脑子要的：这会儿脚下走的是哪一段。
func gait() -> String:
	return str(clip["name"])


## 踱步换个走法。脚没踩回架子上之前不换。
func pace(m: String, k: float) -> void:
	if str(clip["name"]) != m:
		if not settled():
			return
		_go(m, "step", 16.0)
	_gait_k = k


## 脚正踩在架子上，可以起手、换步。
func settled() -> bool:
	return float(clip.get("pace", 0.0)) == 0.0 or tf < 8.0 or tf > float(clip["n"]) - 12.0


## 不出手，只转过来。
func turn_round(m: String) -> void:
	_go(m, "guard", 9.0)


func _idle(flip: bool = false) -> void:
	_go(mind.T["stand"], "step", 16.0, flip)


func _wake() -> void:
	state = "step"
	mind.fresh(46.0)
	_beat = 0.0
	risen.emit()


## 被架开了，露空子。
func _reel() -> void:
	stats["opens"] += 1
	_go(RECOIL[phase], "open", 5.0, _turned())


func _collapse() -> void:
	stats["breaks"] += 1
	_go(BROKEN[phase], "tan", 6.0, _turned())


## 疼到头了：剪掉一根线，进下一幕。
func _cut() -> void:
	body.new_phase()
	body.broken = 0.0
	_unseal()
	if book != null:
		book.cut(phase)
		return
	_go("jinjin", "turn", 8.0, _turned())
	enter(phase + 1)


## 换到第几幕的打法。
func enter(n: int) -> void:
	phase = n
	mind.phase(fight["mind"][n - 1])


## 演一段给人看的：伤不着人，也砍不着她（open 为真时砍得着）。演完了场记的 done() 会被叫到。
func perform(m: String, blend: float = 9.0, open: bool = false, from: float = 0.0) -> void:
	_go(m, "turn", blend, _turned(), from)
	bare = open


## 在台上换个地方（灯黑着、人看不见的时候用）。
func stand_at(m: float, face: int, deep: float = 0.0, high: float = 0.0) -> void:
	px = _m2px(m)
	facing = face
	depth = deep
	floor_z = high
	_x0 = px - float(facing) * _root(tf) * _k * PX_PER_M


func _fall() -> void:
	_unseal()
	if book != null:
		_go("luo1", "bai", 10.0, _turned())
		book.fall()
	else:
		_go("bai", "bai", 8.0, _turned())
	defeated.emit()


## 走完会背过身去的招，半路被打断时人是不是已经转过去了：是的话接下一段要先把左右翻过来。
func _turned() -> bool:
	if not bool(clip.get("flip", false)):
		return false
	var at: int = (int(clip["at"]) + _tick()) * int(Data.J["stride"]) + 2 + 4 * (Data.J["names"] as Array).find("hips")
	var p: PackedFloat32Array = Data.P
	return (Quaternion(p[at], p[at + 1], p[at + 2], p[at + 3]).normalized() * Vector3.RIGHT).x < 0.0


# ---------------- 投技、封能力 ----------------

## 抓着人：他的手腕被托在她手里，跟着她走；剪刀合上的那一格掉血、封一项，再松手。
func _holding(t: int) -> void:
	if player == null:
		return
	if t < 44:
		player.held_at(Vector2(px + float(facing) * 1.02 * PX_PER_M, ground_y), -facing)
	elif t == 44:
		player.held_at(Vector2(px + float(facing) * 1.02 * PX_PER_M, ground_y), -facing)
		_fxq("snip", 0.62, 1.45)
		player.let_go(1, px)
		if not player.is_dead():
			_seal()


func _seal() -> void:
	sealed = SEALS[_rng.randi() % SEALS.size()]
	_seal_t = float(fight["seal"]["time"])
	_seal_hits = 0
	stats["seals"] += 1
	player.sealed = sealed


func _unseal() -> void:
	if sealed == "":
		return
	sealed = ""
	if player != null:
		player.sealed = ""
	_fxq("return", 0.3, 1.4)


## 影穿被封着的时候，不出只能靠影穿躲的招；要裙子陪着跳的招，得裙子有空。
func fair(m: String) -> bool:
	if m in ["wu1", "wu3", "qun2"] and (book == null or not book.can(m)):
		return false
	if sealed != "dodge":
		return true
	for h: Dictionary in Data.J["clips"][m]["hits"]:
		if h["kind"] != "gold":
			return false
	return true


# ---------------- 给画面看的 ----------------

## 她的胯在哪（油画米）。
func shown_x() -> float:
	return _px2m(px)


## 这段动作从哪儿开始的（油画米）、从那儿往前走了多少米。
func origin_x() -> float:
	return _px2m(_x0)


func gone() -> float:
	return (shown_x() - origin_x()) * float(facing)


## 下一刀还有多久到：0 没事，慢慢亮到 1，刃过去就灭。
func warn() -> float:
	var h: Dictionary = warned()
	if h.is_empty():
		return 0.0
	return clampf((tf - float(h["glint"][0])) / maxf(float(h["win"][0]) - float(h["glint"][0]), 1.0), 0.0, 1.0)


## 正在预警的那一刀。
func warned() -> Dictionary:
	if state != "act":
		return {}
	for h: Dictionary in clip["hits"]:
		if h["glint"] != null and tf >= float(h["glint"][0]) and tf < float(h["win"][1]) and not _done.has(h["id"]):
			return h
	return {}


# ---------------- 量 ----------------

## 主角在她面前多远（米，负 = 在背后）。
func ahead() -> float:
	return (player.position.x - px) * float(facing * _eyes) / PX_PER_M


## 往前（1）或往后（-1）还有多少空地（米）。
func room(s: int) -> float:
	return ((_m2px(arena_max_m) - px) if facing * _eyes * s > 0 else (px - _m2px(arena_min_m))) / PX_PER_M


## 会往前走的旧招，照出招那一刻主角站在哪，把步子放大缩小一点，刃正好从那儿过。之后主角挪开了，她不追。
func _reach() -> float:
	var w: Array = clip["hits"][0]["win"]
	var arm: float = {"yao1": 0.65, "zhui2": 0.0}.get(clip["name"], 0.3)
	var mid: int = int(w[1]) - 3 if clip["name"] == "zhui2" else (int(w[0]) + int(w[1])) / 2
	return clampf((ahead() - arm) / maxf(float(clip["root"][mid]), 0.1), float(clip["scale"][0]), float(clip["scale"][1]))


func _tick() -> int:
	return clampi(int(tf + 0.0001), 0, int(clip["n"]) - 1)


## 第 f 格她离这段动作的起点多远（米）。循环的走步，过了一圈接着往前算。
func _root(f: float) -> float:
	var r: PackedFloat32Array = clip["root"]
	var n: int = r.size()
	if bool(clip["loop"]):
		var lap: float = float(clip.get("pace", 0.0))
		var g: float = fposmod(f, float(n))
		var j: int = mini(int(g), n - 1)
		return floorf(f / float(n)) * lap + lerpf(r[j], r[j + 1] if j + 1 < n else lap, g - float(j))
	var i: int = clampi(int(f), 0, n - 1)
	return lerpf(r[i], r[mini(i + 1, n - 1)], clampf(f - float(i), 0.0, 1.0))


## 这一格正活着的那一刀。
func _live() -> Dictionary:
	if state != "act":
		return {}
	var t: int = _tick()
	for h: Dictionary in clip["hits"]:
		if t >= int(h["win"][0]) and t < int(h["win"][1]) and not _done.has(h["id"]):
			return h
	return {}


func _side_of(h: Dictionary) -> float:
	match str(h.get("side", "self")):
		"start":
			return _x0
		"blade":
			return _x0 + float(facing) * float(clip["tip"][maxi(_tick() - 4, 0)][0][0]) * PX_PER_M
	return px


func _rect(b: Array, at: float) -> Rect2:
	var a: float = at + float(facing) * float(b[0]) * PX_PER_M
	var c: float = at + float(facing) * float(b[2]) * PX_PER_M
	return Rect2(minf(a, c), ground_y - float(b[3]) * PX_PER_M, absf(c - a), (float(b[3]) - float(b[1])) * PX_PER_M)


func _m2px(m: float) -> float:
	return X0_PX + (m + 9.4) * PX_PER_M


func _px2m(x: float) -> float:
	return (x - X0_PX) / PX_PER_M - 9.4


func _fxq(n: String, dx: float, z: float, more: Dictionary = {}) -> void:
	var e: Dictionary = {"n": n, "x": oil_x() + float(facing) * dx, "z": z, "d": float(facing), "k": 0}
	e.merge(more)
	fxq.append(e)


func _fxat(n: String, h: Dictionary) -> void:
	_fxq(n, float(h["glint"][1]) + (aim if bool(h.get("abs", false)) else 0.0), float(h["glint"][2]),
		{"red": h["kind"] != "gold", "on": str(h["glint"][3])})
