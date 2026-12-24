extends RefCounted
## 运杆：鼠标往后拉、往前推，杆头跟着走，撞到球那一下的速度就是出杆速度。没有蓄力条，也不替玩家修正力度。
## 每帧喂一次鼠标这一帧走了多少（feed），撞上了就回出杆速度，没撞上回 -1。不碰画面，自检直接喂数来试。

const REST: float = 0.040                      # 架好杆，杆头离球多远（米）
const ARMED: float = 0.058                     # 往后拉过这个位置才算开始运杆：免得手一抖就戳到球
const FAR: float = 0.34                        # 最多拉这么远
const WINDOW: float = 0.045                    # 撞球前多长一段算速度（秒）。只看一帧的话，帧率一抖力度就跟着抖
const SOFT: float = 0.10                       # 比这还慢就只是碰上球，不算出杆

var gain: float = 0.00016                      # 鼠标走一格，杆走多少米
var top_speed: float = 7.5                     # 满杆上限（米每秒）
var pull: float = REST                         # 杆头离球多远
var armed: bool = false
var _past: Array[Vector2] = []                 # [什么时候, 那时离球多远]


func begin(now: float) -> void:
	pull = REST
	armed = false
	_past = [Vector2(now, pull)]


## dy：鼠标这一帧往下（往自己这边）走了多少格；now：秒
func feed(dy: float, now: float) -> float:
	pull = minf(pull + dy * gain, FAR)
	_past.append(Vector2(now, pull))
	while _past.size() > 60:
		_past.pop_front()
	if pull >= ARMED:
		armed = true
	if pull > 0.0:
		return -1.0
	var v: float = speed() if armed else 0.0
	if v < SOFT:
		pull = 0.0
		_past = [Vector2(now, 0.0)]
		return -1.0
	return minf(v, top_speed)


## 刚才这一小段往前推得多快。往回拉的那半程不算，至少跨两帧
func speed() -> float:
	var n: int = _past.size()
	if n < 2:
		return 0.0
	var end: Vector2 = _past[n - 1]
	var from: Vector2 = _past[n - 2]
	for k: int in range(n - 2, -1, -1):
		var p: Vector2 = _past[k]
		if p.y < from.y or (end.x - p.x > WINDOW and k < n - 3):
			break
		from = p
	return maxf(0.0, (from.y - end.y) / maxf(end.x - from.x, 0.001))
