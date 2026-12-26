extends "res://rooms/skylight/base.gd"
## 开局小镇，从最左头那栋吊脚楼到崖边，照用户挑的“天光”画。
## 模型是旧开场那条街的（茶棚、晾布、凉亭、风雨廊桥、磨刀铺、灯笼铺、寨门），画是照着模型画好再贴回去的。
## 塔顶的火一直挂在右前方，走一步近一点；屋顶时不时把它挡住，出了寨门才整座露出来。

## 路面的高低：左右、高。中间两处是台阶，按坡走。
const ROAD: Array[Vector3] = [Vector3(-9.0, 1.65, 0.0), Vector3(4.0, 28.15, 1.35), Vector3(29.6, 66.0, 2.35)]
const END: float = 64.05                          ## 崖边的石栏，人到这儿为止
## 撕碎的云：在那张图上的哪一块（左、上、宽、高，米），摆到天上的哪儿（中心）。最长那片横在塔腰上。
const CLOUDS: Array = [[Rect2(0.0, 0.0, 50.0, 6.4), Vector2(73.0, 7.4)], [Rect2(25.6, 6.6, 27.0, 4.4), Vector2(104.0, 13.6)], [Rect2(0.0, 11.2, 16.0, 3.0), Vector2(49.0, 15.5)],
	[Rect2(17.0, 11.2, 34.0, 4.8), Vector2(9.0, 9.5)], [Rect2(0.0, 6.6, 25.0, 4.2), Vector2(-38.0, 16.0)]]
const CLOUD_SHEET: Vector2 = Vector2(53.333, 16.333)


func _init() -> void:
	title = "开局小镇（天光）"
	art = "res://rooms/town/art/"
	left = -4.0
	right = 80.0
	spawn = Vector2(0.95, 0.0)
	sights = [Rect2(50.0, 1.0, 20.0, 12.0)]


func build() -> void:
	for r: Vector3 in ROAD:
		solid(Rect2(r.x, r.z - 8.0, r.y - r.x, 8.0))
	for i: int in ROAD.size() - 1:
		_slope(Vector2(ROAD[i].y, ROAD[i].z), Vector2(ROAD[i + 1].x, ROAD[i + 1].z))
	solid(Rect2(-6.0, 0.0, 2.6, 24.0))
	solid(Rect2(END, 2.35, 4.0, 24.0))
	_street()
	_far()


func _slope(a: Vector2, b: Vector2) -> void:
	var s: CollisionShape3D = CollisionShape3D.new()
	var c: ConvexPolygonShape3D = ConvexPolygonShape3D.new()
	var pts: PackedVector3Array = PackedVector3Array()
	for z: float in [-1.0, 1.0]:
		for p: Vector2 in [a, b, Vector2(b.x, a.y - 6.0), Vector2(a.x, a.y - 6.0)]:
			pts.append(Vector3(p.x, p.y, z))
	c.points = pts
	s.shape = c
	var body: StaticBody3D = StaticBody3D.new()
	body.add_child(s)
	add_child(body)


func _street() -> void:
	var front: Texture2D = tex("front")
	for n: String in ["front", "fore"]:
		put_mesh(n, wear(n, "scroll", 0, {"scroll": front, "grain": tex("grain")}))
	glass = {"plan": tex("plan"), "grain": tex("grain"), "strong": 0.95}
	put_mesh("ground", wear("ground", "wet", -5, {"plan": tex("plan"), "grain": tex("grain"), "scroll": front, "lo": tex("sky_lo"), "hi": tex("sky_hi")}))
	put_mesh("back", wear("back", "back", -10, {"scroll": tex("back"), "fade": tex("back_fade")}))


func _far() -> void:
	card(Vector4(-92.0, 162.0, -22.0, 44.0), -230.0, wear("sky", "sky", -40, {"lo": tex("sky_lo"), "hi": tex("sky_hi")}))
	for i: int in CLOUDS.size():
		var from: Rect2 = CLOUDS[i][0]
		var at: Vector2 = CLOUDS[i][1]
		var half: Vector2 = from.size * 0.5
		card(Vector4(at.x - half.x, at.x + half.x, at.y - half.y, at.y + half.y), -222.0 + i, wear("cloud%d" % i, "card", -36 + i, {"paint": tex("clouds"), "sail": 7.0,
			"part": Vector4(from.position.x / CLOUD_SHEET.x, from.position.y / CLOUD_SHEET.y, from.size.x / CLOUD_SHEET.x, from.size.y / CLOUD_SHEET.y), "strength": 0.95}))
	card(Vector4(-26.0, 108.0, -9.0, 14.0), -70.0, wear("peaks", "card", -28, {"paint": tex("peaks")}))
	card(Vector4(-18.0, 98.0, -15.0, 9.0), -45.0, wear("valley", "card", -24, {"paint": tex("valley")}))
	card(Vector4(-24.0, 96.0, -14.0, 5.5), -26.0, wear("mist", "mist", -20, {"dense": 0.45}))
	# 雨：远的一层在屋后头，近的一层在人前头，都很稀
	card(Vector4(-14.0, 90.0, -8.0, 22.0), -9.0, wear("rain_far", "rain", -8, {"size": 0.85, "strong": 0.16}))
	card(Vector4(-14.0, 90.0, -8.0, 18.0), 4.0, wear("rain_near", "rain", 40, {"size": 1.5, "strong": 0.13, "sparse": 0.80}))
