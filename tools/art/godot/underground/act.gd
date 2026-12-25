extends RefCounted
## 能动的件怎么动：裙子慢慢晃、转、升降，门开关，幕拉上，弦轮转。
## json 的 moves 写着每一件归哪一类、动多少，pulls 是能拉的幕（材质名）。
## want 是要它到几（0 到 1），have 慢慢跟过去。

const LAG := {"裙转": 0.6, "裙升": 2.4, "门": 1.8, "幕": 3.2, "轮": 1.5}            ## 从 0 到 1 用几秒；也是数字键 1 到 5 的次序
const SAYS := "1 裙子转   2 裙子升降   3 开门   4 拉幕   5 弦轮"

var stage: Node3D
var moves: Dictionary
var pulls: Array
var want := {}
var have := {}
var turned := {}            ## 裙子、弦轮已经转过多少（弧度）
var swing := 1.0            ## 0：不晃，拿来和图对


func _init(s: Node3D) -> void:
	stage = s
	moves = s.info["moves"]
	pulls = s.info.get("pulls", [])
	for k: String in LAG:
		want[k] = 0.0
		have[k] = 0.0


func toggle(kind: String) -> void:
	want[kind] = 0.0 if want[kind] > 0.5 else 1.0


## 往前走 dt 秒；t 是钟，晃到哪儿听它的
func step(dt: float, t: float) -> void:
	for k: String in want:
		have[k] = move_toward(have[k], want[k], dt / LAG[k])
	for name: String in moves:
		var m: Dictionary = moves[name]
		if m["kind"] == "轮":
			turned[name] = _spin(turned.get(name, 0.0), dt * m["speed"], "轮")
		elif m["kind"] == "裙":
			turned[name] = _spin(turned.get(name, 0.0), dt * m["speed"], "裙转")
	pose(t)


## 裙子、弦轮转：叫停以后接着转回正面才停，快到的时候慢下来
func _spin(was: float, by: float, kind: String) -> float:
	if want[kind] > 0.5:
		return fposmod(was + by * have[kind], TAU)
	if was == 0.0:
		return 0.0
	var left := TAU - was
	return 0.0 if left < 0.004 else was + minf(by * clampf(left / 1.4, 0.08, 1.0), left)


## 照 have、turned 摆好
func pose(t: float) -> void:
	for name: String in moves:
		var m: Dictionary = moves[name]
		match m["kind"]:
			"裙":
				var w: Array = m["sway"]            # 晃多少（弧度）、几秒一来回、从哪儿起
				var a: float = sin(t * TAU / w[1] + w[2]) * w[0] * swing
				var b: float = sin(t * TAU / (w[1] * 1.31) + w[2] * 2.0) * w[0] * swing
				stage.pose(name, turned.get(name, 0.0) + a * 1.6, _late(have["裙升"], m["late"]) * m["rise"], Vector2(a, b * 0.6) * 0.5)
			"门":
				stage.pose(name, _late(have["门"], m["late"]) * m["open"])
			"轮":
				stage.pose(name, turned.get(name, 0.0))
				stage.mats[name].set_shader_parameter("worn", smoothstep(0.3, 0.9, have["轮"]))
	for name: String in pulls:
		stage.mats[name].set_shader_parameter("pull", have["幕"])
	for name: String in stage.info.get("lit", {}):            # 跟着一样东西亮起来的：门一开，过道里透出光来
		var c: Array = stage.info["lit"][name]["self"]
		stage.mats[name].set_shader_parameter("self", Vector3(c[0], c[1], c[2]) * smoothstep(0.05, 0.9, have[stage.info["lit"][name]["by"]]))


## 一样东西几件一起动，有先有后
func _late(k: float, late: float) -> float:
	return smoothstep(0.0, 1.0, clampf(k * 1.4 - late * 0.4, 0.0, 1.0))


## 直接摆成某个样子，出图用："裙转:0.25,裙升:1,门:1,幕:0.5,轮:0.1"。裙转、轮写的是转了几圈
func snap(text: String) -> void:
	for k: String in want:
		want[k] = 0.0
		have[k] = 0.0
	turned.clear()
	for q in text.split(",", false):
		var k := q.get_slice(":", 0)
		var v := float(q.get_slice(":", 1))
		if k in ["裙转", "轮"]:
			for name: String in moves:
				if moves[name]["kind"] == k.left(1):
					turned[name] = v * TAU
		else:
			want[k] = v
			have[k] = v
	pose(0.0)
