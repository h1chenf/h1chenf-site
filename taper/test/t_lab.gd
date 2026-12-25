extends RefCounted
## 练功房走一格就是一格；隔一格动一次只改画面不改手感；挑的东西写得出来。


func run(t: Node) -> void:
	var m: Node3D = t.main
	var h: CharacterBody3D = m.hero
	await t.put(0.0)
	m.lab.toggle()
	m.lab.speed = 0
	await t.tap("attack")
	await t.ticks(10)
	t.ok(h.mv.is_empty(), "停住的时候什么都不走")
	m.lab.steps = 1
	await t.ticks(5)
	t.ok(h.mv.get("id", "") == "duanshui" and h.mt == 0, "停住时按的 J 没丢，走一格出第一格", h.mt)
	m.lab.steps = 5
	await t.ticks(10)
	t.ok(h.mt == 5, "再走五格就是第五格", h.mt)
	t.ok(m.lab.rows[0]["name"].begins_with("断水") and int(m.lab.rows[0]["at"]) == 5, "屏幕上的条跟得上")
	m.lab.speed = 4
	await t.ticks(20)
	t.ok(h.mt == 10, "四分之一速：二十个物理帧走五格", h.mt)
	m.lab.toggle()

	var at: Array[int] = []
	for every: int in [1, 2]:
		h.figure.hold_every = every
		await t.put(1.8)
		h.hits_log.clear()
		await t.tap("attack")
		var changed: int = 0
		for i: int in 40:
			var was: int = h.figure.shown
			await t.ticks(1)
			changed += int(h.figure.shown != was)
		at.append(int(h.hits_log[0][2]) if not h.hits_log.is_empty() else -1)
		at.append(changed)
	h.figure.hold_every = 1
	t.ok(at[0] >= 0 and at[0] == at[2], "隔一格动一次，砍中还是同一格", at)
	t.ok(at[3] < at[1] * 0.7, "隔一格动一次，画面换得少了一半上下", at)

	m.apply_choice("duanshui", 0)
	t.ok(h.moves.pick("duanshui")["ver"] == "old", "点旧版就当场换上旧版")
	m.apply_choice("duanshui", 1)
	m.picks.pick("断水", "新版")
	var s: String = m.picks.text()
	t.ok("断水：新版" in s and "一闪：还没挑" in s and s.count("：") >= 19, "挑的写得出来，没挑的也写着")
