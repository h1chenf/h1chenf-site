extends "res://foes/foe.gd"
## 裁缝：脚下走位、出招、伤害框、挡刀、被架开、失衡、换幕、落败。
## 什么时候出手、下一刀接什么归通用脑子（mind/mind.gd），她填四张表，一幕一张；长什么样归 figure.gd，姿势归 pose.gd。
##
## 打法照旧戏台那版搬过来，一个数没改（在 data/tailor.json 的 fight 和 clips 里）：
##   一招接一招：走到“能接”的那一格（flow 的 link）就看上一刀的结果接下一招，不先回去站好；
##   攻防一体：踱着步、收势的时候，正面来的刀她都挡得开（只攒失衡，不掉血），挡两三下就粘住反斩。
##     背后、暴击、她起手的时候、使完收不住的时候、被架开三次露出的空子、瘫倒，才真伤得到她；
##   快慢刀：碰到人之前那 8 格永远一样快，起手能拉长；
##   金芒架得住，红光架不住、要闪。一口气抡出来的几刀算一组，架住或者闪过头一刀，后面几刀不再伤人。
## 血剩四分之三、一半、四分之一，她剪掉身上一根线，进下一幕，换一张表。
## 还没搬的：抓人（主角没有被抓着的动作）、要裙子陪着跳的那几招、开场和换幕的演出。脑子挑到这几招，fair() 直接说不行。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const Pose: GDScript = preload("res://foes/tailor/pose.gd")
const Figure: GDScript = preload("res://foes/tailor/figure.gd")
const Strings: GDScript = preload("res://foes/tailor/strings.gd")
const Mind: GDScript = preload("res://mind/mind.gd")
const RECOIL: PackedStringArray = ["", "jia", "jia", "jia2", "jia"]          ## 被架开了往后一仰，第几幕用哪一段
const BROKEN: PackedStringArray = ["", "tan", "tan", "tan2", "tan"]          ## 瘫倒
## 练功房里那一排写的名字，照排动作时每一段的说明起的
const NAMES: Dictionary[String, String] = {
	"zhan1": "站着", "zou1": "逼近", "tui1": "后撤", "zhuan1": "转身", "hou1": "后跃", "tuo1": "脱身",
	"kuai1": "轮剪三斩", "chong1": "掠进斩", "ci1": "缩身刺", "xuan1": "旋身双斩", "ti1": "旋踢", "ti2": "倒踢", "yue1": "跃劈",
	"hui1": "回身反劈", "hui2": "回身劈", "sao1": "铺地扫", "kong1": "挑空", "jian1": "合剪", "hua1": "踩线滑斩", "fei1": "飞刃回线",
	"yao1": "邀舞", "yaowu_zhong": "邀舞请到了", "bo1": "剪口挡", "bo2": "反手拨", "bo3": "左刃架",
	"fan1": "粘住反斩", "jie1": "借力旋身", "jie2": "弹开直刺", "jia": "露空子", "tan": "瘫倒", "jinjin": "换幕",
	"zhan2": "拖剪站着", "zou2": "拖剪逼近", "tui2": "拖剪后撤", "zhuan2": "拖剪转身", "hou2": "拖剪后跃", "tuo2": "拖刀计",
	"liao2": "拖刀撩", "heng2": "横抡", "lun2": "连抡两圈", "ka2": "连剪三下", "chong2": "拖剪冲", "jian2": "大合剪", "xie2": "反劈",
	"pi2": "抡圆了砸", "hui3": "回身撩", "hui4": "回身砸", "chuan2": "拧身钻", "zhui2": "踩剪扎下", "bo4": "提柄挡", "bo5": "竖柄挡",
	"jie3": "借力抡圆", "jie4": "张口再剪", "hou3": "弹开后跃", "hou4": "弹开后跃", "jia2": "露空子", "tan2": "瘫倒", "bai": "倒下",
	"kai1": "开场", "li1": "见面礼", "li3": "影子里行礼", "xian1": "剪腰线", "jinjin3": "剪尽", "luo1": "落幕", "die1": "跌斩", "duan1": "断线",
	"wu1": "双人舞", "wu3": "放下舞伴", "mu1": "剪左腕", "pao1": "拽幕跑", "ying1": "影子剪", "zhi1": "群舞", "qun1": "提着舞伴走", "qun2": "踩裙扎下"}
const MISSING: PackedStringArray = ["yao1", "wu1", "wu3", "qun2"]            ## 还没搬的招
const CLOSE: float = 0.75                    ## 往前走时最多贴到离主角这么近，不从他身子里穿过去
const FAST: float = 8.0                      ## 碰到人之前这么多格不拉长
const WAKE: float = 6.5                      ## 主角走到这么近开打
const EDGE: float = 7.0                      ## 台上能走到左右多远
const MELT: float = 100.0                    ## 倒下以后几格化没
const GOLD: Color = Color(1.0, 0.86, 0.44)
const RED: Color = Color(0.88, 0.34, 0.30)
const FALL: float = 40.0                     ## 被架飞的刃在地上躺几格，再用 BACK 格顺着线飞回手里
const BACK: float = 14.0

var state: String = "wait"                   ## wait 等人来 / step 踱步 / act 出招 / guard 挡刀、转身 / open 露空子 / tan 瘫 / turn 换幕 / bai 倒下 / gone
var phase: int = 1                           ## 第几幕
var clip: Dictionary = {}
var tf: float = 0.0                          ## 这段动作放到第几格
var origin: float = 0.0                      ## 这段动作从哪儿开始的
var aim: float = 0.0                         ## 粉线和飞着的剪子往前挪了多少米
var flown: Dictionary = {}                   ## 被架飞的那片刃：还在地上躺着、往回飞
var mind: Mind
var fight: Dictionary
var stats: Dictionary = {"strikes": {}, "parried": 0, "hits": 0, "warded": 0, "breaks": 0, "opens": 0}
var pose: Pose
var figure: Figure
var strings: Strings

var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _serial: int = 0
var _k: float = 1.0                          # 根位移放大几倍（旧招）
var _s: float = -1.0                         # 根位移放大几倍（连打的招，每格照主角在哪重算）；-1 = 还没算
var _gait_k: float = 1.0
var _draw_k: float = 1.0                     # 起手放慢几倍，到第 _draw_to 格为止
var _draw_to: float = 0.0
var _linked: bool = false
var _eyes: int = 1                           # -1 = 正转着身，眼睛已经看着后面了
var _from: int = 0                           # 这一格从动作的第几格走到现在：放快了会一次走两格，两格的刃都要算
var _done: Dictionary = {}                   # 这一招里已经了结的那几组
var _sore: Array[float] = []                 # 最近几刀真挨上的时刻
var _clock: float = 0.0
var _beat: float = 0.0
var _his_hp: int = 0
var _front_cut: bool = false                 # 刚才那一刀砍在她架起来的刃上
# 画面
var _cuts: Array[Array] = []                 # 换动作：[左右翻不翻, 几格接过去]
var _went: float = 0.0
var _since: float = 0.0
var _blend: float = 8.0
var _nudge: float = 0.0                      # 刃被架住，整个人往回一晃，1 → 0
var _flinch: float = 0.0                     # 挨了刀，身子一缩，1 → 0
var _flash: float = 0.0
var _fresh: bool = true
var _over: float = 0.0


func _init() -> void:
	super()
	Data.ready()
	body = Body.new("BOSS")
	fight = Data.J["fight"]
	full = float(fight["hp"])
	hp = full
	_rng.randomize()
	pose = Pose.new()
	figure = Figure.new()
	add_child(figure)
	strings = Strings.new()
	add_child(strings)
	mind = Mind.new(self, _rng)
	assert(Mind.check(self).is_empty(), "身子缺：%s" % str(Mind.check(self)))
	mind.phase(fight["mind"][0])
	clip = Data.clip(mind.T["stand"])


func _ready() -> void:
	origin = position.x
	_draw()


# ---------------- 和别的敌人一样的接口（见 foes/foe.gd） ----------------

func fighting() -> bool:
	return state != "wait" and not dead()


func hurts() -> Dictionary[String, Rect2]:
	if dead() or state == "turn":
		return {}
	return {"裁缝": _rect(clip["hurt"][_tick()], position.x)}


func attacks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var h: Dictionary = _live()
	if h.is_empty():
		return out
	var at: float = origin + facing * aim if bool(h.get("abs", false)) else position.x
	for t: int in range(maxi(_from, int(h["win"][0])), _tick() + 1):
		for b: Array in h["box"][t - int(h["win"][0])]:
			out.append({"id": "tailor-%d-%s" % [_serial, h["id"]], "rect": _rect(b, at), "heavy": h["kind"] != "gold", "dmg": int(h["dmg"]), "from_x": _side_of(h)})
	return out


func wounded(hit: Dictionary) -> void:
	if state == "wait":
		_wake()
	_front_cut = not hit["crit"] and _guarding() and _front()
	if _front_cut:
		_ward(hit)
	else:
		stats["hits"] += 1
		hp -= float(hit["dmg"])
		_flash = 1.0
		_flinch = maxf(_flinch, 0.55)
		_sore.append(_clock)
		mind.edge = maxf(mind.edge - 0.08, -1.0)
	var r: int = body.struck(hit, state == "act", _front_cut)
	var next: float = full * float(fight["acts"][phase - 1]) if phase <= (fight["acts"] as Array).size() else 0.0
	if next > 0.0:
		hp = maxf(hp, next - 2.0)            # 一刀再重，也不会跳过一整幕
	if hp < 0.01:
		hp = 0.0
		_go("bai", "bai", 8.0, _turned())
		fell.emit()
	elif hp <= next:
		_cut()
	elif r == Body.BREAK:
		stats["breaks"] += 1
		_go(BROKEN[phase], "tan", 6.0, _turned())


## 金芒那一刀被架住。
func on_parried() -> void:
	var h: Dictionary = _live()
	stats["parried"] += 1
	if h.is_empty():
		return
	_done[h["id"]] = true
	mind.saw("parry", str(_serial))
	if body.parried(1 if position.x >= player.position.x else -1) == Body.BREAK:
		stats["breaks"] += 1
		_go(BROKEN[phase], "tan", 6.0, _turned())
		return
	_nudge = 1.0
	match str(h.get("parry", "flow")):
		"flow":
			var m: String = mind.foil(str(clip["flow"]["b"]) if clip.has("flow") else "N")
			if bool(clip.get("flip", false)) and m != "open":
				m = "go"                         # 正拧着身子，先把这一圈拧完
			if m == "open":
				_reel()
			elif m != "go":
				mind.note(m)
				strike(m, false, 6.0)
		"go":
			pass                                 # 晃一下，拍子照走
		"drop":                                  # 飞着的刃被打落：等线把它拽回来才能再出手
			_drop()
			_idle()
			mind.fresh(66.0)
		_:
			mind.foil("N")
			_reel()


func on_dodged() -> void:
	mind.edge = maxf(mind.edge - 0.15, -1.0)
	mind.got = "dodge"
	mind.saw_dodge(str(_serial))
	for h: Dictionary in clip["hits"]:
		if tf >= float(h["win"][0]) - 6.0 and tf < float(h["win"][1]):
			_done[h["id"]] = true


func moment() -> String:
	return "进门照面" if state == "wait" else ""


func bar() -> Dictionary:
	if clip.is_empty() or state == "gone":
		return {}
	var hs: Array = clip["hits"].map(func(h: Dictionary) -> Array: return [int(h["win"][0]), int(h["win"][1]) - int(h["win"][0]), h["kind"] != "gold"])
	return {"name": NAMES[clip["name"]], "total": int(clip["n"]), "at": int(tf), "hits": hs, "note": "血 %s / %d　第 %d 幕　失衡 %d%%" % [str(snappedf(hp, 0.1)), int(full), phase, roundi(body.posture / maxf(body.full(), 1.0) * 100.0)]}


func between(_part: float) -> void:
	pass


# ---------------- 每一格 ----------------

func live(rate: float) -> void:
	if state == "gone":
		return
	_beat += rate
	_clock += 1.0
	if body.phase != "":
		body.go(1.0)
	var fast: float = 1.0 if state in ["open", "tan", "turn", "bai"] else float(fight["fast"][phase - 1])
	_flash = maxf(_flash - 0.25, 0.0)
	_nudge = maxf(_nudge - rate / 14.0, 0.0)
	_flinch = maxf(_flinch - rate / 14.0, 0.0)
	if state == "wait" and _ok() and absf(player.position.x - position.x) < WAKE:
		_wake()
	mind.tick(rate * fast)
	if state == "bai" and tf >= float(int(clip["n"]) - 1):
		_over += rate
		if _over >= MELT:
			state = "gone"
			hide()
	else:
		_walk(rate * fast)
	if _ok() and not dead() and state != "wait":
		_look(rate * fast)
		if state == "step":
			mind.step(rate * fast)
	_draw()


## 动作往前放：脚下跟着走、到点亮预警、到能接的那一格挑下一招、放完回去踱步。
func _walk(rate: float) -> void:
	var f0: float = tf
	var t0: int = _tick()
	_from = t0
	var go: float = rate * _gait_k * (_draw_k if tf < _draw_to else 1.0)
	tf += go
	_went += go
	_since += rate
	var n: int = clip["n"]
	if bool(clip["loop"]):
		_shift(_root(tf) - _root(f0))
		tf = fposmod(tf, float(n))
		return
	var t1: int = _tick()
	_from = mini(t0 + 1, t1)
	if clip.has("flow") and not bool(clip["flow"].get("fixed", false)):
		_shift((_root(tf) - _root(f0)) * _stretch(f0), bool(clip["flow"].get("pass", false)))
	else:
		if clip.has("track") and t1 >= int(clip["track"][0]) and t1 < int(clip["track"][1]) and _ok():
			var land: float = origin + facing * _root(float(clip["hits"][0]["win"][0])) * _k
			origin += move_toward(land, player.position.x, float(clip["track"][2]) * rate) - land
		var want: float = origin + facing * _root(tf) * _k
		position.x = clampf(want, -EDGE, EDGE)
		origin += position.x - want                 # 到边上了：原地把动作做完，不穿墙
	var id: int = _serial
	for t: int in range(t0 + 1, t1 + 1):
		_on_tick(t)
	if state != "turn" and state != "bai" and clip.has("flow") and not _linked and tf >= float(clip["flow"]["link"]):
		_linked = true
		if _link():
			return
	if _serial == id and tf >= float(clip.get("out", n)):
		_end()


## 往面前走 m 米（负 = 往后），不出台；除了滑过去的那一招（through），也不从主角身子里穿过去。
func _shift(m: float, through: bool = false) -> void:
	if _ok() and not through:
		var d: float = ahead()
		if m > 0.0 and d > 0.0:
			m = clampf(d - CLOSE, 0.0, m)
		elif m < 0.0 and d < 0.0:
			m = clampf(d + CLOSE, m, 0.0)
	position.x = clampf(position.x + facing * m, -EDGE, EDGE)


## 连打的招，脚下跨多大步：照主角这会儿在哪，让刃到跟前那一格他正好在刃底下。最后 6 格、他正影穿的时候不追。
func _stretch(f0: float) -> float:
	var q: Dictionary = clip["flow"]
	var c: float = -1.0
	for t: float in q["c"]:
		if t > f0:
			c = t
			break
	var g: Array = q.get("glide", [0, 9999])
	if c < 0.0 or not _ok():
		_s = 1.0 if _s < 0.0 else lerpf(_s, 1.0, 0.25)
	elif _s < 0.0 or (c - f0 > 6.0 and not mind.eyes.dodging()):
		var a: float = clampf(f0, float(g[0]), float(g[1]))
		var can: float = _root(minf(c, float(g[1]))) - _root(a)
		if absf(can) > 0.04:
			var fix: float = _root(c) - _root(f0) - can
			var want: float = clampf((ahead() - float(q["arm"]) - fix) / can, float(q["lo"]), float(q["hi"]))
			_s = want if _s < 0.0 else lerpf(_s, want, 0.3)
		elif _s < 0.0:
			_s = 1.0
	return _s if f0 >= float(g[0]) and f0 < float(g[1]) else 1.0


func _on_tick(t: int) -> void:
	if clip.has("aim") and t == int(clip["aim"][0]) and _ok():
		aim = clampf((player.position.x - origin) * facing - float(clip["aim"][1]), float(clip["aim"][2]), float(clip["aim"][3]))
	for h: Dictionary in clip["hits"]:
		if state != "act":
			break
		if h["glint"] != null and t == int(h["glint"][0]):
			_say("glint", [_spot.bind(str(h["glint"][3]), Vector2(position.x + facing * float(h["glint"][1]), ground_y + float(h["glint"][2]))), h["kind"] != "gold"])
		if t == int(h["win"][0]):
			var key: String = "%s-%s" % [clip["name"], h["id"]]
			stats["strikes"][key] = int(stats["strikes"].get(key, 0)) + 1


## 预警的光亮在哪：跟着刃尖走（合剪亮在铆钉上），别的就亮在动作表里写的那一点。
func _spot(on: String, still: Vector2) -> Vector2:
	var k: int = "RLO".find(on) if on != "" else -1
	if k < 0:
		return still
	var t: Transform3D = pose.blade[k % 2]
	var q: Vector3 = t.origin + (t.basis.y.normalized() * 0.95 * pose.blade_size[k % 2] if k < 2 else Vector3.ZERO)
	return Vector2(position.x + facing * q.x, ground_y + q.y)


## 到了能接下一招的那一格。
func _link() -> bool:
	if not _ok():
		return false
	var at: String = clip["flow"]["b"]
	_eyes = -1 if bool(clip.get("flip", false)) else 1      # 这一招走完人已经转过来了，远近前后都照转过来以后算
	var m: String = mind.after_ward(at) if state == "guard" else (mind.pressed(at) if _beaten() else mind.link(at))
	_eyes = 1
	if m == "":
		return false
	mind.note(m)
	strike(m, bool(clip.get("flip", false)))
	return true


func _end() -> void:
	if state == "bai":
		tf = float(int(clip["n"]) - 1)
		return
	var after: String = state
	if (after == "open" or after == "tan") and _ok():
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


## 看着他：砍中没有、他闪过去没有、绕到背后没有、他的刀来了抬手挡。
func _look(rate: float) -> void:
	if player.hp < _his_hp and state == "act":
		mind.hit_him()
	_his_hp = player.hp
	if state == "act":
		if mind.eyes.dodging():                  # 他从刃底下闪过去了：这一组后面的刀不再算他的
			for a: Dictionary in attacks():
				if (a["rect"] as Rect2).grow(0.12).intersects(player.hurt_rect()):
					_done[str(a["id"]).get_slice("-", 2)] = true
					mind.got = "dodge"
					mind.saw_dodge(str(_serial))
					break
		if clip.has("flow") and not bool(clip.get("flip", false)) and not _linked and not (clip["flow"]["c"] as Array).is_empty():
			var m: String = mind.behind(rate, str(clip["flow"]["b"])) if tf >= float(clip["flow"]["c"][0]) + 4.0 and not _stuck() else ""
			if m != "":
				mind.note(m)
				strike(m)
				return
	if _guarding() and _front() and absf(ahead()) < 2.4:
		var eta: float = mind.eyes.blade_in(self, position.x)
		if eta >= 0.0 and eta <= 5.0 and not (state == "guard" and tf < 6.0):
			_raise(4.0 - eta)


## 她这会儿抬得起手来挡：踱着步、正挡着、一招收完势。
func _guarding() -> bool:
	if body.broken > 0.0:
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
	return player != null and (player.position.x - position.x) * (-facing if _turned() else facing) > -0.12


## 抬手：从第 from 格放起，第 4 格两把刀碰上。
func _raise(from: float) -> void:
	var list: Array = mind.T["guard"]["N"]
	var m: String = list[0]
	if str(clip["name"]) == m or (str(clip["name"]) != str(list[-1]) and _rng.randf() < 0.5):
		m = list[-1]
	_go(m, "guard", 4.0, _turned(), clampf(from, 0.0, 3.0))


## 挡开了：两把刀碰出火星；她不掉血，只攒失衡。
func _ward(hit: Dictionary) -> void:
	stats["warded"] += 1
	if state != "guard" or tf > 8.0:
		_raise(3.0)                              # 没来得及抬手：当场合上
	mind.warded()
	_say("clash", [Vector2(position.x + signf(player.position.x - position.x) * clampf(absf(ahead()) - 0.45, 0.4, 1.0), hit["at"].y)])


# ---------------- 换动作 ----------------

func _go(m: String, st: String, blend: float, flip: bool = false, from: float = 0.0) -> void:
	if flip:
		facing = -facing
	clip = Data.clip(m)
	state = st
	tf = from
	_from = _tick()
	_serial += 1
	_done.clear()
	_linked = false
	aim = 0.0
	_k = 1.0
	_s = -1.0
	_gait_k = 1.0
	_draw_k = 1.0
	_draw_to = 0.0
	origin = position.x - facing * _root(tf)
	_since = 0.0
	_cuts.append([flip, blend])


## 出一招（脑子挑好了叫它）。
func strike(m: String, flip: bool = false, blend: float = 9.0) -> void:
	_go(m, "act", blend, flip or _turned(), float(Data.clip(m).get("skip", 0)))
	mind.got = "hop" if m == str(mind.T.get("hop", "")) or m == str(mind.T.get("flee", "")) else "miss"
	if clip.has("scale"):
		_k = _reach()
		origin = position.x - facing * _root(tf) * _k
	_time_it()


## 起手该拉多长：等到主角的架刀、影穿都能再用了，再凑到曲子的一份上（一拍 40 格，分三份）。碰到人之前那几格不动。
func _time_it() -> void:
	var m: String = clip["name"]
	if (clip["hits"] as Array).is_empty() or not _ok():
		return
	var c: float = float(clip["hits"][0]["win"][0])
	if clip.has("flow") and not (clip["flow"]["c"] as Array).is_empty():
		c = float(clip["flow"]["c"][0])
	var all: float = c - tf
	var span: float = all - FAST
	if span < 4.0:
		mind.sent(m, all)
		return
	var early: float = maxf(c - float(clip["hits"][0]["win"][0]), 0.0)      # 刃最早能比 c 早几格蹭到人
	var need: float = mind.wait_for(m) * float(fight["fast"][phase - 1]) + early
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
	mind.sent(m, span / _draw_k + FAST)


## 会往前走的旧招，照出招那一刻主角站在哪，把步子放大缩小一点，刃正好从那儿过。之后主角挪开了，她不追。
func _reach() -> float:
	var w: Array = clip["hits"][0]["win"]
	var arm: float = 0.0 if clip["name"] == "zhui2" else 0.3
	var mid: int = int(w[1]) - 3 if clip["name"] == "zhui2" else (int(w[0]) + int(w[1])) / 2
	return clampf((ahead() - arm) / maxf(float(clip["root"][mid]), 0.1), float(clip["scale"][0]), float(clip["scale"][1]))


func _idle(flip: bool = false) -> void:
	_go(mind.T["stand"], "step", 16.0, flip)


func _wake() -> void:
	state = "step"
	_his_hp = player.hp if player != null else 0
	mind.fresh(46.0)
	_beat = 0.0


## 被架开了，露空子。
func _reel() -> void:
	stats["opens"] += 1
	_go(RECOIL[phase], "open", 5.0, _turned())


## 疼到头了：剪掉一根线，进下一幕。
func _cut() -> void:
	body.new_phase()
	body.broken = 0.0
	_go("jinjin", "turn", 8.0, _turned())
	phase += 1
	mind.phase(fight["mind"][phase - 1])


## 走完会背过身去的招，半路被打断时人是不是已经转过去了：是的话接下一段要先把左右翻过来。
func _turned() -> bool:
	if not bool(clip.get("flip", false)):
		return false
	var at: int = (int(clip["at"]) + _tick()) * int(Data.J["stride"]) + 2 + 4 * pose.hips
	return (Quaternion(Data.P[at], Data.P[at + 1], Data.P[at + 2], Data.P[at + 3]).normalized() * Vector3.RIGHT).x < 0.0


# ---------------- 脑子要的 ----------------

## 主角在她面前多远（负 = 在背后）。
func ahead() -> float:
	return (player.position.x - position.x) * facing * _eyes


## 往前（1）或往后（-1）还有多少空地。
func room(s: int) -> float:
	return EDGE - position.x if facing * _eyes * s > 0 else position.x + EDGE


## 踱步换个走法。脚没踩回架子上之前不换。
func pace(m: String, k: float) -> void:
	if str(clip["name"]) != m:
		if not settled():
			return
		_go(m, "step", 16.0)
	_gait_k = k


func gait() -> String:
	return clip["name"]


## 脚正踩在架子上，可以起手、换步。
func settled() -> bool:
	return float(clip.get("pace", 0.0)) == 0.0 or tf < 8.0 or tf > float(clip["n"]) - 12.0


## 不出手，只转过来。
func turn_round(m: String) -> void:
	_go(m, "guard", 9.0)


func fair(m: String) -> bool:
	return m not in MISSING


func kind_of(m: String) -> String:
	var hs: Array = Data.clip(m)["hits"]
	return "none" if hs.is_empty() else str(hs[0]["kind"])


# ---------------- 量 ----------------

func _ok() -> bool:
	return player != null and not player.dead


func _tick() -> int:
	return clampi(int(tf + 0.0001), 0, int(clip["n"]) - 1)


## 第 f 格她离这段动作的起点多远。循环的走步，过了一圈接着往前算。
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


## 正在预警的那一刀。
func _warned() -> Dictionary:
	if state != "act":
		return {}
	for h: Dictionary in clip["hits"]:
		if h["glint"] != null and tf >= float(h["glint"][0]) and tf < float(h["win"][1]) and not _done.has(h["id"]):
			return h
	return {}


## 下一刀还有多久到：0 没事，慢慢亮到 1，刃过去就灭。
func warn() -> float:
	var h: Dictionary = _warned()
	return 0.0 if h.is_empty() else clampf((tf - float(h["glint"][0])) / maxf(float(h["win"][0]) - float(h["glint"][0]), 1.0), 0.0, 1.0)


func _side_of(h: Dictionary) -> float:
	match str(h.get("side", "self")):
		"start":
			return origin
		"blade":
			return origin + facing * float(clip["tip"][maxi(_tick() - 4, 0)][0][0])
	return position.x


## 动作表里的框是（左、下、右、上，朝她面前为正），换成世界里的。
func _rect(b: Array, at: float) -> Rect2:
	var x0: float = at + facing * float(b[0])
	var x1: float = at + facing * float(b[2])
	return Rect2(minf(x0, x1), ground_y + float(b[1]), absf(x1 - x0), float(b[3]) - float(b[1]))


func _say(what: String, a: Array) -> void:
	if is_inside_tree():
		get_tree().callv("call_group", ["ink", what] + a)


# ---------------- 画面 ----------------

## 摆好这一格的样子：换过动作就带着原来的劲接过去；被架住、挨刀晃一下；踩实的脚钉在地上；飞出去的刃自己掉。
func _draw() -> void:
	var gone: float = (position.x - origin) * facing
	var step_: float = _went
	_went = 0.0
	if not _cuts.is_empty():
		var flips: int = 0
		for q: Array in _cuts:
			flips += int(q[0])
			_blend = float(q[1])
		_cuts.clear()
		if not _fresh:
			if flips % 2 == 1:
				pose.flip()
			pose.hand_over(clip, tf, gone)
			_blend = clampf(pose.far / 0.13, _blend, maxf(_blend * 1.8, 9.0))
			if clip.has("let"):
				_blend = minf(_blend, float(clip["let"]))
	_fresh = false
	pose.keep()
	pose.take(clip, tf, gone, _since, _blend, aim)
	var recoil: Dictionary = Data.clip(RECOIL[phase])
	pose.press(recoil, 10.0, sin(_nudge * PI) * 0.26)
	pose.press(recoil, 10.0, sin(_flinch * PI) * 0.18, false)
	pose.pin(clip, _tick(), position.x, float(facing), step_, state == "step" and float(clip.get("pace", 0.0)) == 0.0)
	pose.grip(position.x, float(facing), step_, clip)
	if not flown.is_empty():
		_falling()
	figure.scale.x = float(facing)
	figure.position.x = body.jolt
	figure.rotation.z = -body.lean * 0.35
	figure.show_pose(pose)
	figure.flash(_flash)
	figure.melt(clampf(_over / MELT, 0.0, 1.0))
	_shine()
	strings.visible = state != "bai" or _over < MELT * 0.3
	strings.show_lines(self)


## 刃上的光：出这一刀之前慢慢亮起来，刃一过去就灭。
func _shine() -> void:
	var h: Dictionary = _warned()
	var k: float = warn()
	var src: String = {"body": "RL", "hands": ""}.get(h.get("src", ""), h.get("src", ""))
	for i: int in 2:
		figure.glint(i, k * 0.55 if src.contains("RL"[i]) else 0.0, GOLD if str(h.get("kind", "gold")) == "gold" else RED)


## 飞着的刃被架落。
func _drop() -> void:
	var o: Vector3 = pose.blade[0].origin
	var y: Vector3 = pose.blade[0].basis.y
	flown = {"t": 0.0, "x": position.x + o.x * facing, "y": maxf(o.y, 0.3), "a": atan2(-y.x, y.y), "vx": -1.2 * facing, "vy": 2.6, "w": 16.0}


## 被架飞的刃：翻着跟头掉在地上，躺一会儿，再顺着线飞回手里。
func _falling() -> void:
	var q: Dictionary = flown
	q["t"] += 1.0
	if q["y"] <= 0.04:                            # 落地：顺势躺平
		q["a"] = lerpf(q["a"], PI * (roundf(q["a"] / PI - 0.5) + 0.5), 0.35)
	else:
		q["vy"] -= 14.0 / 60.0
		q["x"] += q["vx"] / 60.0
		q["y"] = maxf(q["y"] + q["vy"] / 60.0, 0.04)
		q["a"] += q["w"] / 60.0
	var home: Transform3D = pose.blade[0]
	var at: Transform3D = Transform3D(Basis(Vector3.BACK, q["a"]), Vector3((q["x"] - position.x) * facing, q["y"], 0.0))
	if q["t"] > FALL:
		var u: float = clampf((q["t"] - FALL) / BACK, 0.0, 1.0)
		u *= u
		at = Transform3D(Basis(at.basis.get_rotation_quaternion().slerp(home.basis.get_rotation_quaternion(), u)), at.origin.lerp(home.origin, u))
	pose.blade[0] = at
	pose.blade_on[0] = true
	if q["t"] > FALL + BACK:
		flown = {}
