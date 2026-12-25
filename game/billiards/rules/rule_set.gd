extends RefCounted
## 一套台球规则要会的事。规则不碰物理：摆好球交出去，一杆打完拿到事件清单，说这杆算什么。
## 现在只有美式九球（nine_ball.gd）。以后做八球、斯诺克、烛城自己的玩法，照这几个函数再写一份就行，物理和操控不用动。
##
## 局面 game 是一个字典，规则自己往里加东西也行，但至少有：
##   turn    轮到谁（0、1）          players  几个人（1 = 自己练，不判输赢、不换人）
##   opening 这一杆是不是开球        fouls    每人连着犯规几次
##   winner  谁赢了（-1 = 还没完）
##
## judge() 的回话：
##   foul     犯了什么规（空字串 = 没犯规）     note    给人看的一句话
##   again    还是同一个人打                    respot  哪几颗球要放回台上
##   in_hand  母球拿在手里："" 不用、"any" 随便放、"kitchen" 只能放开球线后面

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")

const CUE: int = 0                             # 母球永远是 0 号


## 这套规则用几颗球（连母球）
func count() -> int:
	return 1


func title() -> String:
	return ""


func fresh(players: int) -> Dictionary:
	return {"turn": 0, "players": players, "opening": true, "fouls": [0, 0], "winner": -1}


## 开局摆球：每颗球的 [x, y]；母球先放在开球点
func rack(_rng: RandomNumberGenerator) -> Array:
	return []


## 眼下该先碰哪几颗。on 是还在台上的目标球号
func legal(_game: Dictionary, _on: PackedInt32Array) -> PackedInt32Array:
	return PackedInt32Array()


## 一杆打完：events 是求解器的事件清单，before 是打之前每颗球的位置，会直接改 game
func judge(_game: Dictionary, _events: Array, _before: Array) -> Dictionary:
	return {}


# ───────────── 各套规则都用得上的 ─────────────

## 把事件清单理成判罚要的几样：先碰了谁、碰完以后有没有球吃库、哪些球进了、几颗目标球吃过库
static func read(events: Array, before: Array) -> Dictionary:
	var first: int = -1
	var rail_after: bool = false
	var down: PackedInt32Array = PackedInt32Array()
	var railed: Dictionary = {}
	for e: Dictionary in events:
		var kind: int = e.kind
		var a: int = e.a
		match kind:
			Solver.E_BALL:
				var b: int = e.b
				if first < 0 and (a == CUE or b == CUE):
					first = b if a == CUE else a
			Solver.E_RAIL, Solver.E_JAW:
				# 本来就贴着库的球，往库里挤一下不算吃库，得离开再回来
				var p: PackedFloat64Array = before[a]
				var x: float = e.x
				var y: float = e.y
				if Vector2(x - p[0], y - p[1]).length() < 0.001:
					continue
				if first >= 0:
					rail_after = true
				if a != CUE:
					railed[a] = true
			Solver.E_POCKET:
				down.append(a)
	return {"first": first, "rail_after": rail_after, "down": down, "railed": railed.size()}


## 找个能放下这颗球的地方：先试 (x, y)，被占了就沿长边往底库那头挪，还不行再往回挪
static func free_spot(at: Array, who: int, x: float, y: float) -> PackedFloat64Array:
	for sign: float in [1.0, -1.0]:
		var ty: float = y
		while ty >= Spec.R and ty <= Spec.L - Spec.R:
			if clear_at(at, who, x, ty):
				return PackedFloat64Array([x, ty])
			ty += sign * 0.0005
	return PackedFloat64Array([x, y])


## 这颗球放在 (x, y) 会不会压到别的球
static func clear_at(at: Array, who: int, x: float, y: float) -> bool:
	for i: int in at.size():
		var p: PackedFloat64Array = at[i]
		if i != who and p.size() == 2 and (p[0] - x) * (p[0] - x) + (p[1] - y) * (p[1] - y) < 4.0 * Spec.R * Spec.R + 1e-7:
			return false
	return true
