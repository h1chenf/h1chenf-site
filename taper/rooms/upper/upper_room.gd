extends "res://rooms/outdoors.gd"
## 上半村那条岔路：晒坪、风雨廊桥，在低街后头高出六七米的地方。两处石阶下到街上。原点在晒坪左头。

const ROAD: PackedVector2Array = [Vector2(-0.3, 0), Vector2(27.6, 0), Vector2(29.5, 1.2), Vector2(75, 1.2)]


func _init() -> void:
	title = "晒坪、风雨廊桥"
	origin = Vector3(16.0, 6.0, World.UPPER)
	left = -7.0
	right = 73.4
	spawn = Vector2(20.9, 0.0)
	places = [[-99.0, "晒坪"], [29.0, "风雨廊桥"]]
	airs = [[-99.0, "boards"], [29.0, "deck"]]
	ways = [{"to": "village", "x": 20.9, "key": "down"}, {"to": "village", "x": 59.9, "key": "down"}]
	hint = ["有石阶的地方按 {down}，下到街上"]


func build() -> void:
	lay_world()
	ground(ROAD)
	pave(ROAD.slice(0, 3), 0.3)
	pave(ROAD.slice(2), 0.5)
	stop(0.0, -1)                        # 左头横着一户人家的院墙
	stop(73.0, 1)                        # 桥头的门关着
