extends RefCounted
## 整段录下来，画面带声音，四路声音另存：主角、怪、四周、总的。画面和声音一格不差（--write-movie）。
##   --script=/…/录一段.gd --who=tailor|tower|dark --out=/…/目录   配 go2.sh 用；dark 再加 --deaths=0|8|16
const Dance: GDScript = preload("res://test/t_tailor.gd")
var m: Node3D
var h: CharacterBody3D
var n: int = 0
var log_: Array = []
var recs: Dictionary[String, AudioEffectRecord] = {}
var her: Node3D


func wait(k: int) -> void:
	for i: int in k:
		await m.get_tree().physics_frame
		n += 1
		for e: String in m.sound.heard:
			log_.append([n, e, her.beat if her != null else snappedf(h.position.x, 0.01), her.state if her != null else snappedf(m.cam.opened(), 0.001)])
		m.sound.heard.clear()


func run(main: Node3D) -> void:
	m = main
	h = m.hero
	var a: Dictionary = m.args
	for k: String in ["me", "foe"]:
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, k)
		AudioServer.set_bus_send(AudioServer.bus_count - 1, &"Master")
		_rec(k, AudioServer.bus_count - 1)
	_rec("all", 0)
	_rec("around", m.sound._bus)                         # 这一路是那条总线自己减大小之前的；真放出来多大，看总的那一路
	for p: AudioStreamPlayer in m.sound._players:
		p.bus = &"me"
	for p: AudioStreamPlayer in m.sound._crew:
		p.bus = &"foe"
	m.slow_ok = true
	m.picks.keep = false
	m.hud.help = false
	m.hud.modulate.a = 0.0
	h.pad.ghost = true
	seed(int(a.get("seed", "3")))
	m.set_deaths(int(a.get("deaths", "9")))
	await wait(3)
	await call("_" + str(a["who"]))
	log_.append([n, "# 完", 0, 0])
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/%s_%s.wav" % [a["out"], a["who"], k])
	var f: FileAccess = FileAccess.open("%s/%s.json" % [a["out"], a["who"]], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	m.get_tree().quit()


func _rec(k: String, bus: int) -> void:
	recs[k] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(bus, recs[k])


func _go() -> void:
	m.sound.heard.clear()
	log_.append([n, "# 开始", 0, 0])
	for k: String in recs:
		recs[k].set_recording_active(true)


## 裁缝：他走过去，全接对一轮，归他砍四刀；第二轮没穿过去，她拧着转回来。
func _tailor() -> void:
	var d: RefCounted = Dance.new()
	d.m = m
	d.h = h
	m.enter_room("tailor")
	d._fresh(6.0, 1.2, 9)
	her = d.her
	m.cam.snap()
	await wait(140)
	_go()
	await wait(70)
	while her.rounds < 2:
		d._think("right")
		await wait(1)
	while her.rounds < 3 and her.beat < 470:
		d._think("back")
		h.hp = maxi(h.hp, 4)
		await wait(1)
	h.pad.fake.clear()
	await wait(60)


## 换一段壳：崖上挨最后一刀，碎了，全黑里血条缝上多出来的几块，再亮起来。--deaths=0|8|16，下一回碎就换。
func _dark() -> void:
	m.hud.modulate.a = 1.0
	if m.deaths > 0:
		m.save.deaths = m.deaths                          # 往后的几回是在灯边醒，听得见剪子合上；头一回在铺子里，是线绷断
		m.save.rest("yajiao")
	m.enter_room("cliff")
	var x: float = 131.0 - m.room.origin.x
	h.reset(Vector2(x, m.room.height(x)), 1)
	m.cam.snap()
	await wait(150)
	h.pad.fake["right"] = true
	for i: int in 400:
		await wait(1)
		if m.fighting():
			break
	h.pad.fake.clear()
	h.hp = 1
	_go()
	for i: int in 900:
		await wait(1)
		if h.dead:
			break
	log_.append([n, "# 碎", m.deaths, h.hp])
	while h.dead:
		await wait(1)
	log_.append([n, "# 醒", m.deaths, h.hp])
	await wait(150)


## 崖边：从巷子里跑出去，走到看得见整座塔的地方猛地站住，看一会儿，再往前走，镜头收回来。
func _tower() -> void:
	m.enter_room("village")
	h.reset(Vector2(79.0, m.room.height(79.0)))
	m.cam.snap()
	await wait(170)
	_go()
	await wait(30)
	h.pad.fake["right"] = true
	h.pad.fake["run"] = true
	while h.position.x < 91.2:
		await wait(1)
	h.pad.fake.clear()
	log_.append([n, "# 站住", 0, 0])
	await wait(420)
	h.pad.fake["right"] = true
	h.pad.fake["run"] = true
	while h.position.x < 104.0:
		await wait(1)
	h.pad.fake.clear()
	await wait(200)
