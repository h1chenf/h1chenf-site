extends Node
## 练功房自检（12-24，不开窗口）：godot --headless --path game --fixed-fps 60 -- --labtest
## 最要紧的一条：同一串按键，原速、四分之一、一格一格走，每一格人在哪、招放到第几格、对手在哪，必须一模一样。
## 不一样就说明慢放看到的不是真的那一格，这工具就没用了。
## 另外查：关着时不碰游戏；招式条上的前摇、判定、能断和 player.gd 真正的行为对不对得上；停住时按键送不送得到；
## 顿帧和慢镜在慢放里是不是按格数算；陪练打不死、别的敌人回得来；停着按 R 会不会把新的一局卡住。

const Clock = preload("res://lab/clock.gd")

static var _again: bool = false             # 按 R 重来以后又会生一个自检：第二个不跑

var main: Node
var lab: Node
var p: CharacterBody2D
var _n: int = 0
var _fails: Array[String] = []


func _ready() -> void:
	if not _again:
		_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[labtest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _frames(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


func _ticks(k: int) -> void:
	for i: int in range(k):
		await lab.ticked


## 走外框那条路送一个键，和真按键盘一样。
func _press(code: Key) -> void:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = code
	e.pressed = true
	main.view_canvas().get_parent()._input(e)


func _run() -> void:
	_again = true
	p = main.player
	_check(not lab.on and not get_tree().paused and lab._view == null, "没按 Tab：没有画面，游戏没停")
	_check(absi(Clock.ms() - Time.get_ticks_msec()) <= 1 and Clock.frames() == Engine.get_physics_frames(), "没按 Tab：游戏的钟就是真实的钟")
	_press(KEY_T)
	_check(lab._go < 0, "没按 Tab：T 没有反应")
	_press(KEY_TAB)
	_check(lab.on and lab._view.visible, "Tab 打开")
	_press(KEY_T)
	var t: int = 0
	while (lab.foe == null or main.state != "play") and t < 3000:
		await get_tree().process_frame
		t += 1
	_check(main.room_id == "canting" and lab.foe != null and str(lab.foe.foe_name) == "jiansan" and main.state == "play", "开场按 T：直接到残亭，对手是缄伞")
	await _same()
	await _step()
	await _moves()
	await _time()
	await _drill()
	await _reload()
	print("[labtest] ", "全部通过（%d 条）" % _n if _fails.is_empty() else "没过 %d 项：%s" % [_fails.size(), "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


# ---------------- 慢放看到的就是真的那一格 ----------------

## 第几格做什么。连砍、影穿、架刀、跑、跳、空中刀、技能都有。
func _script(k: int) -> void:
	match k:
		0, 12, 40, 330:
			p.do_attack()
		120, 260:
			p.do_dodge()
		150:
			p.do_parry()
		185:
			p.ai_axis = -1.0
		225:
			p.ai_axis = 1.0
		285:
			p.do_jump()
		300:
			p.do_attack()
		345:
			p.ai_axis = 0.0
		400:
			p.skills.press("chansi")


func _trace(speed: int) -> Array:
	lab.speed = 1
	await _ticks(2)
	lab._place(0)
	p.use_ai_axis = true
	p.ai_run = true
	p.ai_axis = 0.0
	p._dodge_cd = 0.0
	p._parry_cd = 0.0
	await _ticks(120)
	lab.speed = speed
	await _frames(3)
	while speed != 1 and not lab.held():
		await get_tree().process_frame
	p.loco.id = p.loco.at("idle", 0)        # 站着的呼吸放到第几格，几次要从同一格起
	lab.foe._idle(99.0)
	p._run_off = 0
	var out: Array = []
	for k: int in range(560):
		_script(k)
		if speed == 0:
			_press(KEY_PERIOD)
		await lab.ticked
		out.append([p.position, p._move if p.swinging else "", p._mv_tick, p.loco.id, p.actor.pose_i, p.actor.facing, p._stop > 0.0, lab.foe.px, lab.foe.frame,
			str(lab.foe.body.phase), snappedf(lab.foe.body.lift, 0.0001)])
	return out


func _same() -> void:
	var real: Array = await _trace(1)
	var moves: Dictionary = {}
	for r: Array in real:
		moves[r[1]] = true
	_check(moves.has("duanshui") and moves.has("nilin") and moves.has("zhezhu") and moves.has("tayun") and moves.has("chansi"), "对比用的那一串里，连砍、空中刀、技能都放出来了：%s" % ", ".join(moves.keys()))
	for s: Array in [[4, "四分之一"], [0, "一格一格走"], [2, "半速"]]:
		var slow: Array = await _trace(s[0])
		var at: int = -1
		for i: int in range(real.size()):
			if str(real[i]) != str(slow[i]):
				at = i
				break
		_check(at < 0, "%s：560 格和原速每一格都一样" % s[1] if at < 0 else "%s：第 %d 格开始不一样，原速 %s，慢放 %s" % [s[1], at + 1, real[at], slow[at]])
	lab.speed = 1


# ---------------- 停住、走一格 ----------------

func _step() -> void:
	lab._place(0)
	await _ticks(60)
	_press(KEY_4)
	await _frames(3)
	var t0: int = lab.ticks
	await _frames(20)
	_check(get_tree().paused and lab.ticks == t0, "按 4：停住，20 个物理帧一格没走")
	_press(KEY_PERIOD)
	await _frames(5)
	_check(lab.ticks == t0 + 1, "句号键：正好走一格")
	_press(KEY_J)
	await _frames(5)
	_check(p.swinging and lab.ticks == t0 + 2 and lab.rows[0]["name"] == "断水" and lab.rows[0]["at"] == 0, "停着按 J：出断水，停在第 1 格")
	for i: int in range(5):
		_press(KEY_PERIOD)
	await _frames(10)
	_check(p._mv_tick == 5 and lab.rows[0]["at"] == 5, "再按五下：第 6 格，条上也是第 6 格")
	_press(KEY_J)
	await _frames(3)
	_check(p._combo_queued and p._mv_tick == 5, "停着提前按下一刀：记住了，没多走")
	_press(KEY_3)
	await _frames(3)
	t0 = lab.ticks
	await _frames(40)
	_check(absi(lab.ticks - t0 - 10) <= 1, "四分之一：40 个物理帧走了 %d 格" % (lab.ticks - t0))
	_press(KEY_1)
	await _frames(3)
	_check(not get_tree().paused, "按 1：回到原速")
	await _ticks(90)


# ---------------- 条上写的和真的一样 ----------------

func _moves() -> void:
	for id: String in p.moves:
		var ground: bool = id not in ["tayun", "duanyue"]
		lab._place(1 if id == "huima" else 0)
		p.use_ai_axis = true
		p.ai_axis = 0.0
		await _ticks(40)
		if not ground:
			p.do_jump()
			await _ticks(12)
		if p.skills.packs.has(id):
			p.skills.press(id)
		else:
			p._start_move(id)
		var bad: PackedStringArray = PackedStringArray()
		var cut: int = 0
		var seen: int = 0
		while seen < 400:
			await lab.ticked
			if not p.swinging or p._move != id:
				break
			seen += 1
			var r: Dictionary = lab.rows[0]
			var k: int = p._mv_tick
			if r["id"] != id or r["at"] != k:
				bad.append("第 %d 格：条上是 %s 第 %d 格" % [k + 1, r["id"], r["at"] + 1])
				continue
			var open: bool = false
			for w: Array in p._mv[id]["hit"]:
				open = open or (k >= int(w[0]) and k < int(w[1]))
			cut += int(open)
			if p._stop > 0.0:
				continue
			if open != (r["ph"][k] == lab.HIT):
				bad.append("第 %d 格判定不对" % (k + 1))
			if (r["free"][k] == 2) != p._in_recovery() and p.is_on_floor():
				bad.append("第 %d 格能不能断不对" % (k + 1))
			if not lab.cuts(p).is_empty() and not open:
				bad.append("第 %d 格不该有攻击框" % (k + 1))
		if id == "huizhen":
			_check(seen > 0 and bad.is_empty() and lab.rows[0]["ph"].has(lab.GUARD), "回针（没人打）：条上标出架得住的那几格")
			continue
		_check(seen > 0 and cut > 0 and bad.is_empty(), "%s：%d 格，条上的段落和真的一样%s" % [lab.title(p, id), seen, "" if bad.is_empty() else "，不对的有 " + "；".join(bad.slice(0, 3))])
	# 砍中的记号落在判定里，或者判定前刀刃先碰到的那三格
	lab._place(0)
	await _ticks(40)
	p.do_attack()
	await _ticks(50)
	var r: Dictionary = lab.rows[0]
	var w0: int = int(p._mv["duanshui"]["hit"][0][0])
	_check((r["hits"] as Array).size() == 1 and int(r["hits"][0]) >= w0 - 3 and int(r["hits"][0]) < w0 + 5, "断水砍中记在第 %s 格（判定从第 %d 格开始）" % [str(int(r["hits"][0]) + 1) if not (r["hits"] as Array).is_empty() else "?", w0 + 1])
	# 影穿：条上几格砍不到，真的就是几格
	p._dodge_cd = 0.0
	p.do_dodge()
	var n: int = 0
	while true:
		await lab.ticked
		if p._dodge_t < 0.0:
			break
		n += 1
	_check(lab.rows[0]["name"] == "影穿" and int(lab.rows[0]["total"]) == n, "影穿：条上 %d 格砍不到，真的是 %d 格" % [lab.rows[0]["total"], n])
	await _ticks(40)
	p._parry_cd = 0.0
	p.do_parry()
	n = 0
	while true:
		await lab.ticked
		if p._parry_t < 0.0:
			break
		n += 1
	_check(lab.rows[0]["name"] == "架刀" and (lab.rows[0]["ph"] as PackedByteArray).count(lab.GUARD) == n, "架刀：条上 %d 格架得住，真的是 %d 格" % [(lab.rows[0]["ph"] as PackedByteArray).count(lab.GUARD), n])
	await _ticks(60)


# ---------------- 顿帧、慢镜 ----------------

func _time() -> void:
	lab.speed = 4
	await _frames(6)
	main.slowmo(0.3, 0.35)
	var n: int = 0
	await lab.ticked
	while Engine.time_scale < 0.9 and n < 100:
		await lab.ticked
		n += 1
	_check(absi(n - 21) <= 1, "四分之一速里来一段 0.35 秒的慢镜：放了 %d 格（该是 21）" % n)
	lab.speed = 1
	await _frames(3)


# ---------------- 陪练 ----------------

func _drill() -> void:
	for i: int in range(lab.FOES.size()):
		if lab.foe_i != i:
			lab._place(i)
		await _ticks(20)
		var f: Node2D = lab.foe
		var seen: int = 0
		for e: Node in get_tree().get_nodes_in_group("enemy"):
			seen += int(e == f or e.get_parent() == f)
		_check(seen == get_tree().get_nodes_in_group("enemy").size(), "换到第 %d 个对手：场上只有它" % (i + 1))
		var h0: int = p.stats["hits_dealt"]
		for k: int in range(6):
			p.do_attack()
			await _ticks(28)
		_check(p.stats["hits_dealt"] > h0 and not f.is_dead() and f.stats.get("attacks", 0) == 0, "第 %d 个对手：站着挨打，砍了 %d 下没死" % [i + 1, p.stats["hits_dealt"] - h0])
	lab._place(1)
	_press(KEY_E)
	_check(lab.fight and not lab.foe.passive, "E：让它出手")
	var t0: int = p.stats["hits_taken"]
	for i: int in range(1500):
		await lab.ticked
		if p.stats["hits_taken"] > t0 + 1:
			break
	_check(p.stats["hits_taken"] > t0 and not p.is_dead(), "它真的打过来，挨了打也死不了")
	_press(KEY_E)
	_press(KEY_TAB)
	await _frames(3)
	var names: Array = []
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e.get("foe_name") != null:
			names.append(e.foe_name)
	_check(not lab.on and names.size() == 6 and p.hp == p.MAX_HP[p.stage] and main.room.foes.all(func(f: Node) -> bool: return not f.passive and f.hp <= f.max_hp), "Tab 关掉：六只洇影都回来了，血也还原了")


func _reload() -> void:
	_press(KEY_TAB)
	_press(KEY_4)
	await _frames(5)
	_check(get_tree().paused, "重来之前是停着的")
	var tree: SceneTree = get_tree()
	get_parent().remove_child(self)
	tree.root.add_child(self)
	main._input(_r())
	await tree.create_timer(0.5).timeout
	_check(not tree.paused and not Clock.held, "停着按 R 重来：新的一局正常走")


func _r() -> InputEventKey:
	var e: InputEventKey = InputEventKey.new()
	e.physical_keycode = KEY_R
	e.pressed = true
	return e
