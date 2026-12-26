extends RefCounted
## 打裁缝的假人，自检、量帧和拍片子用。每格叫一次 think()，它往主角手上按键。知道得比人多：直接看她这一招还有几格到。
##   mix    金芒的架，红芒的往她身后闪，她收不住、瘫倒的时候上去砍：手熟的
##   parry  站着只架，不还手，架不住的也去架
##   hack   不躲不架，凑上去就砍

var h: CharacterBody3D
var e: Node3D
var kind: String = ""


func _init(hero: CharacterBody3D, foe: Node3D, k: String) -> void:
	h = hero
	e = foe
	kind = k
	h.pad.ghost = true


func done() -> void:
	h.pad.ghost = false
	h.pad.fake.clear()


## 她这一招的下一刀：[还有几格, 是不是架不住]。没有要来的，头一个是 -1。
func next() -> Array:
	var best: Array = [-1.0, false]
	if e.state != "act":
		return best
	for q: Dictionary in e.clip["hits"]:
		if float(q["win"][1]) <= e.tf or e._done.has(q["id"]):
			continue
		var left: float = maxf(float(q["win"][0]) - e.tf, 0.0)
		if best[0] < 0.0 or left < best[0]:
			best = [left, q["kind"] != "gold"]
	return best


func _go(side: float) -> void:
	h.pad.fake["left"] = side < 0.0
	h.pad.fake["right"] = side > 0.0


func think() -> void:
	_go(0.0)
	if h.dead or e.dead() or h.dodge_t >= 0:
		return
	var gap: float = e.position.x - h.position.x
	var way: Array = next()
	if way[0] >= 0.0 and way[0] <= 5.0 and absf(gap) < 4.0 and kind != "hack":
		if way[1] and kind == "mix":
			_go(gap)
			h.pad.press("dodge")
		else:
			if h.mv.is_empty():
				h.facing = 1 if gap > 0.0 else -1
			h.pad.press("parry")
		return
	var free: bool = way[0] < 0.0 or way[0] > 16.0
	if not h.mv.is_empty():
		if kind != "parry" and absf(gap) < 1.7 and free:
			h.pad.press("attack")
		return
	h.facing = 1 if gap >= 0.0 else -1
	if absf(gap) > (2.0 if kind == "parry" else 1.25):
		_go(gap)
	elif kind != "parry" and free:
		h.pad.press("attack")
