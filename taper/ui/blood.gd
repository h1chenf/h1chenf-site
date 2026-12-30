extends "res://ui/cloth.gd"
## 左下角，他还能挨几下。头三格是他自己的墨；她每缝一块壳，后头就多缝几格，料子和那块壳一样。
## 挨打从右边撕起：先撕她缝的，露出底下的线头和针眼，最后才洒他自己的墨。死过几次、一共几格，在 hero/nums.gd 的 SHELL。

const LEFT: float = 96.0             ## 头一滴的正中离左边多远
const LATE: int = 4                  ## 几格一起长回来，一格比前一格晚几格
const DROP: float = 9.0              ## 一块料子盖下来用几格
const PULL: int = 5                  ## 盖好以后，每几格收紧一针
const WELL: float = 12.0             ## 一滴墨涌上来、洒掉各用几格
const SPILL: float = 14.0
const FLY: float = 46.0              ## 撕下来的那片飘几格
const SINK: PackedFloat32Array = [0.10, 0.17, 0.11, 0.11, 0.26, 0.26]      ## 往下坠多快：布慢，皮子快，蜡最快

var _cells: Array[Dictionary] = []   # 一格一个：on 还在、t 上回变了以后过了几格、scrap 底下有撕剩的
var _jolt: int = 99                  # 挨打抖了几格
var _beat: int = 0


## 重来，换一间。mend = 死了重来：就在黑屏里亮着，从头一格起一格格缝回来；不然收掉，剩几滴就是几滴。
func reset(mend: bool) -> void:
	if mend:
		return
	away()
	_cells.clear()
	for i: int in main.hero.full:
		var left: bool = i < main.hero.hp
		_cells.append({"on": left, "t": 999, "scrap": not left})


func step(busy: bool) -> void:
	var h: CharacterBody3D = main.hero
	var late: int = 0
	_cells.resize(mini(_cells.size(), h.full))
	while _cells.size() < h.full:
		_cells.append({"on": false, "t": 0, "scrap": false})
	for i: int in h.full:
		var c: Dictionary = _cells[i]
		c["t"] += 1
		if c["on"] == (i < h.hp):
			continue
		c["on"] = not c["on"]
		c["t"] = 0
		if c["on"]:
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
	var t: float = c["t"]
	if c["scrap"] and (not c["on"] or t < DROP):
		put("rest%d" % k, at)
	if c["on"] and t >= 0.0:
		var up: float = pow(1.0 - minf(t / DROP, 1.0), 2.0)
		put("patch%d" % k, at - Vector2(0.0, 18.0 * up), 1.0 - up, 0.12 * up, Vector2.ONE * (1.0 + 0.12 * up))


## 跨过缝的三针黑线，盖好以后一针一针收紧。
func _seam(k: int, c: Dictionary, at: Vector2) -> void:
	for n: int in 3:
		var tight: float = 1.0 if c["scrap"] else clampf((float(c["t"]) - DROP - PULL * n) / 4.0, 0.0, 1.0)
		if tight > 0.0:
			put("seam%d%d" % [k, n], at + Vector2(5.0 * (1.0 - tight), 0.0), tight)


## 撕下来的那片：往上一翻，再飘下去。
func _torn(k: int, t: float, at: Vector2) -> void:
	at += Vector2(1.6 * t + 6.0 * sin(t * 0.16), -2.4 * t + 0.5 * SINK[k] * t * t)
	put("torn%d" % k, at, 1.0 - smoothstep(FLY * 0.45, FLY, t), 0.020 * t + 0.22 * sin(t * 0.14))
