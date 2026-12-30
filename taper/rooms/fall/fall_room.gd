extends "res://rooms/film/film_room.gd"
## 塌石（试验）：第一章上路的尽头，过了残亭，山塌下来把路堵死了。残亭在 rooms/film/，这里只搭它右边这一屏。
## 飞宇没开口就不放怪。x = 第一章的 x 减 186，y = 第一章的 y 加 0.87。
## 样子在 fall_set.gd。镜头钉住不动：他从左边走进来，走到车跟前没路了，站住了，镜头不停，再往右让一米半才停在石头上。

const Fall: GDScript = preload("res://rooms/fall/fall_set.gd")


func _init() -> void:
	super()
	title = "塌石（试验）"
	left = -9.2
	right = 11.1
	spawn = Vector2(-8.0, 0.0)
	sights = []
	frames = [{"name": "塌石", "from": -99.0, "to": -1.4, "x": 0.2, "view": 10.5}, {"name": "没路了", "from": -1.4, "to": 99.0, "x": 1.7, "view": 10.5}]
	stops = [[0, -3.4], [0, -0.3]]


## 走到车跟前就过不去了，再往右是石头。
func _floor() -> void:
	solid(Rect2(left - 14.0, -8.0, 46.8, 8.0))
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0))
	solid(Rect2(0.15, 0.0, 22.75, 24.0))


func _new_stage() -> Node3D:
	return Fall.new()
