extends RefCounted
## 刀这会儿在哪：没事背在背上，打架才拿在手里。右胳膊单独放的那几段（拔、收）也归这里：只换右胳膊和刀，走着、跳着都能盖上去。
## 什么时候该拔、该收由 hero.gd 说；手感的数在 nums.gd。几段胳膊：
##   draw      没人催的时候拔出来：手过右肩，刀从头顶上绕到身前，垂下来
##   sheathe   没人催的时候收回背上，路线反过来
##   front、trail、high    刀还背着就出招：手过右肩搭上刀柄提出来，刀贴着右边身子甩到前头、直接落到身后拖着、举在身后上方，再接进那一招
## 带 _run 的是跑着的时候用的：跑起来刀拖在身后，不用绕到身前去，提出来就从肩膀边直接落到身后，收也从那儿直接提上去。
## 换了主角模型，动作数据重打一份就行，这里不用改。

const Nums: GDScript = preload("res://hero/nums.gd")
## 每一段用动作数据里哪一段的右胳膊，从第几格放起，盖上去用几格，从第几格起松开、到第几格全还给底下的动作，最多放到第几格（负的都从尾巴往前数）
const PARTS: Dictionary[String, Array] = {
	"draw": ["draw", 0, 5, -12, -1, -1], "draw_run": ["draw", 0, 5, 24, 40, 28],
	"sheathe": ["sheathe", 0, 8, -14, -1, -1], "sheathe_run": ["sheathe", 24, 12, -14, -1, -1],
	"front": ["guard_back", 0, 2, 4, 10, -1], "trail": ["pi_back", 0, 3, 5, 12, 5], "high": ["pi_back", 0, 3, 5, 10, 5]}

var held: bool = false               ## 刀在手里；不在就背在背上
var part: String = ""                ## 右胳膊正单独放着哪一段，空的 = 没有
var k: int = 0                       ## 放到第几格
var swap: float = 1.0                ## 拿起刀（或放下刀）以后，两条胳膊换成新那一套走跑跳，换到几成了

var _clip: Dictionary = {}
var _in: Vector2i = Vector2i.ZERO
var _off: Vector2i = Vector2i.ZERO
var _last: int = 0
var _moves: RefCounted


func _init(moves: RefCounted) -> void:
	_moves = moves


## 刀拿起来，或者放回背上。
func hold(on: bool) -> void:
	if held != on:
		held = on
		swap = 0.0


func go(what: String) -> void:
	var p: Array = PARTS[what]
	part = what
	k = p[1]
	_clip = _moves.get_move(p[0])
	_in = Vector2i(k, k + int(p[2]))
	_off = Vector2i(_tick(p[3]), _tick(p[4]))
	_last = _tick(p[5])


func _tick(t: int) -> int:
	return t if t >= 0 else int(_clip["n"]) + t


## 正往背上收。
func sheathing() -> bool:
	return part.begins_with("sheathe")


## 胳膊还给底下的动作。
func clear() -> void:
	part = ""


## 从头来：刀背着，手空着。
func reset() -> void:
	held = false
	swap = 1.0
	clear()


## 走一格。手搭上刀柄的那一格起刀跟着手走，送进扣里的那一格起刀回到背上。
func step() -> void:
	swap = minf(swap + 1.0 / Nums.SWAP, 1.0)
	if part == "":
		return
	k += 1
	if int(_clip["grab"]) > 0 and k >= int(_clip["grab"]):
		hold(true)
	elif int(_clip["drop"]) > 0 and k >= int(_clip["drop"]):
		hold(false)
	if k >= _off.y:
		clear()


## 盖在身子上的右胳膊：[动作数据里第几格, 盖几成, 两条胳膊都换吗]。没有就是空的。
func over() -> Array[Array]:
	if part == "":
		return []
	var w: float = minf(smoothstep(_in.x, _in.y, k), 1.0 - smoothstep(_off.x, _off.y, k))
	return [[int(_clip["start"]) + mini(k, _last), w, false]]
