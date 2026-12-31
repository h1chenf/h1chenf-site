extends "引擎里打两场.gd"
## 按样分开录一场：招前那一声（cue）、怪别的动静（foe）、打铁砍中（hit）、主角别的动静（me）、四周（air），外加总的（all）。rec_stem.py 看真打起来的时候各露出多少。
##   先抄一份工程，给抄出来的 core/sound.gd 的 _put 在 p.play(from) 前头添一行，别动原来的：
##     if has_meta(&"stem"): p.bus = (get_meta(&"stem") as Callable).call(k)
##   godot --headless --path 抄出来的/taper --fixed-fps 60 -- --script=/…/引擎里分样录.gd --who=crane|waver|tailor --bot=fight|mix|right|parry --out=/…/目录 --name=鹤 --secs=40 --seed=3
const Tailor: GDScript = preload("res://test/t_tailor.gd")

func run(main: Node3D) -> void:
	m = main
	h = m.hero
	var a: Dictionary = m.args
	seed(int(a.get("seed", "3")))
	var top: AudioEffectRecord = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, top)
	recs["all"] = top
	for k: String in ["cue", "foe", "hit", "me"]:
		AudioServer.add_bus()
		var i: int = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, k)
		AudioServer.set_bus_send(i, &"Master")
		recs[k] = AudioEffectRecord.new()
		AudioServer.add_bus_effect(i, recs[k])
	recs["air"] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(m.sound._bus, recs["air"])
	m.sound.set_meta(&"stem", func(k: String) -> StringName:
		if k in ["foe/gold", "foe/red", "foe/red2"]:
			return &"cue"
		if k.begins_with("foe/"):
			return &"foe"
		return &"hit" if k in ["parry", "cut", "heavy", "burst"] else &"me")
	m.slow_ok = true
	await _wait(5)
	await call("_" + str(a["who"]), float(a.get("secs", "40")), str(a.get("bot", "poke")))
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/%s_%s.wav" % [a["out"], a.get("name", a["who"]), k])
	var f: FileAccess = FileAccess.open("%s/%s.json" % [a["out"], a.get("name", a["who"])], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	m.get_tree().quit()

func _tailor(_secs: float, way: String) -> void:
	m.set_deaths(int(m.args.get("deaths", "17")))
	m.enter_room("tailor")
	var d: RefCounted = Tailor.new()
	d.m = m
	d.h = h
	h.pad.ghost = true
	d._fresh()
	h.full = 99
	h.hp = 99
	var her: Node3D = d.her
	await _wait(60)
	_begin()
	while n < 45 * 60 and her.rounds <= 3:
		d._think(way)
		await _tick2(her)
	for i: int in 30:
		await _tick2(her)

func _crane(secs: float, kind: String) -> void:
	m.set_deaths(int(m.args.get("deaths", "9")))
	m.enter_room("crane")
	var c: Node3D = m.foes()[0]
	c._rng.seed = int(m.args.get("seed", "3"))
	await _wait(60)
	var b: Bot = Bot.new(h, c, kind)
	_begin()
	while n < secs * 60.0:
		b.think()
		h.hp = maxi(h.hp, 2)
		c.hp = c.full                            # 两边都不死，录满为止
		await _tick(c)
	b.done()

func _tick2(her: Node3D) -> void:
	await m.get_tree().physics_frame
	n += 1
	for k: String in m.sound.heard:
		log_.append([n, k, her.clip["name"], her.beat])
	m.sound.heard.clear()
