extends Node2D
## 灰盒级占位背景（Stage 1 Blockout：纯色块），只为在两种光环境下测角色可读性。
## 明度全部取自 docs/08 第 2.1 节 / 第 7.3 节色板，不是场景美术。
##   alley = 寄居巷雨夜战斗区   shop = 灯芯修锁铺（暖灯）

const Pal: GDScript = preload("res://palette.gd")
const W: int = 640
const H: int = 360
const GROUND_Y: int = 300   # 可踩地面顶边（湿润反光线所在行）

var scene: String = "alley"


func set_scene(s: String) -> void:
	scene = s
	queue_redraw()


func _draw() -> void:
	if scene == "shop":
		_draw_shop()
	else:
		_draw_alley()


func _rect(x: int, y: int, w: int, h: int, c: Color) -> void:
	draw_rect(Rect2(x, y, w, h), c)


func _poly(pts: PackedVector2Array, c: Color) -> void:
	draw_colored_polygon(pts, c)


func _draw_alley() -> void:
	# 远景雨雾托底 V≈4.4
	_rect(0, 0, W, H, Pal.c("rain_mist_bg"))
	# 远景山脊 V≈2.6（08: 1.8–3.5）
	var ridge: Color = Color(0.27, 0.29, 0.32)
	_poly(PackedVector2Array([Vector2(0, 190), Vector2(120, 168), Vector2(260, 182), Vector2(400, 160),
		Vector2(560, 176), Vector2(640, 166), Vector2(640, 300), Vector2(0, 300)]), ridge)
	# 白塔（唯一突破上限的远景地标 V≈7.7）+ 塔顶一点静火
	_rect(500, 36, 10, 140, Pal.c("white_tower"))
	_rect(498, 34, 14, 4, Pal.c("white_tower"))
	_rect(504, 31, 2, 2, Pal.c("peak_flame"))
	# 中景歪斜吊脚木屋 V≈2.8，人物正后方保持平、清
	var wall: Color = Pal.c("alley_mid_wall")
	var roof: Color = Color(0.20, 0.215, 0.24)
	_poly(PackedVector2Array([Vector2(20, 130), Vector2(118, 120), Vector2(124, 300), Vector2(26, 300)]), wall)
	_poly(PackedVector2Array([Vector2(8, 132), Vector2(70, 104), Vector2(134, 118)]), roof)
	_poly(PackedVector2Array([Vector2(540, 112), Vector2(630, 120), Vector2(628, 300), Vector2(534, 300)]), wall)
	_poly(PackedVector2Array([Vector2(528, 114), Vector2(590, 90), Vector2(640, 108), Vector2(640, 122)]), roof)
	# 吊脚木桩（落地可信）
	for x: int in [34, 64, 100, 548, 584, 616]:
		_rect(x, 270, 4, 30, roof)
	# 远处昏黄门灯（点缀，极小面积）
	_rect(90, 210, 2, 3, Color(0.78, 0.62, 0.36))
	# 可踩地面：本体 V≈1.2，顶边 1px 湿润反光线 V≈5
	_rect(0, GROUND_Y, W, H - GROUND_Y, Pal.c("ground_stone"))
	_rect(0, GROUND_Y, W, 1, Pal.c("ground_wet_edge"))
	# 墙根青苔 / 接触暗带
	_rect(20, GROUND_Y - 3, 106, 3, Pal.c("moss_dark"))
	_rect(532, GROUND_Y - 3, 98, 3, Pal.c("moss_dark"))
	# 前景压边暗角 V≈0.35，只在四角
	_poly(PackedVector2Array([Vector2(0, 0), Vector2(70, 0), Vector2(30, 40), Vector2(0, 90)]), Pal.c("fg_frame"))
	_poly(PackedVector2Array([Vector2(640, 0), Vector2(560, 0), Vector2(610, 30), Vector2(640, 80)]), Pal.c("fg_frame"))
	_poly(PackedVector2Array([Vector2(0, 360), Vector2(0, 320), Vector2(40, 340), Vector2(90, 360)]), Pal.c("fg_frame"))


func _draw_shop() -> void:
	# 土墙 V≈3.6（08: 土墙 4.0–5.5 指灯下区域；油灯辐射区 4.5–6.8）
	_rect(0, 0, W, H, Pal.c("shop_plaster"))
	# 油灯辐射：分 3 阶色带（不做平滑渐变，像素下保持干净）
	var lamp: Vector2 = Vector2(530, 236)
	var bands: Array[Array] = [
		[230.0, Color(0.42, 0.37, 0.30)],
		[150.0, Color(0.49, 0.43, 0.34)],
		[80.0, Color(0.56, 0.49, 0.38)],
	]
	for b: Array in bands:
		draw_circle(lamp, float(b[0]), b[1], true, -1.0, false)
	# 深色老木：天花梁、两侧立柱
	var wood: Color = Pal.c("shop_wood")
	_rect(0, 0, W, 22, wood)
	_rect(0, 0, 18, H, wood)
	_rect(622, 0, 18, H, wood)
	# 右侧半开窄窗（窗外一丝冷雨蓝）
	_rect(586, 70, 26, 120, wood)
	_rect(590, 74, 18, 112, Color(0.22, 0.26, 0.31))
	# 修锁台 + 油灯（灯焰是本画面唯一的极亮配额）
	_rect(490, 250, 90, 8, wood)
	_rect(496, 258, 6, 42, wood)
	_rect(568, 258, 6, 42, wood)
	_rect(526, 238, 9, 12, Color(0.52, 0.40, 0.20))   # 黄铜灯身
	_rect(529, 232, 3, 5, Pal.c("shop_lamp_glow"))
	_rect(530, 230, 1, 2, Pal.c("peak_flame"))
	# 地面：木地板本体 + 顶边暖色反光线
	_rect(0, GROUND_Y, W, H - GROUND_Y, wood)
	_rect(0, GROUND_Y, W, 1, Color(0.50, 0.42, 0.32))
