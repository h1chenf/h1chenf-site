extends "res://rooms/film/film_room.gd"
## 崖脚（试验）：第一章断墙走到灯那一段，照“一间房至少是一幅画”搭的头一间，也是头一间用“画框”运镜的。第一章自己的崖脚在 rooms/cliff/，一行没动。
## 飞宇没开口就不放怪。x = 第一章的 x 减 142；路是平的，灯、能贴影子的那面墙都在第一章原来的位置上。
## 样子在 foot_set.gd，镜头怎么走看 frames 和 camera/follow_cam.gd。

const Foot: GDScript = preload("res://rooms/foot/foot_set.gd")


func _init() -> void:
	super()
	title = "崖脚（试验）"
	left = -16.74
	right = 17.4
	spawn = Vector2(-13.0, 0.0)
	sights = []
	airs = [[-99.0, "shore"]]
	flames = [7.5]
	# 三个停得住的画面。人在里头走，镜头不动；走出去了才横着移到下一个
	frames = [
		{"name": "远看断墙和灯", "from": -99.0, "to": -7.0, "x": -4.3, "view": 14.0},
		{"name": "墙脚", "from": -7.0, "to": 2.6, "x": -0.8, "view": 10.5},
		{"name": "灯", "from": 2.6, "to": 99.0, "x": 4.8, "view": 14.0},
	]
	hush = {"from": 5.0, "to": 8.4, "x": 6.9, "views": [10.5, 7.875]}
	stops = [[0, -13.0], [0, -3.0], [0, 5.2]]


func _new_stage() -> Node3D:
	return Foot.new()
