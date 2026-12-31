extends "res://rooms/film/film_room.gd"
## 崖脚前一间（试验）：下完崖边的石阶，到断墙和灯那间之前。第一章自己的在 rooms/cliff/，一行没动。
## 飞宇没开口就不放怪。x = 第一章的 x 减 119，y = 第一章的 y 加 0.87。
## 样子在 shore_set.gd。镜头就一个画面，钉住不动。往左回台阶那间，往右从石头跟前走出画，就是断墙那间。

const Shore: GDScript = preload("res://rooms/shore/shore_set.gd")


func _init() -> void:
	super()
	title = "崖脚前一间（试验）"
	left = -10.5
	right = 9.634                            # 正好到画面右边为止：再宽，他走到最右头时镜头会跟着挪半米
	line = [Vector2(-28.0, 3.2), Vector2(-8.4, 3.2), Vector2(-3.6, 0.0), Vector2(30.0, 0.0)]         # 左头接着上石阶，跟崖边路那间是同一段台阶
	ends = Vector2(-3.4, 9.5)                # 能走的就是画面里这一段：第一章里往左 x -2.8、往右 x 9.2 就换房间了
	spawn = Vector2(-2.0, 0.0)
	sights = []
	airs = [[-99.0, "shore"]]
	flames = []
	frames = [{"name": "崖脚", "from": -99.0, "to": 99.0, "x": 0.3, "view": 10.5}]
	stops = [[0, -0.4], [0, 4.6]]


func _new_stage() -> Node3D:
	return Shore.new()
