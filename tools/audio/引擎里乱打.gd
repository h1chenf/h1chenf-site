extends RefCounted
## 跟怪乱打一通：每一格记下出了什么事、响了什么，给 rec_keys.py 打 查。
##   godot --headless --path taper --fixed-fps 60 -- --script=/…/引擎里乱打.gd --out=/…/一.txt --room=crane [--x=0 --deaths=9 --from=0 --seeds=3 --secs=60]
## 鹤在 crane、pavilion，落壁影在 cliff（--x=128），裁缝在 tailor（--x=-3）。
var m: Node3D
var h: CharacterBody3D
var ev: Array = []

func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.slow_ok = m.args.has("slow")
	m.picks.keep = false
	h.pad.ghost = true
	m.set_deaths(int(m.args.get("deaths", "9")))
	h.swung.connect(func(id: String) -> void: ev.append("挥 " + id))
	h.struck.connect(func(f: Node3D, hit: Dictionary) -> void: ev.append("中 %s%s%s" % ["重" if hit["heavy"] else "轻", " 杀" if hit["kill"] else "", " 破" if hit["broke"] else ""]))
	h.parried.connect(func(_at: Vector2) -> void: ev.append("架"))
	h.grazed.connect(func() -> void: ev.append("擦"))
	h.was_hit.connect(func() -> void: ev.append("挨"))
	h.died.connect(func() -> void: ev.append("碎"))
	var out: FileAccess = FileAccess.open(str(m.args["out"]), FileAccess.WRITE)
	var from: int = int(m.args.get("from", "0"))
	for sd: int in range(from, from + int(m.args.get("seeds", "2"))):
		var r: RandomNumberGenerator = RandomNumberGenerator.new()
		r.seed = 7000 + sd
		m.enter_room(str(m.args.get("room", "crane")))
		if m.args.has("x"):
			h.reset(Vector2(float(m.args["x"]), m.room.height(float(m.args["x"]))))
		for i: int in 30:
			await m.get_tree().physics_frame
		m.sound.heard.clear()
		ev.clear()
		var left: int = 0
		for n: int in int(m.args.get("secs", "60")) * 60:
			var f: Node3D = null
			for g: Node in m.foes():
				if is_instance_valid(g):
					f = g
			var far: float = (f.global_position.x - h.position.x) if f != null else 5.0
			if left <= 0:
				left = r.randi_range(4, 40)
				var way: String = ("right" if far > 0.0 else "left") if r.randf() < (0.85 if absf(far) > 1.6 else 0.4) else ["", "left", "right"][r.randi() % 3]
				h.pad.fake["right"] = way == "right"
				h.pad.fake["left"] = way == "left"
				h.pad.fake["run"] = r.randf() < 0.5
			left -= 1
			if r.randf() < 0.09:
				var keys: Array = Array(m.Keys.actions()).filter(func(k: String) -> bool: return not k in ["left", "right", "up", "down", "run", "use", "map"]) + ["attack", "attack", "attack", "parry", "parry", "parry", "parry"]
				h.pad.press(keys[r.randi() % keys.size()])
			await m.get_tree().physics_frame
			var c: Dictionary = f.cue() if f != null and is_instance_valid(f) and f.has_method("cue") else {}
			out.store_line(JSON.stringify([sd, n, "" if h.mv.is_empty() else h.mv["id"], h.mt, h._by, int(h.is_on_floor()), snappedf(absf(far), 0.01), str(c.get("clip", "-")), int(c.get("t", -1.0)), m._fall, h.hp, 0 if f == null else f.hp, ev.duplicate(), m.sound.heard.duplicate()]))
			ev.clear()
			m.sound.heard.clear()
	out.close()
	m.get_tree().quit()
