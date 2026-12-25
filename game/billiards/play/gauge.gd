extends RefCounted
## 量力气：请玩家用开球的力气推三下，取中间那下，把推杆灵敏度定成“这么推，杆正好到满力”。
## 每个人的鼠标快慢差好几倍，不量的话，有人怎么推都没劲，有人一碰就飞。只算数，不画画面。

const Stroke: GDScript = preload("res://billiards/play/stroke.gd")

const NEED: int = 3
const LEAST: float = 2500.0                    # 每秒不到这么多格，不算猛推
const SPAN: float = Stroke.WINDOW

var hits: PackedFloat64Array = PackedFloat64Array()   # 每一下推得多快（格每秒）
var now_fast: float = 0.0                      # 正在推的这一下，到现在最快多少
var holding: bool = false

var _past: Array[Vector2] = []                 # [什么时候, 一共往前走了多少格]
var _at: float = 0.0


func press(now: float) -> void:
	holding = true
	now_fast = 0.0
	_at = 0.0
	_past = [Vector2(now, 0.0)]


## 松手也算这一下推完了
func let_go() -> bool:
	var got: bool = holding and _keep()
	holding = false
	return got


## dy：鼠标这一帧往自己这边走了多少格。又量完一下就回 true
func feed(dy: float, now: float) -> bool:
	if not holding or done():
		return false
	_at -= dy
	_past.append(Vector2(now, _at))
	while _past.size() > 3 and now - _past[1].x > SPAN:
		_past.pop_front()
	var from: Vector2 = _past[0]
	var fast: float = (_at - from.y) / maxf(now - from.x, 0.001)
	if _past.size() < 3:
		return false
	now_fast = maxf(now_fast, fast)
	return now_fast > LEAST and fast < now_fast * 0.3 and _keep()


func _keep() -> bool:
	if now_fast < LEAST or done():
		return false
	hits.append(now_fast)
	now_fast = 0.0
	_past = [_past[_past.size() - 1]]
	return true


func done() -> bool:
	return hits.size() >= NEED


## 量完了，推杆灵敏度该定多少
func gain(punch: float, top_speed: float) -> float:
	var q: PackedFloat64Array = hits.duplicate()
	q.sort()
	return clampf(Stroke.hand_for(top_speed, punch) / q[q.size() / 2], 0.00004, 0.0006)
