extends "res://rooms/outdoors.gd"
## 残亭，第一章收尾的地方，濡墨鹤在亭子里。亭子和鹤照打鹤的灰模房原样搬来，两头接着真的地：左边是崖脚，右边往后是空寨坡，还没搭。
## 原点在亭子正中。


func _init() -> void:
	title = "残亭"
	origin = Vector3(170.7, -0.87, 0.0)
	left = -19.0
	right = 21.0
	spawn = Vector2(-7.9, 0.0)
	places = [[-99.0, "残亭"]]
	airs = [[-99.0, "open"], [-4.6, "eaves"], [4.9, "open"]]
	ways = [{"to": "cliff", "x": -19.3, "dir": -1}]


func build() -> void:
	lay_world()
	road([Vector2(-30, 0), Vector2(30, 0)])
	add_child(preload("res://rooms/crane/ruin.gd").new())
	stop(15.4, 1)                        # 路给落石埋了，后头是空寨坡，以后接着往下搭


func populate() -> void:
	put(preload("res://foes/crane/crane.gd").new(), Vector2(1.99, 0.0))
