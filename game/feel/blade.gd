extends RefCounted
## 刀刃什么时候碰到敌人（12-22 新手感）。
## 规矩（制作人定）：不许“一刀过去、停下摆姿势、然后才出伤害”。
## 招式表里的判定窗口是从“砍到底”那一格才开的，比刀刃真正扫过敌人的身子晚 1–3 格。这里往前看 EARLY 格：
## 拿上一格到这一格刀刃扫过的那一片去碰敌人画出来的身子，碰到就在这一格出伤害。没碰到的照旧等原来的窗口，所以只会更早，不会更晚、也不会够得更远。
##   身子在哪：feel/身影.json（tools/body_mask.py 从敌人图集里量的，每帧墨占了哪些格子）。挨打的方框四角是空的，只看框的话，刀还贴在外面就算砍中了。
##   没量过的（落壁影、濡墨鹤的几块、还没跑脚本的新敌人）用挨打的框往里收一点。
##   九招的刀在哪：feel/刀刃.json（tools/blade_trace.py 从主角图集的遮罩里量的，[柄 x, 柄 y, 尖 x, 尖 y]，相对脚底，朝前为正）
##   技能的刀在哪：acts/<招>/act.json 里的 pts.hilt / pts.tip

const PATH: String = "res://feel/刀刃.json"
const SHAPES: String = "res://feel/身影.json"
const PX_PER_M: float = 34.285714
const EARLY: int = 3                    # 最多提前几格
const FAST: float = 10.0                # 刀尖这一格走了这么多像素才算在砍；慢慢提刀、引刀时擦到不算
const SEEN: float = 12.0                # 刀正对着镜头抡过来、画面里短得不到这么多像素的那几格不算：看不见刀碰到，就先别掉血
const INSET: Vector2 = Vector2(4, 3)    # 敌人的框往里收一点再碰
const DEEP: int = 3                     # 刀身九个点里至少有几个在框里：刀要真的进到身子里才算，尖儿擦到不算
const INKED: int = 2                    # 按画出来的身子判的时候，至少有几个点在墨里

static var spot: Vector2 = Vector2.INF  # 上一次 touches 碰到的地方（世界像素），墨从这里溅；没碰到是 INF

static var _d: Dictionary = {}
static var _sh: Dictionary = {}
static var _s: Array = []               # 上一格的柄、尖，这一格的柄、尖（世界像素）


## 这一格刀是不是正飞快地划过去。顺便记下扫过的那一片，给 touches 用。
static func cutting(p: CharacterBody2D) -> bool:
	var a: Array = _at(p, p._mv_tick - 1)
	var b: Array = _at(p, p._mv_tick)
	if a.is_empty() or b.is_empty() or (a[1] as Vector2).distance_to(b[1]) < FAST or (b[0] as Vector2).distance_to(b[1]) < SEEN:
		return false
	_s = [_w(p, a[0]), _w(p, a[1]), _w(p, b[0]), _w(p, b[1])]
	return true


## 刀刃碰没碰到它。濡墨鹤一身分好几块：碰到哪一块都算，打中的是哪一块还按原来的规矩挑。
static func touches(e: Node) -> bool:
	spot = Vector2.INF
	var whole: Variant = e.get("crane")
	if whole != null and whole.get("_parts") != null:
		for q: Node in whole._parts.values():
			if q.is_hittable() and _over(q.hurt_rect(), []):
				return true
		return false
	return _over(e.hurt_rect(), _shape(e))


## 墨从哪儿溅：刀刃进到身子里的那一点。刀没真碰到、只是判定框碰到的，用 dflt。
static func where(p: CharacterBody2D, e: Node, dflt: Vector2) -> Vector2:
	if p._early and spot != Vector2.INF:
		return spot
	var b: Array = _at(p, p._mv_tick)
	if b.is_empty():
		return dflt
	_s = [_w(p, b[0]), _w(p, b[1]), _w(p, b[0]), _w(p, b[1])]
	return spot if touches(e) else dflt


static func _over(r: Rect2, sh: Array) -> bool:
	if sh.is_empty():
		var d: Vector2 = Vector2(minf(INSET.x, r.size.x * 0.25), minf(INSET.y, r.size.y * 0.25))
		r = r.grow_individual(-d.x, -d.y, -d.x, -d.y)
	for i: int in range(5, 0, -1):          # 从这一格停下的地方往回找：墨从刀现在的位置溅
		var hilt: Vector2 = (_s[0] as Vector2).lerp(_s[2], i / 5.0)
		var tip: Vector2 = (_s[1] as Vector2).lerp(_s[3], i / 5.0)
		var n: int = 0
		var sum: Vector2 = Vector2.ZERO
		for j: int in range(9):
			var w: Vector2 = hilt.lerp(tip, j / 8.0)
			if r.has_point(w) and (sh.is_empty() or _drawn(sh, w)):
				n += 1
				sum += w
		if n >= (DEEP if sh.is_empty() else INKED):
			spot = sum / float(n)
			return true
	return false


## 敌人这一帧画出来的身子：[左边第几格, 从脚底往上每行起止, 是谁]。没量过的是空的。
static func _shape(e: Node) -> Array:
	if e.get("foe_name") == null:
		return []
	if _sh.is_empty():
		_sh = JSON.parse_string(FileAccess.get_file_as_string(SHAPES))
	var rows: Array = (_sh.get(str(e.foe_name), {}) as Dictionary).get(str(e.clip), [])
	return [] if int(e.frame) >= rows.size() else [int(rows[int(e.frame)][0]), String(rows[int(e.frame)][1]), e]


## 世界里这一点有没有墨。敌人歪着、飞着、躺着的时候画面转了（foe.feel_pose），这里反着转回去查。
static func _drawn(sh: Array, w: Vector2) -> bool:
	var e: Node = sh[2]
	var fp: Array = e.feel_pose()
	var c: Vector2 = Vector2(e.px, e.ground_y - float(fp[2]) * PX_PER_M)
	var q: Vector2 = c + (w + Vector2(0.0, float(fp[1]) * PX_PER_M) - c).rotated(-float(fp[0]))
	var cell: float = float(_sh["格"]) * PX_PER_M
	var row: int = floori((e.ground_y - q.y) / cell)
	var col: int = floori((q.x - e.px) * e._sx() / cell) - int(sh[0])
	var s: String = sh[1]
	if row < 0 or col < 0 or row * 2 >= s.length() or s[row * 2] == "-":
		return false
	var abc: String = _sh["字"]
	return col >= abc.find(s[row * 2]) and col <= abc.find(s[row * 2 + 1])


static func _w(p: CharacterBody2D, v: Vector2) -> Vector2:
	return p.position + Vector2(v.x * float(p._mv_face), v.y)


## 第 tick 格刀的 [柄, 尖]（相对脚底，朝前为正）；没有数据是空的。
static func _at(p: CharacterBody2D, tick: int) -> Array:
	if tick < 0:
		return []
	if p.skills.running():
		var a: RefCounted = p.skills.packs[p._move]
		if not (a.d["pts"] as Dictionary).has("tip"):
			return []
		var i: int = a.frame_at(tick)
		return [a.pt("hilt", i) + p.skills.fly_off, a.pt("tip", i) + p.skills.fly_off]
	if _d.is_empty():
		_d = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	var rows: Array = _d.get(p._move, [])
	var start: Array = p._mv[p._move]["start"]
	var f: int = 0
	while f + 1 < start.size() and int(start[f + 1]) <= tick:
		f += 1
	if f >= rows.size() or rows[f] == null:
		return []
	var r: Array = rows[f]
	return [Vector2(float(r[0]), float(r[1])), Vector2(float(r[2]), float(r[3]))]
