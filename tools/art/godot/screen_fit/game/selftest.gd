extends Node
## 不开窗口的自检：godot --headless --path . -- --selftest
## 自动走一遍：下崖台阶（换到崖脚房间）→ 走回开场房间再下来 → 走过残墙触发落壁影 → 0 死架刀 → 完美影穿 → 砍死它 → 再让它打死一次 → 看重来后是不是缝腕
## → 12-17 再往右走出崖脚进残亭（油画房间：画面切到 1920×1080）→ 走到鹤跟前砍几刀 → 走回崖脚（切回 640×360）。
## 12-17 画面外框（screen.gd）：残亭和像素房间在窗口里的框要一样大。
## 每一步打印 [selftest] 行；全部通过退出码 0，否则 1。

const L: GDScript = preload("res://luobiying.gd")
const ArtCache: GDScript = preload("res://art_cache.gd")
const Rooms: GDScript = preload("res://rooms.gd")
const Lv: GDScript = preload("res://level.gd")

var main: Node = null
var _step: int = 0
var _t: float = 0.0
var _total: float = 0.0
var _fails: Array[String] = []
var _attack_seen: int = -1
var _did: bool = false
var _fade: float = 0.0           # 这次换房间从黑下去到亮起来用了多久
var _black: float = 0.0          # 其中全黑多久
var _oil_anims: Dictionary = {}  # 12-17 砍鹤时油画主角放过哪些动作
var _oil_frame: Rect2i           # 12-17 残亭时画面在窗口里的框（screen.gd fit_rect）


## 12-17 画面外框（screen.gd）：游戏画在它的画布里，画布的上一级就是外框。
func _screen() -> Node:
	var vp: Viewport = main.get_viewport()
	if vp is SubViewport and vp.get_parent() != null and vp.get_parent().has_method("fit_rect"):
		return vp.get_parent()
	return null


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
	if _total > 180.0:          # 12-17 加了残亭那几步，从 120 秒放宽到 180 秒
		_check(false, "总时长超过 180 秒，卡在第 %d 步" % _step)
		_finish()
		return
	var p: CharacterBody2D = main.player
	var e: Node2D = main.enemy
	match _step:
		0:  # 等翻窗落地
			if main.state == "play":
				var orphan: Array[String] = []
				for layer: Array in Lv.LAYERS:
					var used: bool = false
					for id: String in Rooms.ROOMS:
						used = used or (Rooms.ROOMS[id]["layers"] as Array).has(layer[0])
					if not used:
						orphan.append(str(layer[0]))
				_check(orphan.is_empty(), "level.gd 的图层都分到了房间（rooms.gd）%s" % ("" if orphan.is_empty() else "：没分到的 " + "、".join(orphan)))
				p.use_ai_axis = true
				p.position = Vector2(3250, 219)
				p.velocity = Vector2.ZERO
				_next()
		1:  # 往右走下台阶：从开场房间的画面下沿走出去 → 黑一下 → 崖脚房间，接着走到崖脚
			p.ai_axis = 1.0
			_watch_fade(real)
			if p.position.x > 3540.0 and main.state == "play":
				_check(main.room_id == "luobiying", "下台阶换到崖脚房间（现在在 %s）" % main.room_id)
				_check(_fade > 0.3 and _fade < 1.0, "换房间黑一下：%.2f 秒（全黑 %.2f 秒）" % [_fade, _black])
				_check(absf(p.position.y - 330.0) < 3.0, "走下崖边台阶到崖脚（y=%.1f）" % p.position.y)
				var held: PackedStringArray = ArtCache.loaded()
				_check(not held.has("village_front") and not held.has("alley_back"), "开场独有的图（寄居巷、村子）已经放掉，现在留着 %d 张" % held.size())
				p.ai_axis = -1.0
				_next()
			elif _t > 10.0:
				_check(false, "下台阶 10 秒没到崖脚（x=%.0f，房间 %s）" % [p.position.x, main.room_id])
				_next()
		2:  # 再走回台阶上去（回到开场房间的崖边路），再下来（崖脚房间重新载入）
			if not _did:
				p.ai_axis = -1.0
				if (p.position.x < 3200.0 and main.state == "play") or _t > 8.0:
					_check(main.room_id == "kaichang" and absf(p.position.y - 220.0) < 3.0, "台阶能走回去：回到开场房间的崖边路（%s x=%.0f y=%.1f）" % [main.room_id, p.position.x, p.position.y])
					_did = true
					_t = 0.0
			else:
				p.ai_axis = 1.0
				if (main.room_id == "luobiying" and main.state == "play") or _t > 8.0:
					_check(main.room_id == "luobiying" and main.enemy != null and main.enemy.state == L.S.WALL, "再下台阶回到崖脚房间，落壁影在墙上")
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
		11:  # 重来后是缝腕；台阶口在开场房间（崖边路上），再走下台阶进崖脚房间，落壁影回到墙上
			if not _did:
				if main.state == "play" and _t > 1.0:
					_check(p.stage == 1 and p.hp == 4, "死后从台阶口重来，换成缝腕（血 %d/4）" % p.hp)
					_check(p.position.x < 3295.0 and main.room_id == "kaichang", "重来的位置在台阶口（开场房间，现在在 %s）" % main.room_id)
					_did = true
					_t = 0.0
			else:
				p.ai_axis = 1.0
				if (main.room_id == "luobiying" and main.state == "play") or _t > 8.0:
					_check(main.room_id == "luobiying" and main.enemy != null and main.enemy.state == L.S.WALL, "走下台阶回到崖脚房间，落壁影回到墙上")
					p.position = Vector2(4600, 329)
					p.velocity = Vector2.ZERO
					p.ai_run = false
					p.ai_axis = 1.0
					_fade = 0.0
					_black = 0.0
					_next()
		12:  # 12-17 往右走出崖脚 → 走进雨雾 → 残亭（油画）
			p.ai_axis = 1.0
			_watch_fade(real)
			if main.room_id == "canting" and main.state == "play":
				_check(main.view_size() == Vector2i(1920, 1080), "进残亭：画面切到 1920×1080（现在 %s）" % str(main.view_size()))
				var scr: Node = _screen()
				if scr != null:
					_oil_frame = scr.fit_rect()
				_check(_fade > 0.9 and _fade < 3.0, "进残亭的过场（雨雾）：%.2f 秒（全遮住 %.2f 秒）" % [_fade, _black])
				_check(not main.backdrop.visible and not p.visible and main.room.oil != null and main.room.oil.cam.current, "像素那一套藏起来，油画画面在画")
				_check(main.room.oil.hero_x < -6.0 and main.room.oil.zoom_t < 0.2, "进门是游戏镜头（主角在 %.1f 米，推近 %.2f）" % [main.room.oil.hero_x, main.room.oil.zoom_t])
				_next()
			elif _t > 15.0:
				_check(false, "15 秒没进残亭（x=%.0f，房间 %s，状态 %s）" % [p.position.x, main.room_id, main.state])
				_finish()
		13:  # 走到鹤跟前（右头那道墙），镜头推到参考图取景
			p.ai_axis = 1.0
			if _t > 6.5:
				var oil: Node3D = main.room.oil
				_check(absf(p.position.x - (main.room.def["x1"] - 6.0)) < 3.0, "走到鹤跟前停住（x=%.0f）" % p.position.x)
				_check(oil.zoom_t > 0.9, "镜头推到参考图取景（推近 %.2f）" % oil.zoom_t)
				_check(absf(oil.hero_x - (float(oil.S["crane_x"]) - oil.CRANE_GAP)) < 0.15, "油画里的主角和像素世界里的位置对得上（%.2f 米）" % oil.hero_x)
				p.ai_axis = 0.0
				_next()
		14:  # 砍鹤：J J J
			p._set_facing(1)
			if _t > 0.15 and _t < 2.0:
				p.do_attack()
			_oil_anims[main.room.oil._anim] = true
			if _t > 2.6:
				var ct: Node2D = main.room.oil.crane_target
				_check(ct.hits >= 2, "砍得到鹤（%d 刀）" % ct.hits)
				_check(_oil_anims.has("attack1") and _oil_anims.has("attack2"), "油画主角跟着出招（放过 %s）" % "、".join(_oil_anims.keys()))
				p.ai_axis = -1.0
				_fade = 0.0
				_black = 0.0
				_next()
		15:  # 往左走回崖脚：切回像素画面
			p.ai_axis = -1.0
			_watch_fade(real)
			if main.room_id == "luobiying" and main.state == "play":
				_check(main.view_size() == Vector2i(640, 360), "回崖脚：画面切回 640×360（现在 %s）" % str(main.view_size()))
				var scr2: Node = _screen()
				var fr: Rect2i = scr2.fit_rect() if scr2 != null else Rect2i()
				_check(scr2 != null and fr == _oil_frame and Rect2i(Vector2i(scr2.view.position), Vector2i(scr2.view.size)) == fr,
					"画面外框：残亭和像素房间在窗口里的框一样大（像素 %s，残亭 %s）" % [str(fr), str(_oil_frame)])
				_check(main.backdrop.visible and p.visible and main.room.oil == null, "像素那一套回来了，油画房间放掉了")
				_check(not ArtCache.loaded().has("oil/art/painted/near"), "残亭的图已经放掉（现在留着 %d 张）" % ArtCache.loaded().size())
				_finish()
			elif _t > 15.0:
				_check(false, "15 秒没走回崖脚（x=%.0f，房间 %s）" % [p.position.x, main.room_id])
				_finish()


func _watch_fade(real: float) -> void:
	if main.state == "exit" or main.state == "enter":
		_fade += real
		if main.black.modulate.a >= 1.0:
			_black += real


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
