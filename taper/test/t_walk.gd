extends RefCounted
## 走第一章：在修锁铺里醒来，翻窗出去，跑到残亭，再跑回来；石阶上去、从上头那条岔路绕一段、再下来。
## 换房间的时候人在地图上不挪窝，坡上不绊脚、不悬空，走到头拦得住，打赢的鹤走回来不再站着。

const Units: GDScript = preload("res://core/units.gd")
const Nums: GDScript = preload("res://hero/nums.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const World: GDScript = preload("res://world/world.gd")
const ROOMS: Array[Array] = [["village", -38.0, 112.0], ["upper", 0.1, 72.9], ["cliff", 112.0, 152.0], ["pavilion", -19.0, 15.3]]          ## 四间房，各从哪儿走到哪儿
const SLOPES: Array[Array] = [["village", 50.0, 53.6], ["village", 76.3, 79.0], ["village", 110.0, 112.5], ["cliff", 110.0, 116.2], ["upper", 27.0, 30.0]]          ## 几处坡：[哪间, 从, 到]
const MOST: int = 150000             ## 第一章身后那片地最多多少个面
const WIDE: float = 16.0 / 9.0       ## 自检里的窗口是方的，量画面左右的时候照这个算

var t: Node
var m: Node3D
var h: CharacterBody3D
var _worst: float = 0.0              # 脚离路面最多差多少米
var _jump: float = 0.0               # 一格里在地图上最多挪多少米
var _stuck: int = 0                  # 按着往前跑，却没动的格数


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	m.deaths = 0
	await _ground()
	await _shop()
	await _there_and_back()
	await _stairs()
	await _cut_short()
	await _slopes()
	await _sag()
	await _dashes()
	await _tower()
	await _ends()
	await _lamps()
	await _far_lamps()
	await _crane()
	m.enter_room("grey")
	await t.put(0.0)


func _enter(id: String) -> void:
	t.release()
	m.enter_room(id)
	await t.ticks(4)


## 人在第一章那张地图上的哪儿。
func _map() -> Vector3:
	return h.position + m.room.origin


## 四间房脚下的路，碰撞和写的一样高，中间没有洞；接头的地方两间一样高。
func _ground() -> void:
	var off: float = 0.0
	for r: Array in ROOMS:
		await _enter(r[0])
		for f: Node3D in m.foes():
			f.queue_free()
		var x: float = r[1]
		while x < r[2]:
			h.reset(Vector2(x, m.room.height(x) + 0.01))
			await t.ticks(3)
			off = maxf(off, absf(h.position.y - m.room.height(h.position.x)) if h.is_on_floor() else 9.0)
			x += 1.13
		if r[0] == "village":
			var n: int = 0
			for c: Node in m.room.world.find_children("*", "MeshInstance3D", true, false):
				n += (c as MeshInstance3D).mesh.get_faces().size() / 3
			t.ok(n > 60000 and n < MOST, "身后那片地的面数", n)
	t.ok(off < 0.02, "四间房脚下的路没有洞，跟写的一样高", off)


## 修锁铺屋里：左头门闩着，右头有窗台拦着，跳起来才翻得出去，从窗口落到街上；亮着的窗下按上，再翻回来。
func _shop() -> void:
	await _enter("shop")
	var half: float = Nums.BODY.x * 0.5
	t.ok(m.cam.shot == m.cam.CLOSE, "屋里镜头用近的那一档", m.cam.shot)
	# 猫的影子一直到台子上：最低那一圈藏在台面后头，不悬在台子上头，也不从台面底下露出来。台面高 0.68 到 0.75，前沿 z -1.98，后沿 z -2.92，墙在 z -4
	var low: float = (m.room.find_child("shade_cat", true, false) as MeshInstance3D).get_aabb().position.y
	var behind: Callable = func(y: float, z: float) -> float: return y - (m.cam.position.y - y) * (z + 4.0) / (m.cam.position.z - z)          # 顺着镜头看过去，擦着台面这条边落到墙上多高
	t.ok(low < behind.call(0.75, -2.92) and low > behind.call(0.68, -1.98), "猫的影子落在台子上，不悬空", [low, behind.call(0.75, -2.92), behind.call(0.68, -1.98)])
	for e: Array in [["left", -4.2 + half, "门闩着，左头出不去"], ["right", m.room.HALF - half, "光走，窗台拦着"]]:
		t.hold(e[0])
		t.hold("run")
		await t.ticks(130)
		t.release()
		t.near(h.position.x, e[1], 0.05, e[2])
	t.ok(m.room_id == "shop", "还在屋里", m.room_id)
	var crown: float = 0.0
	for c: Array in [["", 0], ["pi", 8], ["tayun", 2]]:
		await _enter("shop")
		h.reset(Vector2(0.0, 0.0), 1)
		await t.ticks(2)
		h.jump()
		for i: int in 60:
			if c[0] != "" and i == c[1]:
				h.start(c[0])
			await t.ticks(1)
			crown = maxf(crown, h.position.y + h.figure.position.y + h.figure.bone_at("head").y + 0.23)
	t.ok(crown > 2.6 and crown < m.room.TALL, "跳到最高，头也不插进顶里", crown)
	await _vault()
	t.ok(m.cam.shot == m.cam.PLAY, "出了门，镜头回到平时", m.cam.shot)
	await _back_in()
	_turn_inside()
	await _on_sill()
	var bad: Array = []
	for c: Array in [["chuanzhen", 3.6, 1], ["yishan", 3.9, 1], ["yishan", -3.8, -1], ["liebei", 3.9, 1], ["feisuo", 0.0, -1], ["fanyao", 4.1, 1], ["jinghong", 0.0, 1], ["fanyao", -4.0, -1]]:
		for up: int in [0, 8]:
			await _enter("shop")
			h.reset(Vector2(c[1], 0.0), c[2])
			await t.ticks(2)
			if up > 0:
				h.jump()
				await t.ticks(up)
			h.start(c[0])
			await t.ticks(110)
			var home_: Vector2 = Vector2(h.position.x, h.position.y)
			if not h.is_on_floor() or (m.room_id == "shop" and (absf(home_.x) > 4.45 or home_.y > m.room.SILL + 0.02 or home_.y < -0.02)) or not m.room_id in ["shop", "village"]:
				bad.append([c, up, m.room_id, home_])
	t.ok(bad.is_empty(), "屋里怎么出招，都穿不出墙、卡不进顶上", bad.slice(0, 3))


## 翻窗：站在窗台边、走着、跑着、刀在手里、从半空扒住，都是手撑、脚踩、跨过去，落到街上。踩着窗台的脚钉得住，人不跳格。
func _vault() -> void:
	for c: Array in [["顶着窗台站着", 4.22, "", false], ["离开半步站着，不按方向", 3.7, "", false], ["往窗走着", 2.6, "right", false], ["往窗跑着", 1.6, "run", false], ["刀在手里", 4.0, "", true]]:
		await _enter("shop")
		await t.put(c[1])
		h.hp = 2
		if c[3]:
			h.blade.hold(true)
			h._keep = 999
		if c[2] != "":
			t.hold("right")
			if c[2] == "run":
				t.hold("run")
			while h.position.x < m.room.sill.x - 1.7:
				await t.ticks(1)
		t.hold("jump")
		await t.ticks(1)
		t.release("jump")
		var got: Dictionary = await _over()
		t.release()
		t.ok(got["went"] <= (60 if c[2] != "" else 38) and got["down"] - got["went"] <= 28 and m.room_id == "village" and h.is_on_floor() and absf(h.position.y) < 0.02 and h.hp == 2 and h.facing == 1,
			c[0] + "，按跳：翻过窗台，落到街上，血没变", [got["went"], got["down"], m.room_id, h.position, h.hp, h.facing])
		t.ok(got["high"] > 0.80, c[0] + "，在街上是从窗口那么高下来的", got["high"])
		t.ok(got["slip"] < 0.01, c[0] + "，踩着窗台的脚钉得住", got["slip"])
		t.ok(got["jerk"] < 0.13, c[0] + "，胯一格挪不过这么多", got["jerk"])
		t.ok(h.blade.held == c[3], c[0] + "，刀还在原来那儿")
	await t.ticks(20)
	await _enter("shop")
	h.reset(Vector2(3.9, 0.0), -1)
	await t.ticks(4)
	await t.tap("jump")
	await t.ticks(4)
	t.ok(h.vault_t < 0 and h.position.y > 0.3, "背对着窗按跳，还是平常的跳", [h.vault_t, h.position])
	await t.put(2.7)
	t.hold("right")
	await t.ticks(2)
	await t.tap("jump")
	t.ok(h._run_up == 1 and h.is_on_floor(), "按着窗那边按跳，差几步，先往窗跑", [h._run_up, h.position])
	t.release("right")
	await t.ticks(4)
	t.ok(h._run_up == 0 and h.position.y > 0.2, "跑到一半松了方向，就在那儿跳", [h._run_up, h.position])
	await t.ticks(50)
	t.ok(m.room_id == "shop" and h.is_on_floor(), "没翻出去", [m.room_id, h.position])
	await t.put(3.9)
	h.facing = 1
	h._vy = 9.0
	h._jumping = true
	h.position.y = 0.3
	t.hold("right")
	for i: int in 20:
		await t.ticks(1)
		if h.vault_t >= 0:
			break
	t.ok(h.vault_t >= 0 and h.position.y > 0.4, "跳在半空够着窗台，扒住翻过去", [h.vault_t, h.position])
	var last: Dictionary = await _over()
	t.release()
	t.ok(m.room_id == "village" and h.is_on_floor() and last["jerk"] < 0.13, "落到街上，人没被一把拽下来", [m.room_id, h.position, last["jerk"]])
	await t.ticks(20)


## 从街上翻回来：亮着的窗下按上，转过身朝窗走，黑一下，亮起来右脚踩着窗台往屋里跨，落到地上站住。
func _back_in() -> void:
	for c: Array in [["刀背着", false, 10.1, 1], ["刀在手里", true, 10.7, -1]]:
		await _enter("village")
		h.reset(Vector2(c[2], m.room.height(c[2])), c[3])
		await t.ticks(20)
		h.hp = 2
		if c[1]:
			h.blade.hold(true)
			h._keep = 999
			await t.ticks(2)
		await t.tap("up")
		await t.ticks(8)
		var r: Vector3 = h.figure.bone_at("uarm_R") - h.figure.bone_at("uarm_L")
		var away: float = r.x * h.figure.face() / Vector2(r.x, r.z).length()          # 1 = 背对镜头，0 = 侧着
		t.ok(m.room_id == "village" and h._by == "rest" and away > 0.7 and m._black.color.a < 0.75, c[0] + "，亮着的窗下按上：先转过身去，还没黑透", [m.room_id, h._by, away, m._black.color.a])
		while m.room_id == "village" and m._door >= 0:
			await t.ticks(1)
		await t.ticks(1)
		var toe: float = h.position.y + h.figure.position.y + h.figure.bone_at("toe_R").y - h._sill.y
		t.ok(m.room_id == "shop" and h.vault_t > 0 and absf(toe) < 0.03 and m._black.color.a > 0.9, c[0] + "，亮起来的时候右脚正踩着窗台", [m.room_id, h.vault_t, toe, m._black.color.a])
		var got: Dictionary = await _over()
		t.ok(got["down"] <= 22 and got["high"] > 0.3 and got["slip"] < 0.01 and got["jerk"] < 0.13, c[0] + "，往屋里跨：窗台上的脚钉得住，人不跳格", got)
		t.ok(h.blade.held == c[1], c[0] + "，刀还在原来那儿")
		await t.ticks(50)
		t.ok(m.room_id == "shop" and h.is_on_floor() and h.position.x > 3.0 and h.position.x < 4.2 and absf(h.position.y) < 0.02 and h.facing == -1 and h.hp == 2 and h.vault_t < 0 and h.collision_mask == 1,
			c[0] + "，落到屋里，站在窗跟前，血没变", [m.room_id, h.position, h.facing, h.hp, h.vault_t, h.collision_mask])


## 往屋里跨，脚一落地就按着往回走（往回架刀）：先脸朝前落稳，再转身。那一格就左右一翻的话，还拖在后头的那条腿一下成了平抬在身前。
func _turn_inside() -> void:
	m.set_physics_process(false)
	h.pad.ghost = true
	var lands: int = 0
	var bad: Array = []
	for keys: Array in [[], ["right"], ["right", "run"], ["right", "parry"]]:          # 头一回什么也不按，数一数第几格落地
		for early: int in [0, 1, 3]:
			h.pad.fake.clear()
			m.enter_room("village")
			h.reset(Vector2(10.1, m.room.height(10.1)))
			_tick(6)
			h.pad.press("up")
			if keys.is_empty():
				lands = 0
				while (m.room_id != "shop" or h.vault_t >= 0) and lands < 120:
					_tick()
					lands += 1
				continue
			_tick(lands - 1 - early)
			for k: String in keys:
				h.pad.fake[k] = true
				h.pad.press(k)
			_tick(early)
			for i: int in 5:
				_tick()
				if m.room_id != "shop" or h.vault_t >= 0 or h.figure.face() != -1:
					bad.append(["+".join(PackedStringArray(keys)), early, i, m.room_id, h.vault_t, h.figure.face()])
	h.pad.fake.clear()
	h.pad.ghost = false
	m.set_physics_process(true)
	t.ok(lands > 20 and lands < 60 and bad.is_empty(), "翻进屋刚落地就往回走，先落稳再转身", [lands, bad])


func _tick(n: int = 1) -> void:
	for i: int in n:
		h.pad.poll()
		m.tick()


## 屋里对着窗往上挑，落在窗台上：比编的早几格踩着，刀从头顶挥下来，不一下跳到脚边。
func _on_sill() -> void:
	await _enter("shop")
	h.reset(Vector2(3.7, 0.0), 1)
	await t.ticks(4)
	h.start("jinghong")
	var was: Vector3 = Vector3.INF
	var most: float = 0.0
	for i: int in 70:
		await t.ticks(1)
		var tip: Vector3 = h.figure._global(h.figure._hilt) * (Vector3.UP * h.figure.BLADE)
		tip = Vector3(h.position.x + tip.x * h.figure.face(), h.position.y + h.figure.position.y + tip.y, 0.0)
		if h.mt >= 40:
			most = maxf(most, was.distance_to(tip))
		was = tip
	t.ok(absf(h.position.y - m.room.SILL) < 0.02 and most > 0.1 and most < 0.6, "往上挑，落在窗台上，刀不一下跳到脚边", [h.position, most])
	var bad: Array = []
	for c: Array in [[4.38, 1, ["jump"]], [4.3, 1, ["right", "jump"]], [4.38, -1, ["right", "jump"]], [4.447, 1, ["left", "jump"]]]:
		var out: bool = c[2] != ["left", "jump"]
		var sunk: float = 0.0
		var went: int = 999
		await _enter("shop")
		h.reset(Vector2(c[0], m.room.SILL), c[1])
		await t.ticks(10)
		for k: String in c[2]:
			t.hold(k)
		for i: int in 60:
			await t.ticks(1)
			if m.room_id != "shop":
				went = i
				break
			var under: float = m.room.SILL if out and (h.vault_t < 0 or h.vault_t < 25) else 0.0          # 出窗以前，脚不离开窗台；往屋里跳的，落在楼板上
			for s: int in 2:
				var leg: PackedInt32Array = h.figure._leg[s]
				var sole: float = h.figure._lowest(s, h.figure._sk.get_bone_global_pose(leg[2]), h.figure._sk.get_bone_global_pose(leg[3]))
				sunk = maxf(sunk, under - sole - h.figure.position.y - h.position.y)
		t.release()
		if sunk > 0.03 or (went < 30) != out:
			bad.append([c, "脚往下掉了 %.2f" % sunk, "第 %d 格出的窗" % went])
	t.ok(bad.is_empty(), "站在窗台上按跳，从窗台上接着翻出去，不先掉回屋里", bad)


## 从按下跳量到落地：went 第几格换到另一间，down 第几格落地，high 在那一间最高到哪，slip 踩着窗台那只脚挪了多少，jerk 胯一格最多挪多少。
## 已经在窗台上的（从街上翻回来），就从这会儿量起。
func _over() -> Dictionary:
	var out: Dictionary = {"went": 999, "down": 999, "high": 0.0, "slip": 0.0, "jerk": 0.0}
	var hips: Vector3 = Vector3.INF
	var foot: Vector3 = Vector3.INF
	var room: String = m.room_id
	var there: bool = h._out and h.vault_t >= 0          # 翻完了 _out 还留着，要正翻着才算
	for i: int in 130:
		var at: Vector3 = h.position + h.figure.position
		var now: Vector3 = at + h.figure.bone_at("hips")
		if m.room_id != room:                # 换过来那一格还没重画，下一格起再量
			room = m.room_id
			there = true
			out["went"] = i
			hips = Vector3.INF
			foot = Vector3.INF
		elif h.vault_t >= 0:
			if hips != Vector3.INF:
				out["jerk"] = maxf(out["jerk"], hips.distance_to(now))
			hips = now
			if h.vault_t >= 15 and h.vault_t <= 30 and h.vault_t >= h._off_t.y:
				var toe: Vector3 = at + h.figure.bone_at("toe_R")
				if foot != Vector3.INF:
					out["slip"] = maxf(out["slip"], foot.distance_to(toe))
				foot = toe
		if there:
			out["high"] = maxf(out["high"], h.position.y)
			if h.is_on_floor():
				out["down"] = i
				return out
		await t.ticks(1)
	return out


## 按住往一头跑，跑到 done 说停。每一格都量。
func _go(way: String, done: Callable, most: int) -> bool:
	t.hold(way)
	t.hold("run")
	var was: Vector3 = _map()
	var sign_: float = 1.0 if way == "right" else -1.0
	for i: int in most:
		await t.ticks(1)
		var now: Vector3 = _map()
		_jump = maxf(_jump, absf(now.x - was.x))
		var gap: float = absf(now.y - m.room.origin.y - m.room.height(h.position.x))
		_worst = maxf(_worst, gap)
		if i > 20 and (now.x - was.x) * sign_ < 0.3 * Nums.RUN / 60.0:
			_stuck += 1
		was = now
		if done.call():
			t.release()
			return true
	t.release()
	return false


func _there_and_back() -> void:
	await _enter("village")
	m._beaten["pavilion"] = true                  # 先不跟它们打
	m._beaten["cliff"] = true
	var seen: PackedStringArray = [m.room_id]
	var note: Callable = func() -> void:
		if seen[-1] != m.room_id:
			seen.append(m.room_id)
	var ok: bool = await _go("right", func() -> bool:
		note.call()
		return m.room_id == "pavilion" and m._door < 0 and h.position.x > -8.0, 2600)
	t.ok(ok and seen == PackedStringArray(["village", "cliff", "pavilion"]), "从修锁铺窗下一口气跑到残亭", seen)
	t.ok(m.foes().is_empty(), "打赢过的鹤不再站着")
	ok = await _go("left", func() -> bool:
		note.call()
		return m.room_id == "village" and m._door < 0 and h.position.x < 90.0, 1600)
	t.ok(ok and seen.slice(2) == PackedStringArray(["pavilion", "cliff", "village"]), "再从残亭跑回崖边路", seen)
	t.ok(_jump < Nums.RUN / 60.0 * 1.6, "换房间的时候人在地图上不挪窝", _jump)
	t.ok(_worst < 0.06, "一路上脚都踩在路面上", _worst)
	t.ok(_stuck == 0, "一路上没有绊住过一格", _stuck)
	m._beaten.clear()


func _stairs() -> void:
	await _enter("village")
	await t.put(30.0)
	await t.tap("up")
	await t.ticks(20)
	t.ok(m.room_id == "village" and m._door < 0, "没有石阶的地方，按上没反应")
	await t.put(36.5)
	h.hp = 2
	await t.tap("up")
	await t.ticks(50)
	t.ok(m.room_id == "upper", "按上，上到晒坪", m.room_id)
	t.near(_map().x, 36.5, 0.03, "上去还是原来那个左右")
	t.near(_map().y, 6.0, 0.03, "站在晒坪上")
	t.ok(h.hp == 2 and m.hud.blood._cells.filter(func(c: Dictionary) -> bool: return c["on"]).size() == 2, "上石阶不回血", h.hp)
	var ok: bool = await _go("right", func() -> bool: return _map().x > 75.6, 900)
	t.ok(ok and m.room_id == "upper", "从晒坪走上廊桥", _map())
	await t.ticks(12)
	await t.tap("down")
	await t.ticks(50)
	t.ok(m.room_id == "village", "按下，回到村街", m.room_id)
	t.near(_map().y, 1.34, 0.03, "站在村街上")
	t.ok(absf(_map().x - 75.9) < 1.2, "从茶嫂门口那处石阶下来", _map().x)
	t.ok(_stuck == 0 and _worst < 0.06, "上头那条路也没绊住", [_stuck, _worst])


## 换到一半点了重来：人站在进门的地方，不会掉到路底下去。真漏出去了也自己摆回来。
func _cut_short() -> void:
	var bad: Array = []
	for w: Array in [["village", 112.0, "right"], ["village", 36.9, "up"], ["cliff", 151.8, "right"], ["cliff", 112.4, "left"], ["pavilion", -18.8, "left"], ["upper", 20.9, "down"], ["shop", 4.1, "jump"], ["village", 10.1, "up"]]:
		for wait: int in [1, 8, 14, 16, 20]:         # 刚开始暗、快黑透、刚换过去、快亮
			await _enter(w[0])
			h.reset(Vector2(w[1], m.room.height(w[1])))
			if w[2] == "jump":
				t.hold("right")
			if w[2] in ["up", "down", "jump"]:
				await t.tap(w[2])
			else:
				t.hold(w[2])
				t.hold("run")
			for i: int in 60:
				if m._door >= 0:
					break
				await t.ticks(1)
			await t.ticks(wait)
			var going: bool = m._door >= 0
			t.release()
			m.again()
			await t.ticks(40)
			if not going or m._door >= 0 or h.pad.deaf or m._black.color.a > 0.0 or not h.is_on_floor() or absf(h.position.x - m.room.spawn.x) > 0.1:
				bad.append([w[0], w[2], wait, going, h.position])
	t.ok(bad.is_empty(), "换到一半点重来，人站在进门的地方", bad.slice(0, 4))
	await _enter("cliff")
	h.position.y = -30.0
	await t.ticks(20)
	t.ok(h.is_on_floor() and absf(h.position.x - m.room.spawn.x) < 0.1, "掉到地底下去了，自己摆回来", h.position)


## 坡上每隔一厘米搁一回，往左往右、走着跑着各迈一格。引擎漏算只在碰巧的那几毫米上出，跑一趟碰不着。
func _slopes() -> void:
	var bad: PackedStringArray = []
	m.set_physics_process(false)
	for s: Array in SLOPES:
		await _enter(s[0])
		for i: int in int((s[2] - s[1]) / 0.01):
			for v: float in [Nums.WALK, -Nums.WALK, Nums.RUN, -Nums.RUN]:
				var x: float = s[1] + i * 0.01
				h.position = Vector3(x, m.room.height(x) + 0.004, 0.0)
				h.velocity = Vector3.ZERO
				h.apply_floor_snap()
				h.velocity = Vector3(v, -0.5, 0.0)
				h.floor_snap_length = h.SNAP + absf(v) / 60.0 * h.grade
				h.move_and_slide()
				var off: float = h.position.y - m.room.height(h.position.x)
				if not h.is_on_floor() or off < -0.02 or off > 0.05 or (h.position.x - x) / v * 60.0 < 0.6:
					bad.append("%s %.2f %+.1f" % [s[0], x, v])
	m.set_physics_process(true)
	t.ok(bad.is_empty(), "坡上每一厘米都踩得实、迈得动", bad.slice(0, 6))


## 往下兜着弯的路（吊桥、水沟）、先缓后陡的坡、两个坡顶当中不到一米的平地：这几样第一章眼下没有，另铺一条试，跑过去跑回来，不漏、不绊。
func _sag() -> void:
	await _enter("village")
	var way: Node3D = load("res://rooms/outdoors.gd").new()
	m.room.add_child(way)
	var y: float = 60.0
	way.ground(PackedVector2Array([Vector2(0, y), Vector2(4, y), Vector2(6, y - 0.5), Vector2(8, y - 0.8), Vector2(10, y - 0.9), Vector2(12, y - 0.7), Vector2(14, y - 0.2), Vector2(15, y),
			Vector2(19, y), Vector2(22, y + 0.3), Vector2(25, y + 1.2), Vector2(25.9, y + 1.2), Vector2(28, y + 0.6), Vector2(33, y + 0.6)]))
	var had: float = h.grade
	h.grade = maxf(had, way.grade)
	await t.ticks(1)
	for go: Array in [["right", 1.0, 31.0], ["left", 31.0, 1.0]]:
		h.reset(Vector2(go[1], way.height(go[1])))
		await t.ticks(4)
		t.hold(go[0])
		t.hold("run")
		var off: float = 0.0
		var stuck: float = NAN
		var was: float = h.position.x
		for i: int in 900:
			await t.ticks(1)
			if (h.position.x - go[2]) * (go[2] - go[1]) > 0.0:
				break
			if i > 20 and is_nan(stuck) and absf(h.position.x - was) < 0.3 * Nums.RUN / 60.0:
				stuck = h.position.x
			was = h.position.x
			off = maxf(off, absf(h.position.y - way.height(h.position.x)))
		t.release()
		t.ok(is_nan(stuck) and absf(h.position.x - go[2]) < 0.5 and off < 0.06, "往下兜着弯的路，跑%s不漏也不绊" % ("过去" if go[0] == "right" else "回来"), [stuck, off, h.position])
	h.grade = had
	way.queue_free()


## 冲得快的招从坡顶坡脚过，脚还贴着坡，不飞出去。穿针冲过口子会自己回来，不算走过去；一闪冲过去才算。
func _dashes() -> void:
	var worst: float = 0.0
	var off: Array = []
	for c: Array in [["village", 109.0, 1, "yishan"], ["village", 109.4, 1, "yishan"], ["village", 79.5, -1, "yishan"], ["village", 51.0, 1, "yishan"], ["upper", 30.5, -1, "yishan"],
			["village", 78.0, 1, ""], ["upper", 29.0, 1, ""], ["upper", 29.5, -1, "liebei"]]:
		await _enter(c[0])
		h.reset(Vector2(c[1], m.room.height(c[1])), c[2])
		await t.ticks(4)
		if c[3] == "":
			h.dodge()
		else:
			h.start(c[3])
		for i: int in 60:
			await t.ticks(1)
			worst = maxf(worst, absf(h.position.y - m.room.height(h.position.x)))
			if not h.is_on_floor():
				off.append([c, i, h.position])
	t.ok(off.is_empty() and worst < 0.13, "一闪、影穿、裂碑冲过坡顶，脚不离地", [worst, off.slice(0, 2)])
	for c: Array in [["chuanzhen", "village"], ["yishan", "cliff"]]:
		await _enter("village")
		h.reset(Vector2(111.4, m.room.height(111.4)))
		await t.ticks(4)
		h.start(c[0])
		var passed: bool = false
		for i: int in 170:
			await t.ticks(1)
			passed = passed or m._door >= 0
		t.ok(m.room_id == c[1] and passed == (c[1] == "cliff"), "%s冲过口子，人在该在的那间" % h.moves.get_move(c[0])["title"], [m.room_id, passed])


## 出村见塔：过了寨门，画面慢慢放开，整座塔从脚到尖都在里面，人也还在；镜头没转。走开就收回来，按 F1 硬看别的远近也收。
## 跑过去的人也看得到整座塔，到灯跟前已经收回来，没点的灯才认得出；在灯边醒来是平时的远近。
func _tower() -> void:
	await _enter("village")
	var top: float = m.room.world.find_child("tower", true, false).mesh.get_aabb().end.y
	t.near(top, World.TIP.y, 1.0, "网格里的塔尖和 world.gd 写的一样高")
	h.reset(Vector2(80.0, m.room.height(80.0)))
	await t.ticks(60)
	t.ok(m.cam.open < 0.001, "没出寨门，画面还是平时的", m.cam.open)
	var was: Vector3 = m.cam.rotation
	h.reset(Vector2(96.0, m.room.height(96.0)))
	await t.ticks(40)
	t.ok(m.cam.open > 0.1 and m.cam.open < 0.6, "是慢慢放开的，不是一下子", m.cam.open)
	await t.ticks(260)
	var all: Rect2 = Rect2(Vector2.ZERO, m.get_viewport().get_visible_rect().size)
	for p: Array in [[World.TIP, "塔尖"], [World.TOWER, "塔脚"], [h.position, "人"]]:
		t.ok(all.has_point(m.cam.unproject_position(p[0])), "见塔的时候，%s在画面里" % p[1], [m.cam.unproject_position(p[0]), all.size])
	t.ok(m.cam.rotation.is_equal_approx(was), "镜头没有转")
	t.ok(_far_seen(m.cam.position + m.room.origin, m.cam.size / m.cam.near * 0.5 * WIDE).size() == 1, "见塔的时候，对岸那盏灯看得见")
	m.cam.force = m.cam.CLOSE
	await t.ticks(300)
	t.ok(m.cam.open < 0.01, "按 F1 看特写，框收回来", m.cam.open)
	m.cam.force = m.cam.PLAY
	h.reset(Vector2(80.0, m.room.height(80.0)))
	await t.ticks(300)
	t.ok(m.cam.open < 0.01 and absf(m.cam.view - m.cam.SHOTS[m.cam.PLAY]["view"]) < 0.05, "往回走，回到平时", [m.cam.open, m.cam.view])
	var lamp: float = 0.0
	for l: Dictionary in Lamps.ALL.values():
		if l["room"] == "village":
			lamp = l["x"]
	var whole: int = 0
	t.hold("right")
	t.hold("run")
	for i: int in 900:
		await t.ticks(1)
		whole += int(all.has_point(m.cam.unproject_position(World.TIP)))
		if h.position.x >= lamp - 0.9:
			break
	var big: float = (m.cam.unproject_position(h.position).y - m.cam.unproject_position(h.position + Vector3.UP * Units.HERO_HEIGHT).y) / all.size.y
	t.release()
	t.ok(whole > 60, "跑过去的人，整座塔看得到一秒以上", whole)
	t.ok(big > 0.09, "跑到灯跟前，画面收回来了，人不小于十一分之一", big)
	h.reset(Vector2(lamp + Lamps.STAND, m.room.height(lamp + Lamps.STAND)))
	m.cam.snap()
	t.ok(m.cam.open == 0.0 and m.cam.shot == m.cam.PLAY, "在灯边醒来是平时的远近", [m.cam.open, m.cam.shot])


func _ends() -> void:
	for e: Array in [["village", "left", -38.2, -30.0], ["upper", "left", 0.0, 6.0], ["upper", "right", 73.0, 66.0], ["pavilion", "right", 15.4, 9.0]]:
		await _enter(e[0])
		for f: Node3D in m.foes():
			f.queue_free()
		h.reset(Vector2(e[3], m.room.height(e[3])))
		t.hold(e[1])
		t.hold("run")
		await t.ticks(160)
		t.release()
		t.near(h.position.x, e[2] - signf(e[2] - e[3]) * Nums.BODY.x * 0.5, 0.06, "%s 的%s头走不过去" % [e[0], "左" if e[1] == "left" else "右"])
		t.ok(m.room_id == e[0], "也没换到别处去", m.room_id)


## 路边的灯：崖脚那盏离落壁影立起来亮金芒的地方（x 146 上下）三米开外，它也够不着灯底下的人；哪间房的画面边上都不露半团光晕。
func _lamps() -> void:
	var cut: Array = []
	for id: String in ["village", "upper", "cliff", "pavilion"]:
		await _enter(id)
		for p: Vector3 in m.room.world.lamps:
			var off: float = maxf(m.room.left + m.room.origin.x - p.x, p.x - m.room.right - m.room.origin.x)
			if p.z > -10.0 and off > 0.0 and off < 3.0:
				cut.append([id, p])
			if id == "cliff" and p.z > -10.0 and p.x > m.room.left and p.x < m.room.right:
				t.ok(p.x > 149.2 and p.x < m.room.right - 1.0, "崖脚的灯离影子够远，又没贴着出口", p.x)
	t.ok(cut.is_empty(), "画面边上没有切剩半团的光晕", cut)


## 崖脚、残亭要打架：镜头挪到哪儿、远近哪一种，画面里都看不见对岸远处的灯。它跟金芒一个颜色，夹在没点的灯笼后头又像漏光。
func _far_lamps() -> void:
	var half: float = tan(deg_to_rad(m.cam.FOV) * 0.5)
	for id: String in ["cliff", "pavilion"]:
		await _enter(id)
		var bad: Array = []
		for shot: Dictionary in m.cam.SHOTS:
			var back: float = shot["view"] * 0.5 / half
			var x: float = m.room.left + back * half * WIDE
			while x < m.room.right - back * half * WIDE:
				var eye: Vector3 = m.room.origin + Vector3(x, m.room.height(x) + shot["view"] * (0.5 - m.cam.FOOT_AT) + sin(m.cam.TILT) * back, cos(m.cam.TILT) * back)
				for p: Vector3 in _far_seen(eye, half * WIDE):
					bad.append([shot["name"], x, p])
				x += 0.5
		t.ok(bad.is_empty(), "%s里看不见对岸远处的灯" % m.room.title, bad.slice(0, 3))


## 镜头在 eye（地图上的位置），隔一米往一边看得见 wide 米：对岸远处哪几盏灯露在画面里。光晕亮的那一圈一米来宽，中间和四边都给山、墙挡住了才算看不见。
func _far_seen(eye: Vector3, wide: float) -> Array:
	var land: Array = m.room.world.find_children("*", "MeshInstance3D", true, false).filter(func(c: Node) -> bool: return c.name.begins_with("near") or c.name.begins_with("far"))
	var hid: Callable = func(p: Vector3) -> bool: return land.any(func(c: Node) -> bool: return not c.mesh.generate_triangle_mesh().intersect_segment(eye, p).is_empty())
	return Array(m.room.world.lamps).filter(func(p: Vector3) -> bool:
		return p.z < -10.0 and absf(p.x - eye.x) < (eye.z - p.z) * wide and not [Vector3.ZERO, Vector3.UP, Vector3.DOWN, Vector3.LEFT, Vector3.RIGHT].all(func(o: Vector3) -> bool: return hid.call(p + o)))


func _crane() -> void:
	await _enter("pavilion")
	t.ok(m.foes().size() == 1, "头一回进残亭，鹤在", m.foes().size())
	m.foes()[0].hp = 5.0
	h.hp = 2
	await _out_and_back()
	t.ok(m.foes().size() == 1 and m.foes()[0].hp == m.foes()[0].full and h.hp == 2, "打到一半走开算重打：鹤回满，主角还是剩下的血", [m.foes().size(), h.hp])
	m.foes()[0]._play("death", "death")
	await _out_and_back()
	t.ok(m.foes().is_empty(), "砍倒了马上就走，没等它化完墨，回来它也不再站着", m.foes().size())
	m._beaten.clear()
	await _enter("pavilion")
	m.foes()[0].fell.emit()
	await _out_and_back()
	t.ok(m.foes().is_empty(), "打赢了，出去再回来，它不再站着", m.foes().size())
	m.home()
	await t.ticks(2)
	t.ok(m.foes().size() == 1, "按 Z，再打一场", m.foes().size())


## 从残亭左头出去到崖脚，再走回来。
func _out_and_back() -> void:
	var hp: int = h.hp
	h.reset(Vector2(-18.6, 0.0))
	h.hp = hp
	await _go("left", func() -> bool: return m.room_id == "cliff" and m._door < 0, 200)
	await _go("right", func() -> bool: return m.room_id == "pavilion" and m._door < 0, 200)
	t.ok(m.room_id == "pavilion", "出去又回到残亭", m.room_id)
