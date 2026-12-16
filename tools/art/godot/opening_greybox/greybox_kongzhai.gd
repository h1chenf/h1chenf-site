extends Node2D
## 灰盒（12-16）：崖边路在塌方前顺台阶下到崖脚，接一段「空寨坡」入口和落壁影贴着的那面残墙。
## 全是平涂灰块占位，之后换 3D 转像素。明度按 08 §2.1：
##   中景（主角身后）V 2.5–4.8、饱和度 ≤18%；可踩地面本体 V 1.2–2.8，顶边湿光 V 4.5–6.2。
## 落壁影本身（墙上的薄影、湿痕、墨）在 luobiying.gd 里画。

const Level: GDScript = preload("res://level.gd")
const Palette: GDScript = preload("res://palette.gd")

const C_CLIFF: Color = Color(0.205, 0.215, 0.235)      # V≈2.4 山体：接住塌方长图右边的断口
const C_CLIFF_EDGE: Color = Color(0.25, 0.26, 0.28)
const C_HILL: Color = Color(0.265, 0.28, 0.30)         # V≈3.0 空寨坡
const C_HILL_EDGE: Color = Color(0.31, 0.325, 0.34)
const C_HOUSE: Color = Color(0.225, 0.235, 0.25)       # V≈2.5 坡上没人住的空屋
const C_HOUSE_HOLE: Color = Color(0.175, 0.18, 0.195)  # 门洞、破窗
const C_WALL: Color = Color(0.335, 0.345, 0.355)       # V≈3.6 落壁影那面残墙（压暗、低饱和，不发黄）
const C_WALL_TOP: Color = Color(0.40, 0.41, 0.42)      # 墙头吃一点雨光
const C_WALL_SEAM: Color = Color(0.31, 0.32, 0.33)     # 砌缝（墙内反差 ΔV≤1.5）
const C_STEP: Color = Color(0.15, 0.16, 0.175)         # 台阶本体 V≈1.75
const C_STEP_TOP: Color = Color(0.36, 0.38, 0.40)      # 台阶踏面边

## 落壁影那面墙的外轮廓（世界坐标）：左高右塌，右上角塌出一个台阶状缺口（照 c002 #6）
const WALL_POLY: Array[Vector2] = [
	Vector2(3950, 330), Vector2(3950, 262), Vector2(3974, 259), Vector2(4006, 261), Vector2(4040, 258),
	Vector2(4078, 260), Vector2(4090, 260), Vector2(4090, 272), Vector2(4112, 272), Vector2(4112, 283),
	Vector2(4128, 283), Vector2(4136, 292), Vector2(4150, 300), Vector2(4156, 330),
]


func _draw() -> void:
	_cliff()
	_hill()
	_houses()
	_wall()
	_ground()
	_stairs()
	_end_cap()


func _poly(pts: Array, col: Color) -> void:
	var a: PackedVector2Array = PackedVector2Array()
	for p: Vector2 in pts:
		a.append(p.round())
	draw_colored_polygon(a, col)


## 塌方右边是山体：盖住长图在 x=3694 的竖直断口，也让"直走过不去"一眼看懂。
func _cliff() -> void:
	_poly([Vector2(3684, -140), Vector2(3740, -150), Vector2(3800, -120), Vector2(3846, -40), Vector2(3880, 60),
		Vector2(3902, 160), Vector2(3916, 250), Vector2(3922, 331), Vector2(3684, 331), Vector2(3690, 200),
		Vector2(3682, 90), Vector2(3690, -20)], C_CLIFF)
	# 迎光的一条棱，压低反差
	for p: Array in [[Vector2(3800, -120), Vector2(3846, -40)], [Vector2(3846, -40), Vector2(3880, 60)], [Vector2(3880, 60), Vector2(3902, 160)]]:
		draw_line(p[0], p[1], C_CLIFF_EDGE, 1.0)


func _hill() -> void:
	var top: Array[Vector2] = [Vector2(3900, 150), Vector2(3960, 118), Vector2(4040, 100), Vector2(4130, 84),
		Vector2(4250, 58), Vector2(4380, 36), Vector2(4520, 16), Vector2(4660, -6), Vector2(4820, -20)]
	var pts: Array = top.duplicate()
	pts.append(Vector2(4820, 331))
	pts.append(Vector2(3900, 331))
	_poly(pts, C_HILL)
	for i: int in range(top.size() - 1):
		draw_line(top[i].round(), top[i + 1].round(), C_HILL_EDGE, 1.0)


## 坡上的空屋：吊脚屋的大轮廓，没灯、门洞黑着（空寨）。
func _houses() -> void:
	for h: Array in [[4196.0, 72.0, 46.0, 38.0], [4420.0, 30.0, 54.0, 42.0], [4600.0, 2.0, 44.0, 36.0]]:
		var x: float = h[0]
		var base: float = h[1]
		var w: float = h[2]
		var ht: float = h[3]
		# 吊脚：几根细柱插进坡里
		for k: int in range(4):
			var lx: float = x + 4.0 + k * (w - 8.0) / 3.0
			draw_rect(Rect2(roundf(lx), base - 2.0, 2, 14), C_HOUSE)
		_poly([Vector2(x, base), Vector2(x, base - ht), Vector2(x + w, base - ht), Vector2(x + w, base)], C_HOUSE)
		# 歪掉的屋顶，一角塌了
		_poly([Vector2(x - 6, base - ht), Vector2(x + w * 0.45, base - ht - 15), Vector2(x + w + 6, base - ht + 1),
			Vector2(x + w * 0.7, base - ht + 3), Vector2(x + w * 0.62, base - ht - 2)], C_HOUSE)
		draw_rect(Rect2(roundf(x + w * 0.2), base - 16.0, 8, 16), C_HOUSE_HOLE)
		draw_rect(Rect2(roundf(x + w * 0.6), base - ht + 9.0, 7, 6), C_HOUSE_HOLE)


func _wall() -> void:
	_poly(WALL_POLY, C_WALL)
	# 砌缝：几道很淡的横缝，低反差
	for y: int in [272, 286, 300, 314]:
		var x0: float = 3952.0
		var x1: float = 4134.0 if y > 290 else (4088.0 if y < 280 else 4110.0)
		draw_line(Vector2(x0, y), Vector2(x1, y), C_WALL_SEAM, 1.0)
	# 墙头一线雨光
	for i: int in range(WALL_POLY.size() - 3):
		var a: Vector2 = WALL_POLY[i + 1]
		var b: Vector2 = WALL_POLY[i + 2]
		if a.y < 300.0 and b.y < 300.0 and absf(a.y - b.y) < 6.0:
			draw_line(a, b, C_WALL_TOP, 1.0)
	# 墙根苔
	draw_rect(Rect2(3950, 326, 206, 4), Palette.c("moss_dark"))
	draw_rect(Rect2(3962, 323, 22, 3), Palette.c("moss_dark"))
	draw_rect(Rect2(4100, 324, 30, 2), Palette.c("moss_dark"))


## 崖脚的路：本体压暗，顶边一条湿光线界定脚底。
func _ground() -> void:
	draw_rect(Rect2(Level.STAIR_BOT.x - 10.0, Level.LOW_G, 4900.0 - Level.STAIR_BOT.x, 70.0), Palette.c("ground_stone"))
	draw_rect(Rect2(Level.STAIR_BOT.x - 10.0, Level.LOW_G, 4900.0 - Level.STAIR_BOT.x, 1.0), Palette.c("ground_wet_edge"))
	# 墙根的水洼（落壁影滴下去的地方），只比地面亮一点
	draw_rect(Rect2(Level.WALL_X - 26.0, Level.LOW_G + 2.0, 52.0, 1.0), Color(0.30, 0.32, 0.34))


## 下崖台阶：贴着崖边路的挡土墙往下，塌方前往下拐。
func _stairs() -> void:
	var n: int = Level.STAIR_STEPS
	var run: float = (Level.STAIR_BOT.x - Level.STAIR_TOP.x) / float(n)
	var rise: float = (Level.STAIR_BOT.y - Level.STAIR_TOP.y) / float(n)
	for i: int in range(n):
		var x0: float = roundf(Level.STAIR_TOP.x + run * i)
		var x1: float = roundf(Level.STAIR_TOP.x + run * (i + 1))
		var y: float = roundf(Level.STAIR_TOP.y + rise * (i + 1))
		draw_rect(Rect2(x0, y, x1 - x0, Level.LOW_G + 8.0 - y), C_STEP)
		draw_rect(Rect2(x0, y, x1 - x0, 1), C_STEP_TOP)
	# 台阶口一截矮栏，提示这里能下去
	draw_rect(Rect2(Level.STAIR_TOP.x - 4.0, Level.STAIR_TOP.y - 9.0, 3, 9), C_STEP)
	draw_rect(Rect2(Level.STAIR_TOP.x - 4.0, Level.STAIR_TOP.y - 9.0, 3, 1), C_STEP_TOP)


## 灰盒尽头：一堵山体收住，往前是空寨坡，待做。
func _end_cap() -> void:
	_poly([Vector2(Level.END_X - 8, 331), Vector2(Level.END_X - 2, 240), Vector2(Level.END_X + 10, 120),
		Vector2(Level.END_X + 30, -40), Vector2(4900, -60), Vector2(4900, 331)], C_CLIFF)
