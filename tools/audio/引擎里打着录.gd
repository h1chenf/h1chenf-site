extends RefCounted
## 照真的快慢录一场：走一阵，打一阵，从总线最后头录（限幅以后，跟耳朵听见的一样），rec_ses.py 看整场多响、顶不顶头。
##   godot --headless --path taper -- --script=/…/引擎里打着录.gd --room=village|cliff|crane|tailor --out=/…/鹤.wav [--x=0 --deaths=9 --seed=1 --secs=60]    不加 --fixed-fps，要它照真的时间走
var m: Node3D
var h: CharacterBody3D
func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.picks.keep = false
	h.pad.ghost = true
	m.set_deaths(int(m.args.get("deaths", "9")))
	var rec: AudioEffectRecord = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, rec)
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = int(m.args.get("seed", "1"))
	m.enter_room(str(m.args.get("room", "crane")))
	if m.args.has("x"):
		h.reset(Vector2(float(m.args["x"]), m.room.height(float(m.args["x"]))))
	var tree: SceneTree = m.get_tree()
	for i: int in 60:
		await tree.physics_frame
	rec.set_recording_active(true)
	var log: Array = []
	var left: int = 0
	m.sound.heard.clear()
	for n: int in int(m.args.get("secs", "60")) * 60:
		var f: Node3D = null
		for g: Node in m.foes():
			if is_instance_valid(g):
				f = g
		var far: float = (f.global_position.x - h.position.x) if f != null else 5.0
		if left <= 0:
			left = r.randi_range(10, 60)
			var way: String = ("right" if far > 0.0 else "left") if r.randf() < (0.85 if absf(far) > 1.6 else 0.4) else ["", "left", "right"][r.randi() % 3]
			h.pad.fake["right"] = way == "right"
			h.pad.fake["left"] = way == "left"
			h.pad.fake["run"] = r.randf() < 0.5
		left -= 1
		if f != null and r.randf() < 0.05:
			h.pad.press(["attack", "attack", "attack", "parry", "parry", "dash"][r.randi() % 6])
		await tree.physics_frame
		for k: Variant in m.sound.heard:
			log.append([n / 60.0, str(k)])
		m.sound.heard.clear()
	rec.set_recording_active(false)
	rec.get_recording().save_to_wav(str(m.args["out"]))
	var o: FileAccess = FileAccess.open(str(m.args["out"]) + ".json", FileAccess.WRITE)
	o.store_string(JSON.stringify(log))
	o.close()
	tree.quit()
