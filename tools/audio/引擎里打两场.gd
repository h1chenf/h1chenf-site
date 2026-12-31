extends RefCounted
## 在新工程里让假人真打一场，声音照装好的响，分三路录下来：雨、主角、怪，外加总的。
##   godot --headless --path taper -- --script=/…/录两场.gd --who=crane|waver --out=/…/目录 [--secs=40] [--bot=poke]

const Bot: GDScript = preload("res://test/bot.gd")
var m: Node3D
var h: CharacterBody3D
var recs: Dictionary[String, AudioEffectRecord] = {}
var log_: Array = []
var n: int = 0


func run(main: Node3D) -> void:
	m = main
	h = m.hero
	var a: Dictionary = m.args
	seed(int(a.get("seed", "3")))
	var top: AudioEffectRecord = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, top)
	recs["all"] = top
	for k: String in ["me", "foe"]:
		AudioServer.add_bus()
		var i: int = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, k)
		AudioServer.set_bus_send(i, &"Master")
		recs[k] = AudioEffectRecord.new()
		AudioServer.add_bus_effect(i, recs[k])
	for p: AudioStreamPlayer in m.sound._players:
		p.bus = &"me"
	if "_open" in m.sound:              # 新一点的 sound.gd 每放一声都把总线接回 _open，光改播放器的没用
		m.sound._open = &"me"
		m.sound._thread.bus = &"me"
	for p: AudioStreamPlayer in m.sound._crew:
		p.bus = &"foe"
	m.slow_ok = true
	await _wait(5)
	await call("_" + str(a["who"]), float(a.get("secs", "40")), str(a.get("bot", "poke")))
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/%s_%s.wav" % [a["out"], a["who"], k])
	var f: FileAccess = FileAccess.open("%s/%s.json" % [a["out"], a["who"]], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	m.sound.on = false
	for p: Node in m.sound.get_children():
		p.stop()
	await _wait(3)
	m.get_tree().quit()


func _wait(k: int) -> void:
	for i: int in k:
		await m.get_tree().physics_frame


func _begin() -> void:
	for k: String in recs:
		recs[k].set_recording_active(true)
	m.sound.heard.clear()
	n = 0


## 走一格，把这一格响的记下来：[第几个物理帧, 名字, 怪的动作, 第几格]
func _tick(foe: Node3D) -> void:
	await m.get_tree().physics_frame
	n += 1
	for k: String in m.sound.heard:
		log_.append([n, k, foe.cue().get("clip", ""), foe.t])
	m.sound.heard.clear()


func _crane(secs: float, kind: String) -> void:
	m.set_deaths(9)
	m.enter_room("crane")
	var c: Node3D = m.foes()[0]
	c._rng.seed = 5
	await _wait(60)
	var b: Bot = Bot.new(h, c, kind)
	_begin()
	while n < secs * 60.0 and c.state != "gone":
		b.think()
		h.hp = maxi(h.hp, 2)
		await _tick(c)
	b.done()
	for i: int in 60:
		await _tick(c)


## 走过残墙：它淌下来，头一下架住，还两刀；它回手推袖，挨一下；再架住，重刀打飞，砍散。
func _waver(_secs: float, _kind: String) -> void:
	m.set_deaths(9)
	m.enter_room("cliff")
	var w: Node3D = m.foes()[0]
	var x: float = w.wall.x - 5.0
	h.reset(Vector2(x, m.room.height(x)), 1)
	await _wait(60)
	h.pad.ghost = true
	_begin()
	var parried: int = 0
	while n < 40 * 60 and w.state != "gone":
		h.hp = maxi(h.hp, 2)
		var gap: float = w.position.x - h.position.x
		h.pad.fake["right"] = w.state in ["wall", "stop"] or (absf(gap) > 1.25 and gap > 0.0 and w.fighting() and h.mv.is_empty() and w.state in ["idle", "near", "stun", "parried"])
		h.pad.fake["left"] = false
		if h.mv.is_empty():
			h.facing = 1 if gap > 0.0 else -1
		if w.state == "sweep" and w.t >= 26.0 and w.t < 27.0 and h.mv.is_empty():
			h.pad.press("parry")
			parried += 1
		elif w.state in ["parried", "stun"] and absf(gap) < 1.5 and h.mv.is_empty():
			h.pad.press("attack")
		await _tick(w)
	h.pad.ghost = false
	h.pad.fake.clear()
	for i: int in 90:
		await _tick(w)
