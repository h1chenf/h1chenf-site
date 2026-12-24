extends RefCounted
## 一局球：球在哪、轮到谁、这杆能不能打。只管流程，不画画面、不读鼠标，自检也直接拿它来打。
## 顺序：new_rack() → 母球在手里就 place() → shoot() 把这一杆算完 → 画面放完了调 settle() 按规则收尾。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const RuleSet: GDScript = preload("res://billiards/rules/rule_set.gd")
const NineBall: GDScript = preload("res://billiards/rules/nine_ball.gd")

const CUE: int = 0
const UNDO: int = 60                           # 练习时最多退几杆

var rules: RefCounted = NineBall.new()
var par: Dictionary = Spec.DEFAULT.duplicate()  # 物理数，调手感面板改的就是它
var game: Dictionary = {}
var at: Array = []                             # 每颗球的 [x, y]，空的 = 不在台上
var in_hand: String = ""                       # 母球在手里："" 不在、"any" 随便放、"kitchen" 开球线后面
var last: Dictionary = {}                      # 上一杆的判罚
var rng: RandomNumberGenerator = RandomNumberGenerator.new()

var _undo: Array = []


func new_rack(players: int) -> void:
	game = rules.fresh(players)
	at = rules.rack(rng)
	in_hand = "kitchen"
	last = {}
	_undo = []


func alone() -> bool:
	return int(game.players) < 2


func on_table() -> PackedInt32Array:
	var out: PackedInt32Array = PackedInt32Array()
	for i: int in range(1, at.size()):
		if at[i].size() == 2:
			out.append(i)
	return out


func legal() -> PackedInt32Array:
	return rules.legal(game, on_table())


## 母球放在这儿行不行
func can_place(x: float, y: float) -> bool:
	return can_put(CUE, x, y) and (in_hand != "kitchen" or y <= Spec.L * 0.25 + 1e-9)


func can_put(who: int, x: float, y: float) -> bool:
	return x >= Spec.R and x <= Spec.W - Spec.R and y >= Spec.R and y <= Spec.L - Spec.R and RuleSet.clear_at(at, who, x, y)


func place(x: float, y: float) -> bool:
	if not can_place(x, y):
		return false
	at[CUE] = PackedFloat64Array([x, y])
	in_hand = ""
	return true


## 做一个摆好这个局面的求解器
func solver() -> RefCounted:
	var s: RefCounted = Solver.new()
	s.par = par.duplicate()
	s.set_balls(at)
	return s


## 出杆，算到全停稳。算完还没收尾：画面要照着 s.track 放一遍，放完再 settle(s)
func shoot(speed: float, aim: float, side: float, up: float, tilt: float) -> RefCounted:
	keep()
	var s: RefCounted = solver()
	s.strike(CUE, speed, aim, side, up, tilt)
	s.run()
	return s


## 记下现在的局面，练习时能退回来
func keep() -> void:
	_undo.append({"at": at.duplicate(true), "game": game.duplicate(true), "in_hand": in_hand})
	if _undo.size() > UNDO:
		_undo.pop_front()


func undo() -> bool:
	if _undo.is_empty() or not alone():
		return false
	var q: Dictionary = _undo.pop_back()
	at = q.at
	game = q.game
	in_hand = q.in_hand
	last = {}
	return true


## 这一杆放完了：球停在哪就记在哪，按规则判，该放回来的放回来
func settle(s: RefCounted) -> Dictionary:
	var before: Array = at
	at = []
	for i: int in s.n:
		at.append(PackedFloat64Array() if s.state[i] == Solver.DOWN else PackedFloat64Array([s.x[i], s.y[i]]))
	last = rules.judge(game, s.events, before)
	in_hand = last.in_hand
	for b: int in last.respot:
		var spot: Vector2 = Spec.foot_spot()
		at[b] = RuleSet.free_spot(at, b, spot.x, spot.y)
	if in_hand != "":
		at[CUE] = PackedFloat64Array()
	return last


## 台上的目标球打光了（自己练的时候会这样）
func cleared() -> bool:
	return on_table().is_empty()
