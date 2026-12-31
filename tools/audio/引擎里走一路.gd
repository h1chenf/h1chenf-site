extends RefCounted
## 在新工程里走一路，声音照装好的响，分几路录下来：主角、四周（雨、风、水）、灯火、菜单，外加总的。
##   godot --headless --path taper -- --script=/…/录一路.gd --out=/…/目录 [--deaths=9]

const Rival: GDScript = preload("res://test/t_sheath.gd").Rival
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
	for k: String in ["me", "flame", "menu"]:
		AudioServer.add_bus()
		var i: int = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, k)
		AudioServer.set_bus_send(i, &"Master")
		recs[k] = AudioEffectRecord.new()
		AudioServer.add_bus_effect(i, recs[k])
	for p: AudioStreamPlayer in m.sound._players + [m.sound._steel]:
		p.bus = &"me"
	if "_open" in m.sound:              # 新一点的 sound.gd 每放一声都把总线接回 _open，光改播放器的没用
		m.sound._open = &"me"
		m.sound._thread.bus = &"me"
	m.sound._bed["flame"].bus = &"flame"
	m.sound._paper.bus = &"menu"
	m.set_deaths(int(a.get("deaths", "9")))
	await _wait(5)
	for k: String in recs:
		recs[k].set_recording_active(true)
	m.sound.heard.clear()
	n = 0
	h.pad.ghost = true
	await _shop()
	await _lamp()
	await _bridge()
	await _draw()
	h.pad.ghost = false
	h.pad.fake.clear()
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/走_%s.wav" % [a["out"], k])
	var f: FileAccess = FileAccess.open("%s/走.json" % a["out"], FileAccess.WRITE)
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


## 走 k 格，把每一格响的记下来：[第几个物理帧, 名字, 哪间, 哪种地方, 人在哪]
func _go(k: int, dir: int = 0, run: bool = false) -> void:
	h.pad.fake["right"] = dir > 0
	h.pad.fake["left"] = dir < 0
	h.pad.fake["run"] = run
	for i: int in k:
		await m.get_tree().physics_frame
		n += 1
		for e: String in m.sound.heard:
			log_.append([n, e, m.room_id, m.sound.air, snappedf(h.position.x, 0.01)])
		m.sound.heard.clear()


func _say(what: String) -> void:
	log_.append([n, "# " + what, m.room_id, m.sound.air, snappedf(h.position.x, 0.01)])


func _shop() -> void:
	m.enter_room("shop")
	_say("铺子里站着")
	await _go(180)
	_say("走到灯跟前")
	await _go(70, -1)
	await _go(150)
	_say("菜单")
	m._menu()
	await _go(50)
	for i: int in 4:
		var e: InputEventAction = InputEventAction.new()
		e.action = "ui_focus_next"
		e.pressed = true
		m.get_viewport().push_input(e)
		await _go(24)
	for b: Button in m.pause.find_children("*", "Button", true, false):
		if b.text.begins_with("设置"):
			b.pressed.emit()
			break
	await _go(60)
	m._menu()
	await _go(50)
	m._menu()
	await _go(40)
	_say("走去翻窗")
	while h.position.x < 3.9:
		await _go(1, 1)
	h.pad.press("jump")
	await _go(1, 1)
	while m.room_id == "shop":
		await _go(1, 1)
	_say("到了街上")
	await _go(120, 1)
	await _go(40)


func _lamp() -> void:
	m.enter_room("village")
	h.reset(Vector2(102.0, m.room.height(102.0)))
	_say("崖边路")
	await _go(150)
	while h.position.x < 106.6:
		await _go(1, 1)
	await _go(40)
	_say("点灯")
	h.pad.press("use")
	await _go(200)
	_say("再歇一回")
	h.pad.press("use")
	await _go(130)
	await _go(100, 1)
	await _go(60)


func _bridge() -> void:
	m.enter_room("upper")
	h.reset(Vector2(20.0, m.room.height(20.0)))
	_say("晒坪")
	await _go(120)
	await _go(140, 1)
	_say("跑上廊桥")
	await _go(200, 1, true)
	await _go(150)
	_say("闪、跳")
	h.pad.press("dodge")
	await _go(60)
	h.pad.press("jump")
	await _go(80)


func _draw() -> void:
	m.enter_room("cliff")
	for f: Node3D in m.foes():
		f.passive = true
	h.reset(Vector2(118.0, m.room.height(118.0)))
	var foe: Node3D = Rival.new()
	foe.position.x = 160.0
	m.room.add_child(foe)
	_say("崖脚")
	await _go(100)
	_say("来了，慢慢拔")
	foe.on = true
	await _go(90)
	_say("举起来架")
	h.pad.press("parry")
	await _go(70)
	_say("擦着刀躲开")
	h.pad.press("dodge")
	await _go(1)
	foe.hit = [{"id": "擦", "rect": Rect2(h.position.x - 1.0, -4.0, 2.0, 8.0), "dmg": 1, "heavy": false, "from_x": h.position.x + h.facing}]
	await _go(2)
	foe.hit = []
	await _go(60)
	h.pad.press("attack")
	await _go(60)
	_say("走了，收刀")
	foe.on = false
	await _go(300)
	_say("一把抽出来")
	h.pad.press("attack")
	await _go(100)
	foe.free()
