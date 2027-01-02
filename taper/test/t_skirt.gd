extends RefCounted
## 腿抬高了，下摆前片跟着上去：哪一格大腿往前抬过九十度，前片的上半截都盖在大腿上头，不掉回腿底下去。
## 动作数据是 tools/art/mocap/tryon/前片跟腿.py 改过的。重打了动作总包、忘了过它一遍，这一条会报。
## 按 B 换过去的那四段，腿都没抬这么高，不用查。

const HIGH: float = 90.0             ## 大腿抬过这么高才查。几度：0 顺着胯往下，90 平着往前
const TOP: float = 135.0             ## 前片最多抬到这么高，大腿再高就不跟了
const FLAT: float = 0.9              ## 往旁边劈开的腿归左右两片管：从侧面看，大腿还剩九成长以上才算
const LAG: float = 3.0               ## 前片最多比大腿低几度


func run(t: Node) -> void:
	var fig: Node3D = t.main.hero.figure
	var b: Callable = fig._sk.find_bone
	var pos: Array[Vector3] = fig._pos.duplicate()
	var rot: Array[Quaternion] = fig._rot.duplicate()
	var seen: int = 0
	var low: int = 0
	var worst: Array = [0.0, 0]
	for f: int in fig.frames():
		fig.read(f, pos, rot)
		var cloth: float = _up(rot[b.call("skirt_F1")] * pos[b.call("skirt_F2")])
		var leg: float = 0.0
		for s: String in ["R", "L"]:
			var v: Vector3 = rot[b.call("thigh_" + s)] * pos[b.call("shin_" + s)]
			if Vector2(v.y, v.z).length() > v.length() * FLAT:
				leg = maxf(leg, _up(v))
		if leg > HIGH:
			seen += 1
			var lag: float = minf(leg, TOP) - cloth
			low += int(lag > LAG)
			if lag > worst[0]:
				worst = [lag, f]
	t.ok(seen > 300 and low == 0, "大腿抬过九十度，下摆前片都盖在腿上头（重打过动作包就再过一遍 前片跟腿.py）", ["查了几格", seen, "掉下去几格", low, "最多低几度、第几格", worst])


## 胯自己的侧面里，这个方向抬了几度。
func _up(v: Vector3) -> float:
	var a: float = rad_to_deg(atan2(v.z, -v.y))
	return a + 360.0 if a < -100.0 else a
