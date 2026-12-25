extends Node
## 技能册（12-22）：acts/ 里的招随时能绑到主角身上，不用改代码。
##   绑键   改 acts/技能按键.json：一行一个键，左边键名、右边招名（文件夹名或者中文名都行）。存盘后切回游戏就生效。
##   加招   把烘好的文件夹（仓库 tools/art/blender/anim/bake3.py 出的）整个放进 acts/，在按键表里写一行。
##   调手感 每招的伤害、顿帧、判定框、从哪起能打断，在它自己的 act.json 开头和 hits 里。
##   代码里直接放招：player.skills.press("chansi")
## 招式跑在 player.gd 原来那条轨道上（_start_move / _step_move / _move_hits），和九招一样能被影穿、挨打打断，收招能走开。
## 这里只管那条轨道上没有的：一招多段判定、腾空时挨打的框跟着人、从敌人身子里穿过去、拽线、半空被打断时把人接下来，
## 还有架刀反击（回针）、刀飞在外面时跟着刀走的判定框（飞梭）、砍中把小怪推开 / 拽过来（精英、BOSS 推不动）、
## 跑过去、滑过去的那一段按敌人的远近收放（追刀、踩水，act.json 的 aim），掷出去的刀自己飞到敌人身上再弹回来（追刀，toss）。
## 规矩（12-22 用户定）：刀碰到身上的那一刻就出伤害，敌人当场有反应；不许一刀过去、停下来摆姿势、再出伤害。

const ActPack: GDScript = preload("res://act_pack.gd")
const ArtCache: GDScript = preload("res://art_cache.gd")
const Palette: GDScript = preload("res://palette.gd")
const BIND_PATH: String = "res://acts/技能按键.json"
const BUFFER: float = 0.25                  # 提前按的键记多久（秒）
const Feel = preload("res://feel/feel.gd")      # 新旧手感的开关（F3）；不写类型，写了引擎会把 Feel.on 当常数
const PX_PER_M: float = 34.285714
const HEAVY_HP: float = 10.0                # 血比这厚的（精英、BOSS）推不动
const ARCH: float = 16.0                    # 掷出去的刀弹回来时往上拱多高（像素）：从头顶上过，不从脸上过
const PAD: Dictionary = {"手柄Y": JOY_BUTTON_Y, "手柄LB": JOY_BUTTON_LEFT_SHOULDER, "手柄L3": JOY_BUTTON_LEFT_STICK, "手柄R3": JOY_BUTTON_RIGHT_STICK,
	"手柄上": JOY_BUTTON_DPAD_UP, "手柄下": JOY_BUTTON_DPAD_DOWN, "手柄左": JOY_BUTTON_DPAD_LEFT, "手柄右": JOY_BUTTON_DPAD_RIGHT}
## 已经有用处的键，绑上去会一键两用：不许绑
const TAKEN: Array = [KEY_A, KEY_D, KEY_W, KEY_S, KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_SPACE, KEY_J, KEY_X, KEY_K, KEY_SHIFT, KEY_L, KEY_Q,
	KEY_CTRL, KEY_C, KEY_R, KEY_F1, KEY_F2, KEY_F3, KEY_F4,
	KEY_TAB, KEY_1, KEY_2, KEY_3, KEY_4, KEY_PERIOD, KEY_T, KEY_E, KEY_Z,      # 12-24 这一行是练功房的（E 油灯也用）
	KEY_0, KEY_ESCAPE]      # 12-24 这一行：油灯、换壳试手感、回选档页

static var rev: int = 0                     # 按键表每变一次加一：油画房间要备哪些图跟着变（oil_room.art_list）
static var _binds: Dictionary = {}          # 现在的按键表 {键名: 招的文件夹名}

var p: CharacterBody2D                      # 主角（player.gd）
var packs: Dictionary = {}                  # 招名 → 动作包
var keys: Dictionary = {}                   # 键码 → 招名
var pads: Dictionary = {}                   # 手柄键 → 招名
var want: String = ""                       # 按了还没放出来的招
var marked: Array = []                      # 这一招里砍中过的敌人（拽线那一下打的就是它们）
var _want_t: float = 0.0
var _seg: int = -1                          # 放到第几段判定
var _skip: int = -1                         # 从半路接进来的：到第几段为止已经算过了
var _shoves: Array = []                     # 正在被推开 / 拽过来的敌人：[敌人, 还剩多少像素（带方向）]
var pace: float = 1.0                       # 这一格动作放快几倍（aim 的 fast，平时是 1）
var _aim: int = -1                          # 正在收放哪一段路（act.json 的 aim 里第几条）
var _mark: Variant = null                   # 这一段冲着哪个敌人去的（不写 Node：换房间时它可能已经没了）
var _aim_k: float = 1.0                     # 这一段的路乘几
var _short: bool = false                    # 离得近，跳过中间那个来回
var fly_off: Vector2 = Vector2.ZERO         # 掷出去的刀比图里多飞了多少（像素，朝前、往下为正）
var _fly_on: bool = false                   # 刀正在外面自己飞（act.json 的 toss）
var _fly_back: bool = false                 # 打中了，正往回弹
var _fly_to: Variant = null                 # 冲着谁飞
var _fly_p: Vector2 = Vector2.ZERO          # 刀的正中在世界里的哪儿
var _fly_u: float = 0.0                     # 往回弹的路走了几成


func _ready() -> void:
	reload()
	if OS.get_cmdline_user_args().has("--skilltest"):
		var t: Node = load("res://skill_test.gd").new()      # 不开窗口的技能自检，正式玩的时候不会加载
		t.p = p
		add_child(t)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_IN and p != null and p.is_node_ready():
		reload()                                # 改完按键表切回游戏：重读


# ---------------- 按键表 ----------------

## 重读按键表；和上次的不一样返回 true。
static func refresh(quiet: bool = false) -> bool:
	var t: Dictionary = read_binds(quiet)
	if rev > 0 and t == _binds:
		return false
	_binds = t
	rev += 1
	return true


## 按键表：{键名: 招的文件夹名}。写错的行跳过并在控制台说明；整个文件坏了返回空表。
static func read_binds(quiet: bool = false) -> Dictionary:
	var out: Dictionary = {}
	if not FileAccess.file_exists(BIND_PATH):
		return out
	var js: JSON = JSON.new()
	if js.parse(FileAccess.get_file_as_string(BIND_PATH)) != OK or not js.data is Dictionary:
		if not quiet:
			push_error("acts/技能按键.json 第 %d 行附近写错了（%s），这次先不绑技能" % [js.get_error_line() + 1, js.get_error_message()])
		return out
	var all: Dictionary = names()
	for k: String in js.data:
		if k.begins_with("_") or str(js.data[k]).strip_edges() == "":
			continue                            # 说明、空着的键
		var id: String = str(all.get(str(js.data[k]).strip_edges(), ""))
		if id == "":
			if not quiet:
				push_warning("acts/ 里没有「%s」这一招（技能按键.json 的 %s）" % [js.data[k], k])
			continue
		out[k] = id
	return out


## acts/ 里现在有哪些招：{中文名: 文件夹名, 文件夹名: 文件夹名}。
static func names() -> Dictionary:
	var dirs: PackedStringArray = PackedStringArray()
	var out: Dictionary = {}
	for f: String in DirAccess.get_directories_at("res://" + ActPack.DIR):
		var d: Dictionary = ActPack.read(f)
		if not d.is_empty():
			dirs.append(f)
			out[str(d.get("title", f))] = f
	for f: String in dirs:
		out[f] = f
	return out


## 绑了键的招（一招绑几个键也只算一次）。
static func bound() -> PackedStringArray:
	if rev == 0:
		refresh(true)
	var out: PackedStringArray = PackedStringArray()
	for id: String in _binds.values():
		if not out.has(id):
			out.append(id)
	return out


## 绑了键的招要用的图：像素房间那套 / 油画房间那套。
static func px_art() -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	for id: String in bound():
		out.append_array(ActPack.px_names(id))
	return out


static func oil_art() -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	for id: String in bound():
		out.append_array(ActPack.oil_names(id))
	return out


func reload() -> void:
	if not refresh() and not packs.is_empty():
		return                                  # 按键表没动过
	if not packs.is_empty():
		ArtCache.prefetch(px_art() + oil_art())     # 玩到一半换了招：图在后台先解着
	keys.clear()
	pads.clear()
	var t: Dictionary = _binds
	for k: String in t:
		if learn(t[k]) == null:
			continue
		if PAD.has(k):
			pads[PAD[k]] = t[k]
			continue
		var code: Key = OS.find_keycode_from_string(k)
		if code == KEY_NONE:
			push_warning("技能按键.json：不认识「%s」这个键" % k)
		elif TAKEN.has(code):
			push_warning("技能按键.json：%s 已经有用处了，换一个" % k)
		else:
			keys[code] = t[k]


## 把一招装到主角身上（已经装过的直接返回）。
func learn(id: String) -> RefCounted:
	if packs.has(id):
		return packs[id]
	var a: RefCounted = ActPack.open(id)
	if a == null:
		return null
	a.load_px()                                 # 像素那套不大，先上好显存，头一次放不卡
	var hit: Array = []
	for h: Dictionary in a.d["hits"]:
		hit.append([int(h["t"]), int(h["t"]) + int(h["n"])])
		if a.d.has("toss") and h.has("rects") and not h.has("baked"):
			h["baked"] = (h["rects"] as Array).duplicate(true)      # 烘好的框留一份，飞的时候拿它挪
	packs[id] = a
	p.actor.packs[id] = a
	p.moves[id] = {"hits": a.d["hits"], "chain": -1}
	p._mv[id] = {"start": a.start, "ticks": a.d["ticks"], "adv": a.d["adv"], "total": a.total, "hit": hit, "turn": -1, "at": {},
		"lead": a.frame_at(int(a.d.get("lead", 0))), "free": a.frame_at(int(a.d["free"])), "flow": true}
	return a


# ---------------- 出招 ----------------

## player._unhandled_input 先问这里：是绑了技能的键就收下。
func key(e: InputEvent) -> bool:
	var k: InputEventKey = e as InputEventKey
	if k != null and k.pressed and not k.echo and keys.has(k.physical_keycode):
		press(keys[k.physical_keycode])
		return true
	var jb: InputEventJoypadButton = e as InputEventJoypadButton
	if jb != null and jb.pressed and pads.has(jb.button_index):
		press(pads[jb.button_index])
		return true
	return false


func press(id: String) -> void:
	if learn(id) == null:
		return
	want = id
	_want_t = BUFFER
	_try()


## 每个物理帧最后调一次：提前按的招，到能放的时候放出来。
func tick(delta: float) -> void:
	if want == "":
		return
	if _try():
		p._mv_t += delta                        # 接着上一招放：这一帧已经放了头一张，下一帧接着往后走，不多停一帧
		return
	_want_t -= delta
	if _want_t <= 0.0:
		want = ""


func _try() -> bool:
	if want == "" or p.is_dead() or p.control_locked:
		want = ""
		return false
	if p._busy() or p._parry_pose > 0.0 or not p.is_on_floor():
		return false
	var a: RefCounted = packs[want]
	var from: int = 0
	if p.swinging:
		var m: Dictionary = p._mv[p._move]
		var last: Array = m["hit"]
		var over: bool = last.is_empty() or p._mv_tick >= int(last[last.size() - 1][1])
		var link: Array = (a.d.get("enter", {}) as Dictionary).get(p._move, [])
		if not link.is_empty() and p._mv_tick >= int(link[0]) and p._mv_tick < int(link[0]) + 8:
			from = int(link[1])                 # 同一条动作线上岔出来的：正好从那一刻接着放
		elif p._in_recovery() or (over and int(p.moves[p._move].get("chain", -1)) >= 0):
			from = int(a.d.get("lead", 0))      # 从别的招接过来：人已经在动了，跳过起手那几个 tick
		else:
			return false
		p._end_move()
	var id: String = want
	want = ""
	marked.clear()
	_seg = -1
	_skip = -1
	var hs: Array = a.d["hits"]
	for i: int in range(hs.size()):
		if int(hs[i]["t"]) < from:
			_skip = i                           # 接进来之前那几刀，上一招已经砍过了
	p._start_move(id, 1.0, a.frame_at(from))
	if a.d.has("guard"):
		_branch(id, int(a.d["guard"]["end"]), int(a.d["guard"]["free"]))     # 架刀反击：先只放架刀那一段，架住了才往后放
	return true


## 这一招放到第几个 tick 为止、从哪起能走开（架刀反击有两条路：没人打 / 架住了）。
func _branch(id: String, end: int, free: int) -> void:
	p._mv[id]["total"] = end
	p._mv[id]["free"] = packs[id].frame_at(free)


func running() -> bool:
	return p.swinging and packs.has(p._move)


# ---------------- 招式进行中（player.gd 的几个函数里问） ----------------

## 第 i 段判定开着。
func hit(i: int) -> void:
	if i <= _skip:
		return
	var h: Dictionary = p.moves[p._move]["hits"][i]
	if i != _seg:
		_seg = i
		p._swing_hit.clear()                    # 每一段都能再砍中同一个敌人
	var dmg: float = p.swing_damage * float(h["dmg"]) * p._move_mult
	if str(h.get("who", "")) == "threaded":
		for e: Variant in marked:                  # 线还连着的（穿针、飞梭往回拽）：不看框，前面砍中过的都算，往主角这边来
			if is_instance_valid(e) and e.is_hittable() and not p._swing_hit.has(e):
				p._swing_hit.append(e)
				var back: int = -1 if e.hurt_rect().get_center().x > p.position.x else 1
				p._land_hit(e, dmg, int(h["stop"]), back)
				_shove(e, float(h.get("push", 0.0)) * float(back))
		return
	var box: Variant = h["rect"]
	if h.has("rects"):                          # 刀飞在外面：每个 tick 一个框，null = 这一刻刀不在这条线上
		box = h["rects"][clampi(p._mv_tick - int(h["t"]), 0, h["rects"].size() - 1)]
		if box == null:
			return
	var was: int = p._swing_hit.size()
	p._hit_in(p._rect_of(box), dmg, int(h["stop"]))
	for k: int in range(was, p._swing_hit.size()):
		var e: Node = p._swing_hit[k]
		if not marked.has(e):
			marked.append(e)
		_shove(e, float(h.get("push", 0.0)) * (1.0 if e.hurt_rect().get_center().x > p.position.x else -1.0))


## 现在（或下一段）的判定框。
func rect() -> Rect2:
	var hs: Array = p.moves[p._move]["hits"]
	var i: int = 0
	while i < hs.size() - 1 and p._mv_tick >= int(hs[i]["t"]) + int(hs[i]["n"]):
		i += 1
	return p._rect_of(hs[i]["rect"])


## 这一刻人离地多高（图里画着腾空，节点还在地上）：挨打的框跟着抬。
func lift() -> float:
	return float(packs[p._move].d["lift"][maxi(p._mv_frame, 0)]) if running() else 0.0


## 这一刻能不能从敌人身子里穿过去。
func through() -> bool:
	if running():
		for w: Array in packs[p._move].d.get("through", []):
			if p._mv_tick >= int(w[0]) and p._mv_tick < int(w[1]):
				return true
	return false


## 往前走的路按敌人的远近收放（act.json 的 aim，格式见 bake3.py 开头）。dx = 这一格原来要走多少，gone = 到上一格为止走了多少，返回这一格真走多少。
## 图里的步子是照一个距离排的：敌人近了还照原样走，就会顶着它原地空跑（追刀），或者滑过头、后面几刀全砍空（踩水）。
func stride(dx: float, gone: float) -> float:
	pace = 1.0
	if not running():
		return dx
	var a: RefCounted = packs[p._move]
	var ws: Array = a.d.get("aim", [])
	var i: int = 0
	while i < ws.size() and not _in([ws[i]["from"], ws[i]["to"]]):
		i += 1
	if i >= ws.size():
		_aim = -1
		return dx
	var w: Dictionary = ws[i]
	var s: float = -1.0 if w["side"] == "back" else 1.0       # 往前走，还是倒回来
	var dir: int = p._mv_face * int(s)
	var first: bool = i != _aim
	if first:
		_aim = i
		_aim_k = 1.0
		_short = false
		_mark = _ahead(dir)
	if _mark == null or not is_instance_valid(_mark) or not _mark.is_hittable():
		return dx * _aim_k                                # 前头没人；它半路死了：接着按刚才的走
	var r: Rect2 = _mark.hurt_rect()
	var near: float = (r.position.x - p.position.x) if dir > 0 else (p.position.x - r.end.x)
	var keep: float = float(w["keep"])
	var need: float = (near + r.size.x + keep if w["side"] == "past" else near - keep) - s * (_at(a, int(w["by"])) - _at(a, int(w["to"])))
	if first and w.has("skip"):
		_short = need <= float(w["short"])
	var left: float = s * (_at(a, int(w["to"])) - gone)       # 这一段图里还剩多少路
	if _short and p._mv_tick < int(w["skip"][0]):
		left -= _at(a, int(w["skip"][1]) - 1) - _at(a, int(w["skip"][0]) - 1)
	if w.has("add"):
		var most: float = float(w["add"])
		if first and need - left > most:
			_mark = null
			return dx
		var n: float = float(int(w["to"]) - p._mv_tick)
		var each: float = most / float(int(w["to"]) - int(w["from"]))
		return s * maxf(s * dx + clampf((need - left) / n, -each, each) * _beat(), 0.0)
	var top: float = float(w.get("max", 1.0))
	if left < 1.0:
		return dx * _aim_k                                # 快走完了
	if first and not _short and need > left * top:
		_mark = null                                      # 太远，放到头也够不着：照原样走
		return dx
	_aim_k = clampf(need / left, float(w.get("min", 0.0)), 1.5 if _short else top)
	if w.has("fast") and not _short:
		pace = clampf(1.0 / maxf(_aim_k, 0.01), 1.0, float(w["fast"]))
	return dx * _aim_k


## 这个物理帧游戏里过了几个 tick：平时正好 1，慢镜里不到 1（完美影穿、旧手感的顿帧）。
func _beat() -> float:
	return p.get_physics_process_delta_time() * p.TICK


## 到第 t 个 tick 为止，图里一共走了多少像素。
func _at(a: RefCounted, t: int) -> float:
	return float(a.d["adv"][a.frame_at(t)])


## 用不着跑那么远：跳过中间整整一个来回（aim 的 skip）。返回这一格该放第几个 tick。
func skip(t: int) -> int:
	if not running() or not _short or _aim < 0:
		return t
	var w: Dictionary = packs[p._move].d["aim"][_aim]
	if t < int(w["skip"][0]) or t >= int(w["skip"][1]):
		return t
	t = int(w["skip"][1])
	p._mv_t = float(t) / p.TICK
	p._mv_adv = _at(packs[p._move], t - 1)
	return t


## 掷出去的刀自己飞（act.json 的 toss）。图里刀是跟着人排的，人一少跑，刀就够不着敌人了。
## 前头有人：照直飞到它身上，砍中了（或者飞到头了）弹回来，到时候正好落进伸出去接的手里；没人就照图里的路飞。dx = 人这一格往前走多少。
func fly(dx: float) -> void:
	if not running() or not packs[p._move].d.has("toss"):
		return
	var a: RefCounted = packs[p._move]
	var w: Dictionary = a.d["toss"]
	var t: int = p._mv_tick
	if not _in([w["from"], w["to"]]):
		if _fly_on:
			_land()
		return
	var face: float = float(p._mv_face)
	var c: Vector2 = (a.pt("hilt", p._mv_frame) + a.pt("tip", p._mv_frame)) * 0.5
	var at: Vector2 = p.position + Vector2((dx + c.x) * face, c.y)      # 图里刀的正中在哪
	if not _fly_on:
		_fly_on = true
		_fly_u = 0.0
		_fly_p = at
		_fly_to = _ahead(p._mv_face)
		if _fly_to != null:
			var r0: Rect2 = _fly_to.hurt_rect()
			var far: float = (r0.position.x - at.x) if face > 0.0 else (at.x - r0.end.x)
			if far > float(w["speed"]) * _until(int(w["to"])) * 0.55:
				_fly_to = null                             # 太远，飞过去就来不及弹回来接了：当前头没人
		_fly_back = _fly_to == null
	if not _fly_back and (not is_instance_valid(_fly_to) or not p._swing_hit.is_empty()):
		_fly_back = true
	if _fly_back:
		var part: float = _beat() / maxf(_until(int(w["to"])), _beat()) if _fly_to != null else 1.0
		_fly_p = _fly_p.lerp(at, part)
		_fly_u += (1.0 - _fly_u) * part
	else:
		var r: Rect2 = _fly_to.hurt_rect()
		var to: Vector2 = Vector2(r.position.x + 6.0 if face > 0.0 else r.end.x - 6.0, p.position.y - clampf(p.position.y - r.get_center().y, 12.0, 46.0))
		_fly_p = _fly_p.move_toward(to, float(w["speed"]) * _beat())
		_fly_back = _fly_p.is_equal_approx(to)
	fly_off = Vector2((_fly_p.x - at.x) * face, _fly_p.y - at.y - ARCH * 4.0 * _fly_u * (1.0 - _fly_u))
	a.fly_off = fly_off
	var b: Sprite2D = p.actor.sprite.get_node_or_null("fly")
	if b != null:
		b.position = fly_off.round()
	for h: Dictionary in a.d["hits"]:                         # 判定框跟着刀挪
		var k: int = t - int(h["t"])
		if h.has("rects") and k >= 0 and k < h["rects"].size():
			var q: Array = h["baked"][k]
			h["rects"][k] = [q[0] + fly_off.x, q[1] + fly_off.y, q[2] + fly_off.x, q[3] + fly_off.y]


## 从现在放到第 to 个 tick，还要过多久（tick；跳过的不算，放快的按快的算）。
func _until(to: int) -> float:
	var t: float = maxf(p._mv_t * p.TICK, float(p._mv_tick))
	if _aim < 0:
		return float(to) - t
	var w: Dictionary = packs[p._move].d["aim"][_aim]
	if _short:
		return float(to) - t - (float(int(w["skip"][1]) - int(w["skip"][0])) if p._mv_tick < int(w["skip"][0]) else 0.0)
	return float(to - int(w["to"])) + (float(int(w["to"])) - t) / pace


func _land() -> void:
	_fly_on = false
	_fly_to = null
	fly_off = Vector2.ZERO
	if packs.has(p._move):
		packs[p._move].fly_off = Vector2.ZERO


## 往 dir 那边最近的敌人（和自己一样高低的才算；它的身子已经整个在背后的不算）。
func _ahead(dir: int) -> Node:
	var me: Rect2 = p.hurt_rect()
	var best: Node = null
	var room: float = INF
	for e: Node in p.get_tree().get_nodes_in_group("enemy"):
		if not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var r: Rect2 = e.hurt_rect()
		if r.size.x <= 0.0 or r.end.y < me.position.y or r.position.y > p.position.y:
			continue
		var far: float = (r.end.x - p.position.x) if dir > 0 else (p.position.x - r.position.x)
		if far > 0.0 and far - r.size.x < room:
			room = far - r.size.x
			best = e
	return best


## 砍中把小怪推开 m 米（带方向）：先快后慢，十来个 tick 停住。敌人自己的活动范围照样管着它，推不出去。精英、BOSS 推不动。
func _shove(e: Node, m: float) -> void:
	if Feel.on and e.has_method("feel_body"):
		return                                  # 战斗手感那套（feel/）装上了：击退、击飞由它管，两边不叠
	var hp_max: Variant = e.get("max_hp")
	if m == 0.0 or e.get("px") == null or (hp_max != null and float(hp_max) > HEAVY_HP):
		return
	_shoves.append([e, m * PX_PER_M])


## 断在刀砍上的那一刻（player._land_hit 里，每一刀打完都问）：洇影的死亡动作 12 帧每秒，开头一两格身子还是整的，
## 照放会慢一两拍才断开，所以直接从断开的那一格放起。
func cut(e: Node) -> void:
	if (Feel.on and e.has_method("feel_body")) or str(e.get("clip")) != "death" or int(e.get("frame")) > 0:
		return
	var i: int = 2 if float(e.max_hp) <= HEAVY_HP else 1
	e.t = float(i) / float(e.D["clips"]["death"]["fps"])
	e.frame = i


func _physics_process(_delta: float) -> void:
	for s: Array in _shoves:                    # 砍死的也接着推：断开的身子顺着刀飞出去，不赖在原地
		if not is_instance_valid(s[0]) or absf(s[1]) < 0.4:
			s[1] = 0.0
			continue
		var d: float = float(s[1]) * 0.2
		var r: Rect2 = s[0].hurt_rect()
		if signf(d) != signf(r.get_center().x - p.position.x):
			var room: float = maxf(r.position.x - p.position.x, p.position.x - r.end.x) - 14.0     # 往主角这边拽：到身前就停
			if room <= absf(d):
				s[1] = 0.0
				continue
		s[0].px += d
		s[1] = float(s[1]) - d
	_shoves = _shoves.filter(func(s: Array) -> bool: return float(s[1]) != 0.0)


## 往前冲时离敌人身子留多少像素（撞肩那种要贴得近）。
func gap() -> float:
	return float(packs[p._move].d.get("gap", p.body_gap)) if running() else p.body_gap


## 大招前面几下照样掉血、照样把它砍得一晃，但不致死：最后那一刀砍上去才断。
func temper(e: Node, dmg: float) -> float:
	if not running() or _seg < 0 or not bool(p.moves[p._move]["hits"][_seg].get("spare", false)):
		return dmg
	var left: Variant = e.get("hp")
	if left == null:
		return dmg
	var mult: float = float(e.call("_damage_mult")) if e.has_method("_damage_mult") else 1.0
	return minf(dmg, maxf(float(left) - 0.05, 0.0) / maxf(mult, 0.01))


# ---------------- 架刀反击（回针） ----------------

func _in(w: Array) -> bool:
	return p._mv_tick >= int(w[0]) and p._mv_tick < int(w[1])


## 正架着刀等人打过来。
func guarding() -> bool:
	if not running() or not packs[p._move].d.has("guard"):
		return false
	var g: Dictionary = packs[p._move].d["guard"]
	return _in([g["from"], g["to"]])


## 打到主角身上的一下，技能接不接得住（player._check_enemy_attacks 里问）：true = 不用挨。
func soak(e: Node, a: Dictionary, from_front: bool) -> bool:
	if not running():
		return false
	for w: Array in packs[p._move].d.get("safe", []):
		if _in(w):
			return true
	if not guarding() or not from_front or bool(a["heavy"]):
		return false                            # 05：早期只挡得住正面的轻攻击
	_catch(e, a["rect"])
	return true


## 架住了：金芒、顿帧、把对方弹开都和平时架刀一样（player._parry_ok），然后跳到反击那一段接着放。
func _catch(e: Node, r: Rect2) -> void:
	p._parry_ok(e, r)
	p._parry_pose = 0.0                         # 反击自己有动作：不摆架刀那个姿势，不往后退，也不再另给一次反击
	p._push_v = 0.0
	p._riposte_t = 0.0
	var a: RefCounted = packs[p._move]
	var go: int = int(a.d["guard"]["go"])
	var f: int = a.frame_at(go)
	_branch(p._move, a.total, int(a.d["free"]))
	p._mv_tick = go
	p._mv_t = float(go) / p.TICK
	p._mv_frame = f
	p._mv_adv = float(a.d["adv"][f])
	p._mv_vx = 0.0
	p._swing_hit.clear()
	_seg = -1
	p.actor.show_frame(p._move, f)


## 一招结束或者被打断（player._end_move 里调）：该转身的转过来；还在半空就从那个高度往下落。
func ended() -> void:
	get_tree().call_group("act_fly", "hide")    # 刀还飞在外面就断了：收起来，下一个动作里刀在手上
	pace = 1.0
	_aim = -1
	_mark = null
	_short = false
	_land()
	if not running():
		return
	var d: Dictionary = packs[p._move].d
	var up: float = lift()
	if d.has("turn") and p._mv_tick >= int(d["turn"]):
		p._set_facing(-p._mv_face)
	if up > 4.0:
		p.move_and_collide(Vector2(0.0, -up))
		p.velocity.y = 0.0


# ---------------- 引线（穿针拽线、飞梭牵刀） ----------------

## 线从砍中的敌人身上过来，搭过右肩、缠在刀柄上：松的时候往下垂，拽紧那一下绷直，断了以后落下去淡掉。
## 返回 [[一串点（像素世界坐标）, 不透明度], ...]，没有就是空的。
func threads() -> Array:
	if not running():
		return []
	var a: RefCounted = packs[p._move]
	if a.d.has("rope"):                         # 飞梭：刀环到手里那根，每帧的形状烘好了
		var q: Variant = a.d["rope"][clampi(p._mv_frame, 0, a.n - 1)]
		if q == null:
			return []
		var line: PackedVector2Array = PackedVector2Array()
		for k: int in range(0, q.size(), 2):
			line.append(p.position + Vector2(float(q[k]) * float(p._mv_face), float(q[k + 1])))
		return [[line, 1.0]]
	if marked.is_empty() or not a.d.has("thread"):
		return []
	var th: Dictionary = a.d["thread"]
	var t: float = p._mv_t * 60.0
	var cut: float = float(th["cut"])
	if _seg + 1 < int(th["from"]) or t > cut + 24.0:
		return []
	var f: float = float(p._mv_face)
	var hilt: Vector2 = a.pt("hilt", p._mv_frame)
	var sh: Vector2 = a.pt("shoulder", p._mv_frame) + Vector2(0.0, -3.0)
	var over: bool = t >= float(th["show"])     # 人落稳以后才搭在肩上；之前是从刀上直接拖着
	var b: Vector2 = p.position + (Vector2(sh.x * f, sh.y) if over else Vector2(hilt.x * f, hilt.y))
	var tight: float = smoothstep(float(th["tight"][0]), float(th["tight"][1]), t)
	var gone: float = clampf((t - cut - 10.0) / 14.0, 0.0, 1.0)
	var out: Array = []
	for e: Variant in marked:
		if not is_instance_valid(e) or not e.has_method("hurt_rect"):
			continue
		var r: Rect2 = e.hurt_rect()
		if r.size.x <= 0.0:
			continue
		var c: Vector2 = r.get_center()
		var sag: float = (0.10 + 0.12 * smoothstep(50.0, 62.0, t)) * c.distance_to(b) * 0.9 * (1.0 - tight) if t < cut else 14.0 * gone * gone
		var pts: PackedVector2Array = PackedVector2Array()
		for k: int in range(25):
			var u: float = float(k) / 24.0
			var q: Vector2 = c.lerp(b, u)
			q.y = minf(q.y + 4.0 * u * (1.0 - u) * sag, p.position.y - 0.5)
			pts.append(q)
		if over:
			pts.append(p.position + Vector2(hilt.x * f, hilt.y))
		out.append([pts, 1.0 - gone])
		if t < cut + 6.0:                       # 敌人身上缠的三圈（朝我们这半圈）
			var w: float = clampf(r.size.x * 0.45, 4.0, 8.0) * (1.0 - 0.35 * tight)
			for j: int in range(3):
				var arc: PackedVector2Array = PackedVector2Array()
				for k: int in range(9):
					var g: float = PI * float(k) / 8.0
					arc.append(c + Vector2(cos(g) * w, sin(g) * 1.3 + 4.0 - 4.5 * float(j)))
				out.append([arc, 1.0 - gone])
	return out


## 像素房间里画（player._draw_fx 里调）
func draw_px(on: Node2D) -> void:
	for s: Array in threads():
		var c: Color = Palette.c("ink_player")
		c.a = float(s[1])
		var q: PackedVector2Array = PackedVector2Array()
		for v: Vector2 in s[0]:
			q.append((v - p.position).round() + Vector2(0.5, 0.5) + p.actor.position)      # 和精灵一样贴整数像素
		on.draw_polyline(q, c, 1.0)


## 油画房间里画（oil_room._draw_sparks 里调）
func draw_oil(room: Node, on: Node2D) -> void:
	for s: Array in threads():
		var q: PackedVector2Array = PackedVector2Array()
		for v: Vector2 in s[0]:
			q.append(room._w2s(v))
		on.draw_polyline(q, Color(0.055, 0.057, 0.064, float(s[1])), maxf(room._ppm * 0.0095, 1.2), true)
