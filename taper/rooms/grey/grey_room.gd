extends "res://rooms/room.gd"
## 灰模房：一段平地试招，三级台子试跳和落地，一个木桩。黑剪影加雾，没有别的颜色。
## 最高那级台子是看景的地方：站上去镜头拉远。

const POST_AT: Vector2 = Vector2(3.0, 0.0)
const STEP_RISE: float = 1.2         ## 一级多高。人原地跳能到 1.80 米，一级一级刚好上得去


func _init() -> void:
	title = "灰模房"
	practice = true
	left = -15.0
	right = 27.0
	spawn = Vector2(0.0, 0.0)


func build() -> void:
	solid(Rect2(left - 12.0, -8.0, right - left + 24.0, 8.0), -26.0, 1.6)
	for i: int in 3:
		solid(Rect2(12.0 + i * 3.4, 0.0, 3.4 if i < 2 else 5.2, STEP_RISE * (i + 1)), -4.0)
	# 两头立起实墙，不让人撞上看不见的墙
	solid(Rect2(left - 12.0, 0.0, 12.6, 24.0), -7.0, 1.6)
	solid(Rect2(right - 0.6, 0.0, 12.6, 24.0), -7.0, 1.6)
	sights.append(Rect2(18.8, STEP_RISE * 3 - 0.1, 7.6, 6.0))
	backdrop()


func populate() -> void:
	put(preload("res://foes/post.gd").new(), POST_AT)
