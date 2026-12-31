extends RefCounted
## 挨打、架被打崩：踩着地挨的，人往后滑，脚不离地；从后头挨的往前栽；半空里挨的，腿荡着，快落地了往下伸，人到地上脚也到地上；被打出台子边的，腿跟着荡起来。
## 正出着招、正跑着挨了一下，换成挨打的样子那几格，身子不一格跳过去。架被打崩，刀甩到身后去。

const Post: GDScript = preload("res://foes/post.gd")
const Nums: GDScript = preload("res://hero/nums.gd")
const RING: float = 0.21             ## 柄尾那个环，从手握着的地方往后多远

var t: Node
var m: Node3D
var h: CharacterBody3D
var foe: Node3D


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.enter_room("grey")
	m.set_physics_process(false)
	h.pad.ghost = true
	foe = Post.new()
	foe.position.x = 50.0
	m.room.add_child(foe)
	_ground()
	_air()
	_landing()
	_turning()
	await _ledge()
	_broken()
	_late()
	_smooth()
	foe.free()
	h.pad.ghost = false
	h.pad.fake.clear()
	h.hp = h.full
	m.set_physics_process(true)
	m.enter_room("grey")
	await t.put(0.0)


func _tick(n: int = 1) -> void:
	for i: int in n:
		h.pad.poll()
		m.tick()


func _put(x: float, y: float, face: int, held: bool) -> void:
	h.pad.fake.clear()
	h.reset(Vector2(x, y), face)
	if held:
		h.blade.hold(true)
		h.blade.swap = 1.0
		h._keep = 600
	_tick(3)


func _hold(keys: String) -> void:
	for k: String in keys.split("+", false):
		h.pad.fake[k] = true
		h.pad.press(k)


## 挨一下。side = 从哪边来：1 右、-1 左。
func _hit(side: int, broke: bool = false) -> void:
	h.pad.fake.clear()
	h.hp = 9
	h._take_hit(h.position.x + side, 1, broke, foe)


## 两只脚里踩得低的那只，离地多高。
func _sole() -> float:
	var f: Node3D = h.figure
	var low: float = INF
	for s: int in 2:
		low = minf(low, f._lowest(s, f._global(f._leg[s][2]), f._global(f._leg[s][3])) + f.position.y)
	return low


## 踩着地挨的：前头、后头，脸朝两边，刀在手里、在背上，都是人往外滑半米多，一只脚一直踩着地，一格都不离开。
func _ground() -> void:
	for face: int in [1, -1]:
		for held: bool in [true, false]:
			for side: int in [1, -1]:
				var what: String = "脸朝%s、刀%s、从%s挨打" % ["右" if face > 0 else "左", "在手里" if held else "背着", "前头" if side == face else "后头"]
				_put(-6.0, 0.0, face, held)
				_hit(side)
				var hop: float = 0.0
				var up: float = 0.0
				var sunk: float = 0.0
				var knee: float = 0.0
				var x0: float = h.position.x
				for i: int in Nums.STOP_HURT + Nums.HURT_TICKS + 8:
					_tick()
					var k: int = Nums.HURT_TICKS - h.hurt_t
					if h.hurt_t > 0 and k >= 5 and k <= 9:
						knee = maxf(knee, _knee("R"))
					hop = maxf(hop, h.position.y)
					up = maxf(up, _sole())
					sunk = minf(sunk, _sole())
				t.ok(h._blow == ("hurt" if side == face else "hurt_on"), what + "：放的是这一份", h._blow)
				t.ok(hop < 0.005 and up < 0.03 and sunk > -0.03, what + "：脚踩在地上，不离地、不陷下去", [hop, up, sunk])
				t.near((h.position.x - x0) * -side, 0.63, 0.06, what + "：滑出去多远")
				if side == face:
					t.ok(knee > 1.0 and knee < 42.0, what + "：重量倒到后脚上，留在前头那条腿拽直了，不是蹲着滑", knee)


## 从侧面看这条腿弯了几度，拽直了是 0。
func _knee(s: String) -> float:
	var k: Vector2 = _at("shin_" + s)
	return rad_to_deg(absf((k - _at("thigh_" + s)).angle_to(_at("foot_" + s) - k)))


## 半空里挨的：腿荡着，不踩在空气上；落了地还僵着的，换成撑在地上的那一份，脚不陷进去。
func _air() -> void:
	for side: int in [1, -1]:
		_put(-6.0, 0.0, 1, true)
		h.pad.press("jump")
		_tick(14)
		_hit(side)
		_tick(Nums.STOP_HURT + 2)
		t.ok(h._blow == ("hurt_air" if side > 0 else "hurt_on_air") and not h.is_on_floor(), "半空里从%s挨打，放腿荡着的那一份" % ["前头" if side > 0 else "后头"], h._blow)
		# 快落地的时候挨一下：落了地还没僵完
		_put(-6.0, 0.0, 1, true)
		h.pad.press("jump")
		_tick(8)
		while h.position.y > 0.12 or h._vy > 0.0:
			_tick()
		_hit(side)
		var sunk: float = 0.0
		var down: int = -1
		for i: int in Nums.STOP_HURT + Nums.HURT_TICKS + 8:
			_tick()
			if h.is_on_floor() and h._vy <= 0.0:
				down = h.hurt_t if down < 0 else down
				sunk = minf(sunk, _sole())
		t.ok(down > 0 and not h._blow.ends_with("_air") and sunk > -0.05, "还没僵完就落了地：腿换成撑着地的，脚不陷下去", [down, h._blow, sunk])


## 起跳以后不管第几格挨的：人沾了地，脚也得在地上，不许还缩着悬在那儿。
func _landing() -> void:
	for side: int in [1, -1]:
		var worst: Array = [0.0, ""]
		for k: int in [1, 3, 20, 34, 38, 40, 41, 42]:
			_put(-6.0, 0.0, 1, true)
			h.pad.press("jump")
			_tick(k)
			_hit(side)
			var down: int = 0
			for i: int in 60:
				_tick()
				if h.is_on_floor() and h._vy <= 0.0:
					down += 1
					if _sole() > worst[0]:
						worst = [snappedf(_sole(), 0.001), "起跳第 %d 格挨的，落了地第 %d 格" % [k, down]]
				if down > 8:
					break
			t.ok(down > 8, "起跳第 %d 格从%s挨打，落得了地" % [k, "前头" if side > 0 else "后头"], [h.position, down])
		t.ok(worst[0] < 0.035, "半空里从%s挨打，人落了地，脚也到了地上" % ["前头" if side > 0 else "后头"], worst)


## 半空里挨打，僵完正按着反方向：人还朝着原来那边往下落，转过身去，不一格翻面；膝盖不一格甩到另一边。
func _turning() -> void:
	for held: bool in [true, false]:
		for side: int in [1, -1]:
			var knee: Array = [0.0, ""]
			var quick: int = 99
			for k: int in [4, 8, 14, 20]:
				_put(-6.0, 0.0, 1, held)
				h.pad.press("jump")
				_tick(k)
				_hit(side)
				_hold("left")
				var was: Array[Vector2] = []
				var free: int = 0
				var turned: int = 0
				for i: int in Nums.STOP_HURT + Nums.HURT_TICKS + 24:
					_tick()
					free += int(h.hurt_t <= 0)
					if turned == 0 and h.figure.face() < 0:
						turned = free
					var now: Array[Vector2] = [_at("shin_R") - _at("hips"), _at("shin_L") - _at("hips")]
					for q: int in was.size():
						if now[q].distance_to(was[q]) > knee[0]:
							knee = [snappedf(now[q].distance_to(was[q]), 0.001), "起跳第 %d 格挨的，僵完第 %d 格" % [k, free]]
					was = now
				quick = mini(quick, turned)
			var what: String = "刀%s，半空里从%s挨打，一直按着往回走" % ["在手里" if held else "背着", "前头" if side > 0 else "后头"]
			t.ok(quick > 2 and quick < 20, what + "：转过去要几格，不是一格翻面", quick)
			t.ok(knee[0] < 0.4, what + "：膝盖不一格甩到另一边", knee)


## 站在台子边上挨打，被打了出去。
func _ledge() -> void:
	var ledge: StaticBody3D = StaticBody3D.new()
	var c: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(8.0, 0.5, 4.0)
	c.shape = box
	ledge.add_child(c)
	ledge.position = Vector3(-10.0, 2.75, 0.0)
	m.room.add_child(ledge)
	await t.ticks(2)
	for side: int in [1, -1]:
		_put(-14.0 + 0.1 if side > 0 else -6.0 - 0.1, 3.0, 1, true)
		_hit(side)
		_tick(Nums.STOP_HURT + 14)
		t.ok(h._blow == ("hurt_air" if side > 0 else "hurt_on_air") and h.position.y < 3.0, "从%s挨打，被打出台子边：腿荡起来" % ["前头" if side > 0 else "后头"], [h._blow, h.position])
	# 刚走出台子边就挨打，往回推：够得着台面的踩上去，够不着的顺着台子的侧面往下掉，侧面不许当成地
	for a: Array in [["right", 33], ["right", 34], ["right", 35], ["right", 39], ["right", 41], ["right+run", 20]]:
		_put(-6.6, 3.0, 1, true)
		for key: String in a[0].split("+"):
			h.pad.fake[key] = true
		_tick(a[1])
		_hit(1)
		var was: String = h._blow
		var swaps: int = 0
		var up: float = 0.0
		for i: int in Nums.STOP_HURT + Nums.HURT_TICKS - 1:
			_tick()
			swaps += int(h._blow != was)
			was = h._blow
			if h.is_on_floor() and h._vy <= 0.0:
				up = maxf(up, _sole())
		t.ok(swaps <= 1 and up < 0.05, "%s出台子边，第 %d 格挨打，往回推：腿不来回换，踩上台面的脚不悬着" % ["跑" if "run" in a[0] else "走", a[1]], [swaps, up, h.position])
	ledge.free()


## 架着让重的砸开：顿住的几格刀还顶在身前，一松就连胳膊甩到身后，脚照样踩着地。
func _broken() -> void:
	for face: int in [1, -1]:
		for k: int in [3, 6, 9]:
			_put(-6.0, 0.0, face, true)
			h.pad.press("parry")
			_tick(k)
			_hit(face, true)
			_tick(Nums.STOP_HURT)
			var before: float = _tip() * face
			if k == 9:
				var ring: Vector3 = h.figure.blade() * (Vector3.DOWN * RING)
				var clear: float = Vector2(ring.x - h.position.x, ring.y).distance_to(_at("head") + Vector2(0.0, 0.1))
				t.ok(clear > 0.16, "脸朝%s，架着让重的砸开，顿住的那几格刀环不贴着脸" % ["右" if face > 0 else "左"], clear)
			var up: float = 0.0
			for i: int in 7:
				_tick()
				up = maxf(up, _sole())
			t.ok(h._blow == "parry_break" and before > 0.0 and _tip() * face < -1.0 and up < 0.03, "脸朝%s，架了 %d 格让重的砸开：刀从身前甩到身后，脚不离地" % ["右" if face > 0 else "左", k], [before, _tip() * face, up])


## 刀还背着就架，手刚摸到刀柄、刀还没递到身前就让重的砸开：直接从身后甩出去，不先往身前递一下。
func _late() -> void:
	for face: int in [1, -1]:
		for k: int in [1, 2, 3]:
			_put(-6.0, 0.0, face, false)
			h.pad.press("parry")
			_tick(k)
			_hit(face, true)
			_tick(2)
			var front: float = -INF
			for i: int in Nums.STOP_HURT + 6:
				_tick()
				front = maxf(front, _tip() * face)
			t.ok(front < 0.0 and h.blade.held, "脸朝%s，刀拔了 %d 格就让重的砸开：刀不往身前递" % ["右" if face > 0 else "左", k], front)


## 刀尖在人前头（右边）几米。
func _tip() -> float:
	return (h.figure.blade() * (Vector3.UP * h.figure.BLADE)).x - h.position.x


## 正出着招、正跑着、正跳着挨打，前头后头都试：头几格里头、胯不一格跳过去。
func _smooth() -> void:
	const FROM: Array[Array] = [["right+run", 40], ["jump", 20], ["attack", 9], ["attack", 30], ["chansi", 49], ["chansi", 77], ["fanyao", 53], ["fanyao", 61], ["chuanzhen", 53], ["chuanzhen", 73],
			["huifeng", 40], ["liebei", 45], ["yishan", 30], ["feisuo", 57]]
	var worst: Dictionary = {"head": [0.0, ""], "hips": [0.0, ""]}
	for a: Array in FROM:
		for side: int in [1, -1]:
			_put(-6.0, 0.0, 1, true)
			_hold(a[0])
			_tick(a[1])
			var was: Array[Vector2] = [_at("head"), _at("hips")]
			_hit(side)
			for i: int in Nums.STOP_HURT + 4:
				_tick()
				for q: int in 2:
					var now: Vector2 = _at(["head", "hips"][q])
					var top: Array = worst[["head", "hips"][q]]
					if now.distance_to(was[q]) > top[0]:
						top.assign([snappedf(now.distance_to(was[q]), 0.001), "%s 第 %d 格，从%s，挨了以后第 %d 格" % [a[0], a[1], "前头" if side > 0 else "后头", i + 1]])
					was[q] = now
	t.ok(worst["head"][0] < 0.33 and worst["hips"][0] < 0.24, "不管正在干什么，挨了一下，头和胯都不一格跳过去", worst)


func _at(bone: String) -> Vector2:
	var p: Vector3 = h.figure.bone_at(bone)
	return Vector2(p.x, p.y + h.figure.position.y + h.position.y)
