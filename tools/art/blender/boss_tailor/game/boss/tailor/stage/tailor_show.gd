extends Node
## 裁缝整场演出的场记：哪一段演什么、裙子和幕什么时候动、灯什么时候灭。她自己怎么打在 tailor.gd，台子长什么样在 tailor_stage.gd。
##
## 一条线：她一疼就剪掉身上一根线，剪完就忘了眼前的人，又笑着从头行礼。
##   开场（kai1）→ 第一幕 双刃 → 剪腰线（xian1）、重新行礼（li1）→ 第二幕 搂着一件裙子跳，裙子留在人背后，两头夹（wu1、wu3）
##   → 剪左腕（mu1）、拽着白幕跑过台（pao1）、灭灯，坐在裁衣台边就着油灯剪，影子落在幕上剪人（ying1 三下）→ 第三幕 大剪，白幕前
##   → 剪最后一根（jinjin3），人散了又自己立起来、幕拉开 → 群舞（qun1，十四件裙子扫台）→ 第四幕 没有线了，又快又乱（qun2、die1、duan1）
##   → 落幕（luo1）：把线系回手腕，又被吊回去当一件裙子。
## 死了重来：不再从头看开场，她站在那儿，见面一礼就打。
## 打人的规矩和她手里的刃一样：金的架得住，红的要闪；裙子只扫到腰，跳得过去；每一下来之前至少亮半秒；两下之间隔半秒多。
## 时间都用“格”（60 格一秒）；c 是她这段动作放到第几格。

const PX_PER_M: float = 34.285714
const GOLD: Color = Color(1.0, 0.86, 0.44)
const RED: Color = Color(0.88, 0.34, 0.30)
const WIND: float = 34.0                     # 裙子冲过来之前亮多久
const RUSH: float = 0.33                     # 冲过来一格走多少米
const LET_GO: float = 40.0                   # 提着它走的那段动作（zhi1），第几格往下劈、放它出去
const COVER: float = 64.0                    # 她瘫着，离起来还剩这么多格的时候，舞伴冲过来护她
const SKIRT: float = 1.25                    # 裙摆扫到多高
const HALF: float = 0.58                     # 裙摆半宽
const LAMP_X: float = -6.28
const FAR_K: float = 5.0                     # 灯到幕是灯到她的几倍：影子放大这么多
const ROWS: String = "FAGBCDJEK"             # 群舞时从左到右九列各是哪件
const DROPS: Array = [[202.0, 1], [232.0, 0], [262.0, 1]]        # 落下来的那三拍：第几格砸到地上、单数列还是双数列
const SLAM: float = 314.0
const BITE: float = 60.0                     # 影子剪刀在第几格合上（ying1）
const LUNGE: float = 0.35                    # 剪影子的时候她只往前探这么几成：她动一步，影子动五步
const WICK: float = 128.0                    # 行完礼，第几格剪灭灯芯（li3）
const HOOK: float = 2.0                      # 她混在裙子里吊着的那个位置：开场从这儿下来，落幕又回到这儿
const LINE_UP: Array = [["B", -1.53, 4.7, 4.45], ["C", 0.55, 4.7, 4.20], ["D", 4.6, 4.7, 4.35], ["A", -3.9, 3.2, 4.8], ["E", -6.04, 4.8, 4.04]]      # 她两边那几件：x、往里多深、颈口多高
const FIRST: Dictionary = {2: "wu1", 3: "chong2", 4: "qun2"}      # 每一幕的头一招：先亮这一幕新添的本事
const CLOSE_AT: float = 80.0                 # 落幕：她吊好以后再过几格合幕

static var met: bool = false                 # 这一回开游戏以后见过她没有

var room: Node3D
var foe: Node2D
var cue: String = "wait"                     # wait 等人 / open 开场 / bow 见面礼 / fight 打 / apart 剪线前先退开 / cut1 cut2 cut3 剪线 / run 拽幕 / dark 黑 / shadow 影子 / again 影子重新行礼 / lights 灯亮 / crowd 群舞 / fall 落幕 / end
var t: float = 0.0                           # 这一段过了几格
var mate: Dictionary = {}                    # 飞着的那件裙子（见 _mate_step）
var _beckon: float = 0.0                     # 等她站定了好叫它冲，等了多久了
var echoes: int = 0                          # 它冲过几回了
var snip: int = 0                            # 影子剪到第几下
var dance_cd: float = 0.0                    # 再过多久才能又搂一件下来跳
var danced: bool = false

var _goal: Dictionary = {}                   # 裙子要去哪：字母 → [x, 深, 高, 多快]
var _fade: Dictionary = {}                   # 灯要变到多亮：名字 → [到多少, 一秒变多少]
var _spot_w: float = 0.0
var _seen: Dictionary = {}                   # 这一段里已经做过的事
var _gone: Dictionary = {}                   # 已经了结的那几下
var _no: int = 0
var _s: float = 1.0                          # 拽幕往哪边跑
var _x: float = 0.0
var _mark: Vector2 = Vector2.ZERO            # 影子剪刀合在台上哪儿（米）
var _act: int = 1                            # 正要剪的是第几根
var _first: String = ""                      # 这一幕的头一招还没出


func begin() -> void:
	if met:
		foe.stand_at(2.6, -1)
		return
	foe._go("kai1", "wait", 0.0)
	foe.held = true
	foe.stand_at(HOOK, -1, 4.2)
	room.house = 0.17
	room.her = 0.20
	room.glass = 0.7
	for q: Array in LINE_UP:
		room.gowns[q[0]].put(q[1], q[2], q[3])


## 直接从第 n 幕打起（自检和录片用；游戏里不叫它）。
func jump(n: int) -> void:
	met = true
	_fade.clear()
	_goal.clear()
	mate = {}
	foe.held = false
	foe.bare = false
	foe.enter(n)
	foe.hp = foe.max_hp * (1.0 if n == 1 else float(foe.fight["acts"][n - 2]))
	foe.stand_at(2.4, -1)
	room.house = 0.42 if n == 3 else (0.85 if n == 4 else 1.0)
	room.front_light = 0.72 if n == 3 else 0.0
	room.her = 0.85 if n == 3 else 1.0
	room.glass = 0.6 if n == 4 else 0.0
	room.lamp = 0.0
	room.curtain_root = room.WING
	room.curtain_edge = -room.WING if n == 3 else room.WING
	for k: String in room.gowns:
		room.send_home(k)
		room.gowns[k].visible = n != 3
	danced = false
	if n == 4:
		_after_crowd()
	_fight()


func hero_x() -> float:
	return (foe.player.position.x - foe.X0_PX) / PX_PER_M - 9.4 if foe.player != null else 0.0


# ---------------- 每一格 ----------------

func _physics_process(delta: float) -> void:
	if foe == null or foe.passive or foe.clip.is_empty():
		return
	var r: float = delta * 60.0
	t += r
	dance_cd = maxf(dance_cd - r, 0.0)
	_lights(delta)
	for n: String in _goal:
		var q: Array = _goal[n]
		var g: Node3D = room.gowns[n]
		g.at = g.at.lerp(Vector3(q[0], q[1], q[2]), 1.0 - pow(1.0 - float(q[3]), r))
	var c: float = foe.tf
	match cue:
		"wait":
			_wait(r)
		"open":
			_open(c)
		"apart":
			if c >= float(foe.clip["flow"]["link"]):
				_snip()
		"cut1":
			_cut1(c)
		"cut2":
			_cut2(c)
		"run":
			_run()
		"dark":
			_dark()
		"shadow":
			_shadow(r)
		"again":
			_again(c)
		"lights":
			_lights_up()
		"cut3":
			_cut3(c)
		"fight":
			if foe.phase == 4:
				_adrift(r)
		"crowd":
			_crowd(c)
		"fall":
			_falling(c)
		"end":
			_hang()
	if not mate.is_empty():
		_mate_step(r)


func _to(what: String, v: float, sec: float) -> void:
	_fade[what] = [v, absf(v - float(room.get(what))) / maxf(sec, 0.02)]


func _lights(delta: float) -> void:
	for k: String in _fade.keys():
		var q: Array = _fade[k]
		var v: float = move_toward(float(room.get(k)), float(q[0]), float(q[1]) * delta)
		room.set(k, v)
		if v == float(q[0]):
			_fade.erase(k)
	var s: Vector4 = room.spot
	s.w = lerpf(s.w, _spot_w, 1.0 - exp(-delta * 4.0))
	s.x = lerpf(s.x, foe.shown_x(), 1.0 - exp(-delta * 9.0)) if s.w > 0.02 else foe.shown_x()
	s.y = foe.depth
	s.z = 1.7
	room.spot = s


func _new(what: String) -> void:
	cue = what
	t = 0.0
	_seen.clear()


func _once(what: String) -> bool:
	if _seen.has(what):
		return false
	_seen[what] = true
	return true


## 全台的裙子一起一颤（线绷了一下、断了一根）。
func _tug(up: float) -> void:
	for n: String in room.gowns:
		var g: Node3D = room.gowns[n]
		g.at.z += up
		g._lag_v += Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * 2.4
		if not _goal.has(n):
			_goal[n] = [g.at.x, g.at.y, g.at.z - up, 0.10]


func _send(n: String, x: float, deep: float, z: float, k: float = 0.06) -> void:
	_goal[n] = [x, deep, z, k]


## 回老地方，再高 lift 米。
func _home(n: String, lift: float = 0.0, k: float = 0.04) -> void:
	var h: Array = room.HOME[n]
	var g: Node3D = room.gowns[n]
	var q: float = minf((16.0 + room.WALL - 1.0) / (16.0 + float(h[1])), 1.0)
	_goal[n] = [float(h[0]) * q, (16.0 + float(h[1])) * q - 16.0, 1.055 + (float(h[2]) + lift - 1.055) * q, k]
	g.yaw = lerpf(g.yaw, float(h[4]), 0.2)
	g.far = 1.0 / q
	g.flare = 0.0
	g.glow = 0.0
	g.fwd = 0.0


# ---------------- 开场 ----------------

func _wait(_r: float) -> void:
	if foe.held:                                   # 当一件裙子：慢慢晃
		foe.tf = 32.0 - 32.0 * cos(t * 0.040)
	if foe.player == null or foe.player.is_dead():
		return
	if absf(hero_x() - foe.shown_x()) < (6.4 if foe.held else 5.0):
		poke()


## 有人来了。
func poke() -> void:
	if cue != "wait":
		return
	foe.risen.emit()
	if foe.held:
		_new("open")
		foe.perform("kai1", 0.0, false, foe.tf)
	else:
		_new("bow")
		foe.perform("li1", 10.0, true)


func _open(c: float) -> void:
	foe.depth = 4.2 * (1.0 - smoothstep(282.0, 352.0, c))
	foe.bare = c >= 402.0
	if c >= 71.0 and _once("tug"):
		_tug(0.16)
	if c >= 84.0 and _once("dim"):
		_to("house", 0.09, 1.2)
		_to("glass", 0.45, 1.2)
		_to("her", 0.34, 1.0)
	if c >= 236.0 and _once("face"):
		_spot_w = 1.15
	if c >= 288.0 and _once("up"):
		for n: String in room.gowns:
			_home(n, 1.5 if room.NEAR_FIVE.contains(n) else 0.0, 0.035)
	if c >= 404.0 and _once("day"):
		_to("house", 1.0, 1.5)
		_to("her", 1.0, 1.5)
		_to("glass", 0.0, 1.5)
		_spot_w = 0.5
	if c >= 484.0:
		_spot_w = 0.0
	if c < 288.0:
		room.want_view = Vector3(14.5, lerpf(hero_x(), foe.shown_x(), 0.6), 1.6)
	elif c < 440.0:
		room.want_view = Vector3(11.4, lerpf(hero_x(), foe.shown_x(), 0.62), 2.4)
	else:
		room.want_view = Vector3.ZERO


func _fight() -> void:
	_new("fight")
	room.want_view = Vector3.ZERO
	foe._idle()
	foe.mind.fresh(24.0)
	_first = str(FIRST.get(foe.phase, ""))
	if _first != "" and foe.player != null and not foe.player.is_dead() and foe.mind.fits(_first, foe.ahead()):
		foe.mind.left = 3
		foe.mind._start(_first)                    # 不等，行完礼顺势就起手


## 她演完了一段（tailor.gd 叫）。返回 true = 接下来这里安排了。
func done(m: String) -> bool:
	match m:
		"kai1", "li1":
			met = true
			_fight()
		"xian1":
			foe.enter(2)
			danced = false
			foe.perform("li1", 12.0, true)
		"mu1":
			_new("run")
			foe.perform("pao1", 4.0)
			foe.loose_x = true
		"ying1":
			_next_snip()
		"li3":
			room.shadow(false)
			_new("lights")
			foe.perform("ying1", 6.0)
			foe.held = true
		"jinjin3":
			foe.enter(4)
			_new("crowd")
			_form_up()
			foe.perform("qun1", 9.0)
		"qun1":
			_after_crowd()
			_fight()
		_:
			return false
	return true


## 血掉到坎上了：n = 刚打完第几幕。人贴着她的时候，她先吃痛退开一步再剪，别让人挡在身上。
func cut(n: int) -> void:
	_send_mate_home()
	_gone.clear()
	_act = n
	var turned: bool = foe._turned()
	var d: float = foe.ahead() * (-1.0 if turned else 1.0)
	if absf(d) < 2.6 and foe.player != null:
		var back: bool = d >= 0.0
		var m: String = str(foe.mind.T["hop" if back else "flee"])
		var clear: float = foe.room(-1 if back != turned else 1)
		if clear > 1.6 and (back or m != str(foe.mind.T["hop"])):
			_new("apart")
			foe.perform(m, 5.0)
			return
		foe.player._push_v = signf(foe.player.position.x - foe.px) * 230.0        # 她背后没地方了：线一绷，把人往外推两米
	_snip()


## 剪。
func _snip() -> void:
	match _act:
		1:
			_new("cut1")
			foe.perform("xian1", 8.0)
		2:
			_new("cut2")
			foe.perform("mu1", 8.0)
			_s = float(foe.facing)                 # 她可能正背着身：perform 会先把左右翻过来，翻完了才知道往哪边跑
		3:
			_new("cut3")
			foe.perform("jinjin3", 8.0)


# ---------------- 剪腰线 ----------------

func _cut1(c: float) -> void:
	if foe.clip["name"] != "xian1":                # 剪完了，重新行礼
		return
	if c >= 34.0 and _once("dim"):
		_to("house", 0.42, 0.45)
		_to("glass", 1.0, 0.45)
		_spot_w = 0.8
	room.want_view = Vector3(9.4, lerpf(foe.shown_x(), hero_x(), 0.25), 2.6) if c < 96.0 else Vector3.ZERO
	if c >= 70.0 and _once("snap"):
		_tug(-0.34)
		foe._fxq("snip", -0.2, 1.7)
	if c >= 88.0 and _once("day"):
		_to("house", 1.0, 0.8)
		_to("glass", 0.0, 0.8)
		_spot_w = 0.0


# ---------------- 剪左腕、拽幕、影子 ----------------

func _cut2(c: float) -> void:
	room.curtain_root = -_s * room.WING
	if c < 76.0:
		room.curtain_edge = room.curtain_root
		room.want_view = Vector3(9.8, lerpf(foe.shown_x(), hero_x(), 0.25), 2.4)
	else:
		room.want_view = Vector3(15.5, foe.shown_x() * 0.4, 2.0)
	if c >= 30.0 and _once("dim"):
		_to("house", 0.42, 0.45)
		_to("glass", 1.0, 0.45)
		_spot_w = 0.8
	if c >= 70.0 and _once("snap"):
		_tug(-0.34)
		foe._fxq("snip", 0.1, 3.0)
		_to("house", 0.75, 0.8)
		_spot_w = 0.0
	foe.depth = 0.9 * smoothstep(100.0, 148.0, c)
	if c >= 76.0:                                  # 幕从她背后的边上自己滑过来，凑到她手里
		var u: float = smoothstep(76.0, 128.0, c)
		room.curtain_edge = lerpf(room.curtain_root + _s * 0.1, _hand_x(), u * u)
		room.curtain_pull = 0.35 * sin(u * PI)


## 她攥幕的那只手在哪（米）。
func _hand_x() -> float:
	var p: RefCounted = room.crane_view.pose
	if p == null:
		return foe.shown_x()
	var h: Vector3 = p.gp[p.hand[1]]
	room.curtain_hand = clampf(h.y, 0.6, 3.2)
	return foe.shown_x() + float(foe.facing) * h.x


func _run() -> void:
	room.want_view = Vector3(17.6, foe.shown_x() * 0.15, 2.0)
	room.curtain_edge = _hand_x()
	room.curtain_pull = minf(room.curtain_pull + 0.05, 0.9)
	var at: float = foe.shown_x() * _s
	if at > -1.0 and _once("dim"):
		_to("house", 0.05, 1.0)
		_to("glass", 0.0, 1.0)
		_to("her", 0.05, 0.9)
	if at > room.WING + 0.6:
		room.curtain_edge = _s * room.WING
		room.jolt_curtain(_s * 5.0)
		_new("dark")
		snip = 0


func _dark() -> void:
	room.curtain_pull = move_toward(room.curtain_pull, 0.0, 0.03)
	room.want_view = Vector3(18.8, -0.4, 4.0)
	if _once("sit"):
		foe.perform("ying1", 0.0)
		foe.held = true
		foe.stand_at(-6.0, 1, -2.95, -1.0)
		for n: String in room.gowns:                # 幕挡着的时候，把裙子放低，留着后面用
			room.gowns[n].visible = false
	if t > 34.0 and _once("lit"):
		_to("lamp", 1.0, 0.35)
		_to("her", 0.12, 0.3)
	if t > 34.0:
		_aim(0.25)
		room.shadow(true)
	if t > 84.0:
		_new("shadow")
		foe.held = false
		foe.pace_k = 1.0


## 影子剪一下：她挪到哪儿，影子的剪口才对着人。离灯近，她挪一点影子走五倍。
func _aim(k: float) -> void:
	var hx: float = clampf(hero_x(), -7.4, 7.4)
	var wall: float = hx * 17.5 / 16.0                     # 人后面那块幕
	foe.facing = 1                                         # 人就坐在台子后头，只朝台上剪；影子从左边伸过来
	var f: float = 1.0
	var arm: float = clampf((wall - LAMP_X) / FAR_K + 0.07, 0.60, 1.95)      # 剪口离她的胯多远：影子的身子还要留在画面里
	foe._k = LUNGE
	foe.loose_x = true
	var go: float = f * (foe._root(BITE) - foe._root(foe.tf)) * LUNGE            # 合上那一刻她已经往前探了一步，先让出来
	var want: float = LAMP_X + (wall - LAMP_X) / FAR_K - f * arm - go
	_x = want if k >= 1.0 else lerpf(foe.shown_x(), want, k)
	foe.stand_at(_x, foe.facing, -2.95, -1.0)
	_mark = Vector2(_cast(_x + go + f * arm), 0.95)                     # 金点亮在影子真会合上的地方


func _shadow(_r: float) -> void:
	room.want_view = Vector3(18.8, -0.4, 4.0)
	if foe.tf < 38.0:
		_aim(0.11)
	room.shadow(true)


func _next_snip() -> void:
	snip += 1
	if snip < 3:
		foe.perform("ying1", 6.0)
		foe.pace_k = [1.0, 1.18, 1.42][snip]
		return
	_new("again")                                      # 剪完三下，忘了人，重新行礼；这回看幕上那个大影子行
	_x = foe.shown_x()
	foe.pace_k = 1.0
	foe.perform("li3", 8.0)


func _again(c: float) -> void:
	room.want_view = Vector3(18.8, -0.4, 4.0)
	if c < 42.0:                                       # 往台里让 0.7 米：影子整个人都落在幕上，灯正好在她手边
		foe.loose_x = true
		foe.stand_at(lerpf(_x, LAMP_X + 0.53, smoothstep(4.0, 42.0, c)), 1, -2.95, -1.0)
	room.shadow(true)
	if c >= WICK and _once("wick"):                    # 灯芯也剪了
		foe._fxq("snip", -0.53, 1.30)
		_to("lamp", 0.0, 0.12)
		_to("her", 0.03, 0.12)


func _lights_up() -> void:
	room.want_view = Vector3.ZERO if t > 18.0 else Vector3(15.0, hero_x() * 0.6, 3.0)
	if t > 12.0 and _once("stand"):
		var hx: float = hero_x()
		var side: float = 1.0 if hx < 0.0 else -1.0
		foe.enter(3)
		foe.stand_at(clampf(hx + side * 4.6, -6.6, 6.6), -int(side))
		foe._idle()
		foe.state = "turn"
		foe.bare = false
	if t > 18.0 and _once("up"):
		_to("front_light", 0.72, 0.6)
		_to("house", 0.42, 0.6)
		_to("her", 0.85, 0.6)
	if t > 70.0:
		_fight()


# ---------------- 最后一根线 ----------------

func _cut3(c: float) -> void:
	var back: float = -signf(room.curtain_edge - room.curtain_root)
	if c >= 14.0 and _once("dim"):
		_to("house", 0.09, 0.7)
		_to("front_light", 0.30, 0.7)
		_to("her", 0.5, 0.7)
		_spot_w = 1.1
		for n: String in room.gowns:                # 幕后头先摆好，等着拉开
			var g: Node3D = room.gowns[n]
			g.visible = true
			_goal.erase(n)
			room.send_home(n, -0.5 if room.NEAR_FIVE.contains(n) else 0.0)
	room.want_view = Vector3(9.2, lerpf(foe.shown_x(), hero_x(), 0.2), 1.6) if c < 150.0 else Vector3(14.5, foe.shown_x() * 0.6, 1.2)
	if c >= 112.0 and _once("snap"):
		foe._fxq("snip", 0.4, 2.2)
		_to("wheel_speed", 0.0, 0.5)
		_to("front_light", 0.10, 0.5)
		_tug(-0.4)
	if c >= 150.0:
		var u: float = smoothstep(150.0, 208.0, c)
		if _once("open"):
			_x = room.curtain_edge
			_to("glass", 1.0, 1.2)
		room.curtain_edge = lerpf(_x, room.curtain_root, u)
		room.curtain_pull = -0.4 * sin(u * PI)
		if back == 0.0 or u >= 1.0:
			room.curtain_edge = room.curtain_root
			room.curtain_pull = 0.0
	if c >= 224.0 and _once("wake"):
		_to("house", 0.62, 1.4)
		_to("her", 0.9, 1.2)
		_to("wheel_speed", 11.0, 2.0)
		_spot_w = 0.55


# ---------------- 群舞 ----------------

## 开跳前：九列各在头顶上等着，两件打头的在她背后。
func _form_up() -> void:
	_s = float(foe.facing)
	_x = foe.shown_x()
	for i: int in range(ROWS.length()):
		var n: String = ROWS[i]
		var g: Node3D = room.gowns[n]
		g.size = 0.9
		g.far = 1.0
		_send(n, -7.2 + 1.8 * i, 0.55 + 0.5 * float(i % 2), 5.0 + 0.4 * sin(i * 2.1), 0.07)
	var k: int = 0
	for n: String in "HILMN":
		var g: Node3D = room.gowns[n]
		g.size = 0.9
		g.far = 1.0
		g.put(_x - _s * (2.4 + 1.1 * k), [0.35, 1.5, 2.3, 1.9, 2.7][k], 7.5)
		_send(n, _x - _s * (2.2 + 1.0 * k), [0.35, 1.5, 2.3, 1.9, 2.7][k], 2.3, 0.08)
		k += 1


## 打头那件（和跟着它的四件）第 c 格走到哪儿：先从她那头扫到台边，再扫回来。
func _wave_x(c: float) -> float:
	var from: float = _x - _s * 2.2
	var far: float = _s * 9.4
	if c < 66.0:
		return from - _s * 0.9 * smoothstep(40.0, 66.0, c)
	if c < 128.0:
		return from + _s * maxf(c - 66.0, 0.0) * RUSH - _s * 0.9
	return far - _s * maxf(c - 128.0, 0.0) * RUSH


func _crowd(c: float) -> void:
	room.want_view = Vector3(18.8, 0.0, 2.2)
	foe.pace_k = 0.82 if c > 184.0 and c < 280.0 else 1.0       # 三拍落得太密，人架一刀来不及再架，拉开一点
	foe.bare = c > SLAM + 10.0
	var spin: float = 5.0 + 9.0 * smoothstep(60.0, 90.0, c)
	var k: int = 0
	for n: String in "HILMN":
		var g: Node3D = room.gowns[n]
		if c > 60.0:
			_goal.erase(n)
		if c > 60.0 and c < 186.0:
			g.at.x = _wave_x(c - 3.0 * k) - (0.0 if k == 0 else _s * 1.1 * k * (1.0 if c < 128.0 else -1.0))
			g.at.z = lerpf(g.at.z, 2.30 + 0.12 * sin(c * 0.09 + k), 0.2)
		elif c >= 186.0:
			g.at.z += 0.10
		g.yaw += spin * _s
		g.flare = lerpf(g.flare, 0.85 if c > 62.0 and c < 186.0 else 0.25, 0.10)
		g.glow = 0.0
		k += 1
	var lead: Node3D = room.gowns["H"]
	lead.glow = _swell(c, 40.0, 66.0, 112.0) + _swell(c, 104.0, 128.0, 172.0)
	for i: int in range(ROWS.length()):
		var g: Node3D = room.gowns[ROWS[i]]
		g.yaw += (3.0 + float(i % 3)) * (1.0 if i % 2 == 0 else -1.0)
		var glow: float = 0.0
		var open: float = 0.25
		if c > 176.0 and c < SLAM + 60.0:
			_goal.erase(ROWS[i])
			var z: float = 5.0
			for q: Array in DROPS:
				if i % 2 == int(q[1]):
					var at: float = float(q[0])
					if c > at - 34.0 and c < at + 40.0:
						z = _drop_z(c - at)
						glow = maxf(glow, _swell(c, at - 34.0, at, at + 6.0))
						open = 0.25 + 0.75 * _swell(c, at - 8.0, at + 2.0, at + 34.0)
			if c > 276.0:
				z = 5.0 - 2.7 * smoothstep(296.0, SLAM, c) if c < SLAM else 2.3
				glow = _swell(c, 280.0, SLAM, SLAM + 10.0)
				open = 0.25 + 0.75 * smoothstep(300.0, SLAM + 4.0, c)
				g.yaw += 13.0 * _swell(c, 300.0, SLAM + 4.0, SLAM + 50.0)
			g.at.z = lerpf(g.at.z, z, 0.55)
			g.at.y = lerpf(g.at.y, 0.45, 0.1)
		g.glow = glow
		g.flare = lerpf(g.flare, open, 0.25)
		g.mat.set_shader_parameter("glow_col", Vector3(1.0, 0.72, 0.18) if c < 272.0 else Vector3(0.95, 0.20, 0.14))
	if c >= 40.0 and _once("light"):
		_to("house", 0.80, 1.0)


## 亮起来又灭下去：a 开始、b 最亮、d 灭完。
func _swell(c: float, a: float, b: float, d: float) -> float:
	return smoothstep(a, b, c) * (1.0 - smoothstep(b, d, c)) if c > a and c < d else 0.0


## 头顶上落下来的那件第几格多高：先往上一提，再砸下来，在地上摊一会儿，收上去。
func _drop_z(u: float) -> float:
	if u < -10.0:
		return 5.0 + 0.35 * smoothstep(-26.0, -10.0, u)
	if u < 0.0:
		var k: float = (u + 10.0) / 10.0
		return 5.35 - 3.75 * k * k
	if u < 14.0:
		return 1.6
	return 1.6 + 3.4 * smoothstep(14.0, 38.0, u)


## 群舞完了：裙子退到后面，矮矮地围着，跟着她转。
func _after_crowd() -> void:
	danced = false
	_to("house", 0.85, 1.0)
	_to("glass", 0.6, 1.0)
	_spot_w = 0.0
	var i: int = 0
	for n: String in room.gowns:
		var g: Node3D = room.gowns[n]
		g.glow = 0.0
		g.mat.set_shader_parameter("glow_col", Vector3(1.0, 0.72, 0.18))
		_send(n, -7.8 + 15.6 * float((i * 5) % 14) / 13.0, 1.9 + 0.55 * float(i % 4), 2.55 + 0.5 * float((i * 3) % 4), 0.03)
		i += 1


## 第四幕打着的时候，裙子没停过：各自慢慢转圈，走小小的一圈再走回来，像没有人搂着也还在跳。
func _adrift(r: float) -> void:
	var i: int = 0
	for n: String in room.gowns:
		i += 1
		if not mate.is_empty() and str(mate["n"]) == n:
			continue
		var g: Node3D = room.gowns[n]
		var turn: float = 1.0 if i % 2 == 0 else -1.0
		var u: float = t * 0.0131 * turn + float(i) * 1.7        # 一圈八秒：两小节
		var beat: float = 0.5 + 0.5 * sin(t * TAU / 120.0 + float(i % 3) * TAU / 3.0)      # 三拍子，三组轮着提
		g.yaw += turn * (1.5 + 1.1 * beat) * r
		g.flare = lerpf(g.flare, 0.26 + 0.22 * beat, 0.05)
		g.far = 1.9                                               # 退到雾里去，别和打架的两个人粘在一起
		g.fwd = lerpf(g.fwd, 5.0 * sin(u), 0.05)
		_goal[n] = [-7.8 + 15.6 * float((i * 5 - 5) % 14) / 13.0 + 0.55 * cos(u), 2.2 + 0.55 * float((i - 1) % 4) + 0.35 * sin(u), 2.6 + 0.5 * float((i * 3 - 3) % 4) + 0.10 * beat, 0.05]


# ---------------- 落幕 ----------------

func fall() -> void:
	_send_mate_home()
	_new("fall")
	_x = foe.shown_x()
	_to("house", 0.16, 1.6)
	_to("glass", 0.5, 1.6)
	_to("wheel_speed", 1.5, 2.0)
	_spot_w = 0.9
	var i: int = 0
	for n: String in room.gowns:                       # 她一停，裙子全垂下来
		var g: Node3D = room.gowns[n]
		_goal[n] = [g.at.x, g.at.y, 1.35 if n in room.NEAR_FIVE else g.at.z, 0.05]
		i += 1


func _falling(c: float) -> void:
	room.want_view = Vector3(9.4, foe.shown_x(), 1.0) if c < 420.0 else Vector3(14.0, foe.shown_x() * 0.6, 0.8)
	for n: String in room.NEAR_FIVE:
		var g: Node3D = room.gowns[n]
		g.flare = lerpf(g.flare, 0.5 if c < 400.0 else 0.0, 0.05)
		g.fwd = lerpf(g.fwd, 13.0 * (1.0 if n in "BD" else -1.0) if c < 400.0 else 0.0, 0.04)
	if c >= 430.0:                                     # 线把她提回开场吊着的那个钩子上
		foe.stand_at(lerpf(_x, HOOK, smoothstep(430.0, 556.0, c)), foe.facing, 4.2 * smoothstep(430.0, 540.0, c))
	if c >= 404.0 and _once("up"):
		for n: String in room.gowns:
			_home(n, 0.0, 0.03)
			room.gowns[n].size = lerpf(room.gowns[n].size, float(room.HOME[n][3]), 0.5)
		for q: Array in LINE_UP:
			_send(q[0], q[1], q[2], q[3], 0.03)
		_to("wheel_speed", 0.0, 2.5)
	if c >= 470.0 and _once("dark"):
		_spot_w = 0.0
		_to("her", 0.34, 1.6)
		_to("house", 0.15, 1.6)
	if foe.state == "gone":
		_new("end")
		_x = foe.shown_x()


## 她又是一件裙子了：吊着轻轻晃。过一会儿两边的幕慢慢合上，台上只剩主角和裁衣台上那盏小灯。
func _hang() -> void:
	room.want_view = Vector3(15.0, lerpf(hero_x(), HOOK, 0.6), 0.8) if t < CLOSE_AT + 30.0 else Vector3(18.8, -0.4, 0.7)
	foe.px = foe._m2px(_x + 0.07 * sin(t * 0.034) * smoothstep(0.0, 40.0, t))
	if t < CLOSE_AT or t > CLOSE_AT + 150.0:
		return
	var u: float = smoothstep(CLOSE_AT, CLOSE_AT + 140.0, t)
	room.curtain_root = room.WING
	room.curtain_edge = lerpf(room.WING, -0.3, u)
	room.curtain_edge_b = lerpf(-room.WING, 0.3, u)
	room.curtain_pull = 0.0
	if u < 0.9:
		room.curtain_puff = 0.75 * sin(PI * u)                # 上头先走，底下拖在后面
	if _once("last"):
		_to("house", 0.09, 2.2)
		_to("glass", 0.0, 2.0)
		_to("front_light", 0.16, 1.6)
		_to("lamp", 0.30, 2.4)


# ---------------- 飞着的那件裙子 ----------------
## mate：n 哪一件，mode 现在在干嘛，t 这样多久了，x 在哪，no 第几回冲。
##   hold 她搂着（画在她那边）→ wait 在人的另一边转着 → wind 亮起来 → rush 冲过去 → wait …；knock 被架开弹回去；called 她叫它回来；held 她托着；home 回老地方

func _take(n: String) -> void:
	mate = {"n": n, "mode": "hold", "t": 0.0, "x": foe.shown_x(), "no": 0, "rest": 0.0, "side": 1.0, "dir": 1.0, "len": 0.0, "lead": -1.0}
	_goal.erase(n)
	room.gowns[n].visible = false
	echoes = 0


func _mode(m: String) -> void:
	mate["mode"] = m
	mate["t"] = 0.0


func _mate_step(r: float) -> void:
	var g: Node3D = room.gowns[mate["n"]]
	mate["t"] = float(mate["t"]) + r
	mate["rest"] = maxf(float(mate["rest"]) - r, 0.0)
	if float(mate["lead"]) >= 0.0:
		mate["lead"] = float(mate["lead"]) + r * (LET_GO / WIND if mate["mode"] == "wind" else 1.0)
	var u: float = mate["t"]
	var hx: float = hero_x()
	g.glow = 0.0
	match str(mate["mode"]):
		"hold":
			if foe.clip["name"] != "wu1" or foe.tf >= 190.0:      # 松手了（或者半路被打断）：从她手里飞出去，换成台上的那件
				var q: Array = _lent_at(190.0)
				g.visible = true
				g.size = 0.86
				g.far = 1.0
				g.put(foe.shown_x() + float(foe.facing) * float(q[0]), 0.15, float(q[2]))
				g.yaw = float(q[3])
				g.flare = float(q[6])
				g._was = Vector3.INF
				mate["x"] = g.at.x
				mate["rest"] = 50.0
				_mode("wait")
		"wait":
			var side: float = signf(hx - foe.shown_x()) if absf(hx - foe.shown_x()) > 0.6 else float(mate["side"])
			mate["side"] = side
			var want: float = clampf(hx + side * 3.4, -8.3, 8.3)
			g.at.x = lerpf(g.at.x, want, 0.045 * r)
			g.at.y = lerpf(g.at.y, 0.55 if absf(g.at.x - want) < 1.2 else 1.3, 0.08)
			g.at.z = lerpf(g.at.z, 2.30 + 0.06 * sin(u * 0.05), 0.12)
			g.yaw -= (3.0 + 6.0 * clampf(absf(g.at.x - want), 0.0, 1.0)) * r
			g.flare = lerpf(g.flare, 0.42, 0.05)
			# 她一串打完、退开的那一下，它从背后冲过来；冲完她再接着打。她瘫着，快起来的时候它也来护一下
			_beckon = _beckon + r if foe.state == "step" and _poised() else 0.0
			if (_beckon > 0.0 and (float(foe.clip.get("pace", 0.0)) == 0.0 or _beckon > 46.0)) or (_covers() and _poised()):
				_beckon = 0.0
				_mode("wind")
				mate["lead"] = 0.0
				mate["no"] = _no + 1
				_no += 1
				mate["dir"] = -side
				mate["x"] = g.at.x
				foe.mind.calm = maxf(foe.mind.calm, WIND + absf(hx - g.at.x) / RUSH + 34.0)
		"wind":
			var k: float = smoothstep(0.0, WIND, u)
			g.at.x = lerpf(g.at.x, float(mate["x"]) - float(mate["dir"]) * 0.5 * k, 0.3)
			g.at.y = lerpf(g.at.y, 0.30, 0.15)
			g.at.z = lerpf(g.at.z, 2.42, 0.15)
			g.yaw -= (6.0 + 12.0 * k) * r
			g.flare = lerpf(g.flare, 0.90, 0.10)
			g.glow = k
			if u >= WIND:
				mate["x"] = g.at.x
				mate["len"] = clampf(absf(hx - g.at.x) + 3.2, 4.0, 12.0) / RUSH
				_mode("rush")
		"rush":
			g.at.x = float(mate["x"]) + float(mate["dir"]) * RUSH * u
			g.at.z = lerpf(g.at.z, 2.24, 0.3)
			g.yaw -= 21.0 * r
			g.flare = 1.0
			g.glow = 1.0 - smoothstep(float(mate["len"]) * 0.5, float(mate["len"]), u)
			if u >= float(mate["len"]) or absf(g.at.x) > 8.6:
				echoes += 1
				mate["rest"] = 90.0
				_mode("wait")
		"knock":
			g.at.x -= float(mate["dir"]) * 0.22 * exp(-u / 16.0) * r
			g.at.z = 2.24 + 0.7 * sin(clampf(u / 40.0, 0.0, 1.0) * PI)
			g.yaw += 24.0 * exp(-u / 24.0) * r
			g.fwd = 22.0 * float(mate["dir"]) * exp(-u / 18.0)
			g.flare = lerpf(g.flare, 0.35, 0.08)
			if u >= 44.0:
				g.fwd = 0.0
				mate["rest"] = 80.0
				_mode("wait")
		"called":
			var to: Array = _lent_at(foe.tf)
			var a: float = clampf(1.0 - (18.0 - foe.tf) / 18.0, 0.0, 1.0)
			g.at = g.at.lerp(Vector3(foe.shown_x() + float(foe.facing) * float(to[0]), 0.1, float(to[2])), a * a)
			g.yaw += 18.0 * r
			g.flare = lerpf(g.flare, 0.4, 0.1)
			if foe.clip["name"] != "wu3":
				_send_mate_home()
			elif foe.tf >= 18.0:
				g.visible = false
				_mode("held")
		"held":
			if foe.clip["name"] != "wu3" or foe.tf >= 178.0:
				_send_mate_home()


## 它在人背后站好了，歇够了，随时能冲。
func _poised() -> bool:
	if mate.is_empty() or str(mate["mode"]) != "wait" or float(mate["rest"]) > 0.0 or foe.player == null or foe.player.is_dead():
		return false
	var hx: float = hero_x()
	var want: float = clampf(hx + float(mate["side"]) * 3.4, -8.3, 8.3)
	return absf(room.gowns[mate["n"]].at.x - want) < 0.9 and absf(want - hx) > 1.8


## 她瘫着，再过一秒就要起来了。早了不算：架开三次换来的那几刀，得让人砍踏实。
func _covers() -> bool:
	return foe.state == "tan" and foe.tf > float(foe.clip["n"]) - COVER and foe.tf < float(foe.clip["n"]) - COVER + 12.0


## 要叫它冲了、正提着它走：她先站定。
func beckons() -> bool:
	return _beckon > 0.0 or (not mate.is_empty() and float(mate["lead"]) >= 0.0 and float(mate["lead"]) < 80.0)


## 她往后跃开了：这一串先不接，把人留给舞伴。
func lets_go() -> bool:
	return cue == "fight" and _poised()


## 动作表里，她搂着的那件第 c 格在哪。
func _lent_at(c: float) -> Array:
	var list: Array = foe.Data.J["clips"]["wu1" if str(mate["mode"]) == "hold" else "wu3"]["gown"]
	return (list[clampi(int(c), 0, list.size() - 1)] as Array)[0]


## 舞伴回去：从台顶放下来，挂回老地方。
func _send_mate_home() -> void:
	if mate.is_empty():
		return
	var n: String = mate["n"]
	var g: Node3D = room.gowns[n]
	if foe.phase == 4:
		_send(n, clampf(g.at.x, -7.5, 7.5), 2.2, 2.7, 0.04)
	else:
		if not g.visible:
			g.put(g.at.x, 4.7, 9.5)
			g._was = Vector3.INF
		_home(n, 1.5, 0.04)
		room.gowns[n].size = 1.0
	g.visible = true
	g.glow = 0.0
	g.fwd = 0.0
	mate = {}
	dance_cd = 420.0


# ---------------- 和 tailor.gd、tailor_mind.gd、画面的接口 ----------------

## 这会儿最想出哪一招（空的 = 随她自己挑）。
func wants(d: float) -> String:
	if cue != "fight":
		return ""
	if _first != "" and foe.mind.fits(_first, d):
		return _first
	if foe.phase == 2 and echoes >= 3 and d > 0.8 and can("wu3"):
		return "wu3"
	return ""


## 要裙子陪着的招，这会儿行不行。
func can(m: String) -> bool:
	if cue != "fight":
		return false
	match m:
		"wu1":
			return foe.phase == 2 and mate.is_empty() and dance_cd <= 0.0
		"wu3":
			return foe.phase == 2 and not mate.is_empty() and str(mate["mode"]) == "wait" and echoes >= 2
		"qun2":
			return foe.phase == 4 and (mate.is_empty() or not str(mate["n"]) in "AC")
	return true


## 她出手了。
func struck(m: String) -> void:
	if m == _first:
		_first = ""
	if m == "wu1":
		danced = true
		_take("C")
	elif m == "wu3" and not mate.is_empty():
		_mode("called")
	elif m == "qun2":
		danced = true
		for n: String in "AC":
			room.gowns[n].visible = false
	if m != "qun2" and foe.phase == 4:
		for n: String in "AC":
			room.gowns[n].visible = true


## 动作表里写着的裙子这会儿画不画。
func lends() -> bool:
	match str(foe.clip["name"]):
		"wu1":
			return not mate.is_empty() and str(mate["mode"]) == "hold"
		"wu3":
			return not mate.is_empty() and str(mate["mode"]) == "held"
	return true


func lent(i: int) -> String:
	return "AC"[i] if foe.clip["name"] == "qun2" else "C"


## 裙子自己冲过来的那会儿，她提着它走：演到 zhi1 的第几格，没在提就是 -1。只给画面用，判定还当她站着。
func leading() -> float:
	if mate.is_empty() or foe.state != "step" or float(foe.clip.get("pace", 0.0)) != 0.0:
		return -1.0
	var f: float = mate["lead"]
	return f if f < float(foe.Data.J["clips"]["zhi1"]["n"]) - 1.0 else -1.0


## 这一格台上会伤人的框（裙子、影子）。
func blows() -> Array:
	var out: Array = _boxes(0.0).filter(func(b: Dictionary) -> bool: return not _gone.has(b["id"]))
	var p: Node2D = foe.player
	if p != null and p._dodge_t > p.perfect_window:
		for b: Dictionary in out:                    # 影穿的时候裙子正从身上过去：顺着它跑也算躲开了，出来不再挨这一下
			if (str(b["id"]).contains("mate") or str(b["id"]).contains("wave")) and (b["rect"] as Rect2).intersects(p.hurt_rect()):
				_gone[b["id"]] = true
	return out


## 再过 k 格，框在哪。假人也靠它往前看。
func _boxes(k: float) -> Array:
	var out: Array = []
	if not mate.is_empty():
		var u: float = float(mate["t"]) + k - (WIND if mate["mode"] == "wind" else 0.0)
		if (mate["mode"] == "wind" or mate["mode"] == "rush") and u >= 0.0 and (mate["mode"] == "wind" or u < float(mate["len"])):
			out.append(_box("mate-%d" % int(mate["no"]), float(mate["x"]) + float(mate["dir"]) * RUSH * u, HALF, 0.0, SKIRT, false))
	var c: float = foe.tf + k * foe.pace_k
	if cue == "shadow" and c >= 57.0 and c < 65.0:
		var f: float = float(foe.facing)
		var hip: float = foe.origin_x() + f * foe._root(c) * foe._k
		var a: float = _cast(hip + f * 0.40)                 # 两片刃从铆钉到尖
		var b: float = _cast(hip + f * 2.50)
		out.append(_box("shade-%d-%d" % [snip, _no], (a + b) * 0.5, absf(b - a) * 0.5, 0.25, 1.60, false))
	if cue == "crowd":
		if (c >= 66.0 and c < 126.0) or (c >= 128.0 and c < 184.0):
			out.append(_box("wave-%d" % int(c >= 127.0), _wave_x(c), HALF, 0.0, SKIRT, false))
		for q: Array in DROPS:
			var u: float = c - float(q[0])
			if u >= -2.5 and u < 4.0:
				for i: int in range(ROWS.length()):
					if i % 2 == int(q[1]):
						out.append(_box("drop-%d" % int(q[0]), -7.2 + 1.8 * i, HALF, 0.0, 1.9, false))
		if c >= SLAM and c < SLAM + 7.0:
			out.append(_box("slam", 0.0, 9.5, 0.0, 1.9, true))
	return out


## 她那边的一点（x），影子落到人站的那条线上是哪儿。
func _cast(x: float) -> float:
	return (LAMP_X + (x - LAMP_X) * FAR_K) * 16.0 / 17.5


func _box(id: String, x: float, half: float, z0: float, z1: float, red: bool) -> Dictionary:
	var p: Node2D = foe.player
	var from: float = foe._m2px(x)
	if p != null and (id.begins_with("shade") or id.begins_with("drop")):      # 影子和头顶落下来的，朝哪边都架得住
		from = p.position.x + float(p.facing) * 20.0
	return {"id": "caifeng-" + id, "rect": Rect2(foe._m2px(x - half), foe.ground_y - z1 * PX_PER_M, half * 2.0 * PX_PER_M, (z1 - z0) * PX_PER_M),
		"heavy": red, "grab": false, "dmg": 1, "from_x": from}


func _touching(grow: float) -> Dictionary:
	if foe.player == null:
		return {}
	for b: Dictionary in _boxes(0.0):
		if (b["rect"] as Rect2).grow(grow).intersects(foe.player.hurt_rect()):
			return b
	return {}


## 主角架住了一下：是不是台上的东西（不是她手里的刃）。
func parried(_by: Node) -> bool:
	var b: Dictionary = _touching(6.0)
	if b.is_empty():
		return false
	_gone[b["id"]] = true
	if str(b["id"]).contains("mate"):                 # 舞伴被架开：弹回去；冲过三回她就叫它回来
		echoes += 1
		_mode("knock")
	elif str(b["id"]).contains("shade"):
		foe.nudge = 1.0
	return true


func dodged() -> bool:
	var b: Dictionary = _touching(14.0)
	if b.is_empty():
		return false
	_gone[b["id"]] = true
	return true


## 假人用：往前看 far 格，头一个会碰到 me 的框：[还有几格, 红不红, 从哪边来]；没有就是空的。
func eta(me: Rect2, far: int = 60) -> Array:
	for k: int in range(far):
		for b: Dictionary in _boxes(float(k)):
			if not _gone.has(b["id"]) and (b["rect"] as Rect2).intersects(me):
				return [k, b["heavy"], b["from_x"]]
	return []


# ---------------- 预警 ----------------

## 画在台面上、人后头：影子剪口上的金点、头顶要落下来的地方。
func draw_over(n: Node2D) -> void:
	var ppm: float = room._ppm
	if cue == "shadow" and foe.tf > 34.0 and foe.tf < 58.0:
		var e: float = smoothstep(34.0, 46.0, foe.tf)
		_star(n, room.project(room.B(_mark.x, 0.0, _mark.y)), (0.20 + 0.40 * e) * ppm, GOLD, e)
	if cue == "crowd":
		for q: Array in DROPS:
			var u: float = foe.tf - float(q[0])
			if u > -36.0 and u < 0.0:
				for i: int in range(ROWS.length()):
					if i % 2 == int(q[1]):
						_ring(n, -7.2 + 1.8 * i, smoothstep(-36.0, -4.0, u), GOLD)
		if foe.tf > 280.0 and foe.tf < SLAM:
			for i: int in range(ROWS.length()):
				_ring(n, -7.2 + 1.8 * i, smoothstep(280.0, SLAM, foe.tf), RED)


func _star(n: Node2D, p: Vector2, r: float, col: Color, e: float) -> void:
	var c: Color = Color(col, clampf(e * 1.2, 0.0, 1.0))
	var w: float = maxf(0.018 * room._ppm, 1.4)
	n.draw_colored_polygon(PackedVector2Array([p + Vector2(-r, 0), p + Vector2(0, -w), p + Vector2(r, 0), p + Vector2(0, w)]), c)
	n.draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 0.7), p + Vector2(w, 0), p + Vector2(0, r * 0.7), p + Vector2(-w, 0)]), c)
	n.draw_circle(p, w * 1.6, c)


## 地上一圈越收越紧的光：落下来的裙子要砸在这儿。
func _ring(n: Node2D, x: float, k: float, col: Color) -> void:
	var r: float = HALF * lerpf(1.7, 1.0, k)
	var pts: PackedVector2Array = PackedVector2Array()
	for i: int in range(33):
		var a: float = TAU * float(i) / 32.0
		pts.append(room.project(room.B(x + cos(a) * r, 0.35 + sin(a) * r * 0.8, 0.0)))
	n.draw_polyline(pts, Color(col, 0.25 + 0.65 * k), maxf(0.02 * room._ppm, 1.6), true)
