extends Node
## 不开窗口的自检：godot --headless --path . -- --selftest
## 自动走一遍：下崖台阶（换到崖脚房间）→ 走回开场房间再下来 → 走过残墙触发落壁影 → 0 死架刀 → 完美影穿 → 砍死它 → 再让它打死一次 → 看重来后是不是缝腕
## → 12-17 再往右走出崖脚进残亭（油画房间：画面切到 1920×1080）→ 打濡墨鹤：走近鹤醒来、架住点墨、趁卡住砍头、砍腿跪折、
##   跪着砍头翻倍、半血悬针（滴墨标落点、架不住、第三下扎地、挣扎时能砍）、血到红线斩颈处决化墨 → 走回崖脚（切回 640×360）。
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
var _hp0: int = 0                # 12-17 打鹤那几步用
var _n0: int = 0
var _flag: bool = false
var _pressed: bool = false
var _drop_x: Array = []
var _strike_x: Array = []
var _fx_k: int = 0               # 鹤的特效事件看到第几个了（一个物理帧里可能看到同一批两次）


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
