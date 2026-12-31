extends RefCounted
## 主角碎开：碎的那一格，片子拼起来就是他那时候的样子，屏幕上不挪地方；没拍到以前人还在；刀从他手里、背上那儿往下掉，躺到地上，不钻下去；醒来全都还原。

const Shards: GDScript = preload("res://fx/shards.gd")
const Figure: GDScript = preload("res://hero/figure.gd")

var t: Node
var m: Node3D
var h: CharacterBody3D
var s: Node3D
var _point: Vector3                  # 刀尖那个顶点，照网格自己的坐标


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	s = m.shards
	_tiles()
	for new: int in 2:
		h.look._put(new)
		h.look.want = new
		_steel(["老", "新"][new])
		await _poses(["老", "新"][new])
	h.look._put(0)
	h.look.want = 0
	await _waits()
	await _lies()
	m.enter_room("grey")
	await t.put(0.0)


## 裂好的片子正好拼满：不重叠，中间不漏。
func _tiles() -> void:
	var a: Array = s.sheet.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var sum: float = 0.0
	var thin: int = 0
	for i: int in range(0, v.size(), 3):
		var area: float = (v[i + 1] - v[i]).cross(v[i + 2] - v[i]).z * 0.5
		sum += absf(area)
		thin += int(area < 0.0)
	var edge: float = 0.0
	var ring: PackedVector2Array = s.rim
	for j: int in ring.size():
		edge += ring[j].cross(ring[(j + 1) % ring.size()]) * 0.5
	t.ok(thin == 0 and absf(sum - edge) < 0.0001, "裂好的片子正好拼满一整块，不叠、不漏", [thin, sum, edge])
	t.ok(Array(ring).all(func(p: Vector2) -> bool: return p.length() > Shards.WIDE * 0.47), "拍下来的都有片子盖着", Array(ring).map(func(p: Vector2) -> float: return p.length()).min())


## 掉下来的那把，刀尖、柄尾跟骨架里那根骨头对得上：两副模型绑刀的姿势不一样。
func _steel(who: String) -> void:
	for x: MeshInstance3D in h.figure.model.find_children("*sword*", "MeshInstance3D", true, false):
		var b: Transform3D = h.figure.bound(x)
		var lo: float = INF
		var hi: float = -INF
		var off: float = 0.0
		for i: int in x.mesh.get_surface_count():
			for p: Vector3 in x.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				var q: Vector3 = b * p
				if q.y > hi:
					_point = p
				lo = minf(lo, q.y)
				hi = maxf(hi, q.y)
				off = maxf(off, absf(q.z))
		t.ok(absf(hi - Figure.BLADE) < 0.01 and absf(lo - Shards.BUTT) < 0.02 and off < 0.06, who + "主角：刀不带骨架单独摆，两头的位置对得上", [lo, hi, off])


# ---------------- 碎的那一格 ----------------

func _poses(who: String) -> void:
	for face: int in [1, -1]:
		for what: String in ["站着", "跑着", "跳着", "砍到一半", "往上挑"]:
			await _stage(what, face)
			var name_: String = "%s主角，朝%s，%s：" % [who, "右" if face > 0 else "左", what]
			var tip: Vector3 = h.figure.blade() * h.figure.bound(_own()) * _point
			var at: Vector3 = h.position
			h._take_hit(h.position.x + 1.0, 99, false, m.foes()[0])
			t.ok(h.dead and s.t == 0.0 and h.figure.visible, name_ + "碎的那一刻人还在，等着拍")
			_same_place(name_)
			var fell: float = (s._steel.global_transform * _point).distance_to(tip + h.position - at)
			t.ok(s.sword.visible and fell < 0.01 and not _own().visible, name_ + "刀就从他手里、背上那儿往下掉，不挪地方", snappedf(fell, 0.001))
			m.tick()
			t.ok(not h.figure.visible and s.sheet.visible, name_ + "拍到了，换成片子")
			for i: int in m.falls() - 1:
				m.tick()
			t.ok(not h.dead and h.figure.visible and _own().visible and s.t < 0.0 and not s.sheet.visible and not s.sword.visible, name_ + "醒来全都还原", [h.dead, h.figure.visible, _own().visible, s.t])


func _stage(what: String, face: int) -> void:
	m.set_physics_process(false)
	m.enter_room("grey")
	h.pad.fake.clear()
	h.reset(Vector2(-6.0 * face, 0.0), face)
	h.blade.hold(what != "站着")
	h._keep = 400
	m.cam.snap()
	var way: String = "right" if face > 0 else "left"
	h.pad.ghost = true
	match what:
		"跑着":
			h.pad.fake[way] = true
			h.pad.fake["run"] = true
		"跳着":
			h.pad.fake[way] = true
			h.pad.press("jump")
		"砍到一半":
			h.pad.press("attack")
		"往上挑":
			h.pad.fake["up"] = true
			h.pad.press("attack")
	for i: int in {"跑着": 30, "跳着": 16, "砍到一半": 14, "往上挑": 22}.get(what, 6):
		h.pad.poll()
		m.tick()
	h.pad.fake.clear()
	h.pad.ghost = false
	m.set_physics_process(true)


func _own() -> MeshInstance3D:
	return h.figure.model.find_children("*sword*", "MeshInstance3D", true, false)[0]


## 他身上每一处，拍下来印在片子上，从游戏的镜头看过去还在原来的地方；一处都没拍到框外头去。
func _same_place(name_: String) -> void:
	var sk: Skeleton3D = h.figure._sk
	var heart: Vector3 = s._mat.get_shader_parameter("heart")
	var off: float = 0.0
	var out: float = 0.0
	for b: int in sk.get_bone_count():
		if sk.get_bone_name(b) in ["root", "sword"]:
			continue
		var p: Vector3 = sk.global_transform * sk.get_bone_global_pose(b).origin
		var uv: Vector2 = s._lens.unproject_position(p) / float(Shards.DOTS) - Vector2(0.5, 0.5)
		var on: Vector3 = heart + Vector3(uv.x, -uv.y, 0.0) * Shards.WIDE
		off = maxf(off, m.cam.unproject_position(on).distance_to(m.cam.unproject_position(p)))
		out = maxf(out, maxf(absf(uv.x), absf(uv.y)))
	t.ok(off < 0.5, name_ + "片子拼起来跟他原来在屏幕上的同一个地方（差几个点）", snappedf(off, 0.01))
	t.ok(out < 0.45, name_ + "整个人都拍进去了，边上还有富余（框的一半是 0.5）", snappedf(out, 0.01))


## 画面慢，一帧还没画出来：人原样留着，不能空一格；画出来了才换。
func _waits() -> void:
	await _stage("站着", 1)
	s.blind = false
	h._take_hit(h.position.x + 1.0, 99, false, m.foes()[0])
	m.set_physics_process(false)
	for i: int in 3:
		m.tick()
	t.ok(h.figure.visible and not s.sheet.visible and s.t > 2.0, "还没画出一帧，人先留着，格数照走", [h.figure.visible, s.t])
	s.blind = true
	m.tick()
	t.ok(not h.figure.visible and s.sheet.visible, "画出来了，换成片子")
	h.flip()
	for i: int in m.falls():
		m.tick()
	t.ok(h.look._kept.all(func(k: Dictionary) -> bool: return k["model"].find_children("*sword*", "MeshInstance3D", true, false)[0].visible), "碎着的时候按 B 换了人，两把刀都还在")
	h.look._put(0)
	h.look.want = 0
	m.set_physics_process(true)


# ---------------- 刀掉在地上 ----------------

func _lies() -> void:
	var told: Array[Array] = []          # 刀磕着地那几下：第几格、在哪儿、多重、是不是刀尖
	var hear: Callable = func(x: float, hard: float, tip: bool) -> void: told.append([s.t, x, hard, tip])
	s.knocked.connect(hear)
	for spot: Array in [["grey", 0.0, "平地"], ["cliff", 113.0, "石阶上"], ["cliff", 115.6, "石阶脚下"], ["cliff", 110.9, "石阶顶上"]]:
		for what: String in ["站着", "跳着", "砍到一半"] if spot[0] == "grey" else ["站着"]:          # 换了房间人就站好了，别的姿势只在平地上试
			await _stage(what, 1)
			if spot[0] != "grey":
				m.enter_room(spot[0])
			m.set_physics_process(false)
			h.position = Vector3(spot[1], m.room.height(spot[1]) + h.position.y, 0.0)
			s.shatter(h.figure, m.cam, -1.0, Vector2.ZERO)
			told.clear()
			var low: float = INF
			var last: Transform3D = s.sword.global_transform
			var still: float = 0.0
			for i: int in 150:
				last = s.sword.global_transform
				s.step(1.0)
				low = minf(low, _above())
				still = (s.sword.global_transform * Vector3.UP).distance_to(last * Vector3.UP)
			t.ok(low > -0.002, "%s，%s：刀不钻进地里" % [spot[2], what], snappedf(low, 0.001))
			t.ok(_above(true) < 0.06 and still < 0.01, "%s，%s：最后躺平了，不动了" % [spot[2], what], [snappedf(_above(true), 0.001), snappedf(still, 0.0001)])
			var ends: Array = told.map(func(e: Array) -> bool: return e[3])
			t.ok(ends.size() in [1, 2] and ends.count(true) <= 1 and ends.count(false) <= 1, "%s，%s：磕地报给声音，两头各最多一回" % [spot[2], what], told.size())
			t.ok(told.all(func(e: Array) -> bool: return e[2] >= Shards.KNOCK and e[2] < 12.0 and absf(e[1] - s.sword.global_position.x) < 1.5), "%s，%s：报的是刀那一头、碰得有多重" % [spot[2], what], told.map(func(e: Array) -> Array: return [int(e[0]), snappedf(e[2], 0.1), "尖" if e[3] else "柄"]))
			s.clear()
			m.set_physics_process(true)
	s.knocked.disconnect(hear)


## 刀两头离地多高，低的那头；high = 高的那头。
func _above(high: bool = false) -> float:
	var o: Array[float] = []
	for end: float in [Figure.BLADE, Shards.BUTT]:
		var p: Vector3 = s.sword.global_transform * Vector3(0.0, end - Shards.HEAVY, 0.0)
		o.append(p.y - m.room.height(p.x))
	return o.max() if high else o.min()
