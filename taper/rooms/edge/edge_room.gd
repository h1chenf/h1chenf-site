extends "res://rooms/film/film_room.gd"
## 崖边路和下崖的台阶（试验）：第一章出了寨门到崖脚那一段，两个画面接在一起。第一章自己的在 rooms/village/，一行没动。
## 飞宇没开口就不放怪。x = 第一章的 x 减 106，y = 第一章的 y 减 2.33。台阶的长短、高低、几级跟第一章一样。
## 样子在 edge_set.gd。镜头：崖边路是平时那一档；走过灯退一档，对岸的灰崖这时候才进画面；下台阶镜头钉住，人往画面底下走。

const Edge: GDScript = preload("res://rooms/edge/edge_set.gd")
const Slope: GDScript = preload("res://rooms/outdoors.gd")
const ROAD: PackedVector2Array = [Vector2(-28.0, 0.0), Vector2(4.6, 0.0), Vector2(9.4, -3.2), Vector2(30.0, -3.2)]

var way: Slope                       ## 坡的碰撞是它算的（引擎在坡上会漏算，见 rooms/outdoors.gd）


func _init() -> void:
	super()
	title = "崖边路（试验）"
	left = -13.2
	right = 18.0
	floor_min = -3.2
	spawn = Vector2(-9.0, 0.0)
	sights = []
	frames = [
		{"name": "崖边路", "from": -99.0, "to": 1.2, "x": -3.8, "view": 10.5, "y": 0.0},
		{"name": "下崖的台阶", "from": 1.2, "to": 99.0, "x": 5.5, "view": 14.0, "y": 0.0},
	]
	stops = [[0, -5.4], [0, 3.4], [0, 8.0]]


func _floor() -> void:
	way = Slope.new()
	way.name = "坡"
	add_child(way)
	way.ground(ROAD)
	grade = way.grade
	way.solid(Rect2(left - 14.0, 0.0, 14.4, 24.0))
	way.solid(Rect2(11.2, -4.0, 14.0, 24.0))          # 底下就到水边，再往右是崖脚那间


func height(x: float) -> float:
	return way.height(x)


func _new_stage() -> Node3D:
	return Edge.new()
