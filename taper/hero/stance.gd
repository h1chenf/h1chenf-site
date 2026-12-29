extends RefCounted
## 战斗架势：正打着，或者刚挥过刀、架过刀，人就压低身子拿着刀。架刀和平砍从这儿出来，打完收回这儿。
## 这里只管放到哪一段的第几格；什么时候压下去、什么时候走开，归 hero.gd。四段动作在 data/moves.json：
##   stance_in      从站直压下去；倒着放就是松下来，站直了就散
##   stance         定住，一呼一吸，头尾接得上
##   stance_guard   架刀。没碰上，放完就落回架势
##   stance_took    架住了：手被顶回来，人往后退，落回架势

const DOWN: String = "stance_in"
const HOLD: String = "stance"
const GUARD: String = "stance_guard"
const TOOK: String = "stance_took"

var part: String = ""                ## 正放着哪一段，空的 = 没摆架势
var k: int = 0                       ## 放到这一段的第几格
var easing: bool = false             ## 正松下来

var _at: Dictionary[String, int] = {}            # 每一段在动作数据里从第几格起、多少格
var _n: Dictionary[String, int] = {}


func _init(moves: RefCounted) -> void:
	for id: String in [DOWN, HOLD, GUARD, TOOK]:
		var m: Dictionary = moves.get_move(id)
		_at[id] = m["start"]
		_n[id] = m["n"]


func go(what: String, from: int = 0) -> void:
	part = what
	k = from
	easing = false


func clear() -> void:
	part = ""
	easing = false


## 该不该松下来。架刀、架住那两段先放完；松到一半又要打，从那一格压回去。
func ease(off: bool) -> void:
	if off and part == HOLD:
		go(DOWN, _n[DOWN] - 1)
		easing = true
	elif not off:
		easing = false


## 走一格。
func step() -> void:
	if part == "":
		return
	k += -1 if easing else 1
	if k < 0:
		clear()
	elif part == HOLD:
		k %= _n[HOLD] - 1                       # 最后一格就是第一格
	elif k >= _n[part]:
		go(HOLD)


## 现在是动作数据里的第几格。
func frame() -> int:
	return _at[part] + k


## 某一段的第一格是动作数据里的第几格。
func first(id: String) -> int:
	return _at[id]


## 压下去的那几格，从半路压下去时在里头挑。
func way_down() -> PackedInt32Array:
	return PackedInt32Array(range(_n[DOWN]))
