"""selftest.gd：打鹤那几步开头给鹤补血（主角连段比以前快），最后加刀谱九招的检查。用法：python patch_selftest.py <selftest.gd>"""
import sys

path = sys.argv[1]
s = open(path, encoding="utf-8", newline="").read()
assert "\r\n" not in s


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


rep("""## 每一步打印 [selftest] 行；全部通过退出码 0，否则 1。
""", """## 12-17 刀谱九招（最后几步，在崖脚房间对着木桩打）：J J J 出的是断水 → 逆鳞 → 折竹、出刀在第几帧、冲刺不冲进敌人身子；
##   下 + J 穿林和跑动中 J 掠影各往前冲多远；上 + J 惊鸿把人挑起来、空中接踏云两刀、砍中滞空；影穿后 J 回马打的是身后、收招转身；
##   空中 下 + J 断岳先悬停、下落途中没有判定、落地才砍中；W 不再是跳、空格才是。
## 每一步打印 [selftest] 行；全部通过退出码 0，否则 1。
""")
rep("""var _fx_k: int = 0               # 鹤的特效事件看到第几个了（一个物理帧里可能看到同一批两次）
""", """var _fx_k: int = 0               # 鹤的特效事件看到第几个了（一个物理帧里可能看到同一批两次）
var _dummy: Dummy = null         # 12-17 刀谱九招用的木桩
var _fr: int = 0                 # 这一步过了几个物理帧（顿帧时物理帧不走，所以它就是招式的 tick）
var _k0: int = -1                # 第一下按键在第几个物理帧
var _k1: int = -1                # 第一刀砍中在第几个物理帧
var _x0: float = 0.0
var _peak: float = 0.0
var _cnt: int = 0
var _cnt2: int = 0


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
""")
rep("""func _next() -> void:
	_step += 1
	_t = 0.0
	_did = false
""", """func _next() -> void:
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
""")
rep("""	var p: CharacterBody2D = main.player
	var e: Node2D = main.enemy
	match _step:
""", """	var p: CharacterBody2D = main.player
	var e: Node2D = main.enemy
	_fr += 1
	if main.room_id == "canting" and main.room != null and main.room.oil != null:
		_oil_anims[String(main.room.oil._anim)] = true
	match _step:
""")
# 打鹤：这几步原来默认主角出刀慢、鹤的血够用；九招连段快了，开头把鹤的血补上，检查的内容不变
rep("""				e.stagger = 0.85
				e._stagger_immune = 0.0
				_n0 = e.stats["kneel"]
""", """				e.stagger = 0.85
				e._stagger_immune = 0.0
				e.hp = e.max_hp                 # 12-17 九招连段比以前快：这一步从满血开始，免得砍着砍着掉到红线（跪下就不起来了）
				e.executable = false
				_n0 = e.stats["kneel"]
""")
rep("""				e.phase = 2
				e._xz_ready = true
				e._wait_t = 0.0
				_n0 = e.stats["hits"]
				_hp0 = p.hp
""", """				e.phase = 2
				e._xz_ready = true
				e._wait_t = 0.0
				e.hp = e.max_hp                 # 12-17 同上：挣扎那段能砍到的刀数比以前多，从满血开始
				e.executable = false
				_n0 = e.stats["hits"]
				_hp0 = p.hp
""")
rep("""				_check(not main.room.oil.crane_view.body.visible and main.room.oil.crane_view._pool.size() > 0, "死后石台上留下一摊墨")
""", """				_check(not main.room.oil.crane_view.body.visible and main.room.oil.crane_view._pool.size() > 0, "死后石台上留下一摊墨")
				var seen: Array = _oil_anims.keys()
				seen.sort()
				_check(_oil_anims.has("duanshui") and _oil_anims.has("nilin") and _oil_anims.has("zhezhu") and not _oil_anims.has("attack1"),
					"残亭里油画主角放的是刀谱的招（放过 %s）" % "、".join(seen))
""")
rep("""				_check(not ArtCache.loaded().has("oil/art/painted/near"), "残亭的图已经放掉（现在留着 %d 张）" % ArtCache.loaded().size())
				_finish()
			elif _t > 15.0:
				_check(false, "15 秒没走回崖脚（x=%.0f，房间 %s）" % [p.position.x, main.room_id])
				_finish()
""", """				_check(not ArtCache.loaded().has("oil/art/painted/near"), "残亭的图已经放掉（现在留着 %d 张）" % ArtCache.loaded().size())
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
				if p.move_log.size() >= 3 and not p.swinging:
					_check(p.move_log == ["duanshui", "nilin", "zhezhu"], "连按 J：断水 → 逆鳞 → 折竹（出的是 %s）" % str(p.move_log))
					var dmg: Array = []
					for h: Array in _dummy.hits:
						dmg.append(h[0])
					_check(dmg == [1.0, 1.0, 1.5], "三刀都砍中，折竹 ×1.5（伤害 %s）" % str(dmg))
					_check(_k1 - _k0 >= 4 and _k1 - _k0 <= 7, "断水前摇 4 帧：按下后第 %d 个物理帧砍中" % (_k1 - _k0))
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
				elif p.move_log == ["jinghong"] and p.swinging and p._mv_frame >= 2:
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
		26:  # 跳起来 下 + J：断岳。先悬停，下落途中没有判定，落地那一下才砍中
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
						_check(_cnt2 == 0 and _dummy.hits.size() == 1 and d26 == 1.5, "断岳下落途中没有判定，落地那一下砍中 ×1.5（空中 %d 刀，落地后共 %d 刀）" % [_cnt2, _dummy.hits.size()])
						_next()
				if _t > 4.0:
					_check(false, "断岳那一步超时（出过 %s）" % str(p.move_log))
					_next()
		27:  # 按键：W 不再是跳（留给惊鸿），空格才是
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
					_finish()
""")
open(path, "w", encoding="utf-8", newline="").write(s)
print("ok", len(s.splitlines()), "行")
