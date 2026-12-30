extends "res://rooms/room.gd"
## 打濡墨鹤的灰模房：一段平地，中间一座残亭，大小照旧版残亭能打的那一段。黑剪影加雾。
## 亭子两边都留了退路，不然人被挤在鹤和墙中间，鹤那儿就只剩连踢这一招够得着他。

func _init() -> void:
	title = "打鹤的灰模房"
	left = -9.4
	right = 9.4
	spawn = Vector2(-7.9, 0.0)
	airs = [[-99.0, "open"], [-4.6, "eaves"], [4.9, "open"]]


func build() -> void:
	solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0), -26.0, 1.6)
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0), -7.0, 1.6)
	solid(Rect2(right - 0.4, 0.0, 14.4, 24.0), -7.0, 1.6)
	add_child(preload("res://rooms/crane/ruin.gd").new())
	backdrop()


func populate() -> void:
	var crane: Node3D = preload("res://foes/crane/crane.gd").new()
	put(crane, Vector2(1.99, 0.0))
