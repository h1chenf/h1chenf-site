extends RefCounted
## 练功房：走一格就是一格，慢放照原样慢；按 Esc 停住的时候按的键不算数。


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

	await t.put(0.0)
	m.pause.open()
	await t.tap("attack")
	await t.ticks(5)
	t.ok(h.mv.is_empty(), "停住的时候人不动")
	m.pause.close()
	await t.ticks(5)
	t.ok(h.mv.is_empty(), "接着玩，停住时按的 J 不会冒出来")
