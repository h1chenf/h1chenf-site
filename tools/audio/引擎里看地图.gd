extends RefCounted
## 在新工程里看一回地图，声音照装好的响，分两路录：地图（连菜单那一声）、四周（雨、风、水），外加总的。镜头退到哪儿也一格一格记下来，好对时间。
##   godot --headless --path taper -- --script=/…/录地图.gd --out=/…/目录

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
	var rain: AudioEffectRecord = AudioEffectRecord.new()
	AudioServer.add_bus_effect(AudioServer.get_bus_index("雨"), rain)
	recs["around"] = rain
	AudioServer.add_bus()
	var i: int = AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, "map")
	AudioServer.set_bus_send(i, &"Master")
	recs["map"] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(i, recs["map"])
	m.sound._paper.bus = &"map"
	m.sound._chart.bus = &"map"
	h.pad.ghost = true
	m.save.seen = PackedStringArray(["V2", "V3", "V4", "V7", "K1"])
	m.enter_room("village")
	h.reset(Vector2(30.0, m.room.height(30.0)))
	await _wait(60)
	for k: String in recs:
		recs[k].set_recording_active(true)
	m.sound.heard.clear()
	n = 0
	for turn: int in int(a.get("turns", "4")):
		_say("雨里站着")
		await _go(90)
		_say("开")
		h.pad.press("map")
		await _go(75)
		_say("整张")
		h.pad.press("map")
		await _go(33 if turn % 2 else 80)
		_say("换地区")
		h.pad.press("right")
		await _go(12)
		h.pad.press("left")
		await _go(12)
		h.pad.press("right")
		await _go(40)
		_say("凑近")
		h.pad.press("attack")
		await _go(70)
		_say("回游戏")
		m._menu()
		await _go(90)
		_say("再开，走到一半反悔")
		h.pad.press("map")
		await _go(10)
		m._menu()
		await _go(80)
		_say("从整张图直接回")
		h.pad.press("map")
		await _go(60)
		h.pad.press("map")
		await _go(70)
		h.pad.press("map")
		await _go(90)
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/图_%s.wav" % [a["out"], k])
	var f: FileAccess = FileAccess.open("%s/图.json" % a["out"], FileAccess.WRITE)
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


func _go(k: int) -> void:
	for i: int in k:
		await m.get_tree().physics_frame
		n += 1
		for e: String in m.sound.heard:
			log_.append([n, e])
		m.sound.heard.clear()
		log_.append([n, "z", snappedf(m.map.z, 0.001), m.map.to, snappedf(m.sound._veil.y, 0.01)])


func _say(what: String) -> void:
	log_.append([n, "# " + what])
