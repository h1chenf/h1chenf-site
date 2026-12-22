extends Node2D
## 裁缝（BOSS 3，银发版）怎么打架：站位、出招、伤害框、被架住、失衡、投技、封能力、转阶段、落败。
## 她长什么样不归这里管（tailor_view.gd 照这里的“哪段动作、第几格、朝向、位置”去画），画风换了这里一个字不用动。
##
## 拍子：她踩着自己那首曲子打。动作按一拍 40 格编，放的时候照曲子一分钟多少拍（fight 的 bpm）整体放快放慢；
##   每一招都从拍子上起，歇也歇整拍，一句的头一招落在小节头上。砍中的停顿会让她慢几格，停顿一过她自己赶上拍子。
## 规矩（制作人定的）：
##   台词一句没有；普攻打不断、推不动、打不飞她，只会颤；她的伤害出在刃碰到人的那一格，不停下来摆姿势。
##   金芒架得住，红光架不住、要闪；每一招都躲得开，0 死也打得赢。
##   挨刀、被架住、失衡用全游戏共用的 feel/body.gd（级别 BOSS），她自己不另写一套。
## 数字都在 data/tailor.json 的 fight 和 clips 里（仓库 fight_table.py 烘出来的），全是起步值。
##
## 坐标：像素世界 34.29px = 1 米；px 是她的胯，ground_y 是地面。动作数据里 x 朝她面前为正。

signal risen
signal defeated

const PX_PER_M: float = 34.285714
const Data: GDScript = preload("res://boss/tailor/tailor_data.gd")
const Feel = preload("res://feel/feel.gd")
const Body: GDScript = preload("res://feel/body.gd")
const STANCE: Array[String] = ["", "zhan1", "zhan2"]
const GLIDE: Array[String] = ["", "huaxing", "huaxing2"]
const RECOIL: Array[String] = ["", "jia", "jia2"]
const BROKEN: Array[String] = ["", "tan", "tan2"]
const SEALS: Array[String] = ["dodge", "parry", "skill"]      # 影穿、架刀、技能
const NEAR: float = 2.2                      # 她喜欢离主角这么近（米）

@export var wake_dist: float = 6.5           # 主角走到这么近开打（米）
@export var arena_min_m: float = -8.0
@export var arena_max_m: float = 8.0

var player: Node2D = null                    # main.gd 给
var fx: Node = null
var passive: bool = false                    # 截图用：只站着
var X0_PX: float = 4700.0
var ground_y: float = 330.0

var fight: Dictionary = {}
var max_hp: float = 84.0
var hp: float = 84.0
var phase: int = 1
var state: String = "wait"                   # wait 等人来 / idle 站架 / glide 踩线滑 / act 出招 / hold 抓着人 / open 被架开 / tan 瘫 / turn 剪尽 / bai 落败 / gone
var clip: Dictionary = {}
var tf: float = 0.0                          # 这段动作放到第几格
var px: float = 0.0
var facing: int = -1
var body: RefCounted = Body.new("BOSS")
var flash: float = 0.0
var melt: float = 0.0
var fxq: Array = []                          # 给画面的事件，画面取走
var cuts: Array = []                         # 换动作：[左右翻不翻, 几格接过去]，画面取走
var since: float = 0.0                       # 换到这段动作以后过了几格
var nudge: float = 0.0                       # 被架住晃一下，1 → 0
var sealed: String = ""                      # 现在封着主角哪一项
var stats: Dictionary = {"strikes": {}, "parried": 0, "hits": 0, "grabs": 0, "breaks": 0, "seals": 0}

var _x0: float = 0.0                         # 这段动作的起点（像素）
var _k: float = 1.0                          # 根位移放大几倍
var _serial: int = 0
var _beat: float = 0.0                       # 曲子走到第几格（一拍 40 格），停顿里照走
var _from: float = 0.0                       # 这段动作该从曲子的第几格起，差了多少就是她慢了多少
var _t_from: int = 0                         # 这一帧从动作的第几格走到现在这一格：放快了会一次走两格，两格的刃都要算
var _rest: int = 0                           # 还要歇几拍
var _wait: float = 0.0                       # 被架开以后多久不出招（格）
var _done: Dictionary = {}                   # 这一招里已经被架掉的那几刀
var aim: float = 0.0                         # 粉线和飞着的剪子往前挪了多少米（见 fight_table.py 的 aim）
var _cd: Dictionary = {}
var _last: int = -1                          # 刚打过的是哪一句
var _phrase: Array = []                      # 这一句还剩哪几招 [[招, 打完歇几拍], …]
var _pester: Array[float] = []
var _clock: float = 0.0
var _seal_t: float = 0.0
var _seal_hits: int = 0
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
	clip = Data.J["clips"]["zhan1"]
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
	return not is_dead() and state != "turn" and not clip.is_empty()


func feel_body() -> RefCounted:
	return body


func hurt_rect() -> Rect2:
	var h: Array = clip["hurt"][_tick()]
	return _rect(h, px)


func oil_x() -> float:
	return _px2m(px)


## 这一格里会伤人的框。几个框共用一个 id：先碰到哪个算哪个，同一刀只伤一次。
func active_attacks() -> Array:
	var out: Array = []
	if state != "act":
		return out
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
		_wake()
	var old: bool = Feel.hit.is_empty()
	if old:                                      # F3 切回旧手感时没人填这张单子，自己按伤害填
		Feel.hit = {"heavy": crit or dmg >= 1.5, "crit": crit, "kind": "重" if dmg >= 1.5 else "轻"}
	stats["hits"] += 1
	hp -= dmg * body.mult()
	flash = 0.055
	_pester.append(_clock)
	if sealed != "":
		_seal_hits += 1
		if _seal_hits >= int(fight["seal"]["hits"]):
			_unseal()
	var r: int = body.struck(dir, state == "act")
	if old:
		Feel.hit = {}
	if hp < 0.01:
		hp = 0.0
		_fall()
	elif phase == 1 and hp <= max_hp * float(fight["phase2"]) and state != "hold":
		_second()
	elif r == Body.BREAK:
		_collapse()


## 金芒那一刀被架住。
func on_parried(by: Node) -> void:
	var h: Dictionary = _live()
	stats["parried"] += 1
	if h.is_empty():
		return
	_done[h["id"]] = true
	if body.parried(by, 1 if px >= (by as Node2D).position.x else -1) == Body.BREAK:
		_collapse()
		return
	var shell: float = clampf(float(body.t) / maxf(float(Feel.rules("BOSS").get("被架住", 0.3)), 0.01), 0.0, 1.0)
	match str(h.get("parry", "go")):
		"go":
			nudge = 1.0                         # 晃一下，拍子照走
		"drop":                                  # 飞着的刃被打落：这一招完了，等线把它拽回来才能再出手
			_phrase = []
			_cd["fangxian"] = 420.0              # 刚被打落过：换个路子，别接着又飞
			_fxq("drop", 0.0, 0.0)
			_idle()
			_wait = 66.0
		"open", "spin":
			_phrase = []
			_go(RECOIL[phase], "open", "jia", _turned())
			_wait = float(fight["parry_open"]) * lerpf(0.45, 1.0, shell)


## 投技抓着人了（player.gd 碰到 grab 的框时调）。
func on_grab(p: Node2D) -> void:
	var h: Dictionary = _live()
	if h.is_empty() or not p.has_method("held_by"):
		return
	stats["grabs"] += 1
	facing = 1 if p.position.x >= px else -1
	_go("yaowu_zhong", "hold", "default")
	p.held_by(self)


# ---------------- 每一格 ----------------

func _physics_process(delta: float) -> void:
	if clip.is_empty() or fight.is_empty():
		return
	var real: float = delta * 60.0
	var rate: float = real * float(fight["bpm"]) * float(fight["beat"]) / 3600.0
	var beat0: int = int(_beat) / int(fight["beat"])
	_beat += rate
	var on_beat: bool = int(_beat) / int(fight["beat"]) != beat0
	if state == "open" or state == "tan":
		rate = real                              # 弹开 0.3 秒、瘫 3 秒是全游戏一张表定的，不跟曲子走
	if body.tick(delta):
		rate *= Body.crawl()                     # 停顿里动作还慢慢往前走，不定格
	elif state != "open" and state != "tan":
		rate *= 1.0 + clampf(_late() * 0.05, -0.12, 0.0 if _mid_cuts() else 0.2)     # 刚才停顿慢了几格，赶上拍子
	if body.phase != "":
		body.step(delta)
	flash = maxf(flash - delta, 0.0)
	nudge = maxf(nudge - rate / 14.0, 0.0)
	_clock += real
	if on_beat and _rest > 0 and state == "idle":
		_rest -= 1
	_wait = maxf(_wait - rate, 0.0)
	for k: String in _cd:
		_cd[k] = float(_cd[k]) - rate
	if sealed != "":
		_seal_t -= real
		if _seal_t <= 0.0 or player == null or player.is_dead():
			_unseal()
	if state == "wait":
		if player != null and not passive and not player.is_dead() and absf(player.position.x - px) < wake_dist * PX_PER_M:
			_wake()
	since += rate
	_walk(rate)
	if state == "idle" and not passive:
		_think(on_beat)
	position = Vector2(px, ground_y)


## 比曲子慢了几格。
func _late() -> float:
	if state == "idle":
		return maxf(fposmod(_beat - tf + 60.0, float(clip["n"])) - 60.0, 0.0)
	return _beat - _from - tf


## 一串刀打到一半，这中间不赶拍子：两刀挨得比架刀的冷却（0.55 秒）还近，主角按了也架不出来。
func _mid_cuts() -> bool:
	var h: Array = clip["hits"]
	return h.size() > 1 and tf >= float(h[0]["win"][0]) and tf < float(h[-1]["win"][0])


## 动作往前放：脚下跟着走、到点亮预警、放完接下一段。
func _walk(rate: float) -> void:
	var t0: int = _tick()
	_t_from = t0
	tf += rate
	var n: int = int(clip["n"])
	if bool(clip["loop"]):
		tf = fposmod(tf, float(n))
		return
	var t1: int = _tick()
	_t_from = mini(t0 + 1, t1)
	if clip.has("track") and t1 >= int(clip["track"][0]) and t1 < int(clip["track"][1]) and player != null and not passive:
		var land: float = _x0 + float(facing) * _root(float(clip["hits"][0]["win"][0])) * _k * PX_PER_M
		_x0 += move_toward(land, player.position.x, float(clip["track"][2]) * PX_PER_M * rate) - land
	var want: float = _x0 + float(facing) * _root(minf(tf, float(n - 1))) * _k * PX_PER_M
	px = clampf(want, _m2px(arena_min_m), _m2px(arena_max_m))
	_x0 += px - want                             # 到边上了：原地把动作做完，不穿墙
	for t: int in range(t0 + 1, t1 + 1):
		_on_tick(t)
	if tf >= float(n):
		_end()


func _on_tick(t: int) -> void:
	if clip.has("aim") and t == int(clip["aim"][0]) and player != null and not passive:
		aim = clampf((player.position.x - _x0) * float(facing) / PX_PER_M - float(clip["aim"][1]), float(clip["aim"][2]), float(clip["aim"][3]))
	if clip.has("follow") and t == int(clip["follow"][0]) and player != null and not passive:
		_spot()
	for h: Dictionary in clip["hits"]:
		if t == int(h["glint"][0]):
			_fxat("glint", h)
		if t == int(h["win"][0]) and state == "act":
			var key: String = "%s-%s" % [clip["name"], h["id"]]
			stats["strikes"][key] = int(stats["strikes"].get(key, 0)) + 1
	if state == "hold":
		_holding(t)


func _end() -> void:
	match state:
		"bai":
			state = "gone"
			tf = float(int(clip["n"]) - 1)
			return
		"gone":
			tf = float(int(clip["n"]) - 1)
			return
	var after: String = state
	_idle(bool(clip.get("flip", false)))
	if after == "turn":
		_rest = 1


# ---------------- 想 ----------------

func _think(on_beat: bool) -> void:
	if player == null or player.is_dead():
		return
	var d: float = _ahead()
	if d < -0.25:
		if phase == 1 and d > -float(fight["behind"]["beici"]["max"]) and _ok("beici") and _rest <= 0 and _wait <= 0.0 and _rng.randf() < 0.6:
			_act("beici", float(fight["behind"]["beici"]["cd"]))
			return
		_face_about()
		return
	d = maxf(d, 0.0)                             # 差一点点站在她身子里：当他就在跟前
	if _pestered():                              # 被按着砍了好几刀：抽身，退开了再杀回来；刚抽过身、没地方退就顶着刀接着打
		_pester.clear()
		if _can("zhuanli" if phase == 1 else "tuo", d):
			if phase == 1:
				_phrase = [["fangxian|hejian", 1]]
				_act("zhuanli")
			else:
				_phrase = [["fangchui|zhuicai", 0], ["hejian3", 2]]
				_slip_away()
			return
		if _wait <= 0.0:
			_rest = 0
			_phrase = [["sanbu" if phase == 1 else "hejian3", 2]]
	if not on_beat or _rest > 0 or _wait > 0.0:
		return
	if phase == 1 and not player.is_on_floor() and (ground_y - player.position.y) > 20.0 and d < float(fight["air"]["tiaokong"]["max"]) and _ok("tiaokong"):
		_act("tiaokong", float(fight["air"]["tiaokong"]["cd"]))
		return
	if _phrase.is_empty():
		if (int(_beat) / int(fight["beat"])) % int(fight["bar"]) != 0:
			return                               # 新的一句从小节头上起
		_phrase = _pick(d)
	while not _phrase.is_empty():
		var q: Array = _phrase.pop_front()
		for m: String in str(q[0]).split("|"):
			if _can(m, d):
				match m:
					"tuo":
						_slip_away()
					"jin":
						_glide(_gap(d))
					_:
						_act(m)
				_rest = int(q[1])
				return
	if d > NEAR + 0.5 and _gap(d) > 0.5:
		_glide(_gap(d))
	elif _room(1) < 3.4:
		_slip_away()
	else:
		_glide(minf(_room(1) - 0.5, 4.0))        # 这会儿什么都出不了：从他身边滑过去，不站着发呆


## 挑一句：头一招够得着的里面按份量挑，刚打过的那句少挑。
func _pick(d: float) -> Array:
	var list: Array = fight["p%d" % phase]
	var w: PackedFloat32Array = PackedFloat32Array()
	var all: float = 0.0
	for i: int in range(list.size()):
		var can: bool = false
		for m: String in str(list[i]["seq"][0][0]).split("|"):
			can = can or _can(m, d)
		w.append(float(list[i]["w"]) * (0.3 if i == _last else 1.0) if can else 0.0)
		all += w[i]
	if all <= 0.0:
		return []
	var x: float = _rng.randf() * all
	for i: int in range(list.size()):
		x -= w[i]
		if x <= 0.0 and w[i] > 0.0:
			_last = i
			return (list[i]["seq"] as Array).duplicate()
	return []


## 这一招现在能不能出：远近、前后有没有地方、主角这会儿应付得来应付不来。
func _can(m: String, d: float) -> bool:
	var r: Dictionary = fight["moves"][m]
	if d < float(r["min"]) or d > float(r["max"]) or not _ok(m) or _room(-1) < float(r.get("back", 0.0)):
		return false
	if m == "tuo":
		return true
	if m == "jin":
		return _gap(d) > 0.6
	if not _fair(m):
		return false
	var c: Dictionary = Data.J["clips"][m]
	if c.has("near"):
		return _form(m, d) != ""
	if c.has("scale"):                           # 步子会照远近放大缩小的招，按这一次真要走多远算
		return _room(1) >= _far(c) * _reach(m) + 0.3
	return _room(1) >= float(r.get("room", 0.0))


## 滑到主角跟前要滑多远。他缩在墙角的话少滑一点，给自己留出迈步的地方。
func _gap(d: float) -> float:
	return minf(d - NEAR, _room(1) - 1.4)


## 有小步版的招，这会儿该用哪一版：离得远、前面也空就迈大步，不然走小步；都不合适就是空的。
func _form(m: String, d: float, t: int = 0) -> String:
	var near: Array = Data.J["clips"][m]["near"]
	if d >= float(near[2 if t > 0 else 1]) and _room(1) >= _left(m, t) + 0.1:
		return m
	return str(near[0]) if d <= float(near[3]) and _room(1) >= _left(str(near[0]), t) + 0.1 else ""


## 这段动作从第 t 格往后还要往前走多少米（负的 = 往后）。
func _left(name: String, t: int) -> float:
	var r: PackedFloat32Array = Data.J["clips"][name]["root"]
	return r[r.size() - 1] - r[t]


func _ok(m: String) -> bool:
	return float(_cd.get(m, 0.0)) <= 0.0


## 影穿被封着的时候，不出只能靠影穿躲的招。
func _fair(m: String) -> bool:
	if sealed != "dodge":
		return true
	for h: Dictionary in Data.J["clips"][m]["hits"]:
		if h["kind"] != "gold":
			return false
	return true


func _pestered() -> bool:
	var p: Dictionary = fight["pester"]
	while not _pester.is_empty() and _clock - _pester[0] > float(p["within"]):
		_pester.pop_front()
	return _pester.size() >= int(p["hits"])


## 主角在她面前多远（米，负 = 在背后）。
func _ahead() -> float:
	return (player.position.x - px) * float(facing) / PX_PER_M


## 往前（1）或往后（-1）还有多少空地（米）。
func _room(s: int) -> float:
	return ((_m2px(arena_max_m) - px) if facing * s > 0 else (px - _m2px(arena_min_m))) / PX_PER_M


# ---------------- 换动作 ----------------

func _go(name: String, st: String, blend: String, flip: bool = false, k: float = 1.0) -> void:
	if flip:
		facing = -facing
	clip = Data.J["clips"][name]
	state = st
	tf = 0.0
	_t_from = 0
	_from = _beat + float(fight["lean"].get(name, 0.0))
	_serial += 1
	_done.clear()
	aim = 0.0
	_k = k
	_x0 = px
	since = 0.0
	cuts.append([flip, int(fight["blend"].get(blend, fight["blend"]["default"]))])


func _act(m: String, cd: float = -1.0) -> void:
	_cd[m] = cd if cd >= 0.0 else float(fight["moves"][m].get("cd", 0.0))
	var form: String = _form(m, maxf(_ahead(), 0.0)) if Data.J["clips"][m].has("near") else m
	_go(form if form != "" else m, "act", "default", false, _reach(m))


## 圆舞起转那一格看一眼他在哪（跳舞的人转圈都要找准一个点）：他闪到背后去了，就只转半圈、面朝他接着打；
## 远近变了，后两步就换个大小。几个版本到这一格为止一模一样，换过去看不出来。
func _spot() -> void:
	var t: int = _tick()
	var d: float = _ahead()
	var form: String = ""
	if d < -0.25:
		var about: String = str(clip["follow"][1])
		if d > -3.0 and _room(-1) >= -_left(about, t) + 0.1:
			form = about
	else:
		form = _form(str(clip["name"]).trim_suffix("_jin"), maxf(d, 0.0), t)
	if form == "" or form == str(clip["name"]):
		return
	clip = Data.J["clips"][form]
	_t_from = t
	_x0 = px - float(facing) * _root(tf) * PX_PER_M
	since = 0.0
	cuts.append([false, 8])


## 会往前走的招，照出招那一刻主角站在哪，把步子放大缩小一点，刃正好从那儿过。之后主角挪开了，她不追。
func _reach(m: String) -> float:
	var c: Dictionary = Data.J["clips"][m]
	if not c.has("scale"):
		return 1.0
	var w: Array = c["hits"][0]["win"]
	var arm: float = {"yaowu": 0.65, "zhuicai": 0.0}.get(m, 0.3)
	var mid: int = int(w[1]) - 3 if m == "zhuicai" else (int(w[0]) + int(w[1])) / 2
	return clampf((_ahead() - arm) / maxf(float(c["root"][mid]), 0.1), float(c["scale"][0]), float(c["scale"][1]))


func _glide(far: float) -> void:
	var c: Dictionary = Data.J["clips"][GLIDE[phase]]
	_go(GLIDE[phase], "glide", "default", false, clampf(far / _far(c), float(c["scale"][0]), float(c["scale"][1])))


## 前面是墙、主角又贴着，施展不开：抽身换个地方。
func _slip_away() -> void:
	var far: float = _room(-1) - 0.5
	if far < 1.0:
		return
	if phase == 1:
		_act("zhuanli")
		return
	var c: Dictionary = Data.J["clips"][GLIDE[2]]
	_go(GLIDE[2], "glide", "flip", true, clampf(minf(far, 4.6) / _far(c), float(c["scale"][0]), float(c["scale"][1])))


func _idle(flip: bool = false) -> void:
	_go(STANCE[phase], "idle", "flip" if flip else "idle", flip)
	tf = fposmod(_beat, float(clip["n"]))        # 站着也踩在拍子上


func _face_about() -> void:
	_idle(true)
	_rest = maxi(_rest, 1)


func _wake() -> void:
	state = "idle"
	_rest = 2
	_beat = 0.0
	risen.emit()


func _collapse() -> void:
	stats["breaks"] += 1
	_phrase = []
	_go(BROKEN[phase], "tan", "tan", _turned())
	_rest = 1


func _second() -> void:
	_go("jinjin", "turn", "default", _turned())
	phase = 2
	body.new_phase()
	body.broken = 0.0
	_unseal()
	_cd.clear()
	_phrase = []
	_last = -1


func _fall() -> void:
	_unseal()
	_go("bai", "bai", "default", _turned())
	defeated.emit()


## 走完会背过身去的招（踩线滑斩、纺锤），半路被打断时人是不是已经转过去了：是的话接下一段要先把左右翻过来。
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
		if tf >= float(h["glint"][0]) and tf < float(h["win"][1]) and not _done.has(h["id"]):
			return h
	return {}


# ---------------- 杂 ----------------

## 这段动作一共往前走多少米。
func _far(c: Dictionary) -> float:
	var r: PackedFloat32Array = c["root"]
	return maxf(r[r.size() - 1], 0.1)


func _tick() -> int:
	return clampi(int(tf + 0.0001), 0, int(clip["n"]) - 1)


func _root(f: float) -> float:
	var r: PackedFloat32Array = clip["root"]
	var i: int = clampi(int(f), 0, r.size() - 1)
	return lerpf(r[i], r[mini(i + 1, r.size() - 1)], f - float(i))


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
