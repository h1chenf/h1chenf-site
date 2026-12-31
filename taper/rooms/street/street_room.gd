extends "res://rooms/film/film_room.gd"
## 修锁铺外头（试验）：第一章开头那一段街，换成残石古亭那套光和料子，看第一章能不能照着换。第一章自己的房间在 rooms/village/，一行没动。
## 单独一间，从“修锁铺外头试验房.bat”进。里头没有怪，用户没开口就不放。
##
## 走路、跳、打的地方跟第一章一样：一整条平路，左右、高低用的是第一章的数，只截了 x 从 -12 到 32 这一段，两头各立一堵看不见的墙。
## 换材质、渲染开关、量帧都是残石古亭那间现成的（rooms/film/），这里只写这条街自己的：多长、从哪儿出来、哪儿看景。样子在 street_set.gd。

const Street: GDScript = preload("res://rooms/street/street_set.gd")


func _init() -> void:
	super()
	title = "修锁铺外头（试验）"
	left = -12.0
	right = 32.0
	spawn = Vector2(10.4, 0.0)           # 修锁铺窗下，第一章就从这儿翻窗出来
	sights = [Rect2(2.0, -1.0, 14.0, 6.0)]           # 整座修锁铺都在里头
	airs = [[-99.0, "street"]]
	flames = []
	stops = [[2, 10.4], [0, 10.4], [1, 10.4], [0, -9.0], [0, 18.0], [0, 24.0], [0, 30.0]]


func _new_stage() -> Node3D:
	return Street.new()
