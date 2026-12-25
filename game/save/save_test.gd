extends Node
## 存档、油灯、复生、壳阶段的自检（12-24，不开窗口）：godot --headless --path . -- --savetest
## 存档写到 user://savetest_进程号（跑完删掉），不碰人玩的那三个档。每条打印 [savetest]，全过退出码 0。
## 只跑几份：--savetest 存档,复生（名字见 _run），不写就全跑。

const Save = preload("res://save/save_system.gd")
const Mark = preload("res://save/lasting_mark.gd")
const Shell = preload("res://shell/shell_state.gd")
const Lamps = preload("res://lamp/lamps.gd")
const Level: GDScript = preload("res://level.gd")
const Player: GDScript = preload("res://player.gd")

var main: Node
var p: CharacterBody2D
var _n: int = 0
var _fails: Array[String] = []


## 只管打人一下的假敌人
class Hitter extends Node2D:
	var heavy: bool = true
	var shot: bool = false
	var on: bool = false
	var dmg: int = 1
	var id: int = 0
	var parried: int = 0

	func active_attacks() -> Array:
		if not on:
			return []
		return [{"id": "savetest:%d" % id, "rect": Rect2(position.x - 60, position.y - 60, 60, 60), "dmg": dmg, "heavy": heavy, "shot": shot, "from_x": position.x}]

	func is_hittable() -> bool:
		return false

	func hurt_rect() -> Rect2:
		return Rect2()

	func is_combat() -> bool:
		return false

	func on_parried(_by: Node) -> void:
		parried += 1


func _ready() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[savetest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _ticks(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


## 等到 what 成立，最多 sec 秒。返回等了多久（真实时间）。
func _until(what: Callable, sec: float) -> float:
	var t0: int = Time.get_ticks_msec()
	while not what.call() and Time.get_ticks_msec() - t0 < int(sec * 1000.0):
		await get_tree().process_frame
	return float(Time.get_ticks_msec() - t0) / 1000.0


func _press(code: Key) -> void:
	var k: InputEventKey = InputEventKey.new()
	k.physical_keycode = code
	k.pressed = true
	main._input(k)


func _put(i: int, s: String, tail: String = "") -> void:
	DirAccess.make_dir_recursive_absolute(Save.dir)
	var f: FileAccess = FileAccess.open(Save.path_of(i) + tail, FileAccess.WRITE)
	f.store_string(s)
	f.close()


func _run() -> void:
	p = main.player
	Save.dir = "user://savetest_%d" % OS.get_process_id()      # 带进程号：同时跑两份也不打架
	for i: int in range(Save.SLOTS):
		Save.erase(i)
	Save.off = false
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i0: int = args.find("--savetest")
	var want: PackedStringArray = args[i0 + 1].split(",") if i0 + 1 < args.size() else PackedStringArray()
	for q: Array in [["存档", _slots], ["壳", _shell], ["选档", _page], ["油灯", _lamps], ["复生", _back], ["架刀", _parry], ["精英", _elite]]:
		if want.is_empty() or want.has(q[0]):
			await (q[1] as Callable).call()
	for i: int in range(Save.SLOTS):
		Save.erase(i)
	DirAccess.remove_absolute(Save.dir)
	print("[savetest] 全部通过（%d 条）" % _n if _fails.is_empty() else "[savetest] 有 %d 条没过：%s" % [_fails.size(), "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


# ---------------- 存档文件 ----------------

func _slots() -> void:
	_check(int(Save.peek(0)["state"]) == Save.EMPTY and Save.pick(0) and Save.deaths() == 0, "空槽位：从头开始")
	Save.rest_at("yakou")
	Save.add_death()
	Save.visit("luobiying")
	Save.beat("crane")
	Save.see("tailor")
	Save.pick(1)
	Save.add_death()
	Save.add_death()
	_check(Save.deaths() == 2 and not Save.is_lit("yakou"), "第二个槽位和第一个互不影响")
	Save.pick(0)
	_check(Save.deaths() == 1 and Save.data["lamp"] == "yakou" and Save.is_lit("yakou") and Save.visited("luobiying") and Save.is_beaten("crane") and Save.has_seen("tailor"),
		"存了再读：灯、碎的次数、走过的房间、打赢的精英、看过的开场都在")
	Save.add_death()
	_put(0, "{ 坏掉的")
	Save.pick(0)
	_check(Save.deaths() == 1 and Save.is_beaten("crane"), "正本坏了：用上一份（碎过 %d 次）" % Save.deaths())
	Save.add_death()
	_check(int(Save.peek(0)["data"]["deaths"]) == 2 and not FileAccess.file_exists(Save.path_of(0) + ".tmp"), "用上一份接着玩，还能照常存")
	_put(0, "坏的")
	_put(0, "也坏的", ".bak")
	_check(int(Save.peek(0)["state"]) == Save.BROKEN and not Save.pick(0), "两份都坏了：认得出来，不许进，免得盖掉")
	Mark.leave()
	Save.erase(0)
	Save.erase(1)
	_check(int(Save.peek(0)["state"]) == Save.EMPTY and int(Save.peek(1)["state"]) == Save.EMPTY and Mark.has(), "删档删得干净；收针的印记不归槽位管，还在")
	Mark.clear()
	_check(not Mark.has(), "收针的印记能手动清")
	_put(2, '{"v": 1, "deaths": "三", "lit": 5, "lamp": "没有这盏灯"}')
	Save.pick(2)
	_check(Save.deaths() == 0 and (Save.data["lit"] as Array).is_empty() and main._return_to() == Lamps.HOME, "档里有写错的、认不得的灯：当没有，不崩")
	Save.erase(2)
	Save.off = true
	Save.pick(0)
	Save.rest_at("yakou")
	_check(int(Save.peek(0)["state"]) == Save.EMPTY, "自检、录像时不写真存档")
	Save.off = false
	Save.leave()


# ---------------- 壳的阶段表 ----------------

func _shell() -> void:
	var got: Array = []
	for d: int in [0, 1, 2, 5, 6, 11, 12, 16, 17, 40]:
		got.append(Shell.stage_for(d))
	var want: Array = []
	for d: int in [0, 1, 2, 5, 6, 11, 12, 16, 17, 40]:
		var s: int = 0
		for i: int in range(Shell.count()):
			s = i if d >= int(Shell.row(i)["碎过几次起"]) else s
		want.append(s)
	_check(got == want and Shell.count() == 5, "碎过几次 → 第几段，照表来：%s" % str(got))
	_check(not Shell.should_close(17, true) and not Shell.should_close(99, false), "收针关着：碎再多次也停在%s" % Shell.title(4))
	var good: String = FileAccess.get_file_as_string(Shell.PATH)
	var bad: String = Save.dir.path_join("bad.json")
	DirAccess.make_dir_recursive_absolute(Save.dir)
	var said: PackedStringArray = PackedStringArray()
	for wrong: String in [good.replace('"血": 5,', ""), good.replace('"碎过几次起": 6', '"碎过几次起": 1'), good.replace('"阶段": [', '"阶段": '), "[]"]:
		var f: FileAccess = FileAccess.open(bad, FileAccess.WRITE)
		f.store_string(wrong)
		f.close()
		said.append(Shell.load_table(bad))
	DirAccess.remove_absolute(bad)
	_check(not said.has("") and Shell.count() == 5 and int(Shell.row(2)["血"]) > 0, "表写错了：说得出错在哪，还用上一次对的（%s）" % said[0])
	var hp: Array = []
	var walk: Array = [p.walk_speed, p.run_speed, p.jump_speed, p.dodge_time]
	var same: bool = true
	for i: int in range(5):
		p.wear(i)
		hp.append(p.hp)
		same = same and p.hp == int(Shell.row(i)["血"]) and is_equal_approx(p.swing_damage, float(Shell.row(i)["伤害"])) and walk == [p.walk_speed, p.run_speed, p.jump_speed, p.dodge_time]
	_check(same, "换上每一段，血和伤害照表变，走、跑、跳、影穿的快慢不变（血 %s）" % str(hp))
	p.wear(0)


# ---------------- 选档页 ----------------

func _page() -> void:
	Save.pick(1)
	Save.rest_at("yajiao")
	for i: int in range(3):
		Save.add_death()
	_put(2, "坏的")
	Save.leave()
	main._open_page()
	var pg: Node2D = main.page
	pg.open(0)
	_check(pg.visible and pg.text_of(0) == "空" and pg.text_of(1).contains("空寨坡口") and pg.text_of(1).contains("碎过 3 次") and pg.text_of(2).contains("读不出来"),
		"选档页三行：%s ｜ %s ｜ %s" % [pg.text_of(0), pg.text_of(1), pg.text_of(2)])
	_press(KEY_UP)
	_press(KEY_J)
	_check(pg.cur == 2 and main.state == "slots", "坏掉的档进不去")
	_press(KEY_DELETE)
	_press(KEY_UP)
	_press(KEY_DELETE)
	_press(KEY_J)
	_check(int(Save.peek(1)["state"]) == Save.GOOD and int(Save.peek(2)["state"]) == Save.BROKEN and main.state == "slots", "Delete 只按一次、中间按了别的：都不删，也不会误进")
	_press(KEY_DOWN)
	_press(KEY_DELETE)
	_press(KEY_DELETE)
	_check(int(Save.peek(2)["state"]) == Save.EMPTY and int(Save.peek(1)["state"]) == Save.GOOD, "Delete 连按两次：只删这一个")
	_press(KEY_UP)
	_press(KEY_J)
	await _until(func() -> bool: return main.state == "play", 20.0)
	_check(main.room_id == "luobiying" and absf(p.position.x - Lamps.stand("yajiao").x) < 2.0 and p.visible and p.stage == Shell.stage_for(3) and p.hp == int(Shell.row(p.stage)["血"]),
		"读档：站在最后那盏灯旁，穿着%s，血满" % Shell.title(p.stage))
	_check(main.room.lamps.size() == 1 and main.room.lamps[0].lit, "那盏灯是亮着的")
	await _ticks(60)
	_check(main.enemy.state == main.enemy.S.WALL, "站在灯旁一秒，落壁影还在墙上，没被惊动")


# ---------------- 点灯、歇脚 ----------------

## 站到某个房间的 x 那里，能动。
func _go(room: String, x: float) -> void:
	main._enter_room(room)
	main.state = "play"
	main.black.modulate.a = 0.0
	p.visible = true
	p.control_locked = false
	p.use_ai_axis = true
	p.ai_axis = 0.0
	p.respawn(Vector2(x, Level.floor_at(x)), p.stage)
	main._place_camera(true)
	await _ticks(8)


func _lamps() -> void:
	Save.erase(0)
	Save.pick(0)
	p.wear(0)
	var seen: bool = true
	for id: String in Lamps.ALL:
		await _go(Lamps.room_of(id), Lamps.stand(id).x)
		seen = seen and main.lamp_here() != null and main.lamp_here().id == id and absf(main.lamp_here().position.y - p.position.y) < 3.0
	_check(seen, "每盏灯都在路面上，站在复生的地方就按得到")
	await _go("kaichang", 3300.0)
	_press(KEY_E)
	_check(main.lamp_here() == null and Save.data["lamp"] == "", "离灯远的时候按 E 没反应")
	await _go("kaichang", Lamps.stand("yakou").x)
	var l: Node2D = main.lamp_here()
	p.hp = 1
	var w0: int = Save.writes
	await _until(func() -> bool: return main.lamp_label.visible, 1.0)
	_check(not l.lit and l.power() == 0.0 and main.lamp_label.visible and main.lamp_label.text == "E 点灯", "没点过的灯是冷的，提示“%s”" % main.lamp_label.text)
	_press(KEY_E)
	await _until(func() -> bool: return l.power() >= 1.0, 2.0)
	_check(l.lit and l.power() >= 1.0 and p.hp == p.MAX_HP[0] and Save.writes == w0 + 1 and Save.peek(0)["data"]["lamp"] == "yakou", "按 E：灯亮，血回满，存盘")
	p.hp = 1
	_press(KEY_E)
	_check(p.hp == p.MAX_HP[0] and main.lit_lamps().size() == 1, "再按是歇脚：血回满，点亮的灯还是一盏")
	_check(not main.send_to("yajiao"), "没点亮的灯送不过去")
	await _go("luobiying", Lamps.stand("yajiao").x)
	main.enemy.state = main.enemy.S.IDLE
	_press(KEY_E)
	_check(main.lamp_here() == null and not Save.is_lit("yajiao"), "正打着的时候点不了灯")
	main.enemy.reset()
	_press(KEY_E)
	_check(Save.is_lit("yajiao"), "打完了就能点")
	_check(main.send_to("yakou"), "互传的接口：点亮的灯送得过去")
	await _until(func() -> bool: return main.state == "play", 10.0)
	_check(main.room_id == "kaichang" and absf(p.position.x - Lamps.stand("yakou").x) < 2.0 and Save.deaths() == 0, "人到了那盏灯旁，不算碎")


# ---------------- 碎了复生 ----------------

## 打碎他，返回从碎开到能动用了多久。
func _smash() -> float:
	await _ticks(2)
	p._invuln = 0.0
	p.take_damage(99, p.position.x + 10.0)
	return await _until(func() -> bool: return not p.is_dead() and not p.control_locked, 12.0)


func _back() -> void:
	Save.erase(0)
	Save.pick(0)
	p.wear(0)
	await _go("kaichang", Lamps.stand("yakou").x)
	_press(KEY_E)
	await _go("luobiying", 3700.0)
	await _ticks(2)
	p.take_damage(99, p.position.x + 10.0)
	_check(int(Save.peek(0)["data"]["deaths"]) == 1, "碎的那一刻就存盘了，关掉游戏躲不掉")
	var t: float = await _until(func() -> bool: return main.state == "play", 12.0)
	_check(main.room_id == "kaichang" and absf(p.position.x - Level.START.x) < 3.0 and p.stage == 1 and p.hp == p.MAX_HP[1], "第 1 次碎：点过灯也回灯芯家，从窗里翻出来，换上缝腕（%.2f 秒）" % t)
	await _go("luobiying", 3700.0)
	main.enemy.hp = 1.0
	t = await _smash()
	_check(t > 0.6 and t < 1.3 and main.room_id == "kaichang" and absf(p.position.x - Lamps.stand("yakou").x) < 2.0, "第 2 次碎：回到点过的那盏灯旁，从碎开到能动 %.2f 秒" % t)
	_check(p.stage == Shell.stage_for(2) and p.hp == p.MAX_HP[p.stage] and p.visible, "换上%s，血满" % Shell.title(p.stage))
	await _go("luobiying", Lamps.stand("yajiao").x)
	_press(KEY_E)
	await _go("canting", 4950.0)
	main.enemy.hp = 3.0
	main.enemy.stagger = 0.8
	t = await _smash()
	_check(t > 0.6 and t < 1.3 and main.room_id == "luobiying" and absf(p.position.x - Lamps.stand("yajiao").x) < 2.0 and main.view_size() == Vector2i(640, 360),
		"在残亭里碎了：回到门口那盏灯旁，画面也换回来（%.2f 秒）" % t)
	await _until(func() -> bool: return main.state == "play", 3.0)
	await _go("canting", 4950.0)
	_check(is_equal_approx(main.enemy.hp, main.enemy.max_hp) and main.enemy.stagger == 0.0, "再进去：鹤从头打，血是满的")
	main.fight_lamp = "yakou"
	await _smash()
	_check(main.room_id == "kaichang" and main.fight_lamp == "", "BOSS 流程指定了门口的灯，就回那盏")
	await _until(func() -> bool: return main.state == "play", 3.0)
	for i: int in range(20):
		Save.data["deaths"] = 11 + i
		if i % 5 == 0:
			await _smash()
			await _until(func() -> bool: return main.state == "play", 3.0)
	_check(p.stage == 4, "碎了 %d 次：停在%s，没有进收针" % [Save.deaths(), Shell.title(p.stage)])
	main._try_shell()
	_check(main.trial == 0 and p.stage == 0 and p.hp == p.MAX_HP[0], "按 0 试手感：换成裸影")
	for i: int in range(5):
		main._try_shell()
	_check(main.trial == -1 and p.stage == 4 and Save.deaths() > 12, "转一圈回到本来那一段，存档没动")


# ---------------- 架刀梯度 ----------------

func _parry() -> void:
	await _go("kaichang", 2900.0)
	var h: Hitter = Hitter.new()
	h.add_to_group("enemy")
	main.add_child(h)
	var got: Array = []
	for st: int in range(5):
		var line: Array = []
		for kind: Array in [[false, false], [true, false], [true, true]]:
			p.respawn(Vector2(2900, Level.floor_at(2900)), st)
			p._set_facing(1)
			await _ticks(2)
			h.position = p.position + Vector2(40, 0)
			h.heavy = kind[0]
			h.shot = kind[1]
			h.id += 1
			p.do_parry()
			h.on = true
			await _ticks(2)
			h.on = false
			line.append(p.hp == p.MAX_HP[st])
		got.append(line)
	h.queue_free()
	var want: Array = []
	for st: int in range(5):
		want.append([true, bool(Shell.row(st)["能架重攻击"]), false])
	_check(got == want and want[2][1] == false and want[3][1] == true, "架刀：轻攻击每一段都架得住，重攻击从披衣起架得住，飞过来的还是架不住")


# ---------------- 打赢的精英 ----------------

func _elite() -> void:
	Save.erase(0)
	Save.pick(0)
	p.wear(0)
	await _go("canting", 4950.0)
	main.enemy.hp = 0.0
	main.enemy._play("death", "death")
	for f: Node2D in main.room.foes:
		if f.foe_name in ["fushuan", "qingdan"]:
			f.hp = 0.0
			f.state = "melt"
	await _until(func() -> bool: return Save.is_beaten("crane") and Save.is_beaten("qingdan"), 3.0)
	_check(Save.is_beaten("crane") and Save.is_beaten("qingdan") and not Save.is_beaten("fushuan"), "打赢濡墨鹤、倾担：记进存档；伏闩是小怪，不记")
	await _go("canting", 4950.0)
	var alive: Dictionary = {}
	for f: Node in [main.enemy] + main.room.foes:
		alive[main._save_name(f)] = not f.is_dead()
	_check(not alive["crane"] and not alive["qingdan"] and alive["fushuan"] and alive["zhidu"], "再进残亭：打赢的不在了，小怪和没打过的精英还在")
	_check(main.enemy.active_attacks().is_empty() and not main.enemy.is_combat() and not main.enemy._parts["head"].is_hittable(), "不在了的鹤不出手，也砍不到")
