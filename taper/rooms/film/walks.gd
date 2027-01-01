extends RefCounted
## 资产库里的路、石阶、过沟的、吊桥、栈道：一件一件，他走哪条线、脚底下真的石头在哪。房间不直接用它，在 _init() 里从左到右报一遍摆了哪几件、原点在哪就行：
##     lay([["zc_step_rock", Vector2(-2, 0)], ["zc_sling12", Vector2(6, 2)]])           # 见 film_room.gd
## 平的件不用报，报了也不碍事；头尾直接连着的坡，一段一段都报上，接得上。
## 别抄资产库 清单/ 里的线。那是从模型上量的，几公分一个弯，铺成碰撞他会绊住，会从桥当中漏下去。
## 数在 walks.json，tools/taper/film/walks.py 配的，怎么配的写在它开头；模型改了、添了件再跑一遍，别手改。

const SHORT: float = 0.6             ## 一截短过这么多米，引擎会绊（见 rooms/outdoors.gd 的 ground()）
const BEND: float = 0.02             ## 拐弯小过这么多（坡差几成），引擎会把两个面当成一个，漏下去
const SHARP: float = 0.8             ## 坡顶两边的坡差过这么多，算尖

static var table: Dictionary = preload("res://rooms/film/walks.json").data


## 这几件接成一条线，row 从左到右，每件写 [名字, 原点]。
## 头尾叠着的，前一件的末一点和后一件的头一点并成一个，落在叠着的那截当中、两条线的半高；接完太短的、几乎不拐的再收拾一回。
static func join(row: Array) -> PackedVector2Array:
	var out: PackedVector2Array = []
	for q: Array in row:
		if not table.has(q[0]):
			push_warning("walks.json 里没有 %s，当它是平的" % q[0])
		var had: Dictionary = table.get(q[0], {})
		if had.has("jump"):
			push_error("%s 当中断开，得跳过去，不能报给 lay()，两边的地另外搭" % q[0])
		var next: PackedVector2Array = []
		for p: Array in had.get("line", []):
			next.append(q[1] + Vector2(p[0], p[1]))
		if next.is_empty():
			continue
		if not out.is_empty() and next[0].x < out[-1].x:
			var x: float = (next[0].x + out[-1].x) * 0.5
			var y: float = (_at(out[-2], out[-1], x) + _at(next[0], next[1], x)) * 0.5
			out[-1] = Vector2(x, y)
			next.remove_at(0)
		out.append_array(next)
	var i: int = 1
	while i < out.size() - 2:
		var less: float = SHORT - (out[i + 1].x - out[i].x)              # 两件当中那块平地短了多少：短得厉害就并成一个角，差一点的往两头撑开。爬到头接着就往下的不并，坡顶太尖，人会高出一截
		if less > SHORT * 0.5 and _slope(out[i - 1], out[i]) - _slope(out[i + 1], out[i + 2]) < SHARP:
			out[i] = (out[i] + out[i + 1]) * 0.5
			out.remove_at(i + 1)
		elif less > 0.0:
			out[i].x -= less * 0.5
			out[i + 1].x += less * 0.5
		i += 1
	for k: int in range(out.size() - 2, 0, -1):
		if absf(_slope(out[k - 1], out[k]) - _slope(out[k], out[k + 1])) < BEND:
			out.remove_at(k)
	return out


## 这几件脚底下真的石头，从左到右一截一截：[左边, 右边, 左头多高, 右头多高]。没写的地方就是平的，或者照他走的线。两件叠着的那一点，归左边那件。
static func tops(row: Array) -> Array[Vector4]:
	var out: Array[Vector4] = []
	for q: Array in row:
		for t: Array in (table.get(q[0], {}) as Dictionary).get("tops", []):
			var l: float = t[0] + q[1].x
			var r: float = t[1] + q[1].x
			var from: float = maxf(l, out[-1].y) if not out.is_empty() else l
			if from < r - 0.01:
				out.append(Vector4(from, r, lerpf(t[2], t[3], (from - l) / (r - l)) + q[1].y, t[3] + q[1].y))
	return out


static func _slope(a: Vector2, b: Vector2) -> float:
	return (b.y - a.y) / (b.x - a.x)


static func _at(a: Vector2, b: Vector2, x: float) -> float:
	return a.y + _slope(a, b) * (x - a.x)
