extends RefCounted
## 走、跑、跳：快慢和高度跟旧版的数对得上；台子上得去；两头出不去。

const Nums: GDScript = preload("res://hero/nums.gd")


func run(t: Node) -> void:
	var h: CharacterBody3D = t.main.hero
	await t.put(0.0)
	t.ok(Engine.max_fps > 0 and Engine.max_fps % Engine.physics_ticks_per_second == 0, "一秒画几张是格数的整倍数", Engine.max_fps)
	t.ok(h.is_on_floor(), "站在地上")
	t.near(h.position.y, 0.0, 0.01, "脚在地面高度")
	t.near(h.position.x, 0.0, 0.002, "放下来就站在那儿，不自己迈半步")

	t.hold("left")
	await t.ticks(60)
	var x0: float = h.position.x
	await t.ticks(60)
	t.near(x0 - h.position.x, Nums.WALK, 0.06, "走一秒走多远")
	t.ok(h.facing == -1, "往左走脸朝左")
	t.hold("run")
	await t.ticks(60)
	x0 = h.position.x
	await t.ticks(60)
	t.near(x0 - h.position.x, Nums.RUN, 0.12, "跑一秒跑多远")

	await t.put(0.0)
	await t.tap("jump")
	var top: float = 0.0
	for i: int in 60:
		top = maxf(top, h.position.y)
		await t.ticks(1)
	t.near(top, 1.804, 0.02, "跳多高，和旧版一样")
	t.ok(h.is_on_floor(), "跳完落回地上")

	# 三级台子一级一级跳上去
	await t.put(10.5)
	t.hold("right")
	for i: int in 3:
		await t.ticks(110)               # 走到下一级跟前，顶住
		await t.tap("jump")
		await t.ticks(45)
	t.near(h.position.y, 3.6, 0.02, "跳上第三级台子")

	await t.put(t.main.room.left + 2.0)
	t.hold("left")
	t.hold("run")
	await t.ticks(120)
	t.ok(h.position.x > t.main.room.left, "左头出不去", h.position.x)
	t.near(h.position.z, 0.0, 0.001, "人没有离开打斗的面")

	# 影穿快收完就按跳：收完接着跳；刚闪出去就按的，早过头了，不算
	for c: Array in [[1, false], [9, true], [12, true]]:
		await t.put(0.0)
		await t.ticks(30)
		h.dodge()
		while h.dodge_t < int(c[0]):
			await t.ticks(1)
		await t.tap("jump")
		var up: float = 0.0
		for i: int in 40:
			up = maxf(up, h.position.y)
			await t.ticks(1)
		t.ok((up > 1.0) == c[1], "影穿第 %d 格按跳，%s" % [c[0], "收完就跳" if c[1] else "不跳"], up)
