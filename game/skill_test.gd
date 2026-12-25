extends Node
## 技能自检（12-22，不开窗口）：godot --headless --path . -- --skilltest
## 把 acts/ 里每一招都绑到键上放一遍：按键出不出得来、每段砍没砍中、走多远、腾空时挨打的框有没有跟着抬、
## 穿不穿得过敌人、收招朝向、收招能不能走开、半空被影穿打断会不会接得住；再看按键表改了生不生效、九招有没有受影响、
## 残亭（油画房间）里放的是不是这一招自己的图。招里有特别的（刀飞出去、架刀反击、前面几下不致死）再单独试。
## 每一招都查规矩（12-22 用户定）：掉血的那一刻，画里的刀（撞上去的身子、绷着的线）真的在敌人身上，不许砍完摆个姿势再出伤害。
## 每条打印 [skilltest]，全过退出码 0。全套约 3 分钟；后面跟名字就只测那几样，可以分几份同时跑：
##   -- --skilltest chansi,jianzhu     只测这两招      -- --skilltest 通用     接招、换键、九招、分级      -- --skilltest 残亭     油画房间和真的洇影
## 加了新招不用改这里：它照每招自己的 act.json 检查。

const ActPack: GDScript = preload("res://act_pack.gd")
const ArtCache: GDScript = preload("res://art_cache.gd")
const THROW_STEP: float = 40.0              # 掷出去的刀一格最多飞多远（像素）

class Dummy extends Node2D:
	var rect: Rect2
	var hits: Array = []
	var hp: float = 999.0
	var max_hp: float = 6.0                     # 杂兵的血量：推得动
	var px: float = 0.0:                        # 真敌人的位置也叫 px：推它、拽它就是改这个
		set(v):
			rect.position.x += v - px
			px = v
	var atk: Array = []                         # 它这会儿正打出来的（和真敌人一个格式）
	var parried: int = 0
	var by: CharacterBody2D
	var log: Array = []                         # 每次挨刀的那一刻：[招式放到第几个 tick, 主角在哪, 自己的框, 掷出去的刀比图里多飞了多少]
	func hurt_rect() -> Rect2:
		return rect
	func is_hittable() -> bool:
		return hp > 0.0
	func take_hit(dmg: float, dir: int, _crit: bool) -> void:
		hits.append([dmg, dir])
		log.append([by._mv_tick, by.position, rect, by.skills.fly_off])
		hp -= dmg
	func active_attacks() -> Array:
		return atk
	func on_parried(_by: Node) -> void:
		parried += 1

var p: CharacterBody2D
var main: Node
var _fails: Array[String] = []
var _n: int = 0
var _dummy: Dummy


func _ready() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[skilltest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _frames(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


func _stage(x: float, ahead: float, w: float = 16.0, h: float = 60.0) -> void:
	p.use_ai_axis = true
	p.ai_axis = 0.0
	p.ai_up = false
	p.ai_down = false
	p._end_move()
	p.position = Vector2(x, 329)
	p.velocity = Vector2.ZERO
	p._set_facing(1)
	p.crit_ready = false
	p.skills.want = ""
	p.skills._shoves.clear()
	_dummy.px = x + ahead
	_dummy.rect = Rect2(x + ahead, 330.0 - h, w, h)
	_dummy.hits.clear()
	_dummy.log.clear()
	_dummy.hp = 999.0
	_dummy.max_hp = 6.0
	_dummy.atk = []
	_dummy.parried = 0
	await _frames(30)
	p.move_log.clear()
	p.hit_log.clear()


func _press(code: Key) -> void:
	var ev: InputEventKey = InputEventKey.new()
	ev.physical_keycode = code
	ev.pressed = true
	p._unhandled_input(ev)


## 一直等到这一招放完（或者超时），沿途记下每一帧
func _watch(max_f: int = 400) -> Dictionary:
	var out: Dictionary = {"ticks": [], "x": [], "up": 0.0, "seen": 0, "side": 1, "thread": 0, "px": true}
	var side0: float = signf(_dummy.rect.get_center().x - p.position.x)
	while p.swinging and max_f > 0:
		max_f -= 1
		out["ticks"].append(p._mv_tick)
		out["x"].append(p.position.x)
		out["up"] = maxf(out["up"], p.position.y - 54.0 - p.hurt_rect().position.y)
		if signf(_dummy.rect.get_center().x - p.position.x) != side0:
			out["side"] = -1
		if p.actor.pack == null or p.actor.sprite.texture != p.actor.pack._px[0]:
			out["px"] = false
		if not p.skills.threads().is_empty():
			out["thread"] += 1
		await get_tree().physics_frame
	return out


func _run() -> void:
	main = p.fx
	while main.state != "play":
		await get_tree().process_frame
	main._enter_room("luobiying")
	main.enemy.passive = true
	_dummy = Dummy.new()
	_dummy.by = p
	_dummy.add_to_group("enemy")
	main.add_child(_dummy)

	# 按键表
	var binds: Dictionary = p.skills.read_binds()
	_check(not binds.is_empty() and p.skills.keys.size() + p.skills.pads.size() == binds.size(), "按键表读进来 %d 条，全都认得" % binds.size())
	var codes: Dictionary = {}
	for c: int in p.skills.keys:
		codes[p.skills.keys[c]] = c

	var arg: PackedStringArray = OS.get_cmdline_user_args()
	var at: int = arg.find("--skilltest") + 1
	var only: PackedStringArray = arg[at].split(",") if at < arg.size() and not arg[at].begins_with("--") else PackedStringArray()

	for id: String in DirAccess.get_directories_at("res://acts"):
		var a: RefCounted = p.skills.learn(id)
		if not only.is_empty() and not only.has(id):
			continue
		if a == null:
			_check(false, "acts/%s 读不出来" % id)
			continue
		if a.loops():
			continue
		if a.d.has("guard"):
			await _guard(id, a, codes)
		else:
			await _one(id, a, codes)
		await _honest(id, a)
		if a.d.has("rope"):
			await _fly(id, a)
		if a.d.has("aim"):
			await _reach(id, a)
		if (a.d["hits"] as Array).any(func(h: Dictionary) -> bool: return bool(h.get("spare", false))):
			await _spare(id, a)
	if only.is_empty() or only.has("通用"):
		await _elite()
		await _cancel()
		await _links()
		await _rebind()
		await _nine()
	if only.is_empty() or only.has("残亭"):
		await _oil()
	print("[skilltest] ", "全部通过（%d 条）" % _n if _fails.is_empty() else "没过 %d / %d：%s" % [_fails.size(), _n, "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


func _one(id: String, a: RefCounted, codes: Dictionary) -> void:
	var d: Dictionary = a.d
	var title: String = str(d["title"])
	var hs: Array = d["hits"]
	var need: int = hs.size()
	var pass_by: bool = not (d.get("through", []) as Array).is_empty()
	# 前面没人：走完整段，看位移和时长
	await _stage(4000.0, 600.0)
	var x0: float = p.position.x
	if codes.has(id):
		_press(codes[id])
	else:
		p.skills.press(id)
	_check(p.swinging and p._move == id, "%s：%s出招" % [title, ("按 %s " % OS.get_keycode_string(codes[id])) if codes.has(id) else "代码里"])
	var w: Dictionary = await _watch()
	var gone: float = p.position.x - x0
	var line: bool = true                       # 每个物理帧正好走一个 tick，不停不跳
	for i: int in range(1, w["ticks"].size()):
		line = line and (w["ticks"][i] - w["ticks"][i - 1] == 1 or i == 1)
	_check(line and absf(w["ticks"].size() - a.total) <= 2, "%s：一帧走一个 tick，放完 %d 帧（这一招 %d 个 tick）" % [title, w["ticks"].size(), a.total])
	_check(absf(gone - float(d["adv"][-1])) < 3.0, "%s：往前走了 %.0f 像素（%.2f 米），和图对得上" % [title, gone, gone / 34.2857])
	_check(w["px"], "%s：像素房间里放的是它自己的图" % title)
	var top: float = 0.0
	for v: float in d["lift"]:
		top = maxf(top, v)
	_check(absf(w["up"] - top) < 1.0, "%s：腾空时挨打的框跟着抬了 %.0f 像素" % [title, w["up"]])
	var turned: int = -1 if d.has("turn") else 1
	_check(p.facing == turned and p.actor.pack == null and p.actor.anim in ["idle", "act:" + id] or p.actor.anim == "idle", "%s：放完回到待机，朝向%s" % [title, "转过来了" if turned < 0 else "没变"])
	# 前面有人：每一段都砍中、不会冲进它身子（会穿过去的除外）
	var far: float = 58.0 if pass_by else 34.0
	await _stage(4000.0, far)
	p.skills.press(id)
	w = await _watch()
	var names: Array = []
	for h: Array in p.hit_log:
		names.append(h[1])
	_check(_dummy.hits.size() == need, "%s：%d 段全砍中（第 %s 个 tick）" % [title, need, "、".join(names.map(func(v: int) -> String: return str(v)))] if _dummy.hits.size() == need
		else "%s：应该砍中 %d 段，实际 %d 段（第 %s 个 tick）" % [title, need, _dummy.hits.size(), str(names)])
	if pass_by:
		_check(w["side"] == -1, "%s：从敌人身子里穿过去了" % title)
	else:
		_check(p.position.x < _dummy.rect.position.x, "%s：没冲进敌人身子（停在它前面 %.0f 像素）" % [title, _dummy.rect.position.x - p.position.x])
	if d.has("thread"):
		_check(w["thread"] > 20 and _dummy.hits.size() == need and int(_dummy.hits[-1][1]) == (1 if _dummy.rect.get_center().x < p.position.x else -1), "%s：线搭在敌人身上 %d 帧，最后一下是往主角这边拽" % [title, w["thread"]])


## 架刀反击：没人打自己收；正面轻攻击架住、跳到反击两下都砍中、不掉血；重攻击、背后、架势没起来都照样挨
func _guard(id: String, a: RefCounted, codes: Dictionary) -> void:
	var title: String = str(a.d["title"])
	var g: Dictionary = a.d["guard"]
	await _stage(4000.0, 600.0)
	var x0: float = p.position.x
	if codes.has(id):
		_press(codes[id])
	else:
		p.skills.press(id)
	_check(p.swinging and p._move == id, "%s：%s架起来" % [title, ("按 %s " % OS.get_keycode_string(codes[id])) if codes.has(id) else "代码里"])
	var w: Dictionary = await _watch()
	_check(absf(w["ticks"].size() - int(g["end"])) <= 2 and absf(p.position.x - x0) < 3.0 and p.hit_log.is_empty(), "%s：没人打，%d 帧自己收回来，人在原地" % [title, w["ticks"].size()])
	var full: int = p.hp
	var got: Array = await _struck(id, int(g["from"]) + 6, 1.0, false)
	_check(got[0] == 0 and _dummy.parried == 1 and got[1] == int(g["go"]), "%s：正面轻攻击架住了，不掉血，直接转反击（第 %d 个 tick）" % [title, got[1]])
	w = await _watch()
	_check(_dummy.hits.size() == (a.d["hits"] as Array).size() and p.position.x < _dummy.rect.position.x, "%s：反击 %d 段全砍中，没冲进敌人身子（停在它前面 %.0f 像素）" % [title, _dummy.hits.size(), _dummy.rect.position.x - p.position.x])
	_check(p.actor.anim == "idle", "%s：反击放完回到待机" % title)
	got = await _struck(id, int(g["from"]) + 6, 1.0, true)
	_check(got[0] == 1 and _dummy.parried == 0 and not p.swinging and p.actor.anim == "parry_break", "%s：重攻击架不住，架势被打破" % title)
	await _frames(70)
	p.hp = full
	got = await _struck(id, int(g["from"]) + 6, -1.0, false)
	_check(got[0] == 1 and _dummy.parried == 0, "%s：背后打来的架不住" % title)
	await _frames(70)
	p.hp = full
	got = await _struck(id, 1, 1.0, false)
	_check(got[0] == 1 and _dummy.parried == 0, "%s：刀还没架起来就挨打：照样挨" % title)
	await _frames(70)
	p.hp = full


## 第 at 个 tick 时敌人打过来一下。返回 [掉了几格血, 这一下之后招式放到第几个 tick]
func _struck(id: String, at: int, side: float, heavy: bool) -> Array:
	await _stage(4000.0, 40.0)
	var before: int = p.hp
	p._invuln = 0.0
	p.skills.press(id)
	while p.swinging and p._mv_tick < at:
		await get_tree().physics_frame
	_dummy.atk = [{"id": "t%d" % Time.get_ticks_usec(), "rect": Rect2(p.position.x + (0.0 if side > 0.0 else -50.0), 290.0, 50.0, 30.0), "dmg": 1, "heavy": heavy,
		"from_x": p.position.x + 40.0 * side}]
	await get_tree().physics_frame
	await get_tree().physics_frame
	_dummy.atk = []
	return [before - p.hp, p._mv_tick if p.swinging else -1]


## 刀飞出去的招：远处、身后都打得到；飞着的刀和线每一帧都在；半路被影穿打断，刀不会留在天上
func _fly(id: String, a: RefCounted) -> void:
	var title: String = str(a.d["title"])
	var need: int = (a.d["hits"] as Array).size()
	await _stage(4000.0, 150.0)
	p.skills.press(id)
	var seen: int = 0
	var line: int = 0
	var ok: bool = true
	while p.swinging:
		var b: Sprite2D = p.actor.sprite.get_node_or_null("fly")
		var f: Variant = a.d["px"]["fly"][p._mv_frame]
		var on: bool = b != null and b.visible
		ok = ok and on == (f != null) and (f == null or (b.region_rect == Rect2(f[0], f[1], f[2], f[3]) and b.texture == p.actor.sprite.texture))
		seen += int(on)
		line += int(not p.skills.threads().is_empty())
		await get_tree().physics_frame
	_check(_dummy.hits.size() == need and int(_dummy.hits[-1][1]) == -1, "%s：4.4 米外的敌人 %d 段全砍中，最后一下往回拽" % [title, _dummy.hits.size()])
	_check(ok and seen > 30 and line > seen, "%s：刀在外面 %d 帧、线牵着 %d 帧，都对得上" % [title, seen, line])
	await _stage(4000.0, -110.0)
	p.skills.press(id)
	await _watch()
	_check(_dummy.hits.size() >= 1, "%s：抡的时候打得到身后 3 米的敌人（%d 下）" % [title, _dummy.hits.size()])
	await _stage(4000.0, 600.0)
	p.skills.press(id)
	while p.swinging and p._mv_tick < 25:
		await get_tree().physics_frame
	var was: bool = p.actor.sprite.get_node("fly").visible
	p.do_dodge()
	await get_tree().physics_frame
	_check(was and not p.actor.sprite.get_node("fly").visible and p.skills.threads().is_empty(), "%s：刀飞在外面时影穿：刀和线马上收掉" % title)
	await _frames(60)


## 步子按敌人远近收放的招（act.json 的 aim）：从贴着身到够得着的最远处，后面几刀都得砍中，而且人停在该停的那一边；
## 它半路走过来、退开，最后一刀也得砍中；再远就照原样走，一步不多。
func _reach(id: String, a: RefCounted) -> void:
	var title: String = str(a.d["title"])
	var need: int = (a.d["hits"] as Array).size()
	var w: Dictionary = a.d["aim"][0]
	var past: bool = w["side"] == "past"
	var on: Callable = func(t: int) -> float: return float(a.d["adv"][a.frame_at(t)])
	var from: float = on.call(int(w["from"]) - 1)
	var to: float = on.call(int(w["to"]))
	var by: float = on.call(int(w["by"]))
	var reach: float = from + (to - from) * float(w["max"]) + by - to + (-float(w["keep"]) - 16.0 if past else float(w["keep"]))
	var full: Array = []
	var bad: Array = []
	var stops: Array = []
	for i: int in range(7):
		var far: float = lerpf(14.0, reach - 3.0, i / 6.0)
		await _stage(4000.0, far)
		p.skills.press(id)
		var gap: float = INF
		while p.swinging:
			if p._mv_tick <= int(w["by"]):
				gap = p.position.x - _dummy.rect.end.x if past else _dummy.rect.position.x - p.position.x
			await get_tree().physics_frame
		stops.append(roundf(gap))
		var got: Array = p.hit_log.map(func(h: Array) -> int: return h[1])
		if got.size() == need:
			full.append(far)
		if got.size() < need or gap < minf(far, float(w["keep"])) - 12.0 or gap > float(w["keep"]) + 12.0:
			bad.append("离 %.1f 米：砍中 %s，停在 %.0f 像素" % [far / 34.2857, str(got), gap])
	_check(bad.is_empty(), "%s：从贴身到 %.1f 米外都砍得到（%d 段全中的最远 %.1f 米），第 %d 个 tick 停在它%s %s 像素" % [title, (reach - 3.0) / 34.2857, need,
		(full.max() if not full.is_empty() else 0.0) / 34.2857, int(w["by"]), "身后" if past else "跟前", str(stops)] if bad.is_empty() else "%s：%s" % [title, "；".join(bad)])
	bad.clear()
	for v: float in [-40.0, 30.0]:              # 它一路走过来（1.2 米每秒）、往后退（0.9 米每秒）
		await _stage(4000.0, 70.0)
		p.skills.press(id)
		while p.swinging:
			var side: float = signf(_dummy.rect.get_center().x - p.position.x)
			if absf(_dummy.rect.get_center().x - p.position.x) > 22.0 or v > 0.0:
				_dummy.px += v * side / 60.0
			await get_tree().physics_frame
		var last: int = int(p.hit_log[-1][1]) if not p.hit_log.is_empty() else -1
		if last < int(a.d["hits"][-1]["t"]) - 3:
			bad.append("%s时最后一刀没砍中（砍中 %s）" % ["走过来" if v < 0.0 else "往后退", str(p.hit_log.map(func(h: Array) -> int: return h[1]))])
	_check(bad.is_empty(), "%s：它半路走过来、往后退，最后一刀都砍得中" % title if bad.is_empty() else "%s：%s" % [title, "；".join(bad)])
	await _stage(4000.0, reach + 25.0)
	p.skills.press(id)
	var x0: float = p.position.x
	while p.swinging and p._mv_tick < int(w["to"]):
		await get_tree().physics_frame
	_check(absf(p.position.x - x0 - to) < 6.0 and p.skills.pace == 1.0, "%s：%.1f 米外够不着，照原样走（%.0f 像素）" % [title, (reach + 25.0) / 34.2857, p.position.x - x0])
	await _watch()
	if a.d.has("toss"):
		await _throw(id, a, reach)


## 掷出去的刀（act.json 的 toss）：敌人站在哪儿，刀都是一路飞过去、一路飞回手里的，中间不许有一格突然窜出去老远。
func _throw(id: String, a: RefCounted, reach: float) -> void:
	var title: String = str(a.d["title"])
	var w: Dictionary = a.d["toss"]
	var said: Array = []
	var bad: Array = []
	for far: float in [14.0, reach * 0.4, reach - 3.0, reach + 60.0, 700.0, 2600.0]:
		await _stage(4000.0, far)
		p.skills.press(id)
		var was: Vector2 = Vector2.INF
		var top: float = 0.0
		var out: float = 0.0
		var t0: int = -1
		while p.swinging and p._mv_tick <= int(w["to"]) + 1:
			await get_tree().physics_frame
			var t: int = p._mv_tick
			if t < int(w["from"]) - 1 or t == t0:
				continue
			t0 = t
			var c: Vector2 = (a.pt("hilt", p._mv_frame) + a.pt("tip", p._mv_frame)) * 0.5 + p.skills.fly_off
			var at: Vector2 = p.position + Vector2(c.x * p._mv_face, c.y)
			if was != Vector2.INF:
				top = maxf(top, at.distance_to(was))
			was = at
			out = maxf(out, absf(at.x - p.position.x))
		said.append("离 %.1f 米最快一格 %.0f 像素、最远离人 %.1f 米" % [far / 34.2857, top, out / 34.2857])
		if top > THROW_STEP:
			bad.append(said[-1])
		await _watch()
	_check(bad.is_empty(), "%s：掷出去的刀飞去飞回都连得上（%s）" % [title, "，".join(said)] if bad.is_empty() else "%s：掷出去的刀半路窜了一大截：%s" % [title, "；".join(bad)])
	var when: Array = []
	for slow: float in [1.0, 0.25]:             # 慢镜里（完美影穿）刀跟着一起慢：差不多还是那个 tick 打中（切得碎，会晚一两个）
		await _stage(4000.0, reach * 0.7)
		p.skills.press(id)
		main.slowmo(slow, 30.0)
		while p.swinging and p._mv_tick <= int(w["to"]):
			await get_tree().physics_frame
		when.append(int(p.hit_log[0][1]) if not p.hit_log.is_empty() else -1)
		main.slowmo(1.0, 0.0)
		await _watch()
	_check(when[0] > 0 and absi(when[0] - when[1]) <= 2, "%s：平时第 %d 个 tick 打中，四分之一慢镜里第 %d 个" % [title, when[0], when[1]])


## 规矩：敌人站得近一点、远一点，每一下掉血的那一刻，刀都要真的在它身上。差一个 tick（1/60 秒）以内算当场。
func _honest(id: String, a: RefCounted) -> void:
	var title: String = str(a.d["title"])
	var pass_by: bool = not (a.d.get("through", []) as Array).is_empty()
	var said: Array = []
	var bad: Array = []
	for far: float in ([34.0, 90.0, 150.0] if a.d.has("rope") else [44.0, 58.0, 72.0] if pass_by else [24.0, 34.0, 46.0]):
		await _stage(4000.0, far)
		p.skills.press(id)
		if a.d.has("guard"):
			while p._mv_tick < int(a.d["guard"]["from"]) + 6:
				await get_tree().physics_frame
			_dummy.atk = [{"id": "h%d" % Time.get_ticks_usec(), "rect": Rect2(p.position.x, 290.0, 50.0, 30.0), "dmg": 1, "heavy": false, "from_x": p.position.x + 40.0}]
			await _frames(2)
			_dummy.atk = []
		await _watch()
		var late: Array = []
		for l: Array in _dummy.log:
			var off: int = _off(a, l)
			late.append(off)
			if absi(off) > 1:
				bad.append("离 %.0f 像素、第 %d 个 tick 差 %d" % [far, l[0], off])
		said.append("离 %.1f 米 %d 下" % [far / 34.2857, late.size()])
	_check(bad.is_empty(), "%s：掉血的那一刻刀都在敌人身上（%s）" % [title, "，".join(said)] if bad.is_empty() else "%s：掉血时刀不在敌人身上：%s" % [title, "；".join(bad)])


## 这一下掉血和“刀真的碰着它”差几个 tick：0 = 就在这一刻，正数 = 刀后来才到（出早了），负数 = 刀早就过去了（出晚了），99 = 前后都没碰着。
func _off(a: RefCounted, l: Array) -> int:
	var h: Dictionary = {}
	for q: Dictionary in a.d["hits"]:
		if int(l[0]) >= int(q["t"]):
			h = q
	if str(h.get("who", "")) == "threaded":
		return 0 if _speed(a, "hilt", int(l[0])) > 2.0 else 99      # 拽线：线还连着，手里的刀正在猛拽
	if bool(h.get("body", false)):
		var box: Array = h["rects"][clampi(int(l[0]) - int(h["t"]), 0, h["rects"].size() - 1)]
		return 0 if (l[2] as Rect2).position.x - (l[1] as Vector2).x <= float(box[2]) and _speed(a, "shoulder", int(l[0])) > 2.0 else 99      # 拿身子撞的：框的前沿就是肩膀
	for k: int in [0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6]:
		if _touch(a, l, int(l[0]) + k, bool(h.get("line", false))):
			return k
	return 99


## 第 t 个 tick 那一下，刀从上一个 tick 的位置扫到这个 tick 的位置，扫没扫到敌人的框。line = 牵刀的线绷直了，线扫到也算。
func _touch(a: RefCounted, l: Array, t: int, line: bool) -> bool:
	if t < 1 or t >= a.total:
		return false
	var q: PackedVector2Array = PackedVector2Array()
	for k: int in [t - 1, t]:
		var f: int = a.frame_at(k)
		var at: Vector2 = l[1] + (l[3] as Vector2) + Vector2(float(a.d["adv"][f]) - float(a.d["adv"][a.frame_at(int(l[0]))]), 0.0)
		var c: Variant = a.d["px"]["fly"][f] if a.d["px"].has("fly") else null
		if c != null:                               # 刀飞在外面：就是那一格图占的地方
			q.append_array([at + Vector2(-float(c[4]), -float(c[5])), at + Vector2(float(c[2]) - float(c[4]), float(c[3]) - float(c[5]))])
			if line and a.d["rope"][f] != null:
				q.append(at + Vector2(float(a.d["rope"][f][-2]), float(a.d["rope"][f][-1])))
				q.append(at + Vector2(float(a.d["rope"][f][0]), float(a.d["rope"][f][1])))
		else:
			q.append_array([at + a.pt("hilt", f), at + a.pt("tip", f)])
	var r: Rect2 = (l[2] as Rect2).grow(1.5)
	var box: PackedVector2Array = PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	return not Geometry2D.intersect_polygons(Geometry2D.convex_hull(q), box).is_empty()


func _speed(a: RefCounted, what: String, t: int) -> float:
	var top: float = 0.0
	for k: int in [t - 1, t, t + 1]:
		var f0: int = a.frame_at(k - 1)
		var f1: int = a.frame_at(k)
		top = maxf(top, (a.pt(what, f1) - a.pt(what, f0) + Vector2(float(a.d["adv"][f1]) - float(a.d["adv"][f0]), 0.0)).length() * 60.0 / 34.2857)
	return top


## 大招：前面几下照样掉血，但残血的也撑到最后一刀砍上去才断；带护身的那一段挨不着打，影穿照样能走开。
func _spare(id: String, a: RefCounted) -> void:
	var title: String = str(a.d["title"])
	var hs: Array = a.d["hits"]
	await _stage(4000.0, 34.0)
	_dummy.hp = 2.0
	p.skills.press(id)
	var died: int = -1
	while p.swinging:
		if died < 0 and _dummy.hp <= 0.0:
			died = p._mv_tick
		await get_tree().physics_frame
	var last: int = int(hs[-1]["t"])
	_check(_dummy.hits.size() == hs.size() and died >= last - 3 and died <= last + 1, "%s：只剩 2 点血的敌人也撑到最后一刀，刀砍上去（第 %d 个 tick）当场断" % [title, died])
	for w: Array in a.d.get("safe", []):
		await _stage(4000.0, 34.0)
		p.skills.press(id)
		while p.swinging and p._mv_tick < int(w[0]) + 4:
			await get_tree().physics_frame
		var hp0: int = p.hp
		p._invuln = 0.0
		_dummy.atk = [{"id": "safe", "rect": p.hurt_rect(), "dmg": 1, "heavy": true}]
		await _frames(2)
		_dummy.atk = []
		_check(p.hp == hp0 and p.swinging, "%s：第 %d–%d 个 tick 收尾那两刀挨打不断" % [title, int(w[0]), int(w[1])])
		p.do_dodge()
		_check(not p.swinging and p._dodge_t >= 0.0, "%s：收尾时照样能影穿走开" % title)
		await _frames(60)


## 分级：小怪砍中会被推开，精英、BOSS 推不动（12-22 用户定）
func _elite() -> void:
	var moved: Array = []
	for hp: float in [6.0, 26.0]:
		await _stage(4000.0, 34.0)
		_dummy.max_hp = hp
		var x0: float = _dummy.px
		p.skills.press("liebei")
		await _watch()
		await _frames(20)
		moved.append(_dummy.px - x0)
	_check(moved[0] > 20.0 and moved[1] == 0.0, "裂碑砍中：小怪推开 %.1f 米，精英和 BOSS 一步不动" % (moved[0] / 34.2857))


## 收招能走开；半空被影穿打断：人从那个高度落下来，不是瞬间贴回地面
func _cancel() -> void:
	await _stage(4000.0, 600.0)
	p.skills.press("chansi")
	var free: int = int(p.skills.packs["chansi"].d["free"])
	while p.swinging and p._mv_tick < free + 1:
		await get_tree().physics_frame
	p.ai_axis = -1.0
	await _frames(2)
	var off: bool = not p.swinging and p.actor.pack == null
	await _frames(14)                           # 12-22 身子先转过去再迈步
	_check(off and p.velocity.x < 0.0, "收招时按方向：不等收完直接走开")
	p.ai_axis = 0.0
	await _stage(4000.0, 600.0)
	p.skills.press("fanyao")
	while p.swinging and p._mv_tick < 30:
		await get_tree().physics_frame
	var up: float = p.skills.lift()
	p.do_dodge()
	_check(not p.swinging and p._dodge_t >= 0.0 and 329.0 - p.position.y > up - 3.0, "翻鹞半空被影穿打断：从离地 %.0f 像素的地方接着动" % (329.0 - p.position.y))
	await _frames(60)
	_check(p.is_on_floor(), "落回地面")
	await _stage(4000.0, 600.0)
	p.skills.press("fanyao")
	while p.swinging and p._mv_tick < 30:
		await get_tree().physics_frame
	p.hp = 4
	p.take_damage(1, p.position.x + 20.0)
	_check(not p.swinging and 329.0 - p.position.y > 20.0 and p.actor.anim == "hurt", "翻鹞半空挨打：在半空受击，不是瞬间贴地")
	await _frames(80)
	p.hp = 4


## 接招：普通攻击砍完按技能马上接；逆鳞砍完接回风，正好从那一刻岔出去
func _links() -> void:
	await _stage(4000.0, 34.0)
	p.do_attack()
	while p._mv_tick < 6:
		await get_tree().physics_frame
	p.skills.press("chansi")
	var at: int = -1
	for i: int in range(60):
		if p._move == "chansi":
			at = p._mv_tick
			break
		await get_tree().physics_frame
	_check(p.move_log == ["duanshui", "chansi"] and _dummy.hits.size() >= 1 and at <= 6, "断水里提前按缠丝：断水砍完就接上（从第 %d 个 tick 放起）" % at)
	await _watch()
	await _stage(4000.0, 34.0)
	p.do_attack()
	while p._mv_tick < 8:
		await get_tree().physics_frame
	p.do_attack()
	while p._move != "nilin" or p._mv_tick < 6:
		await get_tree().physics_frame
	p.skills.press("huifeng")
	var seq: Array = []
	for i: int in range(40):
		if p._move == "huifeng":
			break
		seq = [p._move, p._mv_tick]
		await get_tree().physics_frame
	_check(p.move_log == ["duanshui", "nilin", "huifeng"] and p._mv_tick == 31, "断水、逆鳞、回风：逆鳞砍中就岔出去（%s 接第 %d 个 tick）" % [str(seq), p._mv_tick])
	await _watch()
	var who: Array = p.hit_log.map(func(h: Array) -> String: return h[0])
	_check(who == ["duanshui", "nilin", "huifeng"], "这样接只砍三刀，不重复算（%s）" % str(who))
	await _stage(4000.0, 600.0)
	p.skills.press("liebei")
	while p._mv_tick < 50:
		await get_tree().physics_frame
	p.do_attack()                               # 还没到能走开的时候就按 J：记住，到点接断水
	while p._move == "liebei" and p.swinging:
		at = p._mv_tick
		await get_tree().physics_frame
	_check(p._move == "duanshui" and p.swinging and absi(at - int(p.skills.packs["liebei"].d["free"])) <= 1, "裂碑收招里按 J：第 %d 个 tick 接上断水" % at)
	p._end_move()


## 改按键表：换键、中文名、空着、写错招名、占用的键
func _rebind() -> void:
	var path: String = p.skills.BIND_PATH
	var old: String = FileAccess.get_file_as_string(path)
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	f.store_string('{"_说明": "x", "G": "穿针", "U": "", "J": "chansi", "T": "没有这招"}')
	f.close()
	p.skills.reload()
	await _stage(4000.0, 600.0)
	_press(KEY_U)
	var none: bool = not p.swinging
	_press(KEY_G)
	_check(none and p._move == "chuanzhen" and p.swinging, "按键表改成 G = 穿针（写中文名）、U 留空：重读就生效")
	p._end_move()
	await _frames(20)
	_press(KEY_J)
	_check(p._move == "duanshui", "J 已经是挥刀：绑不上去，照常出断水")
	p._end_move()
	f = FileAccess.open(path, FileAccess.WRITE)
	f.store_string(old)
	f.close()
	p.skills.reload()
	_check(p.skills.keys.has(KEY_U) and FileAccess.get_file_as_string(path) == old, "按键表改回去")


## 九招照旧：放完技能再打一遍三连，图和位移都回到原来那套
func _nine() -> void:
	await _stage(4000.0, 34.0)
	p.do_attack()
	var got: Dictionary = {}
	for i: int in range(200):
		if p.swinging:
			got[p._move] = p.actor.pack == null and p.actor.sprite.texture == p.actor._base[0]
			if p._mv_tick == 8 and p._move != "zhezhu":
				p.do_attack()
		await get_tree().physics_frame
	_check(got == {"duanshui": true, "nilin": true, "zhezhu": true} and _dummy.hits.size() == 3, "九招照旧：J J J 还是断水、逆鳞、折竹，用原来的图集（%s）" % str(got.keys()))


## 残亭：油画主角换成这一招的图，每帧的格子、脚底对得上
func _oil() -> void:
	main._enter_room("canting")
	p.position = Vector2(4760, 329)
	main._place_camera(true)
	main.enemy.passive = true
	_dummy.rect = Rect2(9000, 0, 1, 1)
	await _frames(20)
	var oil: Node = main.room.oil
	for id: String in p.skills.packs:
		var a: RefCounted = p.skills.packs[id]
		p.position = Vector2(4900, 329)
		p.velocity = Vector2.ZERO
		p._set_facing(1)
		await _frames(10)
		p.skills.press(id)
		var ok: bool = true
		var seen: int = 0
		var out: int = 0
		while p.swinging:
			await get_tree().process_frame
			if p.swinging and p.actor.pack != null:
				oil._sync_hero()
				var b: Sprite2D = oil.hero.get_node_or_null("fly")
				var f: Variant = a.d["oil"]["fly"][p.actor.pose_i] if a.d["oil"].has("fly") else null
				var r: Array = a.d["oil"]["rects"][p.actor.pose_i]
				ok = ok and (b != null and b.visible) == (f != null) and (f == null or (f[0] == r[0] and b.region_rect == Rect2(f[1], f[2], f[3], f[4])))
				out += int(f != null)
				ok = ok and oil.hero.region_rect == Rect2(r[1], r[2], r[3], r[4]) and oil.hero.offset == -Vector2(r[5], r[6]) \
					and oil.hero.texture != null and oil.hero.texture == ArtCache.tex("acts/%s/oil_%d" % [id, r[0]]) \
					and Vector2i(oil.hero.texture.get_size()) == Vector2i(a.d["oil"]["pages"][r[0]][0], a.d["oil"]["pages"][r[0]][1])
				seen += 1
		_check(ok and seen > 30, "残亭里放%s：油画主角用的是它自己的图（看了 %d 帧%s）" % [a.d["title"], seen, "，其中 %d 帧刀飞在外面" % out if out > 0 else ""])
	await _frames(5)
	oil._sync_hero()
	_check(p.actor.loco != null and oil.hero.texture != null and oil._sheet == "loco/oil", "残亭里放完技能：换回待机的图")      # 12-22 待机在 loco/ 里
	await _foes()


## 真的洇影：砍死的那一刻就断开（不慢半拍），小怪断开的身子顺着刀飞出去，精英不挪窝
func _foes() -> void:
	var got: Dictionary = {}
	for fo: Node2D in main.room.foes:
		fo.passive = true
		fo.arena_min_m = -50.0
		fo.arena_max_m = 90.0
	for fo: Node2D in main.room.foes:
		if got.has(fo.foe_name):
			continue
		var small: bool = fo.max_hp <= 10.0
		var others: Array = main.room.foes.filter(func(f: Node2D) -> bool: return f != fo)
		for f: Node2D in others:
			f.px = 9000.0                       # 别的都请到远处，免得挡刀
		fo.hidden_until_risen = false
		fo.px = 5300.0
		fo.hp = 1.0
		p.position = Vector2(5300.0 - 40.0, 329)
		p.velocity = Vector2.ZERO
		p._end_move()
		p._set_facing(1)
		await _frames(12)
		p.position.x = fo.hurt_rect().position.x - 24.0
		var x0: float = fo.px
		p.skills.press("liebei")
		var at: Array = []
		while p.swinging:
			if at.is_empty() and fo.is_dead():
				at = [p._mv_tick, fo.clip, fo.frame]
			await get_tree().physics_frame
		await _frames(10)
		got[fo.foe_name] = [at, fo.px - x0]
		var ok: bool = not at.is_empty() and int(at[0]) <= 48 and at[1] == "death" and int(at[2]) >= (2 if small else 1)
		_check(ok and (fo.px - x0 > 20.0 if small else absf(fo.px - x0) < 1.0), "%s（%s）：裂碑砍上去当场断开（第 %s 个 tick 已经放到断开那一格），%s" % [fo.foe_name, "小怪" if small else "精英",
			str(at[0]) if not at.is_empty() else "没死", "飞出去 %.1f 米" % ((fo.px - x0) / 34.2857) if small else "原地没动"])
