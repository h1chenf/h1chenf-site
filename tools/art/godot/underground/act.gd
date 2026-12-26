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
var shows := []            ## 每块真布放到哪一段、第几秒


func _init(s: Node3D) -> void:
	stage = s
	moves = s.info["moves"]
	pulls = s.info.get("pulls", [])
	for k: String in LAG:
		want[k] = 0.0
		have[k] = 0.0
	for c: Dictionary in s.cloths:
		shows.append([c["clips"].keys()[0], 0.0, false])            # 哪一段、第几秒、动着没有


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
		elif m["kind"] == "裙" and not _real(name):
			turned[name] = _spin(turned.get(name, 0.0), dt * m["speed"], "裙转")
	for i in shows.size():
		_go_on(stage.cloths[i], shows[i], dt)
	pose(t)


## 这一件换成真布了没有：转多少已经在存好的那一格格里
func _real(name: String) -> bool:
	return stage.cloths.any(func(c: Dictionary) -> bool: return c["rig"] == name)


## 真布往下放。幕：叫拉就放“放”，叫收就放“收”，一段放完才接下一段。裙子：起、转（一圈圈接着放）、停
func _go_on(c: Dictionary, s: Array, dt: float) -> void:
	if c["kind"] == "幕":
		var shut: bool = s[0] == "放" and s[1] >= stage.long(c, "放") + c["late"] - 0.001
		var open: bool = s[0] == "收" and s[1] >= stage.long(c, "收") + c["late"] - 0.001 or s[0] == "放" and s[1] == 0.0
		if open and want["幕"] > 0.5:
			s[0] = "放"
			s[1] = 0.0
			s[2] = true
		elif shut and want["幕"] < 0.5:
			s[0] = "收"
			s[1] = 0.0
			s[2] = true
		if s[2]:
			s[1] += dt
			if s[1] >= stage.long(c, s[0]) + c["late"]:
				s[1] = stage.long(c, s[0]) + c["late"]
				s[2] = false
		stage.play(c, s[0], maxf(s[1] - c["late"], 0.0))
		return
	if not s[2]:
		s[1] = s[1] + dt if want["裙转"] > 0.5 else 0.0            # 停着的时候拿它数还差几秒轮到自己
		if s[1] <= c["late"]:
			return
		s[0] = "起"
		s[1] = 0.0
		s[2] = true
	s[1] += dt
	if s[1] >= stage.long(c, s[0]):
		s[1] -= stage.long(c, s[0])
		if s[0] == "停":
			s[0] = "起"
			s[1] = 0.0
			s[2] = false
		else:
			s[0] = "转" if want["裙转"] > 0.5 else "停"
	stage.play(c, s[0], s[1], s[0] == "转")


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


## 直接摆成某个样子，出图用："裙转:0.25,裙升:1,门:1,幕:0.5,轮:0.1"。裙转、轮写的是转了几圈；真布写“布”加哪一段，后头是第几秒："布放:1.2,布起:2"
func snap(text: String) -> void:
	for k: String in want:
		want[k] = 0.0
		have[k] = 0.0
	turned.clear()
	for c: Dictionary in stage.cloths:
		stage.play(c, c["clips"].keys()[0], 0.0)
	for q in text.split(",", false):
		var k := q.get_slice(":", 0)
		var v := float(q.get_slice(":", 1))
		if k.begins_with("布"):            # 布放:1.2 就是真布那一段放到第 1.2 秒
			for c: Dictionary in stage.cloths:
				if c["clips"].has(k.substr(1)):
					stage.play(c, k.substr(1), v)
			continue
		if k in ["裙转", "轮"]:
			for name: String in moves:
				if moves[name]["kind"] == k.left(1):
					turned[name] = v * TAU
		else:
			want[k] = v
			have[k] = v
	pose(0.0)
