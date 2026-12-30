extends "res://rooms/outdoors.gd"
## 第一章的头一段，坡地村落的低街：出城门洞、修锁铺窗下、寄居巷、村街、崖边路，一口气走到下崖的台阶。
## 长短、高低照旧试玩版。村里没有怪（docs/06）。往左是关死的门洞，往右下台阶到崖脚；两处石阶上到晒坪、风雨廊桥，绕过去还回到街上。

const ROAD: PackedVector2Array = [Vector2(-52, 0), Vector2(50.6, 0), Vector2(52.9, 1.34), Vector2(76.9, 1.34), Vector2(78.3, 2.33),
	Vector2(110.6, 2.33), Vector2(115.4, -0.87), Vector2(200, -0.87)]          ## 人只走到 112，往右是给见塔那一下看的


func _init() -> void:
	title = "坡地村落"
	left = -41.0
	right = 117.0
	floor_min = -0.87
	spawn = Vector2(10.4, 0.0)               # 修锁铺那扇亮着的窗下
	places = [[-99.0, "出城门洞"], [0.0, "修锁铺窗下"], [13.4, "寄居巷"], [48.9, "村街"], [86.4, "崖边路"]]
	vista = Rect2(90.0, 1.8, 20.6, 12.0)                     # 出村见塔（docs/02 开场第三段）
	ways = [{"to": "cliff", "x": 112.6, "dir": 1}, {"to": "upper", "x": 36.9, "key": "up"}, {"to": "upper", "x": 75.9, "key": "up"},
		{"to": "shop", "x": 10.1, "key": "up", "at": Vector2(3.5, 0.0), "face": -1}]
	hint = ["往右走到头，自己换到下一间", "有石阶的地方按 {up}，上到晒坪、风雨廊桥", "亮着的窗下按 {up}，翻回修锁铺", "路边的灯跟前按 {use}，点灯、歇脚"]


func build() -> void:
	lay_world()
	road(ROAD)
	stop(-38.2, -1)                      # 城门关死了
