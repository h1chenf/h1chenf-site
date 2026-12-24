extends Node
## 不开窗口的自检：godot --headless --path . -- --selftest
## 自动走一遍：下崖台阶（换到崖脚房间）→ 走回开场房间再下来 → 走过残墙触发落壁影 → 0 死架刀 → 完美影穿 → 砍死它 → 再让它打死一次 → 看重来后是不是缝腕
## → 12-17 再往右走出崖脚进残亭（油画房间：画面切到 1920×1080）→ 打濡墨鹤：走近鹤醒来、架住点墨、趁卡住砍头、砍腿跪折、
##   跪着砍头翻倍、半血悬针（滴墨标落点、架不住、第三下扎地、挣扎时能砍）、血到红线斩颈处决化墨 → 走回崖脚（切回 640×360）。
## 12-17 画面外框（screen.gd）：残亭和像素房间在窗口里的框要一样大。
## 12-17 刀谱九招（最后几步，在崖脚房间对着木桩打）：J J J 出的是断水 → 逆鳞 → 折竹、出刀在第几帧、冲刺不冲进敌人身子；
##   下 + J 穿林和跑动中 J 掠影各往前冲多远；上 + J 惊鸿把人挑起来、空中接踏云两刀、砍中滞空；影穿穿过敌人后 J 回马打的是身后、收招转身；
##   12-18：影穿没穿过敌人时 J 照常往前出断水（不回马）、收招时按方向能直接走开；
##   空中 下 + J 断岳先悬停、下落途中没有判定、落地才砍中；W 不再是跳、空格才是。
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
var _hp0: int = 0                # 12-17 打鹤那几步用
var _n0: int = 0
var _flag: bool = false
var _pressed: bool = false
var _drop_x: Array = []
var _strike_x: Array = []
var _fx_k: int = 0               # 鹤的特效事件看到第几个了（一个物理帧里可能看到同一批两次）
var _dummy: Dummy = null         # 12-17 刀谱九招用的木桩
var _fr: int = 0                 # 这一步过了几个物理帧（顿帧时物理帧不走，所以它就是招式的 tick）
var _k0: int = -1                # 第一下按键在第几个物理帧
var _k1: int = -1                # 第一刀砍中在第几个物理帧
var _x0: float = 0.0
var _peak: float = 0.0
var _cnt: int = 0
var _cnt2: int = 0
var _foes: Array = []           # 12-17 洇影批量：残亭往右两屏的新怪（按遇到的顺序）
var _fi: int = 0
var _sub: int = 0
var _ts: float = 0.0
var _seen_atk: bool = false
var _seq: Array = []            # 12-21 连按三刀时每个物理帧放的是哪一招第几个 tick（看接得连不连）


## 12-17 刀谱九招用的木桩：只挨打，把每一刀记下来
class Dummy extends Node2D:
	var rect: Rect2
	var hits: Array = []         # [伤害, 往哪边打]

	func hurt_rect() -> Rect2:
		return rect

	func is_hittable() -> bool:
		return true

	func take_hit(dmg: float, dir: int, _crit: bool) -> void:
		hits.append([dmg, dir])

	func active_attacks() -> Array:
		return []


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
	_fr = 0
	_k0 = -1
	_k1 = -1
	_cnt = 0
	_cnt2 = 0


## 12-17 刀谱九招每一步开头：主角站到 x 那里朝右，木桩摆到主角前面 ahead 像素（宽 w、从地面往上 h 高）。
func _stage(p: CharacterBody2D, x: float, ahead: float, w: float, h: float) -> void:
	p.use_ai_axis = true
	p.ai_axis = 0.0
	p.ai_run = true
	p.ai_up = false
	p.ai_down = false
	p.position = Vector2(x, 329)
	p.velocity = Vector2.ZERO
	p._set_facing(1)
	p.hp = 4
	p.crit_ready = false
	p.move_log.clear()
	p.hit_log.clear()
	if _dummy == null:
		_dummy = Dummy.new()
		_dummy.add_to_group("enemy")
		main.add_child(_dummy)
	_dummy.rect = Rect2(x + ahead, 330.0 - h, w, h)
	_dummy.hits.clear()
	_x0 = x
	_peak = 329.0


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
	_fr += 1
	if main.room_id == "canting" and main.room != null and main.room.oil != null:
		_oil_anims[String(main.room.oil._anim)] = true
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
				ArtCache.late.clear()             # 开机那几张不算：开场就是等它们备好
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
				_check(held.has("village_front") and held.has("alley_back"), "开场的图（寄居巷、村子）还留着，走回去、死了重来都不用再等（现在一共 %d 张）" % held.size())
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
		11:  # 第 1 次碎：回灯芯家窗下（修锁铺屋里还没做），翻窗出来是缝腕；再走下台阶进崖脚房间，落壁影回到墙上
			if not _did:
				if main.state == "play" and _t > 1.0:
					_check(p.stage == 1 and p.hp == 4, "碎了重来，换成缝腕（血 %d/4）" % p.hp)
					_check(absf(p.position.x - Lv.START.x) < 3.0 and main.room_id == "kaichang", "第 1 次碎，从灯芯家窗里翻出来（x=%.0f，现在在 %s）" % [p.position.x, main.room_id])
					p.position = Vector2(3250, 219)
					p.velocity = Vector2.ZERO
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
		13:  # 12-17 往鹤走：离鹤约 6 米鹤醒来开打（主角血条出来），站到点墨的距离（2.6 米）；镜头推到参考图取景
			var f13: float = _cf(p, e)
			p.ai_axis = 1.0 if f13 > 2.6 else 0.0
			if not _did and e.state != "wait":
				_did = true
				_check(e == main.room.oil.crane_target and e.has_method("active_attacks"), "残亭的敌人是濡墨鹤（oil/crane.gd）")
				_check(f13 > 4.5 and f13 < 6.4, "走到离鹤 %.1f 米鹤醒来" % f13)
				_check(main.hp_hud.visible, "鹤醒来：主角血条显示出来")
			if _did:
				e._wait_t = 99.0          # 自检接下来按表出招，不让它自己挑
				if f13 <= 2.7 and absf(p.velocity.x) < 1.0 and (main.room.oil.zoom_t > 0.95 or _t > 9.0):
					var oil: Node3D = main.room.oil
					_check(oil.zoom_t > 0.9, "镜头推到参考图取景（推近 %.2f）" % oil.zoom_t)
					_check(absf(oil.hero_x - ((p.position.x - oil.X0_PX) / oil.PX_PER_M - 9.4)) < 0.05 and oil.crane_view.body.visible,
						"油画里的主角、鹤跟着像素世界里的位置画（主角 %.2f 米）" % oil.hero_x)
					_hp0 = p.hp
					_n0 = p.stats["parry_ok"]
					_next()
			elif _t > 12.0:
				_check(false, "12 秒鹤没醒（离鹤 %.1f 米）" % f13)
				_finish()
		14:  # 点墨：喙尖先亮金芒，出手前一瞬架刀 → 架住，喙插进地里拔不出
			e._wait_t = 99.0
			if not _did:
				_did = true
				_flag = false
				e._start_attack("dianmo")
			var cv: Node2D = main.room.oil.crane_view
			for fq: Dictionary in e.fxq:
				if fq["n"] == "glint":
					_flag = true
			if cv._glints.size() > 0:
				_flag = true
			if e.state == "dianmo" and e.t >= 1.12 and not _pressed:
				_face(p, e)
				p.do_parry()
				_pressed = true
			if e.state == "dianmo_stuck":
				_check(_flag, "点墨出手前喙尖亮一点金芒（能架的预警）")
				_check(p.stats["parry_ok"] == _n0 + 1 and p.hp == _hp0, "架住点墨（血 %d）" % p.hp)
				_check(e.stats["parried"] == 1, "点墨被架住：喙插进地里拔不出")
				_hp0 = int(e.hp)
				_n0 = e.stats["hits"]
				_next()
			elif _t > 5.0:
				_check(false, "点墨那一步超时（鹤 %s，架住 %d 次，血 %d）" % [e.state, p.stats["parry_ok"] - _n0, p.hp])
				_next()
		15:  # 趁喙插在地里：走到鹤头跟前砍
			e._wait_t = 99.0
			_hit_part(p, e, ["head", "neck", "body", "leg"])
			if e.state != "dianmo_stuck":
				_check(e.stats["hits"] > _n0, "趁喙插在地里砍中鹤（%d 刀，血 %.1f/%.0f）" % [e.stats["hits"] - _n0, e.hp, e.max_hp])
				p.ai_axis = 0.0
				_next()
			elif _t > 4.0:
				_check(false, "卡住那段没走完")
				_next()
		16:  # 暗的失衡：砍腿攒够了两腿跪折、头垂下来（自检从快满开始）
			p.hp = maxi(p.hp, 2)
			e._wait_t = 99.0
			if not _did:
				_did = true
				e.stagger = 0.85
				e._stagger_immune = 0.0
				e.hp = e.max_hp                 # 12-17 九招连段比以前快：这一步从满血开始，免得砍着砍着掉到红线（跪下就不起来了）
				e.executable = false
				_n0 = e.stats["kneel"]
			if e.state != "kneel" and e.state != "kneel_hold":
				_hit_part(p, e, ["leg"])
			elif e.state == "kneel_hold":
				p.ai_axis = 0.0
				_check(e.stats["kneel"] == _n0 + 1 and e.last_hit.get("part", "") == "leg", "砍腿攒够失衡：鹤两腿跪折、头垂下来")
				_n0 = e.stats["hits"]
				_next()
			if _t > 8.0:
				_check(false, "8 秒没砍跪（鹤 %s，失衡 %.2f）" % [e.state, e.stagger])
				_next()
		17:  # 跪着砍头：伤害翻倍；跪够了站起来
			p.hp = maxi(p.hp, 2)
			e._wait_t = 99.0
			if not _did:
				if e.stats["hits"] > _n0:
					_did = true
					_check(["head", "neck"].has(e.last_hit.get("part", "")) and float(e.last_hit.get("mult", 1.0)) == 2.0,
						"跪着砍头/颈伤害翻倍（砍中 %s ×%.0f）" % [e.last_hit.get("part", ""), float(e.last_hit.get("mult", 1.0))])
				elif e.state == "kneel_hold":
					_hit_part(p, e, ["head", "neck"])
			else:
				p.ai_axis = 0.0
			if e.state == "idle" and _did:
				_check(e.stagger == 0.0, "跪完站起来，失衡清零")
				_next()
			elif _t > 8.0:
				_check(false, "跪着那段没走完（鹤 %s）" % e.state)
				_next()
		18:  # 半血：悬针。上檐倒挂，喙尖先滴墨标落点，垂直急啄（架不住），连啄三下第三下扎地卡住，挣扎时能砍，拔出来落地
			if _flag:
				p.hp = maxi(p.hp, 3)
			if not _did:
				p.hp = 4
				_did = true
				_flag = false
				_pressed = false
				_drop_x = []
				_strike_x = []
				e.phase = 2
				e._xz_ready = true
				e._wait_t = 0.0
				e.hp = e.max_hp                 # 12-17 同上：挣扎那段能砍到的刀数比以前多，从满血开始
				e.executable = false
				_n0 = e.stats["hits"]
				_hp0 = p.hp
			for fq: Dictionary in e.fxq:
				if int(fq["k"]) <= _fx_k:
					continue
				_fx_k = int(fq["k"])
				if fq["n"] == "drop":
					_drop_x.append(snappedf(float(fq["x"]), 0.01))
				elif fq["n"] == "strike":
					_strike_x.append(snappedf(float(fq["x"]), 0.01))
			if e.state == "strike" and _strikes_seen() == 0:
				# 第一下：站着不动，出手前按架刀 → 架不住（硬挡照样挨）
				if e.t >= 1.02 and not _pressed:
					_face(p, e)
					p.do_parry()
					_pressed = true
			if e.state == "hang" and _pressed and not _flag:
				_flag = true
				_check(p.hp == _hp0 - 2, "悬针架不住：硬挡照样挨 2 滴血（血 %d → %d）" % [_hp0, p.hp])
				p.hp = 4
			if e.state == "struggle":
				_hit_part(p, e, ["head", "neck", "body", "leg"])
			elif e.state == "free" or e.state == "idle":
				p.ai_axis = 0.0
			if e.state == "idle" and e.stats["xuanzhen"] >= 1 and _t > 3.0:
				var ok_drop: bool = _drop_x.size() >= 3 and _strike_x.size() >= 3
				for i: int in range(mini(_drop_x.size(), _strike_x.size())):
					ok_drop = ok_drop and absf(_drop_x[i] - _strike_x[i]) < 0.25
				_check(e.stats["strikes"] >= 3 and e.stats["stuck"] == 1, "悬针：上檐倒挂、连啄三下、第三下扎地卡住（啄 %d 下）" % e.stats["strikes"])
				_check(ok_drop, "每一啄之前檐下先滴墨，落点就是啄下来的地方（滴 %s，啄 %s）" % [str(_drop_x), str(_strike_x)])
				_check(e.stats["hits"] > _n0, "倒挂挣扎时砍得到（%d 刀）" % (e.stats["hits"] - _n0))
				_check(e._xz_cd > 10.0, "拔出来落地，隔一阵才再上檐（%.0f 秒）" % e._xz_cd)
				e._wait_t = 99.0
				_next()
			elif _t > 30.0:
				_check(false, "30 秒悬针没走完（鹤 %s，啄 %d 下）" % [e.state, e.stats["strikes"]])
				_next()
		19:  # 血到红线：砍腿跪折 → 砍头 = 斩颈处决 → 化成墨 → 鹤没了
			p.hp = maxi(p.hp, 2)
			e._wait_t = 99.0
			if not _did:
				_did = true
				_flag = false
				_pressed = false
				e.hp = e.max_hp * 0.15
				e.executable = true
				e.stagger = 0.9
				e._stagger_immune = 0.0
				e.defeated.connect(func() -> void: _flag = true)
			if e.state == "idle" or e.state == "kneel":
				_hit_part(p, e, ["leg"])
			elif e.state == "kneel_hold":
				_hit_part(p, e, ["head", "neck"])
			else:
				p.ai_axis = 0.0
			if e.state == "gone" and not _pressed:
				_pressed = true
				_n0 = 0
			elif _pressed:
				_n0 += 1                  # 画面那边下一帧才跟上（crane_view 在 _process 里收）
			if _pressed and _n0 >= 10:
				_check(e.stats["executed"] == 1 and _flag and not e.visible, "血到红线跪折时砍头：斩颈处决，化成墨，鹤没了")
				_check(not main.room.oil.crane_view.body.visible and main.room.oil.crane_view._pool.size() > 0, "死后石台上留下一摊墨")
				var seen: Array = _oil_anims.keys()
				seen.sort()
				_check(_oil_anims.has("duanshui") and _oil_anims.has("nilin") and _oil_anims.has("zhezhu"),
					"残亭里油画主角放的是刀谱的招（放过 %s）" % "、".join(seen))
				p.ai_axis = -1.0
				_fade = 0.0
				_black = 0.0
				_next()
			elif _t > 15.0:
				_check(false, "15 秒没处决（鹤 %s，血 %.1f）" % [e.state, e.hp])
				p.ai_axis = -1.0
				_fade = 0.0
				_black = 0.0
				_next()
		20:  # 往左走回崖脚：切回像素画面
			p.ai_axis = -1.0
			_watch_fade(real)
			if main.room_id == "luobiying" and main.state == "play":
				_check(main.view_size() == Vector2i(640, 360), "回崖脚：画面切回 640×360（现在 %s）" % str(main.view_size()))
				var scr2: Node = _screen()
				var fr: Rect2i = scr2.fit_rect() if scr2 != null else Rect2i()
				_check(scr2 != null and fr == _oil_frame and Rect2i(Vector2i(scr2.view.position), Vector2i(scr2.view.size)) == fr,
					"画面外框：残亭和像素房间在窗口里的框一样大（像素 %s，残亭 %s）" % [str(fr), str(_oil_frame)])
				_check(main.backdrop.visible and p.visible and main.room.oil == null, "像素那一套回来了，油画房间放掉了")
				_check(ArtCache.loaded().has("oil/art/painted/near") and ArtCache.late.is_empty(),
					"残亭的图还留着，走回去不用再等；一路走过来没有一张图是临时现解的%s" % ("" if ArtCache.late.is_empty() else "：漏了 " + "、".join(ArtCache.late)))
				var need: PackedStringArray = main._always() + Rooms.art_of(main.room_id)
				ArtCache.settle(need, 0.0)
				var held2: PackedStringArray = ArtCache.loaded()
				_check(not held2.has("oil/art/painted/near") and Array(need).all(func(n: String) -> bool: return held2.has(n)),
					"图占得太多时：用不着的放掉（剩 %d 张），这间和主角的一张不少" % held2.size())
				_next()
			elif _t > 15.0:
				_check(false, "15 秒没走回崖脚（x=%.0f，房间 %s）" % [p.position.x, main.room_id])
				_finish()
		21:  # 12-17 刀谱九招 · 连按 J：断水 → 逆鳞 → 折竹。落壁影按在墙上不许下来，对着木桩打
			if not _did:
				_did = true
				e.passive = true
				e.reset()
				_stage(p, 4400.0, 46.0, 20.0, 80.0)
			elif _t > 0.4:
				if p.move_log.size() < 3:
					p.do_attack()
					if _k0 < 0:
						_k0 = _fr
				if _k1 < 0 and _dummy.hits.size() >= 1:
					_k1 = _fr
				if p.swinging and p._move != "zhezhu":
					_seq.append([p._move, p._mv_tick, 0.05 if p._stop > 0.0 else Engine.time_scale])      # 12-22 新手感的停顿只停主角自己
				if p.move_log.size() >= 3 and not p.swinging:
					# 12-21 断水 → 逆鳞 → 折竹 是从一整段连续运动切开的：不顿帧的时候每个物理帧正好往前走一个 tick，
					# 换招那一下接在上一招判定刚结束的地方、从下一招第 0 帧放（不停一帧、不跳帧）
					var bad: Array = []
					var go: bool = false
					for q: int in range(1, _seq.size()):
						var a0: Array = _seq[q - 1]
						var a1: Array = _seq[q]
						if not go:
							go = int(a1[1]) > 0
							continue
						if float(a0[2]) < 1.0 or float(a1[2]) < 1.0 or (q >= 2 and float(_seq[q - 2][2]) < 1.0):
							continue                # 砍中顿帧那几下不算
						var ok: bool
						if a1[0] == a0[0]:
							ok = int(a1[1]) == int(a0[1]) + 1
						else:
							var h: Array = p._mv[String(a0[0])]["hit"]
							ok = int(a1[1]) == 0 and int(a0[1]) == int(h[h.size() - 1][1]) - 1
						if not ok:
							bad.append("%s:%d→%s:%d" % [a0[0], a0[1], a1[0], a1[1]])
					_check(bad.is_empty() and _seq.size() > 30,
						"连按三刀接成一整段：每个物理帧走一个 tick，换招不停不跳（看了 %d 帧%s）" % [_seq.size(), "" if bad.is_empty() else "，断在 " + str(bad)])
					_seq.clear()
					_check(p.move_log == ["duanshui", "nilin", "zhezhu"], "连按 J：断水 → 逆鳞 → 折竹（出的是 %s）" % str(p.move_log))
					var dmg: Array = []
					for h: Array in _dummy.hits:
						dmg.append(h[0])
					_check(dmg == [p.swing_damage, p.swing_damage, p.swing_damage * 1.5], "三刀都砍中，折竹 ×1.5（伤害 %s，这一段壳 ×%.2f）" % [str(dmg), p.swing_damage])
					var t_hit: int = int(p._mv["duanshui"]["hit"][0][0])
					_check(_k1 - _k0 >= t_hit and _k1 - _k0 <= t_hit + 3,
						"断水起手 %d 个 tick：按下后第 %d 个物理帧砍中" % [t_hit, _k1 - _k0])
					_check(p.position.x > _x0 + 4.0 and p.position.x <= _dummy.rect.position.x - p.body_gap + 0.6,
						"出刀带着人往前走，但不冲进敌人身子（走了 %.1f px，离木桩 %.1f px）" % [p.position.x - _x0, _dummy.rect.position.x - p.position.x])
					_next()
				elif _t > 4.0:
					_check(false, "连按 J 那一步超时（出过 %s，砍中 %d 刀）" % [str(p.move_log), _dummy.hits.size()])
					_next()
		22:  # 下 + J：穿林，往前冲一大步
			if not _did:
				_did = true
				_stage(p, 4300.0, 300.0, 20.0, 80.0)
			elif _t > 0.4:
				if _k0 < 0:
					_k0 = _fr
					p.ai_down = true
					p.do_attack()
					p.ai_down = false
				elif not p.swinging:
					var d22: float = p.position.x - _x0
					_check(p.move_log == ["chuanlin"] and d22 > 32.0 and d22 < 37.0, "下 + J 出穿林，往前冲 %.1f px（约 1 米）" % d22)
					_next()
				elif _t > 3.0:
					_check(false, "穿林那一步超时")
					_next()
		23:  # 跑动中 J：掠影，带一段滑步
			if not _did:
				_did = true
				_stage(p, 4250.0, 400.0, 20.0, 80.0)
			elif _t > 0.4:
				if _k0 < 0:
					p.ai_axis = 1.0
					if _t > 0.8:
						_k0 = _fr
						_x0 = p.position.x
						p.do_attack()
						p.ai_axis = 0.0
				elif not p.swinging:
					var d23: float = p.position.x - _x0
					_check(p.move_log == ["lueying"] and d23 > 36.0 and d23 < 43.0, "跑动中 J 出掠影，滑出去 %.1f px" % d23)
					_next()
				elif _t > 3.0:
					_check(false, "掠影那一步超时（出过 %s）" % str(p.move_log))
					_next()
		24:  # 上 + J：惊鸿把人挑起来；腾空后 J J = 踏云二连，砍中在空中顿一下
			if not _did:
				_did = true
				_stage(p, 4300.0, 36.0, 24.0, 150.0)
			elif _t > 0.4:
				_peak = minf(_peak, p.position.y)
				if not p.is_on_floor() and p.velocity.y == 0.0 and p._hang_t > 0.0:
					_cnt += 1
				if _k0 < 0:
					_k0 = _fr
					p.ai_up = true
					p.do_attack()
					p.ai_up = false
				elif p.move_log == ["jinghong"] and p.swinging and p._mv_frame >= p._at("jinghong", "过冲"):
					p.do_attack()                   # 腾空衔接窗里按 J：踏云第一刀
				elif p.move_log == ["jinghong", "tayun"] and p.swinging and p._mv_seg == 0 and p._mv_frame >= 1 and _cnt2 == 0:
					_cnt2 = 1
					p.do_attack()                   # 再按一下：第二刀
				elif p.move_log.size() >= 2 and not p.swinging and p.is_on_floor():
					var who: Array = []
					for h: Array in p.hit_log:
						who.append(h[0])
					_check(p.move_log == ["jinghong", "tayun"], "上 + J 出惊鸿，腾空后 J 接踏云（出过 %s）" % str(p.move_log))
					_check(329.0 - _peak > 24.0 and 329.0 - _peak < 60.0, "惊鸿把人挑起来 %.0f px（约 %.1f 米）" % [329.0 - _peak, (329.0 - _peak) / 34.2857])
					_check(who == ["jinghong", "tayun", "tayun"], "惊鸿一刀、踏云两刀都砍中（%s）" % str(who))
					_check(_cnt >= 8, "踏云砍中后在空中顿住（两刀连顿帧共 %d 个物理帧）" % _cnt)
					_next()
				elif _t > 5.0:
					_check(false, "惊鸿 / 踏云那一步超时（出过 %s，砍中 %d 刀）" % [str(p.move_log), _dummy.hits.size()])
					_next()
		25:  # 影穿穿过敌人，收尾马上 J：回马打的是身后，收招时人转过来
			if not _did:
				_did = true
				_stage(p, 4300.0, 24.0, 16.0, 60.0)
			elif _t > 0.4:
				if _k0 < 0:
					_k0 = _fr
					p.do_dodge()
				elif p.move_log.is_empty():
					p.do_attack()                   # 影穿里一直按着：收尾那一刻出
				elif not p.swinging:
					var side: int = int(p.hit_log[0][2]) if p.hit_log.size() > 0 else 0
					_check(p.move_log == ["huima"], "影穿收尾按 J 出回马（出过 %s）" % str(p.move_log))
					_check(p.position.x > _dummy.rect.end.x and _dummy.hits.size() == 1 and side == -1,
						"回马砍中身后的敌人（砍中 %d 刀，敌人在%s）" % [_dummy.hits.size(), "身后" if side == -1 else "身前"])
					_check(p.facing == -1, "回马收招时人转过来面对敌人（朝向 %d）" % p.facing)
					_next()
				elif _t > 3.0:
					_check(false, "回马那一步超时（出过 %s）" % str(p.move_log))
					_next()
		26:  # 12-18 影穿没穿过敌人（木桩在前面 150px，一下穿不过去）：收尾马上 J 往前出断水，不回马；收招时按方向直接走开
			if not _did:
				_did = true
				_stage(p, 4300.0, 150.0, 16.0, 60.0)
			elif _t > 0.4:
				if _k0 < 0:
					_k0 = _fr
					p.do_dodge()
				elif p.move_log.is_empty():
					p.do_attack()                   # 影穿里一直按着：收尾那一刻出
				elif _k1 < 0 and p.swinging:
					if p._mv_frame >= int(p._mv[p._move]["free"]):
						_k1 = _fr
						p.ai_axis = -1.0            # 收招那几帧往回走
				elif _k1 >= 0 and _fr < _k1 + 16:
					if _fr >= _k1 + 2 and not p.swinging:
						_cnt = 1                    # 12-22 一按方向招就断了；身子先转过去再迈步，所以多等十来帧再看走没走
				elif _k1 >= 0:
					var back: bool = false
					for h: Array in p.hit_log:
						back = back or int(h[2]) < 0
					_check(p.move_log == ["duanshui"] and p._mv_face == 1 and not back,
						"影穿没穿过敌人：收尾按 J 往前出断水，不回马（出过 %s，朝向 %d）" % [str(p.move_log), p._mv_face])
					_check(_cnt == 1 and not p.swinging and p.velocity.x < 0.0, "收招时按方向：不等收完直接走开（速度 %.0f）" % p.velocity.x)
					p.ai_axis = 0.0
					_next()
				elif _t > 3.0:
					_check(false, "影穿没穿过敌人那一步超时（出过 %s）" % str(p.move_log))
					p.ai_axis = 0.0
					_next()
		27:  # 跳起来 下 + J：断岳。先悬停，下落途中没有判定，落地那一下才砍中
			if not _did:
				_did = true
				_stage(p, 4300.0, 20.0, 24.0, 130.0)
			elif _t > 0.4:
				if _k0 < 0:
					_k0 = _fr
					p.do_jump()
				elif p.move_log.is_empty():
					if not p.is_on_floor() and p.velocity.y > -60.0:
						p.ai_down = true
						p.do_attack()
						p.ai_down = false
				else:
					if not p.is_on_floor():
						_cnt2 = maxi(_cnt2, _dummy.hits.size())       # 空中砍中了几刀（应该是 0）
						if p.velocity == Vector2.ZERO:
							_cnt += 1                                 # 悬停了几个物理帧
					if not p.swinging and p.is_on_floor():
						var d26: float = float(_dummy.hits[0][0]) if _dummy.hits.size() > 0 else 0.0
						_check(p.move_log == ["duanyue"] and _cnt >= 4, "空中 下 + J 出断岳，先悬停 %d 个物理帧再贯落" % _cnt)
						_check(_cnt2 == 0 and _dummy.hits.size() == 1 and d26 == p.swing_damage * 1.5, "断岳下落途中没有判定，落地那一下砍中 ×1.5（空中 %d 刀，落地后共 %d 刀）" % [_cnt2, _dummy.hits.size()])
						_next()
				if _t > 4.0:
					_check(false, "断岳那一步超时（出过 %s）" % str(p.move_log))
					_next()
		28:  # 按键：W 不再是跳（留给惊鸿），空格才是
			if not _did:
				_did = true
				_stage(p, 4300.0, 300.0, 20.0, 80.0)
			elif _t > 0.4:
				if _k0 < 0:
					_k0 = _fr
					var ev: InputEventKey = InputEventKey.new()
					ev.physical_keycode = KEY_W
					ev.pressed = true
					p._unhandled_input(ev)
				elif _fr == _k0 + 4:
					_flag = p.is_on_floor() and p.velocity.y >= 0.0
					var ev2: InputEventKey = InputEventKey.new()
					ev2.physical_keycode = KEY_SPACE
					ev2.pressed = true
					p._unhandled_input(ev2)
				elif _fr == _k0 + 8:
					_check(_flag and not p.is_on_floor(), "W 不再是跳，空格才是")
					_dummy.queue_free()
					_dummy = null
					e.passive = false
					_next()
		29:  # 12-17 洇影批量：回残亭（直接换房间），往右接的两屏里站着的新怪
			if not _did:
				_did = true
				p.use_ai_axis = true
				p.ai_axis = 0.0
				p.ai_up = false
				while not ArtCache.pump(Rooms.art_of("canting"), 1000.0):      # 走过去的时候这一步在雨雾里做
					OS.delay_msec(2)
				ArtCache.late.clear()
				main._enter_room("canting")
				p.position = Vector2(4720, 329)
				p.velocity = Vector2.ZERO
				main._place_camera(true)
			elif _t > 1.2 and main.room_id == "canting" and main.room.oil != null:
				main.enemy.passive = true
				_foes = main.room.foes.duplicate()
				var names: Array = []
				for f0: Node2D in _foes:
					names.append(f0.foe_name)
					f0.passive = true
				_check(_foes.size() >= 5 and main.room.oil.foe_views.size() == _foes.size(),
					"残亭往右两屏站了 %d 只新怪：%s" % [_foes.size(), "、".join(names)])
				_check(main.room.oil.x_max > 28.0, "残亭往右接了两屏（画到 %.1f 米）" % main.room.oil.x_max)
				_fi = 0
				_sub = -1
				_next()
			elif _t > 6.0:
				_check(false, "6 秒没回到残亭")
				_finish()
		30:  # 一只只打：醒 → 出招有判定框 →（精英：二阶段机制 / 打断）→ 压血砍死、化墨
			if _fi >= _foes.size():
				_check(ArtCache.late.is_empty(), "打完这几只，没有一张图是临时现解的%s" % ("" if ArtCache.late.is_empty() else "：漏了 " + "、".join(ArtCache.late)))
				_finish()
				return
			var f: Node2D = _foes[_fi]
			var nm: String = str(f.foe_name)
			p.hp = maxi(p.hp, 3)
			_ts += real
			if _sub == -1:
				for g: Node2D in _foes:
					g.passive = g != f
				p.position = Vector2(f.px - 3.0 * 34.285714, 329)
				p.velocity = Vector2.ZERO
				p.ai_axis = 0.0
				p._set_facing(1)
				main.room.oil.snap_to_player()
				if f.has_method("selftest_prep"):
					f.call("selftest_prep")
				_sub = 0
				_ts = 0.0
				_seen_atk = false
			elif _sub == 0:
				if f.is_combat():
					_check(true, "%s 走近就醒" % nm)
					_sub = 1
					_ts = 0.0
				elif _ts > 3.0:
					_check(false, "%s 3 秒没醒（%s）" % [nm, f.state])
					_sub = 2
					_ts = 0.0
			elif _sub == 1:
				p.ai_axis = 0.0
				if int(f.stats["attacks"]) >= 1 and not f.active_attacks().is_empty():
					_seen_atk = true
				if _seen_atk:
					_check(true, "%s 出招，招有判定框（第一招 %s）" % [nm, f.clip])
					_sub = 10 if f.has_method("selftest_phase2") else (20 if f.has_method("selftest_break") else 2)
					_ts = 0.0
					_did = false
				elif _ts > 6.0:
					_check(false, "%s 6 秒没出招（%s）" % [nm, f.state])
					_sub = 2
					_ts = 0.0
			elif _sub == 10:  # 滞渡：摆成二阶段 → 划冲到缆绳尽头绷停 → 去砍木桩 3 刀 → 断缆侧翻
				if not _did:
					if f.state == "idle" or f.state == "walk":
						_did = true
						f.call("selftest_phase2")
						p.position = Vector2(f.px - 3.0 * 34.285714, 329)
						p.velocity = Vector2.ZERO
						p._set_facing(1)
						_ts = 0.0
					elif _ts > 4.0:
						_check(false, "滞渡 4 秒没回到待机，摆不了二阶段（%s）" % f.state)
						_sub = 2
						_ts = 0.0
				elif f.state == "beng" or (_flag and int(f.phase) == 2):
					_flag = true
					var sx: float = 4700.0 + (float(f.call("stake_stand_m")) + 9.4) * 34.285714
					if absf(p.position.x - sx) > 4.0:
						p.position = Vector2(sx, 329)
						p.velocity = Vector2.ZERO
					var stx: float = float(f.stake.px) if f.stake != null else f.px
					p._set_facing(1 if stx > p.position.x else -1)
					p.do_attack()
				if int(f.phase) == 3:
					_check(f.state == "fan" or f.state == "fan_hold", "滞渡二阶段：冲到缆绳尽头被扯住，砍木桩断缆，船侧翻瘫痪（%s）" % f.state)
					_flag = false
					_sub = 2
					_ts = 0.0
				elif _ts > 8.0:
					_check(false, "滞渡二阶段 8 秒没断缆（%s，phase %d）" % [f.state, int(f.phase)])
					_flag = false
					_sub = 2
					_ts = 0.0
			elif _sub == 20:  # 倾担：举平倒墨那一下，原地上挑打中脊 → 歪担倒地
				if not _did:
					if f.state == "idle" or f.state == "walk":
						_did = true
						p.position = Vector2(f.position.x + float(f.facing) * 1.0 * 34.285714, 329)     # 重头那边 1 米
						p.velocity = Vector2.ZERO
						p._set_facing(1 if f.position.x > p.position.x else -1)
						f.call("selftest_break")
						_ts = 0.0
						_n0 = 0
					elif _ts > 4.0:
						_check(false, "倾担 4 秒没回到待机，摆不了换秤（%s）" % f.state)
						_sub = 2
						_ts = 0.0
				else:
					if _ts > 0.35 and _n0 == 0:
						_n0 = 1
						p.ai_up = true
						p.do_attack()
						p.ai_up = false
					if f.state == "break" and int(f.stats["breaks"]) == 1:
						_check(true, "倾担举平倒墨时跳起上挑打中脊：歪担倒地")
						_sub = 2
						_ts = 0.0
					elif _ts > 2.5:
						_check(false, "倾担上挑没打断换秤（%s，breaks %d）" % [f.state, int(f.stats["breaks"])])
						_sub = 2
						_ts = 0.0
			elif _sub == 2:
				f.hp = minf(f.hp, 2.0)
				_sub = 3
				_ts = 0.0
			elif _sub == 3:
				var gap: float = float(f.call("selftest_gap")) if f.has_method("selftest_gap") else 1.2
				var side: float = signf(f.position.x - p.position.x)
				if side == 0.0:
					side = 1.0
				var want: float = f.position.x - side * gap * 34.285714
				if f.state != "gone" and not f.is_dead():
					if absf(want - p.position.x) > 8.0:
						p.ai_axis = signf(want - p.position.x)
					else:
						p.ai_axis = 0.0
						p._set_facing(int(side))
						p.do_attack()
				else:
					p.ai_axis = 0.0
				if f.state == "gone":
					_check(not f.visible, "%s 压血后砍死、化墨、没了（%.1f 秒）" % [nm, _ts])
					_fi += 1
					_sub = -1
				elif _ts > 8.0:
					_check(false, "%s 8 秒没砍死（%s，血 %.1f）" % [nm, f.state, f.hp])
					f.passive = true
					_fi += 1
					_sub = -1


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


## 12-17 主角在鹤前面多远（米，正 = 在鹤面朝的那边）
func _cf(p: CharacterBody2D, c: Node2D) -> float:
	return (p.position.x - c.px) * float(c.facing) / 34.285714


func _strikes_seen() -> int:
	return _strike_x.size()


## 12-17 走到鹤身上某一块跟前（站在它左边一点，刀够得着），停下就砍；parts 按先后找第一块砍得到的
func _hit_part(p: CharacterBody2D, c: Node2D, parts: Array) -> void:
	for part: String in parts:
		if not c._part_exposed(part):
			continue
		var r: Rect2 = c._part_rect(part)
		var want: float = r.get_center().x - 26.0
		var dx: float = want - p.position.x
		if absf(dx) > 6.0:
			p.ai_axis = signf(dx)
		else:
			p.ai_axis = 0.0
			p._set_facing(1)
			p.do_attack()
		return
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
