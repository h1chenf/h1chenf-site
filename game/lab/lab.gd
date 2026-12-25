extends Node
## 练功房和逐帧调试（12-24）。Tab 开关，关着的时候什么都不做。
##   1 原速   2 半速   3 四分之一   4 停住   句号键 走一格（按住连着走）
##   T 去练功的地方 / 换对手   E 让它出手 / 站着挨打   Z 两个人摆回原位
## 画面在 lab_view.gd，这里管三件事：
##   慢放和走一格   不是把每一格切碎（Engine.time_scale 那样会切），是一格一格照原样放、隔几个物理帧才放一格，
##                  所以慢着看到的每一格，和原速打的时候是同一格。做法：把场景树停住，自己照引擎的顺序
##                  把每个节点的 _physics_process、_process 各叫一遍。顿帧、慢镜照旧由 main.gd 改 time_scale，两边不打架。
##                  只在正常玩的时候慢（main.state == "play"），翻窗、换房间、死了重来都按原速走。
##   认出这一格     招式的前摇、判定、后摇、哪几格能断，都从 player.gd 真正在用的表里算（_mv、moves），不另外抄一份。
##                  屏幕上的“第几格”从 1 数起；代码和 act.json 里的 tick 从 0 数起，差 1。
##   陪练           残亭里挑一只洇影站桩：打不死，也打不死你。别的先藏起来，关掉练功房就都放回来。

const Clock = preload("res://lab/clock.gd")
const View: GDScript = preload("res://lab/lab_view.gd")
const Feel = preload("res://feel/feel.gd")
const Blade = preload("res://feel/blade.gd")
const TICK: float = 60.0
const PX_PER_M: float = 34.285714
const ROOM: String = "canting"
const FOES: PackedStringArray = ["jiansan", "fulong", "qingdan", "crane"]      # 小怪、重甲小怪、精英、鹤，各一只
const GAP_M: float = 1.3                    # 摆好时主角离它身子多远
const TOUGH: float = 9999.0
const KEEP: int = 3                         # 主角最近几个动作留在屏幕上

enum { NONE, WIND, HIT, BETWEEN, BACK, GUARD, SAFE, PERFECT, HURT }

const LOCO: Dictionary = {"idle": "站着", "walk": "走", "run": "跑"}
const CLIPS: Dictionary = {
	"idle": "站着", "idle_shaky": "站着（腿抖）", "walk": "走", "hit": "挨刀", "hit_front": "挨刀", "death": "死", "lurk": "埋伏", "wake": "醒", "turn": "转身", "break": "瘫",
	"chongshuan": "插闩平冲", "shuaisheng": "甩绳磕扫", "tui": "后缩", "chuisheng": "垂绳钝拍", "diexiang": "扛箱压进",
	"choubian": "轻笼抽鞭", "hangnang": "沉囊夯地", "huancheng": "倾墨换秤", "choushi": "湿角斜抽", "fushui": "覆水沉压", "knock": "震落",
	"jingcheng": "惊撑顶伞", "tanmo": "抛墨弹", "xieshan": "平射", "back": "后退",
	"chong": "双桨划冲", "qiejiang": "折桨平切", "shuaiwei": "拖桩甩尾", "tanfan": "反弹回掠",
	"dianmo": "点墨", "dianmo_stuck": "喙卡住", "tuobi": "拖笔", "hebu": "鹤步折返", "strike": "悬针", "stuck": "悬针卡住", "struggle": "倒挂挣扎", "kneel": "跪折", "kneel_hold": "跪着", "getup": "站起",
}

signal ticked                               # 游戏走完一格、算完这一格（自检用）

var main: Node = null
var on: bool = false
var speed: int = 1                          # 每几个物理帧走一格；0 = 停住
var ticks: int = 0                          # 打开以后看了多少格（自检用）

## 下面这些每走一格算一次，lab_view.gd 照着画
var rows: Array = []                        # 主角最近的动作，最新的在最前：{id, name, total, ph, free, at, hits, live, pic}
var foe_row: Dictionary = {}
var boxes: Array = []                       # [哪一种, Rect2（像素世界）]
var blade: Array = []                       # 刀刃现在的 [柄, 尖]，只在刀刃能砍到人的那几格有
var line: String = ""                       # 没在做动作时：走、跑、跳到第几格
var tags: PackedStringArray = []
var can: Array = []                         # [按键, 干什么, 现在按有没有用]

var foe: Node2D = null                      # 陪练
var foe_i: int = -1
var fight: bool = false                     # 陪练出不出手

var _view: Node = null
var _beat: int = 0
var _steps: int = 0
var _go: int = -1                           # 正要去找第几个陪练
var _home: Dictionary = {}
var _benched: Array = []                    # 先藏起来的敌人：[节点, 原来 passive 是什么]
var _hits: int = 0
var _parries: int = 0
var _dodge_was: float = -1.0
var _parry_was: float = -1.0
var _hurt_was: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_priority = 1000                 # 每一帧别人都做完了才轮到它
	process_physics_priority = 1000
	if OS.get_cmdline_user_args().has("--labtest"):
		var t: Node = load("res://lab/lab_test.gd").new()       # 不开窗口的自检，正式玩的时候不会加载
		t.main = main
		t.lab = self
		add_child(t)


func _exit_tree() -> void:
	_hold(false)                            # 停着的时候按 R 重来：新的一局不能还停着


# ---------------- 开关、按键 ----------------

func _input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	if k != null and k.pressed and _key(k):
		get_viewport().set_input_as_handled()
		return
	if not held():
		return
	# 场景树停着，按键到不了游戏那边，替它送过去
	var before: Array = _doing()
	main._input(e)
	if not get_viewport().is_input_handled():
		main.player._unhandled_input(e)
	if speed == 0 and _doing() != before:
		_steps = maxi(_steps, 1)            # 停着按出了一招：走一格，看得到第 1 格


func _doing() -> Array:
	var p: Node = main.player
	return [p.swinging, p._move, p._mv_tick, p._dodge_t >= 0.0, p._parry_t >= 0.0, p._jumping]


func _key(k: InputEventKey) -> bool:
	if k.physical_keycode == KEY_PERIOD and on:
		speed = 0
		_steps += 1                         # 按住：键盘自己会连着发
		return true
	if k.echo or k.alt_pressed:
		return false
	if k.physical_keycode == KEY_TAB:
		switch(not on)
		return true
	if not on:
		return false
	match k.physical_keycode:
		KEY_1:
			speed = 1
		KEY_2:
			speed = 2
		KEY_3:
			speed = 4
		KEY_4:
			speed = 0
		KEY_T:
			_go = (foe_i + 1) % FOES.size()
		KEY_E:
			set_fight(not fight)
		KEY_Z:
			if foe != null:
				_place(foe_i)
		_:
			return false
	_steps = 0
	return true


func switch(to: bool) -> void:
	on = to
	speed = 1
	_steps = 0
	_go = -1
	if on:
		if _view == null:
			_view = View.new()
			_view.lab = self
			main.view_canvas().get_parent().add_child(_view)        # 画在外框上：窗口多大字就多清楚，不跟着像素画面变糊
			for a: AudioStreamPlayer in main.feel._players:
				a.process_mode = Node.PROCESS_MODE_ALWAYS           # 停着的时候，已经响起来的打击声让它响完
		rows.clear()
		_hits = int(main.player.stats["hits_dealt"])
		_parries = int(main.player.stats["parry_ok"])
		_observe()
	else:
		_leave_drill()
	_view.visible = on


# ---------------- 慢放、走一格 ----------------

func held() -> bool:
	return Clock.held


func _hold(to: bool) -> void:
	if to == Clock.held:
		return
	get_tree().paused = to
	_beat = 0
	if to:
		Clock.hold()
	else:
		Clock.release()


## 这一帧别人都做完了（物理、画面都走完整一格），才停住或者放开。
func _process(_delta: float) -> void:
	if on:
		_travel()
	_hold(on and speed != 1 and main.state == "play")


func _physics_process(delta: float) -> void:
	if not on:
		return
	if held():
		_beat += 1
		var go: bool = _steps > 0 if speed == 0 else _beat >= speed
		if not go:
			Clock.skipped += 1
			return
		_beat = 0
		_steps = maxi(_steps - 1, 0)
		_one(delta)
	ticks += 1
	_observe()
	ticked.emit()


## 整个游戏走一格：先物理、后画面，和引擎一样的先后。
func _one(delta: float) -> void:
	Clock.step()
	var all: Array[Node] = []
	_gather(main, all)
	for physics: bool in [true, false]:
		for n: Node in _ordered(all, physics):
			if not is_instance_valid(n) or not n.is_inside_tree():
				continue
			if physics and n.is_physics_processing() and n.has_method("_physics_process"):
				n._physics_process(delta)
			elif not physics and n.is_processing() and n.has_method("_process"):
				n._process(delta)


func _gather(n: Node, out: Array[Node]) -> void:
	if n == self:
		return
	if n.get_script() != null:
		out.append(n)
	for c: Node in n.get_children():
		_gather(c, out)


## 优先级小的在前；一样的照场景树里的先后。
static func _ordered(all: Array[Node], physics: bool) -> Array[Node]:
	var by: Dictionary = {}
	for n: Node in all:
		var k: int = n.process_physics_priority if physics else n.process_priority
		if not by.has(k):
			by[k] = []
		by[k].append(n)
	var keys: Array = by.keys()
	keys.sort()
	var out: Array[Node] = []
	for k: int in keys:
		out.append_array(by[k])
	return out


# ---------------- 认出这一格 ----------------

func _observe() -> void:
	var p: CharacterBody2D = main.player
	_keep_alive()
	_watch_move(p)
	_watch_dodge(p)
	_watch_parry(p)
	_watch_hurt(p)
	_mark_hits(p)
	line = _loco_line(p)
	tags = PackedStringArray()
	if p._stop > 0.0:
		tags.append("停顿，还剩 %d 格" % ceili(p._stop * TICK - 0.01))
	if Engine.time_scale < 0.99:
		tags.append("慢镜 %.2f 倍" % Engine.time_scale)
	can = _can(p)
	boxes = _boxes(p)
	blade = _blade(p)
	var f: Node = _target(p)
	foe_row = {} if f == null else _foe_row(f)


func _begin(id: String, name: String, total: int) -> Dictionary:
	for r: Dictionary in rows:
		r["live"] = false
	var ph: PackedByteArray = PackedByteArray()
	ph.resize(total)
	var free: PackedByteArray = PackedByteArray()
	free.resize(total)
	var r: Dictionary = {"id": id, "name": name, "total": total, "ph": ph, "free": free, "at": 0, "hits": [], "live": true, "pic": ""}
	rows.push_front(r)
	rows.resize(mini(rows.size(), KEEP))
	return r


## 正在做的那个动作（没有就是空的）。
func _live(id: String) -> Dictionary:
	return rows[0] if not rows.is_empty() and rows[0]["live"] and rows[0]["id"] == id else {}


func _stop_live(id: String) -> void:
	var r: Dictionary = _live(id)
	if not r.is_empty():
		r["live"] = false


func _watch_move(p: CharacterBody2D) -> void:
	if not p.swinging:
		if not rows.is_empty() and p._mv.has(rows[0]["id"]):
			rows[0]["live"] = false
		return
	var id: String = p._move
	var r: Dictionary = _live(id)
	if r.is_empty() or p._mv_tick < int(r["at"]) and id != "duanyue":       # 断岳往下落的那两张来回放，格数会倒回去，不是又出了一招
		r = _begin(id, title(p, id), int(p._mv[id]["total"]))
		_paint(p, r)
	elif int(r["total"]) != int(p._mv[id]["total"]):
		_paint(p, r)                        # 回针架住了：从“只架刀”换成后面还有反击
	r["at"] = p._mv_tick
	var nm: String = label(p, id, p._mv_frame)
	r["pic"] = "" if nm == "" else "「%s」" % nm
	if not bool(p._mv[id]["flow"]):         # 连续运动的招一格一张图，不用再报一遍
		r["pic"] = "第 %d / %d 张图" % [p._mv_frame + 1, (p._mv[id]["start"] as Array).size()] + r["pic"]


static func title(p: CharacterBody2D, id: String) -> String:
	return str(p.skills.packs[id].d.get("title", id)) if p.skills.packs.has(id) else Feel.cn(id)


## 这张图在帧表里叫什么；连续运动的招只有几张有名字，用它前面最近的那个。
static func label(p: CharacterBody2D, id: String, frame: int) -> String:
	var a: Array = (p.actor.anims.get(id, {}) as Dictionary).get("labels", [])
	for i: int in range(mini(frame, a.size() - 1), -1, -1):
		if str(a[i]) != "":
			return str(a[i])
	return ""


## 一招每一格算哪一段、能不能断。free：1 = 能接下一招，2 = 收招，按方向、跳、出刀都能断。
func _paint(p: CharacterBody2D, r: Dictionary) -> void:
	var id: String = r["id"]
	var m: Dictionary = p._mv[id]
	var total: int = int(m["total"])
	var d: Dictionary = p.skills.packs[id].d if p.skills.packs.has(id) else {}
	var g: Dictionary = d.get("guard", {})
	var ph: PackedByteArray = PackedByteArray()
	var free: PackedByteArray = PackedByteArray()
	var ws: Array = m["hit"]
	var first: int = int(ws[0][0])
	var last: int = int(ws[ws.size() - 1][1])
	var chain: int = int(p.moves[id].get("chain", -1))
	var off: int = int(m["start"][m["free"]]) if int(m["free"]) < (m["start"] as Array).size() else total
	var air: bool = id == "jinghong" or id == "tayun"               # 人在半空，收招那几格断不了，只能接空中的招
	for t: int in range(total):
		var k: int = WIND if t < first else (BACK if t >= last else BETWEEN)
		for w: Array in ws:
			if t >= int(w[0]) and t < int(w[1]):
				k = HIT
		if not g.is_empty() and t < first:
			if t >= int(g["from"]) and t < int(g["to"]):
				k = GUARD
			elif t >= int(g["to"]) and t < int(g["end"]):
				k = BACK
		ph.append(k)
		var f: int = 0
		if id == "jinghong":
			f = int(t >= last)
		elif id == "tayun":
			f = int(t > int(m["start"][p._at(id, "一·收")]) and t < int(m["start"][p._at(id, "二·拧")]))
		elif chain >= 0 and t >= last + chain:
			f = 1
		if not air and t >= off:
			f = 2
		free.append(f)
	r["total"] = total
	r["ph"] = ph
	r["free"] = free


func _watch_dodge(p: CharacterBody2D) -> void:
	var t: float = p._dodge_t
	if t >= 0.0:
		var r: Dictionary = _live("影穿")
		if r.is_empty() or t < _dodge_was:
			var n: int = int(p.dodge_time * TICK + 0.001)
			r = _begin("影穿", "影穿", n)
			for i: int in range(n):
				r["ph"][i] = PERFECT if float(i + 1) / TICK <= p.perfect_window + 0.0001 else SAFE
		r["at"] = clampi(roundi(t * TICK) - 1, 0, int(r["total"]) - 1)
	else:
		_stop_live("影穿")
	_dodge_was = t


func _watch_parry(p: CharacterBody2D) -> void:
	if p._parry_pose > 0.0 and not p.swinging:
		var r: Dictionary = _live("架刀")
		if r.is_empty() or (p._parry_t >= 0.0 and p._parry_t < _parry_was):
			var open: int = int(p.PARRY_WINDOW[p.stage] * TICK + 0.001)
			r = _begin("架刀", "架刀", int(0.22 * TICK))
			for i: int in range(int(r["total"])):
				r["ph"][i] = GUARD if i < open else BACK
		else:
			r["at"] = mini(int(r["at"]) + 1, int(r["total"]) - 1)
		_parry_was = p._parry_t if p._parry_t >= 0.0 else _parry_was
	else:
		_stop_live("架刀")
		_parry_was = -1.0


func _watch_hurt(p: CharacterBody2D) -> void:
	var t: float = p._hurt_t
	if t > 0.0:
		var r: Dictionary = _live("挨打")
		if r.is_empty() or t > _hurt_was:
			r = _begin("挨打", "挨打", ceili(t * TICK - 0.01))
			var ph: PackedByteArray = r["ph"]
			ph.fill(HURT)
			r["ph"] = ph
		r["at"] = clampi(int(r["total"]) - ceili(t * TICK - 0.01), 0, int(r["total"]) - 1)
	else:
		_stop_live("挨打")
	_hurt_was = t


## 砍中、架住发生在第几格，在那一格上做个记号。
func _mark_hits(p: CharacterBody2D) -> void:
	var n: int = int(p.stats["hits_dealt"])
	for i: int in range(maxi(p.hit_log.size() - (n - _hits), 0), p.hit_log.size()):
		for r: Dictionary in rows:
			if r["id"] == p.hit_log[i][0]:
				if not (r["hits"] as Array).has(int(p.hit_log[i][1])):
					r["hits"].append(int(p.hit_log[i][1]))
				break
	_hits = n
	if int(p.stats["parry_ok"]) != _parries:
		_parries = int(p.stats["parry_ok"])
		if not rows.is_empty():
			rows[0]["hits"].append(int(rows[0]["at"]))


func _loco_line(p: CharacterBody2D) -> String:
	if p.is_dead():
		return "死了"
	if not p.loco.active:
		return ""
	var c: Array = p.loco.clips[p.loco._of[p.loco.id]]
	return "%s　第 %d / %d 格" % [LOCO.get(str(c[0]), str(c[0])), p.loco.id - int(c[1]) + 1, int(c[2])]


## 这一格按下去马上有用的键（和 player.gd 里的条件一样）。
func _can(p: CharacterBody2D) -> Array:
	var free: bool = not p._busy() and not p.swinging and p._parry_pose <= 0.0
	var out: bool = p._in_recovery()
	var next: bool = false
	var nm: String = "出刀"
	if p.swinging:
		var r: Dictionary = _live(p._move)
		next = not r.is_empty() and p._mv_tick < (r["free"] as PackedByteArray).size() and r["free"][p._mv_tick] == 1
		nm = "接下一刀" if next or (not out and int(p.moves[p._move].get("chain", -1)) >= 0) else "从头出刀"
		if p._combo_queued:
			nm += "（已按）"
	var parry: bool = not p._busy() and p._parry_cd <= 0.0 and p.is_on_floor() and (not p._mid_cut() if Feel.on else not p.swinging)
	return [["J", nm, free or out or next], ["K", "影穿", not p._busy() and p._dodge_cd <= 0.0 and not p._locked_in_move()],
		["L", "架刀", parry], ["空格", "跳", (free or out) and p.is_on_floor()], ["A D", "走开", free or out]]


# ---------------- 框 ----------------

func _boxes(p: CharacterBody2D) -> Array:
	var out: Array = []
	if p.visible or main.oil_mode:
		out.append(["me_safe" if p._dodge_t >= 0.0 or p._invuln > 0.0 or _skill_safe(p) else "me", p.hurt_rect()])
	for r: Rect2 in cuts(p):
		out.append(["cut", r])
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e.has_method("is_hittable") and e.is_hittable():
			var h: Rect2 = e.hurt_rect()
			if h.has_area():
				out.append(["foe", h])
		for a: Dictionary in e.active_attacks():
			out.append(["heavy" if bool(a["heavy"]) else "light", a["rect"]])
	return out


static func _skill_safe(p: CharacterBody2D) -> bool:
	if p.skills.running():
		for w: Array in p.skills.packs[p._move].d.get("safe", []):
			if p.skills._in(w):
				return true
	return false


## 这一格主角的攻击框。拽线那一下不看框（砍中过的都算），刀飞在外面又不在这条线上的那几格也没有。
static func cuts(p: CharacterBody2D) -> Array[Rect2]:
	var out: Array[Rect2] = []
	if not p.swinging:
		return out
	var ws: Array = p._mv[p._move]["hit"]
	for i: int in range(ws.size()):
		if p._mv_tick < int(ws[i][0]) or p._mv_tick >= int(ws[i][1]):
			continue
		if not p.skills.running():
			out.append(p.attack_rect())
			return out
		var h: Dictionary = p.moves[p._move]["hits"][i]
		if str(h.get("who", "")) == "threaded":
			return out
		var box: Variant = h["rects"][clampi(p._mv_tick - int(h["t"]), 0, h["rects"].size() - 1)] if h.has("rects") else h["rect"]
		if box != null:
			out.append(p._rect_of(box))
		return out
	return out


## 新手感里，判定开始前几格刀刃先碰到身子也算砍中（feel/blade.gd），那几格把刀刃标出来。
func _blade(p: CharacterBody2D) -> Array:
	if not p.swinging or not Feel.on:
		return []
	for w: Array in p._mv[p._move]["hit"]:
		if p._mv_tick >= int(w[0]) - Blade.EARLY and p._mv_tick < int(w[1]):
			var b: Array = Blade._at(p, p._mv_tick)
			return [] if b.is_empty() else [Blade._w(p, b[0]), Blade._w(p, b[1])]
	return []


# ---------------- 对手 ----------------

## 看哪一只：陪练；没有陪练就看最近的、已经醒了的那只。
func _target(p: CharacterBody2D) -> Node:
	if foe != null:
		return foe
	var best: Node = null
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e.get("px") == null or not e.is_combat():
			continue
		if best == null or absf(e.px - p.position.x) < absf(best.px - p.position.x):
			best = e
	return best


func _foe_row(f: Node) -> Dictionary:
	var body: RefCounted = f.feel_body() if f.has_method("feel_body") else f.get("body")
	var r: Dictionary = {"name": Feel.cn(str(f.foe_name)) if f.get("foe_name") != null else ("濡墨鹤" if f.has_method("kp") else "落壁影"),
		"what": "", "total": 0, "at": 0, "ph": PackedByteArray()}
	var act: Array = []                     # [前摇到第几秒, 判定 [[从, 到]], 一共几秒, 现在第几秒]
	if f.has_method("_clip"):
		var c: Dictionary = f._clip()
		r["what"] = str(CLIPS.get(str(f.clip), "动作"))
		if not c.is_empty() and not bool(c["loop"]):
			act = [(c["hits"] as Array).map(func(h: Dictionary) -> Array: return [float(h["t0"]), float(h["t1"])]), float(c["n"]) / float(c["fps"]), float(f.t)]
	else:
		act = _wall_shadow(f, r)
	var stuck: String = {"stun": "僵直", "air": "被打飞", "down": "倒地", "rise": "爬起来"}.get(str(body.phase), "")
	if float(body.broken) > 0.0:
		stuck = "失衡，瘫着"
	if stuck != "":
		r["what"] = stuck
		var all: float = {"stun": body.t, "air": body.air_time, "down": body._down_t, "rise": body.up_time}.get(str(body.phase), float(body.t))
		r["total"] = maxi(roundi(all * TICK), 1)
		r["at"] = clampi(roundi(float(body.pt) * TICK), 0, int(r["total"]) - 1)
		var hurt: PackedByteArray = PackedByteArray()
		hurt.resize(int(r["total"]))
		hurt.fill(HURT)
		r["ph"] = hurt
		return r
	if act.is_empty():
		return r
	var n: int = maxi(roundi(float(act[1]) * TICK), 1)
	r["total"] = n
	r["at"] = clampi(int(float(act[2]) * TICK + 0.001), 0, n - 1)
	var ph: PackedByteArray = PackedByteArray()
	for i: int in range(n):
		var s: float = float(i) / TICK
		var k: int = NONE
		if not (act[0] as Array).is_empty():
			k = WIND if s < float(act[0][0][0]) - 0.001 else BACK
			for w: Array in act[0]:
				if s >= float(w[0]) - 0.001 and s <= float(w[1]) + 0.001:
					k = HIT
				elif s < float(w[0]) and k == BACK:
					k = BETWEEN
		ph.append(k)
	r["ph"] = ph
	return r


## 落壁影没有动作表，按它的状态算。
func _wall_shadow(f: Node, r: Dictionary) -> Array:
	var s: String = str(f.S.find_key(f.state))
	r["what"] = {"IDLE": "站着", "APPROACH": "走", "HURT": "挨刀", "STAGGER": "被架开", "FLY": "被打飞", "SWEEP_WIND": "辞行横挥", "SWEEP": "辞行横挥",
		"PUSH_WIND": "回身推袖", "PUSH": "回身推袖", "RECOVER": "收招"}.get(s, "动作")
	for k: String in ["SWEEP", "PUSH"]:
		if s.begins_with(k):
			var wind: float = f.get(k.to_lower() + "_wind")
			var act: float = f.get(k.to_lower() + "_active")
			return [[[wind, wind + act]], wind + act + float(f.get(k.to_lower() + "_recover")), float(f._t) + (0.0 if s.ends_with("WIND") else wind)]
	return []


# ---------------- 陪练 ----------------

## 按了 T：不在残亭就走一趟换房间，到了把两个人摆好。
func _travel() -> void:
	if foe_i >= 0 and (main.room_id != ROOM or not is_instance_valid(foe)):
		_leave_drill()                      # 自己走出去了
	if _go < 0:
		return
	if main.state == "wake":
		main.player.visible = true
		main._landed()                      # 开场还在窗外：不等翻窗
	if main.room_id != ROOM:
		if main.state == "play":
			main._begin_exit(ROOM, 1)
	elif main.state == "enter" or main.state == "play":
		_place(_go)
		_go = -1


func _find(id: String) -> Node2D:
	for f: Node2D in main.room.foes:
		if f.foe_name == id:
			return f
	return main.room.oil.crane_target


func _place(i: int) -> void:
	if foe_i != i:
		_leave_drill()
		foe_i = i
		foe = _find(FOES[i])
		_bench()
	if not _home.has(foe):
		_home[foe] = foe.px
	foe.px = _home[foe]
	foe.position.x = foe.px
	foe.facing = -1
	foe.body.reset()
	foe._idle(0.5)
	foe.passive = not fight
	if foe.get("stagger") != null:
		foe.stagger = 0.0
	var p: CharacterBody2D = main.player
	p._end_move()
	p._leave_loco()
	p._parry_pose = 0.0
	p._hurt_t = 0.0
	p._stop = 0.0
	p.velocity = Vector2.ZERO
	p.position = Vector2(_front_of(foe) - GAP_M * PX_PER_M, foe.ground_y - 1.0)
	p._set_facing(1)
	if not main._ai_saved.is_empty():
		p.ai_axis = 0.0                     # 刚换进房间，人还在自己往前走：站住
	rows.clear()
	_keep_alive()
	main._place_camera(true)


## 它身子最靠主角这边的那条边（像素世界）。
func _front_of(f: Node2D) -> float:
	var x: float = f.px
	for e: Node in ([f] + f.get_children()):
		if e.has_method("hurt_rect") and e.is_hittable():
			x = minf(x, e.hurt_rect().position.x)
	return x


## 别的先退场：不挨刀、不出手、不画。
func _bench() -> void:
	var oil: Node = main.room.oil
	for f: Node2D in main.room.foes + [oil.crane_target]:
		if f != foe:
			_benched.append([f, f.passive])
			f.passive = true
			_show(f, false)


func _show(f: Node2D, yes: bool) -> void:
	for n: Node in [f] + f.get_children():
		if not n.has_method("is_hittable"):
			continue
		if yes:
			n.add_to_group("enemy")
		elif n.is_in_group("enemy"):
			n.remove_from_group("enemy")
	var oil: Node = main.room.oil
	var i: int = oil.foes.find(f)
	var v: Node2D = oil.foe_views[i] if i >= 0 else oil.crane_view
	v.visible = yes
	v.front.visible = yes


func _leave_drill() -> void:
	if foe_i < 0:
		return
	if is_instance_valid(foe):
		foe.hp = foe.max_hp
		foe.passive = false
	for b: Array in _benched:
		if is_instance_valid(b[0]):
			b[0].passive = b[1]
			_show(b[0], true)
	_benched.clear()
	_home.clear()
	foe = null
	foe_i = -1
	var p: CharacterBody2D = main.player
	if not p.is_dead():
		p.hp = p.MAX_HP[p.stage]
		p.hp_changed.emit(p.hp, p.hp)


func _keep_alive() -> void:
	if foe != null and is_instance_valid(foe) and not main.player.is_dead():
		foe.hp = TOUGH
		main.player.hp = int(TOUGH)


func set_fight(to: bool) -> void:
	fight = to
	if foe != null and is_instance_valid(foe):
		foe.passive = not fight
		if fight and foe.state == "idle":
			foe._wait_t = minf(foe._wait_t, 0.4)
