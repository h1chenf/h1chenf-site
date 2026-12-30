extends "res://rooms/outdoors.gd"
## 崖脚：从崖边路下来的台阶，一片塌下来的石头，三截残墙，一盏灯。往右进残亭。落壁影贴在头一截墙上。

const Waver: GDScript = preload("res://foes/waver/waver.gd")
const ROAD: PackedVector2Array = [Vector2(100, 2.33), Vector2(110.6, 2.33), Vector2(115.4, -0.87), Vector2(162, -0.87)]


func _init() -> void:
	title = "崖脚"
	left = 108.5
	right = 152.0
	floor_min = -0.87
	spawn = Vector2(117.0, -0.87)
	places = [[-99.0, "崖脚"]]
	airs = [[-99.0, "open"]]
	hint = ["残墙上挥手的影子会淌下来拦路", "它袖口亮金就 {parry} 架住，跟着 {attack} 还手", "也可以迎着金光 {dodge} 穿过去", "灯跟前按 {use}，点灯、歇脚"]
	ways = [{"to": "village", "x": 111.8, "dir": -1}, {"to": "pavilion", "x": 152.3, "dir": 1}]


func build() -> void:
	lay_world()
	road(ROAD)


func populate() -> void:
	var w: Waver = Waver.new()
	w.wall = Vector3(136.75, -0.87, -3.35)       # 第一截残墙，窗洞右边那一整块
	w.left = 116.0
	w.right = 147.0                              # 再往右留给进残亭的口子：在那边挨它一下，也不会退出这间房
	put(w, Vector2(w.wall.x, -0.87))
