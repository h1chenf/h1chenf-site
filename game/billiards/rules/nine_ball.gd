extends "res://billiards/rules/rule_set.gd"
## 美式九球，按 WPA 规则。没做的：开球后的推球（push out）；连着三次犯规判负留了开关，默认关。

const NINE: int = 9

var three_fouls_lose: bool = false


func count() -> int:
	return 10


func title() -> String:
	return "美式九球"


## 菱形：1 号在最前面压着置球点，9 号在正中，其余随便放。
## 球之间留一点头发丝宽的缝，每局不一样，真的摆球也是这样；所以同样一杆，每局炸开的样子不同。
func rack(rng: RandomNumberGenerator) -> Array:
	var rest: Array[int] = [2, 3, 4, 5, 6, 7, 8]
	for i: int in range(rest.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var keep: int = rest[i]
		rest[i] = rest[j]
		rest[j] = keep
	var order: Array[int] = [1, rest[0], rest[1], rest[2], NINE, rest[3], rest[4], rest[5], rest[6]]
	var at: Array = []
	at.resize(count())
	var spot: Vector2 = Spec.foot_spot()
	var head: Vector2 = Spec.head_spot()
	at[CUE] = PackedFloat64Array([head.x, head.y - 0.02])
	var gap: float = 2.0 * Spec.R + 0.00002        # 摆紧的球堆：球和球之间只留百分之二毫米上下，每颗再随机偏一点点，所以每局炸出来不一样
	var k: int = 0
	var rows: Array[int] = [1, 2, 3, 2, 1]
	for r: int in rows.size():
		for c: int in rows[r]:
			var x: float = spot.x + (c - (rows[r] - 1) * 0.5) * gap + rng.randf_range(-0.000006, 0.000006)
			var y: float = spot.y + r * gap * sqrt(3.0) * 0.5 + rng.randf_range(-0.000006, 0.000006)
			at[order[k]] = PackedFloat64Array([x, y])
			k += 1
	return at


## 永远先碰台上号最小的
func legal(_game: Dictionary, on: PackedInt32Array) -> PackedInt32Array:
	var low: int = 99
	for b: int in on:
		low = mini(low, b)
	return PackedInt32Array([low]) if low < 99 else PackedInt32Array()


func judge(game: Dictionary, events: Array, before: Array) -> Dictionary:
	var on: PackedInt32Array = PackedInt32Array()
	for i: int in range(1, before.size()):
		var p: PackedFloat64Array = before[i]
		if p.size() == 2:
			on.append(i)
	var want: PackedInt32Array = legal(game, on)
	var low: int = want[0] if want.size() > 0 else -1
	var got: Dictionary = read(events, before)
	var first: int = got.first
	var down: PackedInt32Array = got.down
	var opening: bool = game.opening
	var turn: int = game.turn
	var alone: bool = int(game.players) < 2
	var potted: Array[int] = []
	for b: int in down:
		if b != CUE:
			potted.append(b)
	potted.sort()

	var foul: String = ""
	if down.has(CUE):
		foul = "母球进袋"
	elif first < 0:
		foul = "没碰到球"
	elif first != low:
		foul = "先碰了 %d 号，该先碰 %d 号" % [first, low]
	elif opening and potted.is_empty() and int(got.railed) < 4:
		foul = "开球不够力：没进球，只有 %d 颗球吃库，至少要 4 颗" % int(got.railed)
	elif not opening and potted.is_empty() and not bool(got.rail_after):
		foul = "碰球以后没有球吃库"

	var out: Dictionary = {"foul": foul, "note": "", "again": false, "respot": [], "in_hand": "", "potted": potted}
	game.opening = false
	if foul != "":
		game.fouls[turn] = int(game.fouls[turn]) + 1
		out.in_hand = "any"
		if potted.has(NINE):
			out.respot = [NINE]
		if alone:
			out.again = true
			out.note = foul
			# 自己练不罚：母球没进袋就留在原地
			if not down.has(CUE):
				out.in_hand = ""
		elif three_fouls_lose and int(game.fouls[turn]) >= 3:
			game.winner = 1 - turn
			out.in_hand = ""
			out.note = "%s。连着三次犯规，这局输了" % foul
		else:
			game.turn = 1 - turn
			out.note = "犯规：%s。母球随便放" % foul
		return out

	game.fouls[turn] = 0
	if potted.has(NINE):
		out.again = true
		out.note = "9 号进袋"
		if not alone:
			game.winner = turn
		return out
	if potted.is_empty():
		out.again = alone
		if not alone:
			game.turn = 1 - turn
		return out
	out.again = true
	out.note = "进了 %s 号" % "、".join(PackedStringArray(potted.map(func(b: int) -> String: return str(b))))
	return out
