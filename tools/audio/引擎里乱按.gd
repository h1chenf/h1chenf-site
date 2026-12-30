extends RefCounted
## 随手乱按一通：走、跑、跳、闪、砍、架，把每一格的人和每一声都记下来，给 rec_keys.py 走 查。
##   godot --headless --path taper --fixed-fps 60 -- --script=/…/引擎里乱按.gd --out=/…/一.txt [--room=village --x=60 --deaths=9 --from=0 --seeds=3 --secs=60]
## 三分钟的路十来秒跑完；开四个一起跑，--from 错开。
var m: Node3D
var h: CharacterBody3D

func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.slow_ok = false
	m.picks.keep = false
	h.pad.ghost = true
	m.set_deaths(int(m.args.get("deaths", "9")))
	var out: FileAccess = FileAccess.open(str(m.args["out"]), FileAccess.WRITE)
	for sd: int in range(int(m.args.get("from", "0")), int(m.args.get("from", "0")) + int(m.args.get("seeds", "4"))):
		var r: RandomNumberGenerator = RandomNumberGenerator.new()
		r.seed = 1000 + sd
		m.enter_room(str(m.args.get("room", "village")))
		var x0: float = float(m.args.get("x", "60"))
		h.reset(Vector2(x0, m.room.height(x0)))
		for i: int in 30:
			await m.get_tree().physics_frame
		m.sound.heard.clear()
		var left: int = 0
		var way: String = ""
		for n: int in int(m.args.get("secs", "40")) * 60:
			if left <= 0:
				left = r.randi_range(3, 50)
				way = ["", "right", "left", "right", "left"][r.randi() % 5]
				if absf(h.position.x - x0) > 9.0:
					way = "left" if h.position.x > x0 else "right"
				h.pad.fake["right"] = way == "right"
				h.pad.fake["left"] = way == "left"
				h.pad.fake["run"] = r.randf() < 0.6
			left -= 1
			var did: String = ""
			if r.randf() < 0.045:
				did = ["jump", "jump", "dodge", "dodge", "light", "parry", "jump"][r.randi() % 7]
				h.pad.press(did)
			await m.get_tree().physics_frame
			var c: String = str(h.loco.clips[h.loco._of[h.loco.id]][0]) if h.loco.active else "-"
			out.store_line(JSON.stringify([sd, n, did, way, h._by, c, h.loco.kind() if h.loco.active else "-", int(h.is_on_floor()), snappedf(h.position.x, 0.001), snappedf(h.position.y, 0.001), snappedf(m.room.height(h.position.x), 0.001), snappedf(h.velocity.x, 0.01), int(h.running), h.dodge_t, "" if h.mv.is_empty() else h.mv["id"], h._air_n, snappedf(h.figure.toe(0), 0.001), snappedf(h.figure.toe(1), 0.001), m.sound.heard.duplicate()]))
			m.sound.heard.clear()
	out.close()
	m.get_tree().quit()
