extends Node
## 新手感自检（12-22，不开窗口）：godot --headless --path . --fixed-fps 60 -- --feeltest
## 照 分级表.json 查：每一级吃轻刀、重刀、被架住各是什么反应，谁会飞谁不会，一套三连砍不砍得死，失衡几下瘫；
## 主角这边查：伤害是不是在刀刃碰到的那一格出、停顿多长、停的时候刀还走不走、挥刀时能不能架刀、F3 切不切得回旧的。
## 每条打印 [feeltest]，全过退出码 0。改了表里的数不用改这里（按表里现在的数查）。
## 只跑几份：--feeltest 小怪,连贯（名字见 PARTS），不写就全跑。

const Feel = preload("res://feel/feel.gd")
const Body: GDScript = preload("res://feel/body.gd")
const Blade = preload("res://feel/blade.gd")
const PPM: float = 34.285714
const SMALL: Array = ["fushuan", "xuanwei", "jiansan"]
const ELITE: Array = ["qingdan", "zhidu"]

const PARTS: Array = ["小怪", "重甲", "精英", "鹤", "BOSS", "主角", "砍中", "连贯", "大招", "像素房间", "切换"]

var main: Node
var p: CharacterBody2D
var _home: Dictionary = {}               # 每只怪一开始站在哪
var _n: int = 0
var _fails: Array[String] = []


func _ready() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	_n += 1
	print("[feeltest] ", "通过  " if ok else "没过  ", what)
	if not ok:
		_fails.append(what)


func _ticks(k: int) -> void:
	for i: int in range(k):
		await get_tree().physics_frame


func _run() -> void:
	p = main.player
	main.state = "play"
	main.black.modulate.a = 0.0
	p.visible = true
	p.control_locked = false
	p.use_ai_axis = true
	p.position = Vector2(5000, 329)
	main._enter_room("canting")
	await _ticks(3)
	for q: Array in [["小怪", _tiers], ["重甲", _armour], ["精英", _elites], ["鹤", _crane], ["BOSS", _boss], ["主角", _hero],
			["砍中", _contact], ["连贯", _smooth], ["大招", _last_cut]]:
		if _wanted(q[0]):
			p._invuln = 0.0 if q[0] in ["主角", "砍中", "大招"] else 9999.0      # 主角只是站在旁边的那几份：它们真会出招，别把他砍死换了房间
			await (q[1] as Callable).call()
	p._invuln = 0.0
	p._end_move()
	p._swing_hit.clear()
	p.position = Vector2(3700, 329)
	main._enter_room("luobiying")
	await _ticks(3)
	if _wanted("像素房间"):
		await _pixel()
	if _wanted("切换"):
		await _switch()
	print("[feeltest] ", "全部通过（%d 条）" % _n if _fails.is_empty() else "没过 %d 项：%s" % [_fails.size(), "；".join(_fails)])
	get_tree().quit(0 if _fails.is_empty() else 1)


func _wanted(part: String) -> bool:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = a.find("--feeltest")
	if i < 0 or i + 1 >= a.size() or a[i + 1].begins_with("--"):
		return true
	return part in a[i + 1].split(",")


# ---------------- 摆场 ----------------

func _foe(id: String) -> Node2D:
	for f: Node2D in main.room.foes:
		if f.foe_name == id:
			return f
	return null


## 只留这一只：满血、发呆、朝左，站回自己原来的地方。别的先退场（不在 enemy 组里就砍不到）。
func _alone(f: Node2D, face: int = -1) -> void:
	for g: Node2D in main.room.foes:
		if not _home.has(g):
			_home[g] = g.px
		g.passive = true
		if g != f and g.is_in_group("enemy"):
			g.remove_from_group("enemy")
	if not f.is_in_group("enemy"):
		f.add_to_group("enemy")
	f.px = _home[f]
	f.hp = f.max_hp
	f.body.reset()
	f.facing = face
	f._idle(99.0)
	await _ticks(2)


## 不经过主角，直接按“这是一刀什么”打它一下。
func _hit(f: Node, kind: String, dmg: float, dir: int = 1, crit: bool = false) -> void:
	Feel.hit = {"heavy": crit or Feel.is_heavy(kind), "kind": kind, "crit": crit, "move": "", "at": Vector2.ZERO, "spray": Vector2(1, 0)}
	f.take_hit(dmg, dir, crit)
	Feel.hit = {}


func _rule(f: Node, k: String) -> Dictionary:
	return Feel.rules(f.body.tier).get(k, {})


## 从现在起到它缓过来一共多少秒。
func _until_free(f: Node, most: float = 5.0) -> float:
	var t: int = 0
	while f.body.phase != "" and t < int(most * 60.0):
		await get_tree().physics_frame
		t += 1
	return t / 60.0


# ---------------- 小怪 ----------------

func _tiers() -> void:
	for id: String in SMALL:
		var f: Node2D = _foe(id)
		var nm: String = Feel.cn(id)
		_check(f.body.tier == "小怪", "%s 是小怪" % nm)
		var light: Dictionary = _rule(f, "轻刀")
		var heavy: Dictionary = _rule(f, "重刀")
		# 正在出招时吃一记轻刀
		await _alone(f)
		var clips: Array = (f.D["clips"] as Dictionary).keys().filter(func(c: String) -> bool: return not (f.D["clips"][c]["hits"] as Array).is_empty())
		f._attack(str(clips[0]))
		await _ticks(6)
		var x0: float = f.px
		_hit(f, "轻", 0.5)
		_check(f.body.phase == "stun" and f.clip == "hit" and f.active_attacks().is_empty(), "%s 出招时吃轻刀：当场断招、僵住" % nm)
		var t: float = await _until_free(f)
		_check(absf(t - float(light["多久"])) < 0.05, "%s 轻刀僵直 %.2f 秒（表里 %.2f）" % [nm, t, float(light["多久"])])
		var back: float = (f.px - x0) / PPM
		_check(back > float(light["退"]) * 0.6 and back < float(light["退"]) + 0.25, "%s 轻刀往后退 %.2f 米（表里 %.2f）" % [nm, back, float(light["退"])])
		# 重刀
		await _alone(f)
		x0 = f.px
		_hit(f, "重", 0.5)
		_check(f.body.phase == "air", "%s 吃重刀：飞出去" % nm)
		var top: float = 0.0
		var down: int = 0
		for i: int in range(200):
			await get_tree().physics_frame
			top = maxf(top, float(f.body.lift))
			down += int(f.body.phase == "down")
			if f.body.phase == "":
				break
		var far: float = (f.px - x0) / PPM
		_check(absf(far - float(heavy["飞"])) < 0.35, "%s 飞了 %.2f 米（表里 %.1f），最高 %.2f 米" % [nm, far, float(heavy["飞"]), top])
		_check(absf(down / 60.0 - float(heavy["倒地"])) < 0.05 and f.state == "idle" and f.body.tilt == 0.0, "%s 倒地 %.2f 秒，自己爬起来站直" % [nm, down / 60.0])
		# 一套三连刚好砍死：1 + 1 + 1.5
		await _alone(f)
		_hit(f, "轻", 1.0)
		_hit(f, "轻", 1.0)
		var alive: bool = not f.is_dead()
		_check(alive, "%s 两刀还活着（剩 %.2f）" % [nm, f.hp])
		f.body.reset()
		# 架住它
		f._idle(99.0)
		for st: int in range(2):
			p.stage = st
			f.body.reset()
			if id == "xuanwei":
				f._attack("choushi")
				await _ticks(6)
			f.on_parried(p)
			var want: float = float(Feel.rules("小怪")["被架住"]) * Feel.num("被架住按壳打折/" + p.STAGE_NAMES[st], 1.0)
			if id == "xuanwei":
				_check(f.body.phase == "air", "悬帷 被架住：照它自己的规矩震落")
				var low: int = 0
				for i: int in range(200):
					await get_tree().physics_frame
					low += int(f.body.phase == "down")
					if f.body.phase == "":
						break
				_check(absf(low / 60.0 - 0.9) < 0.05, "悬帷 在地上趴 %.2f 秒再浮回去" % (low / 60.0))
				break
			t = await _until_free(f)
			_check(absf(t - want) < 0.05, "%s 被%s架住僵 %.2f 秒（该 %.2f）" % [nm, p.STAGE_NAMES[st], t, want])
	p.stage = 1


# ---------------- 重甲小怪 ----------------

func _armour() -> void:
	var f: Node2D = _foe("fulong")
	_check(f.body.tier == "重甲小怪", "负笼 是重甲小怪")
	await _alone(f, -1)                     # 朝左，主角在左边：砍的是箱面
	p.position = Vector2(f.px - 40.0, 329)
	await _ticks(2)
	f._attack("chuisheng")
	await _ticks(6)
	var x0: float = f.px
	_hit(f, "轻", 1.0, 1)
	_check(f.clip == "chuisheng" and f.body.phase == "", "负笼 正面轻刀：晃一下，接着出招")
	await _alone(f, -1)
	x0 = f.px
	_hit(f, "重", 1.0, 1)
	_check(f.body.phase == "stun", "负笼 正面重刀：僵住，不飞")
	var t: float = await _until_free(f)
	var r: Dictionary = _rule(f, "正面重刀")
	_check(absf(t - float(r["多久"])) < 0.05 and absf((f.px - x0) / PPM - float(r["退"])) < 0.12, "负笼 正面重刀僵 %.2f 秒、退 %.2f 米" % [t, (f.px - x0) / PPM])
	await _alone(f, 1)                      # 背对主角
	x0 = f.px
	_hit(f, "重", 1.0, 1)
	_check(f.body.phase == "air", "负笼 背后重刀：掀翻")
	await _until_free(f)
	_check(absf((f.px - x0) / PPM - float(_rule(f, "重刀")["飞"])) < 0.35, "负笼 背后重刀飞了 %.2f 米" % ((f.px - x0) / PPM))


# ---------------- 精英 ----------------

func _elites() -> void:
	for id: String in ELITE:
		var f: Node2D = _foe(id)
		var nm: String = Feel.cn(id)
		var full: float = float(Feel.rules("精英")["失衡满"])
		_check(f.body.tier == "精英" and f.body.big(), "%s 是精英" % nm)
		await _alone(f)
		if id == "zhidu":
			f._play("float", "idle")
		var x0: float = f.px
		_hit(f, "轻", 1.0)
		_check(f.body.phase == "" and not f.clip.begins_with("hit"), "%s 待机吃轻刀：只颤一下" % nm)
		await _ticks(10)
		_hit(f, "重", 1.0)
		_check(f.body.phase == "stun", "%s 待机吃重刀：僵住" % nm)
		var t: float = await _until_free(f)
		_check(absf(t - float(_rule(f, "重刀")["多久"])) < 0.05, "%s 重刀僵 %.2f 秒" % [nm, t])
		# 出招时谁也打不断
		var clips: Array = (f.D["clips"] as Dictionary).keys().filter(func(c: String) -> bool: return not (f.D["clips"][c]["hits"] as Array).is_empty())
		f._attack(str(clips[0]))
		await _ticks(6)
		_hit(f, "重", 1.0)
		await _ticks(6)
		_check(f.clip == str(clips[0]) and f.body.phase == "", "%s 出招时吃重刀：不断招" % nm)
		# 怎么砍都不飞、不后退
		await _alone(f)
		x0 = f.px
		for i: int in range(3):
			f.body.posture = 0.0
			_hit(f, "重", 0.5)
			await _ticks(30)
		_check(absf(f.px - x0) < 1.0 and f.body.lift == 0.0 and f.body.tilt == 0.0, "%s 连吃三记重刀：不飞、不后退（挪了 %.2f 米）" % [nm, (f.px - x0) / PPM])
		# 失衡：三连一套 = 1 + 1 + 3 = 5，四套满 20
		await _alone(f)
		var sets: int = 0
		while f.body.broken <= 0.0 and sets < 9:
			sets += 1
			_hit(f, "轻", 0.1)
			_hit(f, "轻", 0.1)
			_hit(f, "重", 0.1)
			await _ticks(2)
		_check(sets == int(ceil(full / 5.0)), "%s 连砍 %d 套三连瘫倒（失衡满 %d）" % [nm, sets, int(full)])
		var hp0: float = f.hp
		_hit(f, "轻", 1.0)
		_check(absf((hp0 - f.hp) - float(Feel.rules("精英")["瘫时伤害"]) * f._damage_mult()) < 0.6, "%s 瘫着挨一刀掉 %.2f 滴血" % [nm, hp0 - f.hp])
		var bt: float = 0.0
		while f.body.broken > 0.0 and bt < 5.0:
			await get_tree().physics_frame
			bt += 1.0 / 60.0
		_check(bt > 1.8 and bt < 3.0, "%s 瘫了 %.1f 秒" % [nm, bt])
		# 停手 3 秒后回落
		await _alone(f)
		_hit(f, "重", 0.1)
		var got: float = f.body.posture
		await _ticks(170)
		var held: float = f.body.posture
		await _ticks(90)
		_check(got == held and f.body.posture < 0.01, "%s 失衡停手 3 秒内不掉（%.0f），之后回落到 %.0f" % [nm, held, f.body.posture])
		f.on_parried(p)
		_check(f.body.posture >= Feel.num("失衡/架住", 5.0), "%s 被架住一次攒 %.0f 失衡" % [nm, f.body.posture])


func _crane() -> void:
	var c: Node2D = main.enemy
	_check(c.body.tier == "精英" and c.body.own_break, "濡墨鹤 是精英，失衡用它自己那套（砍腿跪折）")
	c.passive = true
	c.hp = c.max_hp
	c._idle(99.0)
	await _ticks(2)
	var part: Node = null
	for q: Node in c._parts.values():
		if q.is_hittable():
			part = q
			break
	var x0: float = c.px
	_hit(part, "轻", 1.0)
	_check(c.body.phase == "" and c.state == "idle", "濡墨鹤 待机吃轻刀：只颤一下")
	await _ticks(20)
	_hit(part, "重", 1.0)
	_check(c.body.phase == "stun", "濡墨鹤 待机吃重刀：僵住")
	var t: float = await _until_free(c)
	_check(absf(t - float(Feel.rules("精英")["重刀"]["多久"])) < 0.05 and absf(c.px - x0) < 1.0, "濡墨鹤 重刀僵 %.2f 秒，没挪地方" % t)


# ---------------- BOSS（还没有 BOSS 进游戏，直接查组件） ----------------

func _boss() -> void:
	var b: RefCounted = Body.new("BOSS")
	var full: int = int(Feel.rules("BOSS")["失衡满"])
	Feel.hit = {"heavy": false, "kind": "轻", "crit": false}
	var a: int = b.struck(1, false)
	Feel.hit = {"heavy": true, "kind": "重", "crit": false}
	var h: int = b.struck(1, false)
	_check(a == Body.SHIVER and h == Body.SHIVER and b.phase == "" and not b.airborne(), "BOSS 轻刀重刀都只颤：不断招、不飞")
	_check(is_equal_approx(b.posture, 4.0), "BOSS 失衡：轻 1 重 3，一共 %.0f" % b.posture)
	Feel.hit = {"heavy": true, "kind": "重", "crit": true}
	b.struck(1, true)
	_check(is_equal_approx(b.posture, 9.0), "BOSS 影穿后的暴击攒 5，一共 %.0f" % b.posture)
	var n: int = 0
	Feel.hit = {"heavy": true, "kind": "重", "crit": false}
	b.posture = 0.0
	while n < 99:
		n += 1
		if b.struck(1, true) == Body.BREAK:
			break
	_check(n == int(ceil(full / 3.0)) and is_equal_approx(b.t, float(Feel.rules("BOSS")["瘫"])), "BOSS 失衡满 %d 瘫 %.0f 秒（重刀 %d 下）" % [full, b.t, n])
	_check(is_equal_approx(b.mult(), 1.5) and is_equal_approx(b.posture_max(), full * 1.25), "BOSS 瘫着伤害 ×1.5，下一次要攒 %.0f" % b.posture_max())
	b.new_phase()
	_check(is_equal_approx(b.posture_max(), float(full)) and b.posture == 0.0, "BOSS 换阶段：失衡清零、又从 %d 攒起" % full)
	b.reset()
	p.stage = 1
	var r: int = b.parried(p, 1)
	_check(r == Body.STAGGER and b.t > 0.1 and b.t < 0.31 and b.move(0.1) == 0.0, "BOSS 金芒被架住：被架开 %.2f 秒，不后退" % b.t)
	Feel.hit = {}


# ---------------- 主角 ----------------

func _stage(f: Node2D, gap: float) -> void:
	await _alone(f)
	while p._dodge_t >= 0.0:
		await get_tree().physics_frame
	p._end_move()
	p.position = Vector2(f.px - gap, 329)
	p.velocity = Vector2.ZERO
	p._set_facing(1)
	p.crit_ready = false
	p._riposte_t = 0.0
	p._atk_buffer = 0.0
	await _ticks(40)
	p.move_log.clear()
	p.hit_log.clear()
	main.feel.log.clear()
	main.feel.swings = 0


func _hero() -> void:
	var f: Node2D = _foe("jiansan")
	await _stage(f, 42.0)
	var log_: Array = []                    # 每格：[招, tick, 血, 停顿还剩几格, 敌人在哪, 反馈条数, 刀在不在身子里]
	var hp0: float = f.hp
	for i: int in range(120):
		if p.move_log.size() < 3 and i % 3 == 0:
			p.do_attack()
		await get_tree().physics_frame
		log_.append([p._move, p._mv_tick, f.hp, roundi(p._stop * 60.0), f.px, main.feel.log.size()])
	_check(f.is_dead(), "主角一套三连刚好砍死缄伞（%s）" % str(p.hit_log))
	_check(main.feel.swings == 3, "三刀三声挥刀（%d）" % main.feel.swings)
	var hurt_at: Array = []
	for i: int in range(1, log_.size()):
		if float(log_[i][2]) < float(log_[i - 1][2]):
			hurt_at.append(i)
	var late: Array = []
	for i: int in hurt_at:
		var w: Array = p._mv[log_[i][0]]["hit"][0]
		if int(log_[i][1]) > int(w[0]):
			late.append("%s %d>%d" % [log_[i][0], log_[i][1], w[0]])
	_check(hurt_at.size() == 3 and late.is_empty(), "三刀都没等到“砍到底”才出伤害：%s" % str(hurt_at.map(func(i: int) -> String: return "%s 第 %d 格（砍到底是第 %d 格）" % [Feel.cn(log_[i][0]), log_[i][1], int(p._mv[log_[i][0]]["hit"][0][0])])))
	var same: bool = true
	for i: int in hurt_at:
		same = same and int(log_[i][5]) == int(log_[i - 1][5]) + 1
	_check(same, "掉血的那一格，墨、镜头、声音一起到")
	var missing: Array = []
	for s: String in main.feel.SOUNDS:
		if (main.feel._snd[s] as Array).size() != int(main.feel.SOUNDS[s]):
			missing.append(s)
	_check(missing.is_empty(), "打击声 %d 种都读进来了%s" % [main.feel.SOUNDS.size(), "" if missing.is_empty() else "，缺 " + str(missing)])
	var most: int = 0
	var still: int = 0
	var run: int = 0
	for i: int in range(1, log_.size()):
		most = maxi(most, int(log_[i][3]))
		run = run + 1 if log_[i][0] == log_[i - 1][0] and log_[i][1] == log_[i - 1][1] and p._mv.has(log_[i][0]) and int(log_[i][3]) > 0 else 0
		still = maxi(still, run)
	_check(most <= int(Feel.num("停顿/最多", 7.0)), "停顿最长 %d 格（%.2f 秒）" % [most, most / 60.0])
	_check(still <= 3, "停顿里刀还在走：同一张图最多连着 %d 格" % (still + 1))
	var k: int = int(hurt_at[2]) if hurt_at.size() == 3 else 0
	_check(absf(float(log_[k + 6][4]) - float(log_[k][4])) > 5.0, "砍死的那一刀：6 格后敌人已经飞出去 %.0f 像素" % absf(float(log_[k + 6][4]) - float(log_[k][4])))

	# 挥刀时架刀
	await _stage(f, 400.0)
	p.do_attack()
	await _ticks(4)
	p.do_parry()
	_check(p._parry_t >= 0.0 and not p.swinging, "起手时按架刀：收刀，马上架起来")
	await _stage(f, 400.0)
	p.do_attack()
	while p._mv_tick < int(p._mv["duanshui"]["hit"][0][0]):
		await get_tree().physics_frame
	p.do_parry()
	var held: bool = p.swinging and p._parry_buf > 0.0
	var wait: int = 0
	while p._parry_t < 0.0 and wait < 20:
		await get_tree().physics_frame
		wait += 1
	_check(held and p._parry_t >= 0.0 and wait <= 9, "刀正砍出去时按架刀：先砍完，%d 格后架起来" % wait)
	# 停顿里影穿
	await _stage(f, 42.0)
	p.do_attack()
	for i: int in range(40):
		await get_tree().physics_frame
		if p._stop > 0.0:
			break
	var was: float = p._stop
	p.do_dodge()
	_check(was > 0.0 and p._stop == 0.0 and p._dodge_t >= 0.0, "停顿里按影穿：马上能动")
	# 技能：收尾那一下才击飞；力道、收尾标记从 act.json 读
	for id: String in p.skills.packs:
		p.skills.learn(id)
	var a: Array = await _skill(f, "chansi")
	_check(a[0] == ["stun", "stun", "stun", "air"], "缠丝四下：前三下僵住，最后一下才砍飞（%s）" % str(a[0]))
	_check(main.feel.swings == 4, "缠丝四下四声挥刀（%d）" % main.feel.swings)
	var odd: Array = []
	for name: String in p.BLADE:
		p._move = name
		p._swish = -1
		main.feel.swings = 0
		for i: int in range(p._mv[name]["hit"].size()):
			p._swing_begins(i)
		if main.feel.swings != (2 if name == "tayun" else 1):
			odd.append("%s %d" % [Feel.cn(name), main.feel.swings])
	_check(odd.is_empty(), "九招都是一刀一声，踏云两声%s" % ("" if odd.is_empty() else "，不对的：" + str(odd)))
	a = await _skill(f, "chuanzhen")
	_check(not a[0].is_empty() and a[0].back() == "air" and float(a[2]) < 0.0, "穿针最后一下：往主角这边拽飞，离主角近了 %.1f 米" % -float(a[2]))
	var hs: Array = p.skills.packs["liebei"].d["hits"]
	hs[0]["push"] = 3.0
	a = await _skill(f, "liebei")
	_check(a[0] == ["air"] and absf(float(a[1]) - 3.0) < 0.4, "act.json 里写 push: 3，裂碑就砍飞 %.1f 米" % float(a[1]))
	hs[0].erase("push")
	hs = p.skills.packs["chansi"].d["hits"]
	hs[1]["fin"] = true
	a = await _skill(f, "chansi")
	_check(a[0].size() > 1 and a[0][1] == "air", "act.json 里标 fin，那一下就算收尾重击（%s）" % str(a[0]))
	hs[1].erase("fin")
	p._end_move()


## 六种洇影各挨一套三连：刀砍进画出来的身子的那一格就掉血，最晚不晚过“砍到底”；三刀三声挥刀。
func _contact() -> void:
	for id: String in ["fushuan", "xuanwei", "jiansan", "fulong", "qingdan", "zhidu"]:
		var f: Node2D = _foe(id)
		await _stage(f, 72.0 if id == "zhidu" else 42.0)
		f.hp = 1000.0
		var at: Array = []
		var late: bool = false
		for i: int in range(130):
			if p.move_log.size() < 3 and i % 3 == 0:
				p.do_attack()
			var n: int = p.hit_log.size()
			await get_tree().physics_frame
			if p.hit_log.size() > n:
				var h: Array = p.hit_log.back()
				var w0: int = int(p._mv[h[0]]["hit"][0][0])
				late = late or int(h[1]) > w0
				at.append("%s 第 %d 格%s" % [Feel.cn(h[0]), h[1], "" if int(h[1]) < w0 else "（砍到底）"])
		_check(at.size() == 3 and not late and main.feel.swings == 3, "%s 三连：%s，%d 声挥刀" % [Feel.cn(id), "、".join(at), main.feel.swings])
	# 技能也一样：最多早 3 格，不晚
	var j: Node2D = _foe("jiansan")
	for id: String in p.skills.packs:
		await _skill(j, id)
		var hs: Array = p.skills.packs[id].d["hits"]
		var said: Array = []
		var ok: bool = not p.hit_log.is_empty()
		var k: int = 0
		for h: Array in p.hit_log:
			while k < hs.size() and int(h[1]) >= int(hs[k]["t"]) + int(hs[k]["n"]):
				k += 1
			ok = ok and k < hs.size() and int(h[1]) >= int(hs[k]["t"]) - 3
			if k < hs.size():
				said.append("%d/%d" % [h[1], int(hs[k]["t"])])
			k += 1
		_check(ok, "%s 砍中/砍到底（格）：%s" % [p.skills.packs[id].d["title"], "、".join(said)])


## 放一招，看这只怪 [每挨一下是什么反应, 最后一下以后被挪了多远（米，往右为正）, 离主角远了多少（米）]。血给够，不让它死。
func _skill(f: Node2D, id: String) -> Array:
	await _stage(f, 42.0)
	f.hp = 1000.0
	var seen: Array = []
	var x0: float = f.px
	var d0: float = 0.0
	p.skills.press(id)
	for i: int in range(30):
		await get_tree().physics_frame
		if p.swinging:
			break
	var g: Dictionary = p.skills.packs[id].d.get("guard", {})
	while p.swinging:
		if not g.is_empty() and p._mv_tick == int(g["from"]) + 6:
			p.skills._catch(f, f.hurt_rect())      # 架刀反击：当它正好打过来
		var h0: float = f.hp
		await get_tree().physics_frame
		if f.hp < h0:
			seen.append(f.body.phase)
			x0 = f.px
			d0 = absf(f.px - p.position.x)
	await _until_free(f)
	return [seen, (f.px - x0) / PPM, (absf(f.px - p.position.x) - d0) / PPM]


# ---------------- 画面连不连贯 ----------------

## 挨打、飞、落地、爬起来、死：身子不许一格从这儿跳到那儿。砍中的那一格换成受击图，可以跳得多一点。
func _smooth() -> void:
	for id: String in ["fushuan", "xuanwei", "jiansan", "fulong", "qingdan", "zhidu"]:
		var f: Node2D = _foe(id)
		var worst: Array = [0.0, "", 0.0, ""]
		for c: String in f.D["clips"]:
			if c != "idle" and (f.D["clips"][c]["hits"] as Array).is_empty():
				continue
			for how: String in ["轻", "重", "架住", "砍死", "飞着砍死", "躺着再挨"]:
				var got: Array = await _jumps(f, c, how)
				for k: int in [0, 2]:
					if float(got[k]) > float(worst[k]):
						worst[k] = got[k]
						worst[k + 1] = got[k + 1]
		_check(float(worst[0]) < 0.5 and float(worst[2]) < 0.35, "%s 砍中那一格最多挪 %.2f 米（%s），之后每格最多 %.2f 米（%s）" %
			[Feel.cn(id), worst[0], worst[1], worst[2], worst[3]])


## 身子在哪：挨打的框的正中；悬帷的布一直在甩，看它的竿子。
func _spot(f: Node2D) -> Vector2:
	return Vector2(f.px, f.ground_y - f._hang_now() * PPM) if f._hovers() else f.hurt_rect().get_center()


## 它出招 c 走到一多半时这样打它，之后身子一格最多挪多远：[砍中的那一格, 说明, 之后各格, 说明]（米）。
## 它自己接着出招的、死法那段图自己带的动作不算。
func _jumps(f: Node2D, c: String, how: String) -> Array:
	var out: Array = [0.0, "", 0.0, ""]
	await _alone(f)
	f.hp = 1000.0
	if c != "idle":
		f._attack(c)
		await _ticks(int(0.55 * float(f.D["clips"][c]["n"]) / float(f.D["clips"][c]["fps"]) * 60.0))
	var last: Vector2 = _spot(f)
	var again: int = 14 if how == "飞着砍死" else 40 if how == "躺着再挨" else -1
	if how == "架住":
		f.on_parried(p)
	else:
		_hit(f, "轻" if how == "轻" else "重", 5000.0 if how == "砍死" else 0.1)
	var was: bool = true
	for i: int in range(150):
		if i == again:
			_hit(f, "轻" if how == "飞着砍死" else "重", 5000.0 if how == "飞着砍死" else 0.1)
		var now: Vector2 = _spot(f)
		var k: int = 0 if i == 0 or i == again else 2
		var d: float = now.distance_to(last) / PPM
		var mine: bool = not f.is_dead() and f.body.phase != ""
		if d > float(out[k]) and (mine or was or k == 0):
			out[k] = d
			out[k + 1] = "%s 时%s，第 %d 格，往右 %.2f、往上 %.2f" % [c, how, i, (now.x - last.x) / PPM, (last.y - now.y) / PPM]
		was = mine
		last = now
		if i > again + 2 and not mine:
			break
		await get_tree().physics_frame
	return out


## 剪烛前八下砍不死：不管哪种小怪，都撑到最后一刀才断。
func _last_cut() -> void:
	for id: String in SMALL + ["fulong"]:
		var f: Node2D = _foe(id)
		await _stage(f, 42.0)
		f.hp = f.max_hp if id != "fulong" else 2.0      # 负笼正面硬，满血砍不死，只看剩一点血的时候
		p.skills.press("jianzhu")
		var hs: Array = p.skills.packs["jianzhu"].d["hits"]
		var died: int = -1
		var n: int = 0
		for i: int in range(400):
			await get_tree().physics_frame
			if died < 0 and f.is_dead():
				died = p._mv_tick
				n = p.hit_log.size()
			if i > 30 and not p.swinging:
				break
		var t: int = int(hs[-1]["t"])
		_check(died >= t - 3 and died <= t + 1, "%s 吃一整套剪烛：第 %d 下、第 %d 格断（最后一刀在第 %d 格）" % [Feel.cn(id), n, died, t])


func _pixel() -> void:
	var e: Node2D = main.enemy
	e.reset()
	e.passive = true
	_check(e.body.tier == "小怪", "落壁影 是小怪")
	e._go(e.S.IDLE)
	e._idle_time = 99.0
	await _ticks(2)
	var x0: float = e.px
	_hit(e, "轻", 1.0)
	_check(e.body.phase == "stun" and e.state == e.S.HURT, "落壁影 轻刀僵直")
	var t: float = await _until_free(e)
	_check(absf(t - float(_rule(e, "轻刀")["多久"])) < 0.05, "落壁影 僵 %.2f 秒，退 %.2f 米" % [t, (e.px - x0) / PPM])
	x0 = e.px
	_hit(e, "重", 0.1)
	_check(e.body.phase == "air" and e.state == e.S.FLY, "落壁影 重刀：飞出去")
	t = await _until_free(e)
	_check(absf((e.px - x0) / PPM - float(_rule(e, "重刀")["飞"])) < 0.35 and e.state == e.S.IDLE, "落壁影 飞了 %.2f 米，摊在地上又立起来（一共 %.1f 秒）" % [(e.px - x0) / PPM, t])
	e.hp = e.max_hp
	_hit(e, "轻", 1.0)
	_hit(e, "轻", 1.0)
	var alive: bool = not e.is_dead()
	_hit(e, "重", 1.5)
	_check(alive and e.is_dead(), "落壁影 一套三连刚好砍死")
	x0 = e.px
	await _ticks(20)
	_check(absf(e.px - x0) < 0.5, "落壁影 死的那一刀：墨飞出去，人留在原地")


## 切回旧的：敌人又是老样子；再切回来。
func _switch() -> void:
	var e: Node2D = main.enemy
	main.feel.switch(false)
	e.reset()
	e._go(e.S.IDLE)
	e._idle_time = 99.0
	await _ticks(2)
	var hp0: float = e.hp
	_hit(e, "重", 1.5)
	_check(e.body.phase == "" and is_equal_approx(hp0 - e.hp, 1.5) and p._stop == 0.0, "F3 切回旧手感：重刀不击飞，掉的血也照旧")
	main.feel.switch(true)
	e.reset()
	e._go(e.S.IDLE)
	e._idle_time = 99.0
	await _ticks(2)
	_hit(e, "重", 0.1)
	_check(e.body.phase == "air", "再按 F3：又是新手感")
