extends Node
## 走、跑、停、转身、影穿、起跳落地的自检（12-22，不开窗口）：godot --headless --path . -- --locotest [只跑哪几段，用逗号隔开]
## 规则和烘图那边逐格对一遍；再在关卡里真按键：起步、停下、回头、影穿各要多久、走多远，能不能随时被打断，
## 踩着地的脚动没动，跳多高多久变没变，半空里掉头、影穿、出招，慢镜、台阶、顶墙，残亭（油画房间）里用的是不是这一套的图。
## 每条打印 [locotest]，全过退出码 0。

const HeroLoco: GDScript = preload("res://hero_loco.gd")
const M: float = 34.2857                    # 一米几像素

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
	print("[locotest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _frames(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


## 站到 x 那里，朝 f，等到真站住。
func _stage(x: float, f: int = 1) -> void:
	p.use_ai_axis = true
	p.ai_axis = 0.0
	p.ai_run = true
	p.ai_up = false
	p.ai_down = false
	p._end_move()
	p._leave_loco()
	p._dodge_t = -1.0
	p._dodge_cd = 0.0
	p._dash_atk_t = 0.0
	p._land_t = 0.0
	p.hp = 4
	p.loco.ask = 0
	p.position = Vector2(x, 329)
	p.velocity = Vector2.ZERO
	p._set_facing(f)
	p.actor.set_facing(f)
	p.actor.play("idle", true)
	p.move_log.clear()
	_dummy.hits.clear()
	await _frames(12)


## 按住 dir 过 k 个物理帧，记下每一帧在哪、放的哪一格、脚钉在哪一列。
func _hold(dir: float, run: bool, k: int, out: Array = []) -> Array:
	p.ai_axis = dir
	p.ai_run = run
	for i: int in range(k):
		await get_tree().physics_frame
		out.append(_now())
	return out


func _now() -> Dictionary:
	var f: float = p.loco._foot[p.loco._img[p.loco.id]] if p.loco.active else NAN
	var col: float = NAN
	if not is_nan(f):
		col = p.position.x + p.actor.position.x + float(p.loco.face) * floorf(f + 0.5)
	return {"x": p.position.x, "y": p.position.y, "face": p.actor.facing, "clip": p.loco.clip() if p.loco.active else "", "id": p.loco.id, "col": col,
		"foot": p.position.x + float(p.loco.face) * f, "anim": p.actor.anim, "floor": p.is_on_floor(), "s": p.loco._s}


## 从第几帧起满足 f；没有 = -1
func _first(log: Array, f: Callable) -> int:
	for i: int in range(1, log.size()):
		if f.call(log[i], log[i - 1]):
			return i
	return -1


func _run() -> void:
	main = p.fx
	while main.state != "play":
		await get_tree().process_frame
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var at: int = args.find("--locotest") + 1
	var only: PackedStringArray = args[at].split(",") if at < args.size() else PackedStringArray()
	main._enter_room("luobiying")
	main.enemy.passive = true
	_dummy = Dummy.new()
	_dummy.rect = Rect2(9000, 0, 1, 1)
	_dummy.add_to_group("enemy")
	main.add_child(_dummy)
	var parts: Dictionary = {"规则": _trace, "走跑": _walk_run, "回头": _turns, "键盘": _keys, "影穿": _dodge, "打断": _cut_in, "接回": _back_to,
		"慢镜": _slow, "起跳": _jump, "掉头": _air_turn, "半空": _air, "台阶": _wall_stairs, "残亭": _oil}
	for nm: String in parts:
		if only.is_empty() or nm in only:
			await (parts[nm] as Callable).call()
	print("[locotest] ", "全部通过（%d 条）" % _n if _fails.is_empty() else "没过 %d / %d：%s" % [_fails.size(), _n, "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


## 乱按 100 秒，和烘图那边的规则一格一格对。
func _trace() -> void:
	var l: RefCounted = HeroLoco.new()
	l.enter("idle", 0, 1, 0, false, 1, false, false)
	_check(l.ready and l.clips.size() > 150, "动作表读进来 %d 段、%d 格" % [l.clips.size(), l._img.size()])
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://loco/trace.json"))
	var t: int = 0
	var x: float = 0.0
	var bad: int = -1
	var off: float = 0.0
	for k: Array in d["keys"]:
		if int(k[3]) != 0:
			l.dodge(int(k[3]))
		for q: int in range(int(k[0])):
			x += l.tick(int(k[1]), bool(int(k[2])))
			if bad < 0 and l.id * 2 + (1 if l.face < 0 else 0) != int(d["at"][t]):
				bad = t
			t += 1
			if t % 60 == 0:
				off = maxf(off, absf(x - float(d["x"][t / 60 - 1])))
	_check(bad < 0 and off < 0.2, "乱按 %d 个 tick：放哪一格、朝哪边、走到哪，和烘图那边一样" % t if bad < 0 else "乱按到第 %d 个 tick 就和烘图那边不一样了" % bad)


func _walk_run() -> void:
	for run: bool in [false, true]:
		var nm: String = "跑" if run else "走"
		var full: float = 150.0 if run else 68.0
		await _stage(3900.0)
		var log: Array = await _hold(1.0, run, 90)
		var v: Callable = func(a: Dictionary, b: Dictionary) -> bool: return (a["x"] - b["x"]) * 60.0 > full * 0.95
		var t0: int = _first(log, v)
		var sp: float = (log[89]["x"] - log[59]["x"]) * 2.0
		_check(absf(sp - full) < full * 0.03, "%s起来每秒 %.0f 像素（和原来一样 %.0f）" % [nm, sp, full])
		_check(t0 > 0 and t0 <= 18, "站着起步%s：第 %d 帧到全速" % [nm, t0])
		_check(_feet(log), "%s的时候踩着地的脚钉在同一列像素上" % nm)
		var x0: float = p.position.x
		var out: Array = await _hold(0.0, run, 60)
		var still: int = _first(out, func(a: Dictionary, b: Dictionary) -> bool: return absf(a["x"] - b["x"]) < 0.01)
		var gone: float = (out[59]["x"] - x0) / M
		_check(gone > 0.03 and gone < (1.3 if run else 0.6) and still < 34, "松开%s：滑 %.2f 米、第 %d 帧站住" % [nm, gone, still])
		_check(_feet(out), "刹停的时候脚不滑")
		_check(out[59]["anim"] == "idle", "停下后回到待机")
	# 点一下就松
	await _stage(3900.0)
	var y: Array = await _hold(1.0, false, 3)
	y = await _hold(0.0, false, 50, y)
	_check(p.actor.anim == "idle" and absf(y[-1]["x"] - 3900.0) < 0.8 * M, "点一下方向：挪 %.2f 米就站回去" % ((y[-1]["x"] - 3900.0) / M))


## 踩着的脚：动作里这只脚没动，画出来就得在同一列像素上。动作里自己往前蹭的（刹车头几格蹭十来厘米）、换了一只脚的不算；
## 换动作的那一格差 1 个像素以内也不算。
func _feet(log: Array) -> bool:
	var ok: bool = true
	for i: int in range(1, log.size()):
		var a: Dictionary = log[i - 1]
		var b: Dictionary = log[i]
		if is_nan(a["col"]) or is_nan(b["col"]):
			continue
		var d: float = absf(a["col"] - b["col"])
		var own: float = absf(a["foot"] - b["foot"])
		if d > (1.01 if a["clip"] != b["clip"] else 0.01) and own < 0.05:
			ok = false
			print("[locotest]   脚从 %.2f 挪到 %.2f，%s 接 %s 第 %d 格" % [a["col"], b["col"], a["clip"], b["clip"], i])
		if absf(b["col"] - b["foot"]) > 0.76:
			ok = false
			print("[locotest]   画的脚离真正的位置 %.2f 像素，%s 第 %d 格" % [b["col"] - b["foot"], b["clip"], i])
	return ok


func _turns() -> void:
	var back_from := func(log: Array, x0: float) -> Array:      # [第几帧转过来, 第几帧往回走, 多冲几米, 第几帧回到按下的地方]
		var top: float = 0.0
		var home: int = -1
		for i: int in log.size():
			top = maxf(top, log[i]["x"] - x0)
			if home < 0 and i > 2 and log[i]["x"] <= x0:
				home = i + 1
		return [_first(log, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0),
			_first(log, func(a: Dictionary, b: Dictionary) -> bool: return a["x"] < b["x"]), top / M, home]
	await _stage(4000.0)
	await _hold(1.0, false, 60)
	var log: Array = await _hold(-1.0, false, 70)
	var r: Array = back_from.call(log, 4000.0 + 60.0)
	_check(r[0] > 3 and r[0] < 20 and r[1] > 0 and r[1] < 20 and p.velocity.x < -60.0, "走着回头：第 %d 帧转过来，第 %d 帧往回走" % [r[0], r[1]])
	_check(_feet(log), "走着回头的时候脚不滑")
	# 跑着：随便哪一步往回按，都是马上拧过去，冲出去的距离也差不多
	var worst: Array = [0, 0, 0.0, 0]
	var feet: bool = true
	for j: int in 7:
		await _stage(3900.0)
		await _hold(1.0, true, 40 + j * 6)
		var x0: float = p.position.x
		log = await _hold(-1.0, true, 30)
		r = back_from.call(log, x0)
		for i: int in 4:
			worst[i] = maxf(worst[i], r[i] if r[i] > 0 else 99.0)
		feet = _feet(log) and feet
	_check(worst[0] <= 7 and worst[1] <= 7 and worst[2] <= 0.32 and worst[3] <= 13 and p.velocity.x < -148.0,
		"跑着往回按，七个步点里最慢的：第 %d 帧转过来，第 %d 帧往回走，多冲 %.2f 米，第 %d 帧回到按下的地方" % worst)
	_check(feet, "跑着回头的时候脚不滑")
	await _stage(4000.0)                                        # 左右来回快按：每次都跟得上，最后朝哪边按就往哪边跑
	await _hold(1.0, true, 40)
	var span: Array = [p.position.x, p.position.x]
	for j: int in 8:
		for q: Dictionary in await _hold(-1.0 if j % 2 == 0 else 1.0, true, 14):
			span = [minf(span[0], q["x"]), maxf(span[1], q["x"])]
	log = await _hold(-1.0, true, 16)
	_check(p.actor.facing == -1 and p.velocity.x < -148.0 and span[1] - span[0] < 2.2 * M, "左右来回快按 8 次：都在 %.1f 米里来回，最后往左跑" % ((span[1] - span[0]) / M))
	await _stage(4000.0)
	var y: Array = await _hold(-1.0, false, 2)
	y = await _hold(0.0, false, 50, y)
	_check(p.facing == -1 and p.actor.facing == -1 and p.actor.anim == "idle", "站着点一下反方向：身子转过去站好（第 %d 帧转过来）" % _first(y, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0))


func _key(code: Key, down: bool) -> void:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = down
	Input.parse_input_event(e)


## 真按键盘往回跑（上面那些是直接给方向的）：手指叠着换键、松开再按、连点出来的跑，都不许先刹住、不许变成走。
func _keys() -> void:
	var stops: Callable = func(log: Array) -> bool: return log.any(func(q: Dictionary) -> bool: return String(q["clip"]).begins_with("刹"))
	var left: Callable = func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0
	await _stage(3800)
	p.use_ai_axis = false
	_key(KEY_CTRL, true)
	_key(KEY_D, true)
	await _frames(40)
	_key(KEY_A, true)                                       # 右边还没松，左边先按下了
	var log: Array = await _watch(6)
	_key(KEY_D, false)
	log = await _watch(30, log)
	var f: int = _first(log, left)
	_check(f >= 0 and f <= 8 and not stops.call(log) and p.velocity.x < -145.0, "两个方向键叠着换：第 %d 帧转过脸，没先刹住，接着往回跑" % f)
	_key(KEY_D, true)
	await _frames(4)
	_key(KEY_D, false)                                      # 后按的那个松开了，先按的还按着
	await _frames(40)
	_check(p.actor.facing < 0 and p.velocity.x < -145.0, "点一下反方向又松开：还照先按着的那边跑")
	_key(KEY_CTRL, false)
	_key(KEY_A, false)
	await _frames(50)
	_key(KEY_D, true)                                       # 连点两下跑起来，不按 Ctrl
	await _frames(4)
	_key(KEY_D, false)
	await _frames(9)
	_key(KEY_D, true)
	await _frames(40)
	var run: bool = p.velocity.x > 145.0
	_key(KEY_D, false)
	await _frames(4)
	_key(KEY_A, true)
	log = await _watch(34)
	f = _first(log, left)
	_check(run and f >= 0 and f <= 10 and p.velocity.x < -145.0, "连点跑起来，松开 4 帧再往回按：第 %d 帧转过脸，还是跑，不用重新连点" % f)
	_key(KEY_A, false)
	await _frames(30)
	_key(KEY_A, true)
	await _frames(40)
	_check(p.velocity.x < -60.0 and p.velocity.x > -75.0, "松开半秒再按：是走（%.0f 像素/秒）" % p.velocity.x)
	_key(KEY_A, false)
	await _frames(4)
	p.use_ai_axis = true


## 什么都不按，只记 k 帧。
func _watch(k: int, out: Array = []) -> Array:
	for i: int in range(k):
		await get_tree().physics_frame
		out.append(_now())
	return out


func _dodge() -> void:
	await _stage(3900.0)
	p.do_dodge()
	var log: Array = []
	var guard: int = 0
	for i: int in range(60):
		await get_tree().physics_frame
		log.append(_now())
		if p._dodge_t >= 0.0:
			guard += 1
	var gone: float = log[59]["x"] - 3900.0
	_check(absf(gone - 69.0) < 5.0, "站着影穿：掠出去 %.0f 像素（%.2f 米）" % [gone, gone / M])
	_check(guard >= 13 and guard <= 15, "影穿里 %d 帧刀砍不到（0.22 秒，和原来一样）" % guard)
	_check(log[2]["anim"] == "dash" and p.actor.anim == "idle" and _feet(log), "影穿从蹬地到站住脚不滑，完了回到待机")
	# 穿过敌人
	await _stage(3900.0)
	_dummy.rect = Rect2(3925, 270, 16, 60)
	p.do_dodge()
	await _frames(16)
	_check(p.position.x > 3941.0 and p._passed_enemy(), "影穿能从敌人身子里穿过去")
	p.do_attack()
	_check(p._move == "huima" and p.swinging, "穿过去马上按 J：还是回马")
	p._end_move()
	_dummy.rect = Rect2(9000, 0, 1, 1)
	# 跑着往前闪、往后闪、闪完接着跑
	for back: bool in [false, true]:
		await _stage(4000.0)
		await _hold(1.0, true, 50)
		var x0: float = p.position.x
		p.ai_axis = -1.0 if back else 1.0
		p.do_dodge()
		log = []
		await _hold(p.ai_axis, true, 50, log)
		var d: float = (log[23]["x"] - x0) * p.ai_axis
		var flip: int = _first(log, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0)
		_check(d > (45.0 if back else 75.0) and p.velocity.x * p.ai_axis > 145.0, "跑着%s闪：24 帧掠 %.0f 像素，闪完接着跑%s" % ["往后" if back else "往前", d, "，第 %d 帧转过身" % flip if back else ""])
		_check(_feet(log), "跑、闪、跑连起来脚不滑")
	# 冷却：闪完没歇够不能再闪
	await _stage(3900.0)
	p.do_dodge()
	await _frames(20)
	p.do_dodge()
	var early: bool = p._dodge_t >= 0.0
	await _frames(18)
	p.do_dodge()
	_check(not early and p._dodge_t >= 0.0, "冷却和原来一样：隔 38 帧能再闪")
	await _frames(60)


## 起步、刹车、转身、影穿落地，随便哪一刻都能出刀、跳、架刀、再闪。
func _cut_in() -> void:
	var how: Dictionary = {"起步": [1.0, 5, 1.0, 0], "刹车": [1.0, 40, 0.0, 4], "回头": [1.0, 40, -1.0, 6], "影穿落地": [0.0, 0, 0.0, 17]}
	for nm: String in how:
		var h: Array = how[nm]
		var ok: Array = []
		for act: String in ["刀", "跳", "架", "闪"]:
			await _stage(4000.0)
			if nm == "影穿落地":
				p.do_dodge()
			else:
				await _hold(h[0], true, h[1])
			await _hold(h[2], true, h[3])
			p._dodge_cd = 0.0
			match act:
				"刀":
					p.do_attack()
					await _frames(1)
					ok.append(p.swinging and p.actor.loco == null and p.actor.facing == p.facing)
				"跳":
					p.do_jump()
					await _frames(3)
					ok.append(not p.is_on_floor() and p.actor.anim == "jump_up")
				"架":
					p.do_parry()
					await _frames(1)
					ok.append(p._parry_pose > 0.0 and p.actor.anim == "parry" and absf(p.velocity.x) < 1.0)
				"闪":
					p.do_dodge()
					var safe: bool = p._dodge_t >= 0.0      # 刀从按下那一刻就砍不到了；身子最多等几格，等脚踩稳
					await _frames(6)
					ok.append(safe and p.actor.anim == "dash")
		_check(ok == [true, true, true, true], "%s到一半：出刀、跳、架刀、闪都马上出（%s）" % [nm, str(ok)])


## 从招式、架刀、受击、落地接回走、跑、站。
func _back_to() -> void:
	for act: String in ["刀", "架", "挨打", "跳"]:
		var said: Array = []
		for dir: float in [0.0, 1.0]:
			await _stage(4000.0)
			match act:
				"刀":
					p.do_attack()
				"架":
					p.do_parry()
				"挨打":
					p.take_damage(0, p.position.x + 20.0)
				"跳":
					p.do_jump()
			p.ai_axis = dir
			p.ai_run = true
			var k: int = 0
			while k < 120 and (k < 3 or not p.loco.active or p.loco.flying):
				await get_tree().physics_frame
				k += 1
			var from: String = p.loco.clip()
			await _frames(40)
			said.append("%s 第 %d 帧接 %s" % ["松手" if dir == 0.0 else "按着跑", k, from])
			_check(p.loco.active and (p.actor.anim == "idle" if dir == 0.0 else absf(p.velocity.x - 150.0) < 3.0), "%s完了：%s" % [act, said[-1]])


## 完美影穿的慢镜：身子按比例慢下来，不会一帧一格照跑。
func _slow() -> void:
	await _stage(3900.0)
	await _hold(1.0, true, 60)
	var x0: float = p.position.x
	main.slowmo(0.3, 20.0)
	await _frames(3)
	var x1: float = p.position.x
	await _frames(20)
	var v: float = (p.position.x - x1) / 20.0
	_check(v > 0.55 and v < 0.95 and x0 < x1, "慢镜里跑：每帧 %.2f 像素（平时 2.5 的三成）" % v)
	main._slow_until = 0
	while Engine.time_scale < 1.0:
		await get_tree().process_frame
	await _stage(3900.0)
	p.do_dodge()
	await _frames(5)
	main.slowmo(0.3, 20.0)
	await _frames(3)
	var xs: Array = []
	for i: int in range(12):
		await get_tree().physics_frame
		xs.append(p.position.x)
	var lo: float = 99.0
	var hi: float = 0.0
	for i: int in range(1, 12):
		lo = minf(lo, xs[i] - xs[i - 1])
		hi = maxf(hi, xs[i] - xs[i - 1])
	_check(lo > 0.8 and hi < 3.2, "慢镜里影穿：每帧挪 %.1f–%.1f 像素，匀着掠过去" % [lo, hi])
	main._slow_until = 0
	while Engine.time_scale < 1.0:
		await get_tree().process_frame


## 一直按着现在的键，等到脚沾地（最多 k 帧），记下每一帧。
func _fall(k: int = 90) -> Array:
	var out: Array = []
	while out.size() < k and (out.size() < 2 or not p.is_on_floor()):
		await get_tree().physics_frame
		out.append(_now())
	return out


## 起跳、腾空、落地：跳多高、多久和原来一样；蹬地的时候脚在地上；落地前腿已经伸好；不会在半空又跳一次，落地前一点点按的跳算数。
func _jump() -> void:
	for run: bool in [false, true]:
		await _stage(3900.0)
		var pre: Array = await _hold(1.0, true, 50) if run else []
		var nm: String = "跑着跳" if run else "原地跳"
		var y0: float = p.position.y
		p.do_jump()
		var log: Array = await _fall()
		var off: float = 0.0
		var top: float = 0.0
		var low: int = 0
		var on: int = 0
		for l: Dictionary in pre.slice(-3):                    # 按跳的前 3 帧也算：后脚正要离地的那一刻按的跳，蹬的就是跑的这一步
			on += int(not is_nan(l["col"]))
		for i: int in range(log.size() - 1):
			var t: float = float(i + 1)
			off = maxf(off, absf(y0 - log[i]["y"] - (5.6667 * t - 0.27222 * t * (t - 1.0) / 2.0)))
			top = maxf(top, y0 - log[i]["y"])
			var im: int = p.loco._img[log[i]["id"]]
			if run and not is_nan(p.loco._foot[im]):       # 蹬地：图里最低那一行就是脚底（原地跳的刀尖比脚还低，不看）
				on += 1
				var q: PackedInt32Array = p.loco._px_r.slice(im * 6, im * 6 + 6)
				low = maxi(low, absi(q[3] - q[5] - roundi(5.6667 * t - 0.27222 * t * (t - 1.0) / 2.0)))
		_check(off < 0.6 and absf(top - 62.0) < 1.5 and log.size() == 43, "%s：跳 %.0f 像素高，第 %d 帧落地，和原来一样" % [nm, top, log.size()])
		if run:
			_check(on >= 2 and low <= 1, "起跳前后脚踩着地 %d 帧，蹬地时脚底就在地面上（差 %d 像素）" % [on, low])
		_check(log[-2]["s"] > 40.0 and log[-1]["clip"].contains("落"), "%s：落地前腿伸好了（带子第 %.0f 格），接 %s" % [nm, log[-2]["s"], log[-1]["clip"]])
		if run:
			var out: Array = await _hold(1.0, true, 30)
			_check(_feet(out) and p.velocity.x > 145.0, "落地接着跑：不停、脚不滑")
	# 按得快不会在半空又跳一次
	await _stage(3900.0)
	p.do_jump()
	for i: int in range(6):
		await _frames(1)
		p.do_jump()
	_check(p.velocity.y > -340.0 + 16.0 * 5.0, "起跳以后马上又按：不会在半空再跳一次")
	await _fall()
	await _frames(20)
	# 落地前提前按
	for early: int in [3, 10]:
		await _stage(3900.0)
		p.do_jump()
		await _frames(42 - early)
		p.do_jump()
		await _frames(early + 4)
		_check((p.velocity.y < -200.0) == (early == 3), "落地前 %d 帧按了跳：%s" % [early, "脚一沾地就跳" if early == 3 else "太早了，不算"])
		await _fall()
	# 落地还蹲着的时候：接着跳、闪、往回走都能马上动
	for act: String in ["跳", "闪", "回头"]:
		await _stage(3900.0)
		p.do_jump()
		await _fall()
		await _frames(4)
		match act:
			"跳":
				p.do_jump()
				await _frames(2)
				_check(not p.is_on_floor(), "落地蹲着又跳：马上起来（接 %s）" % p.loco.clip())
				await _fall()
			"闪":
				p.do_dodge()
				await _frames(4)
				_check(p.position.x > 3903.0 and p.actor.anim == "dash", "落地蹲着又闪：马上掠出去（接 %s）" % p.loco.clip())
			"回头":
				var log: Array = await _hold(-1.0, true, 30)
				var t: int = _first(log, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0)
				_check(t > 0 and t <= 13 and p.velocity.x < -90.0, "落地蹲着往回按：边起身边转，第 %d 帧转过来，接着就跑" % t)


## 半空掉头：出招的方向按下就变，画出来的身子是拧过去的；拧到一半反悔就拧回来；快落地才按也来得及。
func _air_turn() -> void:
	await _stage(4000.0)
	await _hold(1.0, true, 50)
	p.do_jump()
	await _hold(1.0, true, 12)
	var x0: float = p.position.x
	var log: Array = await _hold(-1.0, true, 1)
	_check(p.facing == -1 and p.actor.facing == 1 and p.position.x < x0, "跨到半空往回按：马上往回飞，身子还没转")
	await _hold(-1.0, true, 24, log)
	var flip: int = _first(log, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0)
	var spun: int = 0
	for q: Dictionary in log:
		spun += int(q["clip"].contains("转"))
	_check(flip >= 7 and flip <= 14 and spun >= 7, "身子拧过去：第 %d 帧转过来，中间 %d 帧是侧着、背着的" % [flip, spun])
	var down: Array = await _fall()
	_check(down[-1]["face"] == -1 and down[-1]["clip"].ends_with("跑"), "落地接着往回跑（%s）" % down[-1]["clip"])
	# 反悔
	await _stage(4000.0)
	await _hold(1.0, true, 50)
	p.do_jump()
	await _hold(1.0, true, 14)
	log = await _hold(-1.0, true, 7)
	var half: String = p.loco.clip()
	await _hold(1.0, true, 14, log)
	var turned: int = _first(log, func(a: Dictionary, _b: Dictionary) -> bool: return a["face"] < 0)
	_check(half.contains("转") and turned < 0 and not p.loco.clip().contains("转"), "拧到一半又按回来：倒着拧回去，没翻面")
	await _fall()
	# 快落地才按
	await _stage(4000.0)
	await _hold(1.0, true, 50)
	p.do_jump()
	await _hold(1.0, true, 37)
	await _hold(-1.0, true, 1)
	down = await _fall(20)
	await _hold(-1.0, true, 6)
	_check(down[-1]["floor"] and p.actor.facing == -1 and p.velocity.x < -100.0, "落地前 5 帧才往回按：落地就朝新的那边跑")


## 半空影穿：往前、往身后都没有蹬地、落地那几格，高度不变，掠完往下掉；脚还没离地就按的，贴着地闪；半空里出招、出完接着落。
func _air() -> void:
	for back: bool in [false, true]:
		await _stage(3900.0)
		p.do_jump()
		await _frames(14)
		var y: float = p.position.y
		var x0: float = p.position.x
		p.ai_axis = -1.0 if back else 0.0
		p.do_dodge()
		var clean: bool = true
		var lift: bool = true
		var flip: int = 0
		var k: int = 0
		while p._dodge_t >= 0.0:
			await get_tree().physics_frame
			k += 1
			if p.actor.facing < 0 and flip == 0:
				flip = k
			if p._dodge_t >= 0.0:
				clean = clean and is_nan(p.loco._foot[p.loco._img[p.loco.id]]) and (p.loco.clip() == "影穿" or p.loco.clip().contains("闪"))
				lift = lift and absf(p.position.y - y) < 0.5
		p.ai_axis = 0.0
		var gone: float = (p.position.x - x0) * (-1.0 if back else 1.0)
		_check(clean and lift and gone > 50.0 and gone < 66.0, "半空%s影穿：平着掠 %.0f 像素，放的全是腾空那几格%s" % ["往身后" if back else "", gone, "，第 %d 帧拧过来" % flip if back else ""])
		if back:
			_check(flip >= 4 and flip <= 8, "往身后影穿是边掠边拧，不是一下子翻面")
		await _fall()
		await _frames(40)
		_check(p.is_on_floor() and p.actor.anim == "idle", "掠完落回地上站好")
	await _stage(3900.0)
	var g: float = p.position.y
	p.do_jump()
	await _frames(2)
	p.do_dodge()
	await _frames(3)
	_check(p.is_on_floor() and absf(p.position.y - g) < 0.5 and p.actor.anim == "dash", "刚按跳、脚还没离地就影穿：贴着地闪")
	await _frames(60)
	# 半空出招
	for act: String in ["踏云", "断岳"]:
		await _stage(3900.0)
		p.do_jump()
		await _frames(16)
		p.ai_down = act == "断岳"
		p.do_attack()
		await _frames(1)
		var begun: bool = p.swinging and p._move == ("duanyue" if act == "断岳" else "tayun")
		p.ai_down = false
		var k: int = 0
		var fell: bool = false
		while k < 200 and (p.swinging or not p.is_on_floor()):
			await get_tree().physics_frame
			fell = fell or (not p.swinging and p.loco.active and p.loco.flying)
			k += 1
		await _frames(40)
		_check(begun and p.is_on_floor() and p.actor.anim == "idle" and p.loco.active, "半空出%s：马上出，完了落地站好%s" % [act, "，中间接回下落" if fell else ""])


func _wall_stairs() -> void:
	# 台阶：斜面上每帧横着挪的还是动作里那么多
	main._enter_room("kaichang")
	await _stage(1180.0)
	p.position = Vector2(1180.0, 299.0)
	await _frames(10)
	var log: Array = await _hold(1.0, true, 100)
	var worst: float = 0.0
	for i: int in range(40, 70):
		worst = maxf(worst, absf(log[i]["x"] - log[i - 1]["x"] - 2.5))
	_check(p.position.y < 290.0 and worst < 0.35 and _feet(log), "跑上石阶：每帧横着还是 2.5 像素（最多差 %.2f），脚不滑" % worst)
	# 顶墙：站住
	p.position = Vector2(70.0, 299.0)
	p.velocity = Vector2.ZERO
	log = await _hold(-1.0, true, 90)
	var stuck: float = absf(log[89]["x"] - log[70]["x"])
	_check(stuck < 0.01 and p.actor.anim == "idle" and p.actor.facing == -1, "顶着墙：站住，不在原地蹬腿（停在 %.0f）" % p.position.x)
	log = await _hold(1.0, true, 40)
	_check(p.velocity.x > 145.0, "离开墙照常跑起来")
	# 跳上、跳下石阶：地比平时来得早、来得晚，腿都是伸好的
	for up: bool in [true, false]:
		await _stage(1140.0 if up else 1420.0)
		p.position = Vector2(1140.0 if up else 1420.0, 299.0 if up else 253.0)
		await _hold(1.0 if up else -1.0, true, 40)
		p.do_jump()
		log = await _fall(120)
		_check(log[-1]["floor"] and log[-2]["s"] > 38.0 and log[-1]["clip"] == "跨落跑", "跳%s石阶：第 %d 帧落地，腿伸好了（带子第 %.0f 格）" % ["上" if up else "下", log.size(), log[-2]["s"]])


## 残亭：油画主角用这一套的图，格子、脚底、倒影对得上。
func _oil() -> void:
	main._enter_room("canting")
	main.enemy.passive = true
	await _stage(4800.0)
	main._place_camera(true)
	await _frames(20)
	var oil: Node = main.room.oil
	var ok: bool = true
	var seen: int = 0
	var pages: Dictionary = {}
	for step: Array in [[1.0, true, 40, ""], [0.0, true, 24, ""], [-1.0, false, 50, ""], [1.0, true, 30, ""], [1.0, true, 30, "闪"], [-1.0, true, 30, "闪"], [1.0, true, 16, "跳"], [-1.0, true, 40, ""],
			[0.0, true, 14, "跳"], [1.0, true, 60, "闪"], [0.0, false, 40, ""]]:
		p.ai_axis = step[0]
		p.ai_run = step[1]
		if step[3] == "闪":
			p._dodge_cd = 0.0
			p.do_dodge()
		elif step[3] == "跳":
			p.do_jump()
		for i: int in range(step[2]):
			await get_tree().physics_frame
			oil._sync_hero()
			var j: int = p.loco._img[p.loco.id] * 7
			var r: PackedInt32Array = p.loco._oil_r.slice(j, j + 7)
			pages[r[0]] = true
			ok = ok and oil.hero.region_rect == Rect2(r[1], r[2], r[3], r[4]) and oil.hero.offset.is_equal_approx(-Vector2(r[5], r[6] + p.loco.lift * p.loco._oil_k)) \
				and oil.hero.texture == load("res://art_cache.gd").tex("loco/oil_%d" % r[0]) and oil.hero_refl.texture == oil.hero.texture \
				and oil.hero.texture.get_width() >= r[1] + r[3] and oil.hero.texture.get_height() >= r[2] + r[4]
			seen += 1
	_check(ok and seen > 200, "残亭里走、跑、停、转、闪、跳：油画主角用的是这一套的图（看了 %d 帧，用到 %d 页）" % [seen, pages.size()])
	p.do_attack()
	await _frames(2)
	oil._sync_hero()
	_check(oil.hero.texture == oil.tex("hero/duanshui_0") and oil.hero_refl.texture == oil.hero.texture, "残亭里一出刀就换回九招的图")
	p._end_move()
