extends Node
## 技能册（12-22）：acts/ 里的招随时能绑到主角身上，不用改代码。
##   绑键   改 acts/技能按键.json：一行一个键，左边键名、右边招名（文件夹名或者中文名都行）。存盘后切回游戏就生效。
##   加招   把烘好的文件夹（仓库 tools/art/blender/anim/bake3.py 出的）整个放进 acts/，在按键表里写一行。
##   调手感 每招的伤害、顿帧、判定框、从哪起能打断，在它自己的 act.json 开头和 hits 里。
##   代码里直接放招：player.skills.press("chansi")
## 招式跑在 player.gd 原来那条轨道上（_start_move / _step_move / _move_hits），和九招一样能被影穿、挨打打断，收招能走开。
## 这里只管那条轨道上没有的：一招多段判定、腾空时挨打的框跟着人、从敌人身子里穿过去、拽线、半空被打断时把人接下来。

const ActPack: GDScript = preload("res://act_pack.gd")
const Palette: GDScript = preload("res://palette.gd")
const BIND_PATH: String = "res://acts/技能按键.json"
const BUFFER: float = 0.25                  # 提前按的键记多久（秒）
const PAD: Dictionary = {"手柄Y": JOY_BUTTON_Y, "手柄LB": JOY_BUTTON_LEFT_SHOULDER, "手柄L3": JOY_BUTTON_LEFT_STICK, "手柄R3": JOY_BUTTON_RIGHT_STICK,
	"手柄上": JOY_BUTTON_DPAD_UP, "手柄下": JOY_BUTTON_DPAD_DOWN, "手柄左": JOY_BUTTON_DPAD_LEFT, "手柄右": JOY_BUTTON_DPAD_RIGHT}
## 已经有用处的键，绑上去会一键两用：不许绑
const TAKEN: Array = [KEY_A, KEY_D, KEY_W, KEY_S, KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_SPACE, KEY_J, KEY_X, KEY_K, KEY_SHIFT, KEY_L, KEY_Q,
	KEY_CTRL, KEY_C, KEY_R, KEY_F1, KEY_F2, KEY_F3, KEY_F4]

var p: CharacterBody2D                      # 主角（player.gd）
var packs: Dictionary = {}                  # 招名 → 动作包
var keys: Dictionary = {}                   # 键码 → 招名
var pads: Dictionary = {}                   # 手柄键 → 招名
var want: String = ""                       # 按了还没放出来的招
var marked: Array = []                      # 这一招里砍中过的敌人（拽线那一下打的就是它们）
var _want_t: float = 0.0
var _seg: int = -1                          # 放到第几段判定
var _skip: int = -1                         # 从半路接进来的：到第几段为止已经算过了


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
	for k: String in js.data:
		if k.begins_with("_") or str(js.data[k]).strip_edges() == "":
			continue                            # 说明、空着的键
		var id: String = find(str(js.data[k]).strip_edges())
		if id == "":
			if not quiet:
				push_warning("acts/ 里没有「%s」这一招（技能按键.json 的 %s）" % [js.data[k], k])
			continue
		out[k] = id
	return out


## 文件夹名或中文名 → 文件夹名；没有返回空。
static func find(who: String) -> String:
	if FileAccess.file_exists("res://acts/%s/act.json" % who):
		return who
	for f: String in DirAccess.get_directories_at("res://acts"):
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://acts/%s/act.json" % f)) if FileAccess.file_exists("res://acts/%s/act.json" % f) else null
		if v is Dictionary and str(v.get("title", "")) == who:
			return f
	return ""


## 残亭那种油画房间进门前要先解好的图：绑了键的招才算。
static func oil_art() -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	var ids: Dictionary = {}
	for id: String in read_binds(true).values():
		ids[id] = true
	for id: String in ids:
		out.append_array(ActPack.oil_names(id))
	return out


func reload() -> void:
	keys.clear()
	pads.clear()
	var t: Dictionary = read_binds()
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
	a.load_px()                                 # 像素那套不大，先读好，头一次放不卡
	var hit: Array = []
	for h: Dictionary in a.d["hits"]:
		hit.append([int(h["t"]), int(h["t"]) + int(h["n"])])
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
	return true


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
		for e: Node in marked:
			if is_instance_valid(e) and e.is_hittable() and not p._swing_hit.has(e):
				p._swing_hit.append(e)
				p._land_hit(e, dmg, int(h["stop"]), -1 if e.hurt_rect().get_center().x > p.position.x else 1)      # 往主角这边拽
		return
	p._hit_in(p._rect_of(h["rect"]), dmg, int(h["stop"]))
	for e: Node in p._swing_hit:
		if not marked.has(e):
			marked.append(e)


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


## 一招结束或者被打断（player._end_move 里调）：该转身的转过来；还在半空就从那个高度往下落。
func ended() -> void:
	if not running():
		return
	var d: Dictionary = packs[p._move].d
	var up: float = lift()
	if d.has("turn") and p._mv_tick >= int(d["turn"]):
		p._set_facing(-p._mv_face)
	if up > 4.0:
		p.move_and_collide(Vector2(0.0, -up))
		p.velocity.y = 0.0


# ---------------- 拽线（穿针） ----------------

## 线从砍中的敌人身上过来，搭过右肩、缠在刀柄上：松的时候往下垂，拽紧那一下绷直，断了以后落下去淡掉。
## 返回 [[一串点（像素世界坐标）, 不透明度], ...]，没有就是空的。
func threads() -> Array:
	if not running() or marked.is_empty():
		return []
	var a: RefCounted = packs[p._move]
	if not a.d.has("thread"):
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
	for e: Node in marked:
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
			q.append((v - p.position).round() + Vector2(0.5, 0.5))
		on.draw_polyline(q, c, 1.0)


## 油画房间里画（oil_room._draw_sparks 里调）
func draw_oil(room: Node, on: Node2D) -> void:
	for s: Array in threads():
		var q: PackedVector2Array = PackedVector2Array()
		for v: Vector2 in s[0]:
			q.append(room._w2s(v))
		on.draw_polyline(q, Color(0.055, 0.057, 0.064, float(s[1])), maxf(room._ppm * 0.0095, 1.2), true)
