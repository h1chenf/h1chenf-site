extends Node
## 不开窗口的自检：godot --headless --path . -- --selftest
## 自动走一遍：下崖台阶 → 走过残墙触发落壁影 → 0 死架刀 → 完美影穿 → 砍死它 → 再让它打死一次 → 看重来后是不是缝腕。
## 每一步打印 [selftest] 行；全部通过退出码 0，否则 1。

const L: GDScript = preload("res://luobiying.gd")

var main: Node = null
var _step: int = 0
var _t: float = 0.0
var _total: float = 0.0
var _fails: Array[String] = []
var _attack_seen: int = -1
var _did: bool = false


func _log(s: String) -> void:
	print("[selftest] ", s)


func _check(ok: bool, what: String) -> void:
	_log(("通过  " if ok else "没过  ") + what)
	if not ok:
		_fails.append(what)


func _next() -> void:
	_step += 1
	_t = 0.0
	_did = false


func _physics_process(delta: float) -> void:
	var real: float = delta / maxf(Engine.time_scale, 0.01)
	_t += real
	_total += real
	if _total > 120.0:
		_check(false, "总时长超过 120 秒，卡在第 %d 步" % _step)
		_finish()
		return
	var p: CharacterBody2D = main.player
	var e: Node2D = main.enemy
	match _step:
		0:  # 等翻窗落地
			if main.state == "play":
				p.use_ai_axis = true
				p.position = Vector2(3250, 219)
				p.velocity = Vector2.ZERO
				_next()
		1:  # 往右走下台阶
			p.ai_axis = 1.0
			if p.position.x > 3540.0:
				_check(absf(p.position.y - 330.0) < 3.0, "走下崖边台阶到崖脚（y=%.1f）" % p.position.y)
				p.ai_axis = -1.0
				_next()
		2:  # 再走回台阶上去
			p.ai_axis = -1.0
			if p.position.x < 3300.0 or _t > 4.0:
				_check(p.position.x < 3300.0 and absf(p.position.y - 220.0) < 3.0, "台阶能走回去（x=%.0f y=%.1f）" % [p.position.x, p.position.y])
				p.position = Vector2(3940, 329)
				p.velocity = Vector2.ZERO
				p.ai_axis = 1.0
				_next()
		3:  # 走过墙中线，触发
			if e.state != L.S.WALL:
				p.ai_axis = 0.0
				_check(e.state == L.S.STOP, "走过残墙中线时墙上的影子停手")
				_next()
			elif _t > 5.0:
				_check(false, "走过残墙中线没触发")
				_next()
		4:  # 淌下来、滑到前面、立起来，第一下是辞行横挥
			if e.state == L.S.SWEEP_WIND:
				var ahead: float = (e.px - p.position.x) * 1.0
				_check(ahead > 40.0, "落壁影立在主角前面（相距 %.0f px）" % ahead)
				_check(_t > 1.5 and _t < 3.5, "从停手到出第一招 %.2f 秒" % _t)
				_next()
			elif _t > 6.0:
				_check(false, "落壁影没立起来出招（状态 %d）" % e.state)
				_next()
		5:  # 往前凑进攻击范围，等它出手前一瞬按架刀（0 死）
			_approach(p, e, 40.0)
			if e.state == L.S.SWEEP_WIND and not _did and e._t >= e.sweep_wind - 0.05:
				_face(p, e)
				p.do_parry()
				_did = true
			if _did and (e.state == L.S.STAGGER or e.state == L.S.RECOVER):
				_check(p.stats["parry_ok"] == 1 and p.hp == 3, "0 死架刀架住辞行横挥（血 %d）" % p.hp)
				_check(e.state == L.S.STAGGER, "架开后落壁影硬直、露出生前人形")
				_next()
			elif _t > 8.0:
				_check(false, "架刀那一步超时（状态 %d，架住 %d 次）" % [e.state, p.stats["parry_ok"]])
				_next()
		6:  # 0 死架完冷却还没好：马上再按应该没反应
			if not _did:
				_check(p._parry_cd > 0.3, "0 死架刀冷却长（还剩 %.2f 秒）" % p._parry_cd)
				_did = true
			if e.state == L.S.IDLE or e.state == L.S.APPROACH or _t > 2.0:
				_next()
		7:  # 完美影穿：它出手前一瞬朝它影穿过去
			_approach(p, e, 40.0)
			var wind: float = e.sweep_wind if e.state == L.S.SWEEP_WIND else (e.push_wind if e.state == L.S.PUSH_WIND else -1.0)
			if wind > 0.0 and not _did and e._t >= wind - 0.02:
				_face(p, e)
				p.do_dodge()
				_did = true
			if _did and p._dodge_t < 0.0 and _t > 0.0:
				_check(p.stats["perfect"] >= 1 and p.crit_ready, "完美影穿：刀光擦身，下一刀暴击（完美 %d 次）" % p.stats["perfect"])
				_check(p.hp == 3, "影穿时没挨打（血 %d）" % p.hp)
				_next()
			elif _t > 10.0:
				_check(false, "完美影穿那一步超时")
				_next()
		8:  # 砍死它：一直砍，它要出手就架（0 死）
			_approach(p, e, 30.0)
			_face(p, e)
			var w2: float = e.sweep_wind if e.state == L.S.SWEEP_WIND else (e.push_wind if e.state == L.S.PUSH_WIND else -1.0)
			if w2 > 0.0 and e._t >= w2 - 0.05:
				p.do_parry()
			elif absf(e.px - p.position.x) < 50.0:
				p.do_attack()
			if e.is_dead():
				_check(true, "砍死落壁影（用了 %.1f 秒，挨打 %d 次，架住 %d 次）" % [_t, p.stats["hits_taken"], p.stats["parry_ok"]])
				_next()
			elif _t > 40.0:
				_check(false, "40 秒没砍死（它还剩 %.1f 血）" % e.hp)
				_next()
		9:  # 等它淡掉
			if e.state == L.S.GONE or _t > 3.0:
				_check(e.state == L.S.GONE, "落壁影死后淡掉")
				e.reset()
				p.position = Vector2(4000, 329)
				p.velocity = Vector2.ZERO
				p.ai_axis = 1.0
				_next()
		10:  # 站着挨打直到死
			if e.state != L.S.WALL:
				p.ai_axis = 0.0
			if e.is_combat():
				_approach(p, e, 30.0)
			if main.state == "dead":
				_check(main.deaths == 1, "被打死一次")
				_next()
			elif _t > 40.0:
				_check(false, "40 秒没被打死")
				_next()
		11:  # 重来后是缝腕
			if main.state == "play" and _t > 1.0:
				_check(p.stage == 1 and p.hp == 4, "死后从台阶口重来，换成缝腕（血 %d/4）" % p.hp)
				_check(p.position.x < 3295.0, "重来的位置在台阶口")
				_check(e.state == L.S.WALL, "落壁影回到墙上")
				_finish()


func _approach(p: CharacterBody2D, e: Node2D, gap: float) -> void:
	if not e.is_combat():
		p.ai_axis = 0.0
		return
	var dx: float = e.px - p.position.x
	if absf(dx) > gap:
		p.ai_axis = signf(dx)
	else:
		p.ai_axis = 0.0


func _face(p: CharacterBody2D, e: Node2D) -> void:
	var f: int = 1 if e.px > p.position.x else -1
	p._set_facing(f)


func _finish() -> void:
	if _fails.is_empty():
		_log("全部通过")
	else:
		_log("没过 %d 项：%s" % [_fails.size(), "；".join(_fails)])
	Engine.time_scale = 1.0
	get_tree().quit(0 if _fails.is_empty() else 1)
	set_physics_process(false)
