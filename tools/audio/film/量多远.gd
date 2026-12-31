extends RefCounted
## 木桩站多远最好：每一招从近到远试一遍，数砍中几下。
const Post: GDScript = preload("res://foes/post.gd")
func run(m: Node3D) -> void:
	var h: CharacterBody3D = m.hero
	m.slow_ok = false; m.picks.keep = false; h.pad.ghost = true; m.sound.on = false
	m.set_deaths(9); m.enter_room("village"); m.cam.force = 1
	for id: String in ["chansi", "fanyao", "chuanzhen", "huifeng", "liebei", "yishan", "feisuo", "huizhen", "duanyue", "slashes"]:
		var row: Array = []
		for d10: int in range(9, 45, 3):
			for f: Node3D in m.foes(): f.free()
			var foe: Node3D = Post.new()
			h.reset(Vector2(100.0, m.room.height(100.0)))
			h.blade.hold(true); h.blade.swap = 1.0
			foe.player = h
			var x: float = 100.0 + d10 / 10.0
			foe.position = Vector3(x, m.room.height(x), 0.0)
			m.room.add_child(foe)
			for i: int in 10: await m.get_tree().physics_frame
			m.sound.heard.clear()
			var got: Array = []
			if id == "duanyue":
				h.pad.press("jump")
				for i: int in 15: await m.get_tree().physics_frame
				h.pad.fake["down"] = true; h.pad.press("attack")
			elif id == "huizhen":
				foe.poke(h.position.x)
				for i: int in 16: await m.get_tree().physics_frame
				h.pad.press(id)
			elif id == "slashes":
				for k: int in 2:
					h.pad.press("attack")
					for i: int in 26: await m.get_tree().physics_frame
				h.pad.press("attack")
			else:
				h.pad.press(id)
			for i: int in 4: await m.get_tree().physics_frame
			h.pad.fake["down"] = false
			var n: int = 0
			while not h.mv.is_empty() and n < 400:
				await m.get_tree().physics_frame
				n += 1
			for k: String in m.sound.heard:
				if k in ["cut", "heavy", "parry", "hurt"] or k.begins_with("limb/ram") or k.begins_with("limb/taut") or k.begins_with("limb/tug") or k.begins_with("hurt"): got.append(k.trim_prefix("limb/")[0])
			row.append("%.1f:%s" % [d10 / 10.0, "".join(got)])
		print(id, " ", " ".join(row))
	m.get_tree().quit()
