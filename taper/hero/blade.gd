extends RefCounted
## 刀这会儿在哪：没事背在背上，打架才拿在手里。胳膊单独放的那几段（拔、收）也归这里：只换胳膊和刀，走着、跳着都能盖上去。
## 什么时候该拔、该收由 hero.gd 说；手感的数在 nums.gd。几段胳膊：
##   draw      没人催的时候拔出来：手过右肩，刀从头顶上绕到身前，垂下来
##   sheathe   没人催的时候收回背上，路线反过来
##   front、trail、high    刀还背着就出招：手过右肩搭上刀柄提出来，刀贴着右边身子甩到前头、直接落到身后拖着、举在身后上方，再接进那一招
## 带 _run 的是跑着的时候用的：跑起来刀拖在身后，不用绕到身前去，提出来就从肩膀边直接落到身后，收也从那儿直接提上去。
## 换了主角模型，动作数据重打一份就行，这里不用改。

const Nums: GDScript = preload("res://hero/nums.gd")
const Figure: GDScript = preload("res://hero/figure.gd")
## 每一段用动作数据里哪一段的右胳膊，从第几格放起，盖上去用几格，从第几格起松开、到第几格全还给底下的动作，最多放到第几格（负的都从尾巴往前数）
const PARTS: Dictionary[String, Array] = {
	"draw": ["draw", 0, 5, -12, -1, -1], "draw_run": ["draw", 0, 5, 24, 40, 28],
	"sheathe": ["sheathe", 0, 8, -14, -1, -1], "sheathe_run": ["sheathe", 24, 12, -14, -1, -1],
	"front": ["guard_back", 0, 2, 4, 10, -1], "trail": ["pi_back", 0, 3, 5, 12, 5], "high": ["pi_back", 0, 3, 5, 10, 5]}

## 站着、走着慢慢拔、慢慢收：左手抓住胸前的背带往下一拽，刀才蹿得上来；松开，刀落回去。[从第几格盖上来, 到第几格全盖上, 从第几格松开, 到第几格全还给底下的动作]
const TUG: Dictionary[String, Array] = {"draw": [0, 6, 20, 30], "sheathe": [26, 36, 70, 84]}

var held: bool = false               ## 刀在手里；不在就背在背上
var part: String = ""                ## 右胳膊正单独放着哪一段，空的 = 没有
var k: int = 0                       ## 放到第几格
var swap: float = 1.0                ## 拿起刀（或放下刀）以后，两条胳膊换成新那一套走跑跳，换到几成了
var hitch: float = 0.0               ## 背着的刀顺着自己往上蹿了几米。平时背得低，柄不挨着头；手从肩上伸过来够不着，刀蹿一截迎上去

var _top: float = 0.0                # 从蹿了几米的地方往下落的
var _fell: int = 0                   # 落了几格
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
	hitch = 0.0
	_top = 0.0
	clear()


## 没人催、慢慢拔、慢慢收的那几段。
func _calm() -> bool:
	return part.begins_with("draw") or sheathing()


## 背着的刀这一格蹿到哪儿：手还差几格搭上刀柄就开始蹿，搭上的前一格正好到那一段要的地方；收好松了手，再落下去。clip、t = 身子正放着哪一段的第几格，没有就是空的。
## away = 身子转到正背对镜头几成：掉头掉到一半，刀得顺着脊梁竖着（figure.gd 的 _on_back），不蹿。急着出招的顾不上，照蹿。
func shift(clip: Dictionary, t: int, away: float = 0.0) -> void:
	var to: Dictionary = _clip if part != "" else clip
	var left: int = int(to.get("grab", 0)) - (k if part != "" else t)
	_fell += 1
	if held:
		hitch = float(_clip.get("slide", 0.0))
	elif int(to.get("grab", 0)) > 0 and left <= Nums.HITCH:
		hitch = move_toward(hitch, float(to["slide"]) * (1.0 - smoothstep(1.0, Nums.HITCH + 1.0, left)) * (1.0 - away if _calm() else 1.0), float(to["slide"]) * 0.5)
	else:
		hitch = minf(hitch, _top * minf(1.0 - smoothstep(0.0, Nums.SETTLE, _fell), 1.0 - away))
		return
	_top = hitch
	_fell = 0


## 走一格。手搭上刀柄的那一格起刀跟着手走，送进扣里的那一格起刀回到背上。
## away 见 shift：掉头掉到一半，背上的刀竖着，手上的斜着，这几格不换手，等身子转过去再搭上、再松开。
func step(away: float = 0.0) -> void:
	swap = minf(swap + 1.0 / Nums.SWAP, 1.0)
	if part == "" or (away > Nums.AWAY and _calm() and k + 1 == maxi(int(_clip["grab"]), int(_clip["drop"]))):
		return
	k += 1
	if int(_clip["grab"]) > 0 and k >= int(_clip["grab"]):
		hold(true)
	elif int(_clip["drop"]) > 0 and k >= int(_clip["drop"]):
		hold(false)
	if k >= _off.y:
		clear()


## 盖在身子上的胳膊：[动作数据里第几格, 盖几成, 换哪边]。没有就是空的。
func over() -> Array[Array]:
	if part == "":
		return []
	var f: int = int(_clip["start"]) + mini(k, _last)
	var out: Array[Array] = [[f, minf(smoothstep(_in.x, _in.y, k), 1.0 - smoothstep(_off.x, _off.y, k)), Figure.RIGHT]]
	var tug: Array = TUG.get(part, [])
	if not tug.is_empty() and k > tug[0] and k < tug[3]:
		out.append([f, minf(smoothstep(tug[0], tug[1], k), 1.0 - smoothstep(tug[2], tug[3], k)), Figure.LEFT])
	return out
