extends RefCounted
## 走、跑、点一下、站住、转身：每一声脚步响在第几格。量间隔匀不匀、有没有一步响两声。
##   godot --headless --path taper --fixed-fps 60 -- --script=/…/听脚步.gd --deaths=9
var m: Node3D
var h: CharacterBody3D


func hold(name: String, tag: String, plan: Array) -> void:
	h.reset(Vector2(60.0, m.room.height(60.0)))
	for i: int in 20:
		await m.get_tree().physics_frame
	m.sound.heard.clear()
	var out: PackedStringArray = []
	var last: int = 0
	var n: int = 0
	for p: Array in plan:
		h.pad.fake["right"] = "r" in p[0]
		h.pad.fake["left"] = "l" in p[0]
		h.pad.fake["run"] = "跑" in p[0]
		if "闪" in p[0]:
			h.pad.press("dodge")
		out.append("｜%s" % p[0])
		for i: int in int(p[1]):
			await m.get_tree().physics_frame
			n += 1
			for e: String in m.sound.heard:
				if e.begins_with("wet") or e.begins_with("dry") or e.begins_with("wood") or e.begins_with("act") or e.begins_with("limb"):
					out.append("%s%d(+%d)" % [e.get_slice("/", 2).left(4) if "/" in e and not e.begins_with("act") else e, n, n - last] + ("" if not h.loco.active else "[%s 脚%.2f 速%.1f]" % [h.loco.clips[h.loco._of[h.loco.id]][0], h.loco.foot(), h.velocity.x]))
					last = n
			m.sound.heard.clear()
	h.pad.fake["right"] = false
	h.pad.fake["left"] = false
	h.pad.fake["run"] = false
	print(name, " ", tag, "  ", " ".join(out), "   x=%.2f" % h.position.x)


func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.slow_ok = false
	m.picks.keep = false
	h.pad.ghost = true
	m.set_deaths(int(m.args.get("deaths", "9")))
	m.enter_room("village")
	await hold("点一下", "", [["r", 4], ["-", 50]])
	await hold("走", "", [["r", 150], ["-", 60]])
	await hold("走着转身", "", [["r", 70], ["l", 80], ["-", 50]])
	await hold("跑", "", [["r跑", 130], ["-", 60]])
	await hold("跑着转身", "", [["r跑", 80], ["l跑", 90], ["-", 60]])
	await hold("影穿接着跑", "", [["r闪跑", 110], ["-", 60]])
	await hold("走着跑起来", "", [["r", 60], ["r跑", 80], ["r", 60], ["-", 40]])
	m.get_tree().quit()
