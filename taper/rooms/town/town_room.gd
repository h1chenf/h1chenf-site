extends "res://rooms/skylight/base.gd"
## 开局小镇，从最左头那栋吊脚楼到崖边，照用户挑的“天光”画。
## 塔外的世界冷、静、孤独，像睡着了（用户 12-27 定的）：铺子上着门板，灯熄了，人睡了，瓦塌了几处；大半条街在暗里，隔很远才有一盏灯。
## 模型是旧开场那条街的（茶棚、晾布、凉亭、廊桥、磨刀铺、灯笼铺、寨门），画是照着模型画好再贴回去的。
## 烛塔大得一屏装不下，只看得见塔身，贴着往上爬的影子一个个只有几个像素高；塔顶的火在画面上头。

## 路面的高低：左右、高。中间两处是台阶，按坡走。
const ROAD: Array[Vector3] = [Vector3(-9.0, 1.65, 0.0), Vector3(4.0, 28.15, 1.35), Vector3(29.6, 66.0, 2.35)]
const END: float = 64.05                          ## 崖边的石栏，人到这儿为止
## 天和烛塔画在一张上，挂得最远，跟着镜头左右走：人走到哪儿，塔都在那儿压着。下面几样的左右都是从镜头正中算的。
const SKY_Z: float = -352.0
const SKY: Vector4 = Vector4(-134.6, 134.6, -48.4, 60.1)
## 塔腰上横过去的云：在那张图上的哪一块、摆到哪儿（左右、高）、多大，后两样是米。
const CLOUDS: Array = [[Rect2(0.0, 0.0, 1.0, 0.391), Vector2(-6.0, 35.6), Vector2(190.0, 24.8)], [Rect2(0.0, 0.398, 0.586, 0.274), Vector2(-26.0, 18.6), Vector2(104.0, 16.2)], [Rect2(0.0, 0.680, 0.781, 0.312), Vector2(84.0, 23.0), Vector2(140.0, 18.7)]]
## 塔照在河里的那一道，也跟着镜头走。挂在谷里那张卡跟前一点点。
const GLADE: Vector4 = Vector4(-3.4, 10.6, -14.6, -7.2)

var _with_cam: Dictionary[Node3D, float] = {}     ## 跟着镜头走的那几张卡，各离镜头正中多远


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
	put_mesh("ground", wear("ground", "wet", -5, {"plan": tex("plan"), "grain": tex("grain"), "scroll": front, "lo": tex("heaven"), "hi": tex("heaven"), "sky_box": SKY, "sky_z": SKY_Z, "sky_y": Vector3(-6.0, 34.0, 45.0), "veil": Color(0.20, 0.26, 0.26, 0.24)}))
	put_mesh("back", wear("back", "back", -10, {"scroll": tex("back"), "fade": tex("back_fade")}))


func _far() -> void:
	_hang(card(SKY, SKY_Z, wear("sky", "card", -40, {"paint": tex("heaven")})))
	for i: int in CLOUDS.size():
		var from: Rect2 = CLOUDS[i][0]
		var at: Vector2 = CLOUDS[i][1]
		var half: Vector2 = CLOUDS[i][2] * 0.5
		_hang(card(Vector4(at.x - half.x, at.x + half.x, at.y - half.y, at.y + half.y), SKY_Z + 5.0 + i, wear("cloud%d" % i, "card", -36 + i,
			{"paint": tex("clouds"), "sail": 9.0, "strength": 0.86, "part": Vector4(from.position.x, from.position.y, from.size.x, from.size.y)})))
	card(Vector4(-60.0, 130.0, -9.0, 14.0), -150.0, wear("peaks", "card", -28, {"paint": tex("peaks")}))
	card(Vector4(-18.0, 98.0, -15.0, 9.0), -45.0, wear("valley", "card", -24, {"paint": tex("valley")}))
	_hang(card(GLADE, -44.9, wear("glade", "glade", -23, {"grain": tex("grain"), "strength": 0.55, "lean": 0.05})))
	card(Vector4(-24.0, 96.0, -14.0, 5.5), -26.0, wear("mist", "mist", -20, {"dense": 0.42, "low": Vector3(0.30, 0.37, 0.36), "high": Vector3(0.55, 0.61, 0.57), "pace": 0.022}))
	# 雨：直直地落，远的一层在屋后头，近的一层在人前头，都很稀
	var cold: Dictionary = {"cold": Vector3(0.62, 0.70, 0.69), "warm": Vector3(0.62, 0.70, 0.69), "lean": 0.02}
	card(Vector4(-14.0, 90.0, -8.0, 22.0), -9.0, wear("rain_far", "rain", -8, {"size": 0.85, "strong": 0.15}.merged(cold)))
	card(Vector4(-14.0, 90.0, -8.0, 18.0), 4.0, wear("rain_near", "rain", 40, {"size": 1.5, "strong": 0.12, "sparse": 0.80}.merged(cold)))


func _hang(i: MeshInstance3D) -> void:
	_with_cam[i] = i.position.x


func _process(delta: float) -> void:
	super(delta)
	var c: Camera3D = get_viewport().get_camera_3d()
	if c == null:
		return
	for i: Node3D in _with_cam:
		i.position.x = c.global_position.x + _with_cam[i]
	skin["ground"].set_shader_parameter("sky_x", c.global_position.x)
