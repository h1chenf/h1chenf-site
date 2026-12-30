extends RefCounted
## 打鹤的假人，自检和量帧用。每格叫一次 think()，它往主角手上按键。知道得比人多：直接看鹤这一招第几格到。
##   through 只会影穿，回回往鹤背后穿        parry 只会架，架不住的也去架        jump 只会跳
##   mix     会换办法：点墨架住，拖笔跳过去，连踢往后闪开，悬针看着落点躲
##   fight   照 mix 躲，得空就上去砍，它没空还手就往下连：手熟的
##   poke    一样，只是一回只砍一刀，不连：手生的
## 前四种不还手。

var h: CharacterBody3D
var e: Node3D
var kind: String = ""
var _n: int = 0
var _flee: bool = false


func _init(hero: CharacterBody3D, foe: Node3D, k: String) -> void:
	h = hero
	e = foe
	kind = k
	h.pad.ghost = true


func done() -> void:
	h.pad.ghost = false
	h.pad.fake.clear()


func _go(side: float) -> void:
	h.pad.fake["left"] = side < 0.0
	h.pad.fake["right"] = side > 0.0


func _face(side: float) -> void:
	if h.mv.is_empty() and h.dodge_t < 0:
		h.facing = 1 if side >= 0.0 else -1


## 鹤这一段动作的下一下，还有几格碰到他现在站的地方。-1 = 没有要来的，或者够不着。
func eta() -> float:
	var c: Dictionary = e.Clips.clip(e.clip)
	var me: Rect2 = h.hurt_rect().grow_individual(0.09, 0.0, 0.09, 0.0)
	var best: float = -1.0
	for q: Dictionary in c["hits"]:
		for k: int in range(maxi(int(e.t) - int(q["t"]), 0), int(q["n"])):
			var b: Array = q["rects"][k]
			if e._place(Rect2(b[0], b[1], b[2] - b[0], b[3] - b[1])).intersects(me):
				var left: float = maxf(float(q["t"]) + k - e.t, 0.0)
				best = left if best < 0.0 else minf(best, left)
				break
	return best


func think() -> void:
	_n += 1
	_go(0.0)
	h.pad.fake["down"] = false
	if h.dead or e.dead():
		return
	var gap: float = e.position.x - h.position.x
	var soon: float = eta()
	if e.state != "hebu":
		_flee = false
	if _flee:                                        # 连踢：闪开以后接着往远处走，等它落完墨
		_go(-gap)
		return
	if e._aloft() and kind in ["mix", "fight", "poke"]:
		_under(gap)
		return
	if soon < 0.0:
		_idle(gap)
		return
	if h.dodge_t >= 0:
		return                                       # 还在影穿里：不乱按
	var way: String = kind
	if kind in ["mix", "fight", "poke"]:
		way = {"dianmo": "parry", "tuobi": "jump"}.get(e.state, "away")
	match way:
		"parry":
			if soon <= 4.0:
				_face(gap)
				h.pad.press("parry")
		"through":
			if soon <= 5.0:
				_go(gap if absf(gap) > 0.03 else float(h.facing))
				h.pad.press("dodge")
		"jump":
			if soon <= 7.0:
				h.pad.press("jump")
		"away":
			if soon <= 5.0:
				_go(-gap if absf(gap) > 0.03 else -float(h.facing))
				h.pad.press("dodge")
				_flee = true


## 没事的时候。不还手的：一阵站在点墨够得着的地方，一阵站近。还手的：凑到腿跟前砍。
func _idle(gap: float) -> void:
	_face(gap)
	var f: float = e._front()
	if kind in ["fight", "poke"]:
		if e.state in ["kneel", "kneel_hold"]:       # 跪下了：站到头颈跟前
			gap = (e.at("head").x + e.at("neck_base").x) * 0.5 - h.position.x
		_hack(gap, 0.95)
		return
	if f > -0.3 and not e.state in e.GROUND:         # 稍微偏到背后一点也算在它喙底下，照样退出来
		var want: float = 2.7 if (_n / 420) % 2 == 0 else 1.6
		if absf(f - want) > 0.25:
			_go(e.facing * (want - f))


## 它在檐上：落点在头顶就走开；第三下扎住了，凑过去砍。
func _under(gap: float) -> void:
	var tip: float = e.at("tip").x if e.state in ["stuck", "struggle", "strike"] else 99.0
	if e.state in ["strike", "stuck"] and e.t < 86.0:
		tip = e._aim_x + e._aim_dx - float(e.Clips.info["tip"][0]) * e.facing
		if absf(tip - h.position.x) < 1.3:
			var side: float = 1.0 if h.position.x >= tip else -1.0
			if absf(h.position.x + side) > 8.6:                # 背后就是墙
				side = -side
			_go(side)
		return
	if kind in ["fight", "poke"] and e.state in ["stuck", "struggle"] and not e.hurts().is_empty():
		_hack(tip - h.position.x, 0.8)


## 手上这一刀还没完。手熟的，刀一停住就能干别的；手生的，要等架势散了才想起来动。
func _cutting() -> bool:
	return not h.mv.is_empty() and not (h._in_recovery() and (kind == "fight" or h.mt >= int(h.mv.get("until", 9999))))


## 走到跟前，砍；它没空还手的时候接着往下连。gap = 要砍的地方在哪边多远。
func _hack(gap: float, reach: float) -> void:
	if _cutting():
		if kind == "fight" and gap * h.mface > 0.0 and absf(gap) < 1.6 and e.state in ["dianmo_stuck", "kneel_hold", "struggle", "stuck"]:
			h.pad.press("attack")
		return
	_face(gap)
	if absf(gap) > reach:
		_go(gap)
	elif not e.hurts().is_empty() and h.dodge_t < 0:
		h.pad.press("attack")
