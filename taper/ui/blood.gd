extends "res://ui/cloth.gd"
## 左下角，他还能挨几下。头三格是他自己的墨；她每缝一块壳，后头就多缝几格，料子和那块壳一样。
## 挨打从右边撕起：先撕她缝的，露出底下的线头和针眼，最后才洒他自己的墨。死过几次、一共几格，在 hero/nums.gd 的 SHELL。
## 碎了换一段壳的那几回，多黑一会儿，屏幕上只剩这一条：玩家看得见自己多了什么。平时碎了不等，亮起来的时候一起长回来。

const LEFT: float = 96.0             ## 头一滴的正中离左边多远
const LATE: int = 4                  ## 几格一起长回来，一格比前一格晚几格
const DROP: float = 9.0              ## 一块料子盖下来用几格
const PULL: int = 5                  ## 盖好以后，每几格收紧一针
const WELL: float = 12.0             ## 一滴墨涌上来、洒掉各用几格
const SPILL: float = 14.0
const FLY: float = 46.0              ## 撕下来的那片飘几格
const EYES: int = 22                 ## 黑着缝的时候：前头的先长满，眼睛也落到这儿了，过这么多格才盖多的那块
const NEXT: int = 12                 ## 多好几块的，一块比一块晚几格
const SLOW: float = 0.7              ## 多的那几块盖得慢一点，放到几成快
const REST: int = 10                 ## 最后一针收紧了，再看这么多格才亮起来
const TIE: float = 4.0               ## 一针抽多少格勒住
const SINK: PackedFloat32Array = [0.10, 0.17, 0.17, 0.11, 0.11, 0.11]      ## 往下坠多快：布慢，皮子快
const STUFF: PackedInt32Array = [0, 1, 1, 2, 2, 2]           ## 每一块是什么料子，缝的时候响哪一套：粗布、皮子、大衣

var _cells: Array[Dictionary] = []   # 一格一个：on 还在、t 上回变了以后过了几格、rate 这一回放到几成快、scrap 底下有撕剩的
var _to: int = -1                    # 正黑着缝：缝到一共几格，-1 = 没在缝
var _jolt: int = 99                  # 挨打抖了几格
var _beat: int = 0


## 重来，换一间。mend = 死了重来：就在黑屏里亮着，从头一格起一格格缝回来；不然收掉，剩几滴就是几滴。
func reset(mend: bool) -> void:
	_to = -1
	if mend:
		return
	away()
	_cells.clear()
	for i: int in main.hero.full:
		var left: bool = i < main.hero.hp
		_cells.append({"on": left, "t": 999, "rate": 1.0, "scrap": not left})


## 醒来一共 full 格，比现在多的那几块，黑着缝上去要几格。没多就是 0，不用等。
func takes(full: int) -> int:
	var more: int = full - _cells.size()
	return 0 if more <= 0 else EYES + NEXT * (more - 1) + ceili((DROP + PULL * 2 + TIE) / SLOW) + REST


## 全黑了，他还没醒：先照醒来以后的样子缝。
func sew(full: int) -> void:
	_to = full


func step(busy: bool) -> void:
	var full: int = main.hero.full if _to < 0 else _to
	var hp: int = main.hero.hp if _to < 0 else _to
	var late: int = 0
	_cells.resize(mini(_cells.size(), full))
	var old: int = _cells.size()
	while _cells.size() < full:
		_cells.append({"on": false, "t": 0, "rate": 1.0, "scrap": false})
	for i: int in full:
		var c: Dictionary = _cells[i]
		c["t"] += 1
		if _to >= 0 and c["t"] == 0 and c["rate"] == SLOW:          # 盖上去、三针收紧是一整道声音，跟着这一块起头
			main.sound.act("sew", STUFF[i - main.hero.Nums.HP])
		if c["on"] == (i < hp):
			continue
		c["on"] = not c["on"]
		c["t"] = 0
		c["rate"] = 1.0
		if c["on"] and _to >= 0 and i >= old:
			c["t"] = -EYES - NEXT * (i - old)
			c["rate"] = SLOW
		elif c["on"]:
			c["t"] = -LATE * late
			late += 1
		else:
			c["scrap"] = true
			_jolt = 0
		busy = true
	_jolt += 1
	_beat += 1
	keep(busy)


func _draw() -> void:
	var at: Vector2 = Vector2(LEFT + 6.0 * sin(_jolt * 1.9) * exp(-_jolt / 5.0), size.y - UP)
	var last: bool = main.hero.hp == 1       # 只剩一滴：雾一明一暗，像在喘
	put("fog", at + _spot(info["fog"]), 0.80 + 0.20 * cos(_beat * TAU / 80.0) if last else 1.0)
	var own: int = main.hero.Nums.HP
	for i: int in _cells.size():
		if i < own:
			_ink(i, _cells[i], at + _spot(info["cells"][i]))
		else:
			_patch(i - own, _cells[i], at + _spot(info["cells"][i]))
	for i: int in range(own, _cells.size()):
		_seam(i - own, _cells[i], at + _spot(info["cells"][i]))
	for i: int in range(own, _cells.size()):
		if not _cells[i]["on"] and _cells[i]["scrap"] and _cells[i]["t"] < FLY:
			_torn(i - own, float(_cells[i]["t"]), at + _spot(info["cells"][i]))


func _spot(a: Array) -> Vector2:
	return Vector2(a[0], a[1])


## 他自己的一滴墨。洒了只剩一圈干印子。
func _ink(i: int, c: Dictionary, at: Vector2) -> void:
	var t: float = c["t"]
	if c["scrap"] and (not c["on"] or t < WELL):
		put("dry%d" % i, at)
	if c["on"] and t >= 0.0:
		var k: float = 1.0 - pow(1.0 - minf(t / WELL, 1.0), 2.0)
		put("ink%d" % i, at + Vector2(0.0, 26.0 * (1.0 - k)), minf(k * 2.0, 1.0), 0.0, Vector2(0.6 + 0.4 * k, maxf(k, 0.02)))
	elif not c["on"] and c["scrap"] and t < SPILL:
		var k: float = t / SPILL
		put("ink%d" % i, at + Vector2(0.0, 24.0 * k), 1.0 - k, 0.0, Vector2(1.0 + 0.8 * k, 1.0 - 0.8 * k))


## 她缝的一块。撕了还剩一条边挂着。
func _patch(k: int, c: Dictionary, at: Vector2) -> void:
	var t: float = c["t"] * c["rate"]
	if c["scrap"] and (not c["on"] or t < DROP):
		put("rest%d" % k, at)
	if c["on"] and t >= 0.0:
		var up: float = pow(1.0 - minf(t / DROP, 1.0), 2.0)
		put("patch%d" % k, at - Vector2(0.0, 18.0 * up), 1.0 - up, 0.12 * up, Vector2.ONE * (1.0 + 0.12 * up))


## 跨过缝的三针黑线，盖好以后一针一针收紧。
func _seam(k: int, c: Dictionary, at: Vector2) -> void:
	for n: int in 3:
		var tight: float = 1.0 if c["scrap"] else clampf((c["t"] * c["rate"] - DROP - PULL * n) / TIE, 0.0, 1.0)
		if tight > 0.0:
			put("seam%d%d" % [k, n], at + Vector2(5.0 * (1.0 - tight), 0.0), tight)


## 撕下来的那片：往上一翻，再飘下去。
func _torn(k: int, t: float, at: Vector2) -> void:
	at += Vector2(1.6 * t + 6.0 * sin(t * 0.16), -2.4 * t + 0.5 * SINK[k] * t * t)
	put("torn%d" % k, at, 1.0 - smoothstep(FLY * 0.45, FLY, t), 0.020 * t + 0.22 * sin(t * 0.14))
