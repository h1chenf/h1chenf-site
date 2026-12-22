extends Node
## 技能自检（12-22，不开窗口）：godot --headless --path . -- --skilltest
## 把 acts/ 里每一招都绑到键上放一遍：按键出不出得来、每段砍没砍中、走多远、腾空时挨打的框有没有跟着抬、
## 穿不穿得过敌人、收招朝向、收招能不能走开、半空被影穿打断会不会接得住；再看按键表改了生不生效、九招有没有受影响、
## 残亭（油画房间）里放的是不是这一招自己的图。每条打印 [skilltest]，全过退出码 0。
## 加了新招不用改这里：它照每招自己的 act.json 检查。

const ActPack: GDScript = preload("res://act_pack.gd")

class Dummy extends Node2D:
	var rect: Rect2
	var hits: Array = []
	func hurt_rect() -> Rect2:
		return rect
	func is_hittable() -> bool:
		return true
	func take_hit(dmg: float, dir: int, _crit: bool) -> void:
		hits.append([dmg, dir])
	func active_attacks() -> Array:
		return []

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
	_dummy.rect = Rect2(x + ahead, 330.0 - h, w, h)
	_dummy.hits.clear()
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
	_dummy.add_to_group("enemy")
	main.add_child(_dummy)

	# 按键表
	var binds: Dictionary = p.skills.read_binds()
	_check(not binds.is_empty() and p.skills.keys.size() + p.skills.pads.size() == binds.size(), "按键表读进来 %d 条，全都认得" % binds.size())
	var codes: Dictionary = {}
	for c: int in p.skills.keys:
		codes[p.skills.keys[c]] = c

	for id: String in DirAccess.get_directories_at("res://acts"):
		var a: RefCounted = p.skills.learn(id)
		if a == null:
			_check(false, "acts/%s 读不出来" % id)
			continue
		if not a.loops():
			await _one(id, a, codes)
	await _cancel()
	await _links()
	await _rebind()
	await _nine()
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


## 收招能走开；半空被影穿打断：人从那个高度落下来，不是瞬间贴回地面
func _cancel() -> void:
	await _stage(4000.0, 600.0)
	p.skills.press("chansi")
	var free: int = int(p.skills.packs["chansi"].d["free"])
	while p.swinging and p._mv_tick < free + 1:
		await get_tree().physics_frame
	p.ai_axis = -1.0
	await _frames(2)
	_check(not p.swinging and p.velocity.x < 0.0 and p.actor.pack == null, "收招时按方向：不等收完直接走开")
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
		while p.swinging:
			await get_tree().process_frame
			if p.swinging and p.actor.pack != null:
				oil._sync_hero()
				var r: Array = a.d["oil"]["rects"][p.actor.pose_i]
				ok = ok and oil.hero.region_rect == Rect2(r[0], r[1], r[2], r[3]) and oil.hero.offset == -Vector2(r[4], r[5]) \
					and oil.hero.texture != null and oil.hero.texture.get_width() == int(a.d["oil"]["sheet"][0])
				seen += 1
		_check(ok and seen > 30, "残亭里放%s：油画主角用的是它自己的图（看了 %d 帧）" % [a.d["title"], seen])
	await _frames(5)
	oil._sync_hero()
	_check(oil.hero.texture == oil.tex("hero/idle"), "残亭里放完技能：换回待机的图")
