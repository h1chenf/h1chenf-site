extends Node2D
## 开场灰盒的可玩层：地面、碰撞、占位建筑和 NPC 色块。
## 路线（世界像素，34px ≈ 1 米）：
##   修锁铺 40–300 → 寄居巷 300–1340 → 坡地村落 1340–2700 → 出村栈道 2700–3840
## 明度按 docs/08 §2.1：主角正后方的立面 2.5–4.8、内部反差低；地面本体 1.2 + 顶边湿润反光线；
## 背景装饰不画顶边高光（§5.1），能踩的才有那条亮线。
## 全是 Stage 1 色块，建筑造型只交代体量和节奏，不代表定稿。

const Pal: GDScript = preload("res://palette.gd")

const WALL: Color = Color(0.24, 0.26, 0.29)        # V≈2.8 前排立面
const WALL_UP: Color = Color(0.265, 0.285, 0.315)  # 悬挑上层略亮
const POST: Color = Color(0.205, 0.22, 0.245)      # 柱、枋
const ROOF: Color = Color(0.185, 0.20, 0.225)      # 青瓦
const BACK: Color = Color(0.30, 0.325, 0.36)       # V≈3.3 后排屋（更远、更灰）
const BACK_ROOF: Color = Color(0.27, 0.295, 0.33)
const LATTICE: Color = Color(0.19, 0.205, 0.23)    # 暗窗
const WARM_WIN: Color = Color(0.70, 0.56, 0.34)    # 亮着的窗（少量）
const LANTERN: Color = Color(0.62, 0.62, 0.60)     # 没点的送行白灯笼
const INDIGO: Color = Color(0.25, 0.31, 0.42)      # NPC 淡靛蓝 / 蓝靛布
const HEMP: Color = Color(0.50, 0.47, 0.40)        # NPC 麻色
const STONE: Color = Color(0.15, 0.16, 0.18)       # 石墩、挡墙
const PLANK: Color = Color(0.17, 0.165, 0.16)      # 栈道木板

const SHOP: Rect2 = Rect2(40, 212, 252, 88)        # 修锁铺室内（地面 y=300，净高约 2.6 米）
const WINDOW_X: float = 292.0                      # 右墙内皮；窗洞 y 222–270
const SHOP_OUT_X: float = 314.0                    # 翻窗后的落脚点
const ALLEY_Y: float = 316.0
const TITLE_X: float = 3080.0                      # 走到这里亮题
const END_X: float = 3840.0

## 地面折线：(x, y)。相邻两点 y 不同 = 台阶（画成 4px 一级，碰撞是斜面，误差 ≤2px）。
const GROUND: Array[Vector2] = [
	Vector2(300, 316), Vector2(640, 316), Vector2(676, 340), Vector2(980, 340), Vector2(1016, 316),
	Vector2(1700, 316), Vector2(1772, 268), Vector2(2130, 268),
]
const GROUND_B: Array[Vector2] = [
	Vector2(2260, 268), Vector2(2440, 268), Vector2(2512, 220), Vector2(2700, 220), Vector2(2724, 236), Vector2(2760, 236),
]
const GROUND_C: Array[Vector2] = [Vector2(3500, 236), Vector2(3900, 236)]
const BRIDGE: Rect2 = Rect2(2130, 268, 130, 6)        # 风雨廊桥桥面
const BOARDWALK: Rect2 = Rect2(2760, 236, 740, 5)     # 出村栈道
const AWNING: Rect2 = Rect2(790, 284, 64, 3)          # 单向平台示例：窄斜雨棚

var _body: StaticBody2D


func _ready() -> void:
	_body = StaticBody2D.new()
	_body.collision_layer = 1
	add_child(_body)
	for g: Array[Vector2] in [GROUND, GROUND_B, GROUND_C]:
		for i: int in range(g.size() - 1):
			_solid_poly(PackedVector2Array([g[i], g[i + 1], g[i + 1] + Vector2(0, 260), g[i] + Vector2(0, 260)]))
	_solid(BRIDGE)
	_solid(BOARDWALK)
	_solid(Rect2(30, 300, 270, 276))                  # 铺子地板 + 台基
	_solid(Rect2(30, 150, 10, 150))                   # 左墙
	_solid(Rect2(30, 204, 270, 8))                    # 天花
	_solid(Rect2(WINDOW_X, 150, 8, 166))              # 右墙（翻窗是演出，不靠物理钻）
	_solid(Rect2(END_X, 60, 60, 176))                 # 尽头塌方
	_solid(Rect2(-20, 0, 50, 400))
	_one_way(AWNING)


func _solid(r: Rect2) -> void:
	var s: RectangleShape2D = RectangleShape2D.new()
	s.size = r.size
	var cs: CollisionShape2D = CollisionShape2D.new()
	cs.shape = s
	cs.position = r.get_center()
	_body.add_child(cs)


func _solid_poly(pts: PackedVector2Array) -> void:
	var cp: CollisionPolygon2D = CollisionPolygon2D.new()
	cp.polygon = pts
	_body.add_child(cp)


func _one_way(r: Rect2) -> void:
	var s: RectangleShape2D = RectangleShape2D.new()
	s.size = r.size
	var cs: CollisionShape2D = CollisionShape2D.new()
	cs.shape = s
	cs.position = r.get_center()
	cs.one_way_collision = true
	_body.add_child(cs)


# ---------------------------------------------------------------- 画 ----

func _r(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(x, y, w, h), c)


func _draw() -> void:
	_house(-130, 316, 150, 20, 2, WALL, ROOF)       # 铺子左邻，挡住画面左缘
	_draw_alley_houses()
	_draw_village()
	_draw_road_dressing()
	_draw_shop()
	_draw_ground()


func _draw_ground() -> void:
	var body: Color = Pal.c("ground_stone")
	var wet: Color = Pal.c("ground_wet_edge")
	for g: Array[Vector2] in [GROUND, GROUND_B, GROUND_C]:
		for i: int in range(g.size() - 1):
			var a: Vector2 = g[i]
			var b: Vector2 = g[i + 1]
			if is_equal_approx(a.y, b.y):
				_r(a.x, a.y, b.x - a.x, 300, body)
				_r(a.x, a.y, b.x - a.x, 1, wet)
				# 石板大缝：成组、稀疏，只在本体里压一点暗线
				var x: float = a.x + 14.0
				while x < b.x - 8.0:
					_r(x, a.y + 2, 1, 7, body.darkened(0.3))
					x += 23.0 + fmod(x * 0.37, 19.0)
			else:
				var n: int = int(absf(b.y - a.y) / 4.0)
				var sw: float = (b.x - a.x) / float(n)
				for k: int in range(n):
					# 每级台阶的顶面取斜面在这一级中点的高度
					var top: float = a.y + (b.y - a.y) * (float(k) + 0.5) / float(n)
					_r(roundf(a.x + sw * float(k)), roundf(top), ceilf(sw), 300, body)
					_r(roundf(a.x + sw * float(k)), roundf(top), ceilf(sw), 1, wet)
	# 沟（廊桥下面）：两岸石岸
	_r(2126, 268, 4, 300, STONE)
	_r(2260, 268, 4, 300, STONE)
	# 尽头塌方：一堆落石，明确的实体阻挡（§5.1 不许空气墙）
	draw_colored_polygon(PackedVector2Array([
		Vector2(END_X - 26, 236), Vector2(END_X - 10, 200), Vector2(END_X + 4, 150), Vector2(END_X + 20, 96),
		Vector2(END_X + 60, 60), Vector2(END_X + 60, 236)]), STONE)
	_r(END_X - 30, 233, 40, 3, Pal.c("moss_dark"))
	_r(END_X - 44, 229, 9, 7, STONE)
	_r(END_X - 60, 232, 6, 4, STONE)


## 吊脚楼占位：细腿落石墩、悬挑上层、青瓦坡顶。x = 左边，gy = 落地处地面高。
func _house(x: float, gy: float, w: float, stilt: float, floors: int, col: Color, roof: Color, lit: int = -1) -> void:
	var fh: float = 62.0                      # 层高约 1.8 米偏矮的穿斗层（灰盒值）
	var body_top: float = gy - stilt - fh * float(floors)
	# 吊脚 + 石墩 + 斜撑
	if stilt > 0.0:
		var legs: int = maxi(2, int(w / 34.0))
		for i: int in range(legs + 1):
			var lx: float = roundf(x + 4.0 + (w - 10.0) * float(i) / float(legs))
			_r(lx, gy - stilt, 3, stilt - 4, POST.lerp(col, 0.3))
			_r(lx - 2, gy - 4, 7, 4, STONE.lerp(col, 0.3))
		_r(x, gy - stilt - 3, w, 3, POST.lerp(col, 0.3))
	# 墙身：一层收进去，上层挑出来
	_r(x + 5, gy - stilt - fh, w - 10, fh, col)
	for f: int in range(1, floors):
		_r(x - 3, gy - stilt - fh * float(f + 1), w + 6, fh, col.lightened(0.03))
		_r(x - 5, gy - stilt - fh * float(f) - 2, w + 10, 3, POST.lerp(col, 0.3))   # 腰檐 / 美人靠的一条横线
	# 窗：一层一两扇暗格窗
	for f: int in range(floors):
		var wy: float = gy - stilt - fh * float(f + 1) + 16.0
		var wx: float = x + w * (0.28 if f % 2 == 0 else 0.58)
		var is_lit: bool = lit == f
		_r(roundf(wx), wy, 14, 18, WARM_WIN if is_lit else LATTICE.lerp(col, 0.35))
		if is_lit:
			_r(roundf(wx) + 4, wy, 1, 18, col)
			_r(roundf(wx) + 9, wy, 1, 18, col)
			_r(roundf(wx), wy + 8, 14, 1, col)
	# 青瓦坡顶：出檐深，檐角略起
	var ov: float = 14.0
	draw_colored_polygon(PackedVector2Array([
		Vector2(x - ov - 4, body_top + 1), Vector2(x - ov, body_top + 4), Vector2(x + w * 0.5 - 6, body_top - 24),
		Vector2(x + w * 0.5 + 6, body_top - 24), Vector2(x + w + ov, body_top + 4), Vector2(x + w + ov + 4, body_top + 1),
		Vector2(x + w + ov, body_top + 8), Vector2(x - ov, body_top + 8)]), roof)
	# 檐下一只没点的送行白灯笼
	_r(roundf(x + w + ov - 9), body_top + 10, 3, 5, LANTERN.lerp(col, 0.25))
	# 墙根：接触暗带 + 青苔
	_r(x + 5, gy - 2, w - 10, 2, Pal.c("moss_dark").lerp(col, 0.3))


func _box(x: float, gy: float, s: float = 12.0) -> void:
	# 贴白封条的竹编箱笼（没拆封的行李）：背景装饰，不画顶边亮线
	_r(x, gy - s, s + 4, s, Color(0.20, 0.205, 0.20))
	_r(x + 2, gy - s + 2, s, 1, Color(0.50, 0.50, 0.48))
	_r(x + s * 0.5 + 1, gy - s, 1, s, Color(0.50, 0.50, 0.48))
	_r(x, gy - 2, s + 4, 2, Pal.c("moss_dark"))


func _npc(x: float, gy: float, col: Color, seated: bool = false, hat: bool = false) -> void:
	# NPC 占位：一个色块人。淡靛蓝 / 麻色，和纯黑主角拉开。
	var h: float = 40.0 if seated else 56.0
	_r(x - 5, gy - h + 8, 11, h - 8, col)
	_r(x - 3, gy - h, 7, 8, col.darkened(0.25))
	if hat:
		_r(x - 8, gy - h - 1, 17, 2, HEMP.darkened(0.2))
		_r(x - 4, gy - h - 4, 9, 3, HEMP.darkened(0.2))
	_r(x - 6, gy - 1, 13, 1, Pal.c("ground_stone"))


func _sign(x: float, y: float, kind: String) -> void:
	# 幌子：不识字也看得懂的木牌
	_r(x, y - 8, 1, 8, POST)
	_r(x - 6, y, 13, 15, Color(0.17, 0.165, 0.16))
	var g: Color = Color(0.56, 0.54, 0.48)
	match kind:
		"lock":
			_r(x - 3, y + 6, 7, 6, g)
			_r(x - 2, y + 3, 1, 3, g)
			_r(x + 2, y + 3, 1, 3, g)
			_r(x - 2, y + 2, 5, 1, g)
		"knife":
			_r(x - 1, y + 2, 2, 9, g)
			_r(x - 3, y + 10, 6, 1, g)
			_r(x, y + 11, 1, 3, g)
		"lantern":
			_r(x - 2, y + 4, 5, 7, g)
			_r(x - 1, y + 3, 3, 1, g)
			_r(x - 1, y + 11, 3, 1, g)
		"teapot":
			_r(x - 3, y + 5, 6, 6, g)
			_r(x + 3, y + 6, 2, 1, g)
			_r(x - 5, y + 6, 2, 3, g)
			_r(x - 1, y + 3, 2, 2, g)


## 寨门：两根柱 + 一个小坡顶（不要平直双横梁，那样像鸟居）
func _gate(x: float, gy: float, w: float = 64.0, h: float = 84.0) -> void:
	_r(x, gy - h, 5, h, POST)
	_r(x + w - 5, gy - h, 5, h, POST)
	draw_colored_polygon(PackedVector2Array([
		Vector2(x - 16, gy - h + 2), Vector2(x + w * 0.5 - 4, gy - h - 20), Vector2(x + w * 0.5 + 4, gy - h - 20),
		Vector2(x + w + 16, gy - h + 2), Vector2(x + w + 12, gy - h + 7), Vector2(x - 12, gy - h + 7)]), ROOF)
	_r(x - 3, gy - 3, 11, 3, STONE)
	_r(x + w - 8, gy - 3, 11, 3, STONE)


func _draw_alley_houses() -> void:
	# 后排屋：更远更灰，比前排高，交代“层层叠上山坡”
	for h: Array in [[330, 2, 120], [520, 3, 96], [700, 2, 130], [900, 3, 110], [1090, 2, 120], [1250, 3, 100]]:
		_house(float(h[0]), 292.0, float(h[2]), 26.0, int(h[1]), BACK, BACK_ROOF)
	# 前排：贴着巷子。中间故意留几处空档，让远山和塔从屋缝里漏出来。
	_house(352, 316, 118, 22, 2, WALL, ROOF, 0)
	_house(498, 316, 96, 30, 2, WALL, ROOF)
	_house(716, 340, 150, 34, 2, WALL, ROOF)
	_house(1040, 316, 130, 22, 2, WALL, ROOF, 1)
	# 巷子低处：石挡墙托住上面那排屋
	_r(640, 316, 60, 24, STONE)
	_r(960, 316, 60, 24, STONE)
	# 窄斜雨棚（能踩的单向平台：薄、顶边有亮线、下面看得见支架）
	_r(AWNING.position.x, AWNING.position.y, AWNING.size.x, AWNING.size.y, ROOF)
	_r(AWNING.position.x, AWNING.position.y, AWNING.size.x, 1, Pal.c("ground_wet_edge"))
	_r(AWNING.position.x + 4, AWNING.position.y + 3, 2, 22, POST)
	_r(AWNING.position.x + AWNING.size.x - 6, AWNING.position.y + 3, 2, 22, POST)
	# 门前长苔的箱笼：几代没拆封
	_box(404, 316)
	_box(422, 316, 9)
	_box(560, 316)
	_box(742, 340, 14)
	_box(760, 340, 10)
	_box(1080, 316)
	_box(1150, 316, 10)
	# 巷尾塌墙 + 风化开裂的「永缀」空壳（只是一块苍白的中空弧壳，不加旁白）
	draw_colored_polygon(PackedVector2Array([
		Vector2(1220, 316), Vector2(1224, 270), Vector2(1240, 262), Vector2(1250, 284), Vector2(1272, 290),
		Vector2(1280, 306), Vector2(1300, 316)]), STONE)
	var husk: Color = Color(0.56, 0.55, 0.52)       # 风化蜡壳，压在雾色之上、塔白之下
	draw_colored_polygon(PackedVector2Array([
		Vector2(1262, 316), Vector2(1266, 300), Vector2(1278, 292), Vector2(1292, 294), Vector2(1300, 304),
		Vector2(1296, 316), Vector2(1290, 316), Vector2(1291, 306), Vector2(1284, 300), Vector2(1275, 302), Vector2(1270, 316)]), husk)
	_r(1304, 313, 5, 3, husk)
	_r(1214, 314, 96, 2, Pal.c("moss_dark"))
	# 这里本来是 1–2 只底层洇影的教学战（docs/02 第三幕），灰盒不做战斗，只留位置：x≈1120–1220


func _draw_village() -> void:
	# 后排叠屋（坡上更高的两层）
	for h: Array in [[1380, 3, 130], [1580, 3, 120], [1800, 3, 140], [2010, 2, 110], [2300, 3, 130], [2500, 2, 120]]:
		_house(float(h[0]), 250.0 if float(h[0]) < 2200.0 else 206.0, float(h[2]), 20.0, int(h[1]), BACK, BACK_ROOF)
	# 低街（y=316）：寨门口、茶摊
	_gate(1352, 316)                                # 进村的寨门
	_house(1470, 316, 120, 0, 2, WALL, ROOF, 1)     # 茶嫂家
	_sign(1604, 262, "teapot")
	_r(1612, 300, 30, 3, POST)                      # 茶桌
	_r(1616, 303, 2, 13, POST)
	_r(1636, 303, 2, 13, POST)
	_npc(1654, 316, INDIGO)                         # 茶嫂
	_npc(1600, 316, HEMP, true, true)               # 歇脚的过路人
	# 中街（y=268）：晒坪蓝靛布、送行亭、廊桥、磨刀铺
	_r(1800, 214, 2, 54, POST)                      # 晒架
	_r(1876, 214, 2, 54, POST)
	_r(1798, 214, 82, 2, POST)
	for i: int in range(5):
		_r(1806 + i * 14, 217, 10, 34 + (i % 2) * 6, INDIGO.darkened(0.12))
	# 送行亭：一家人坐着看塔，檐下一排没点的白灯笼
	_r(1930, 212, 3, 56, POST)
	_r(2030, 212, 3, 56, POST)
	draw_colored_polygon(PackedVector2Array([
		Vector2(1908, 214), Vector2(1980, 190), Vector2(2056, 214), Vector2(2052, 218), Vector2(1912, 218)]), ROOF)
	for i: int in range(6):
		_r(1938 + i * 16, 220, 3, 5, LANTERN)
	_npc(1958, 268, INDIGO, true)
	_npc(1976, 268, HEMP, true)
	_npc(2000, 268, INDIGO.lightened(0.08))         # 指塔的孩子的家里人（占位）
	_r(2014, 268 - 34, 8, 34, HEMP)                 # 指塔的孩子
	# 风雨廊桥：桥面是实心地面，梁下挂满名签（图鉴），记事先生在桥头
	_r(BRIDGE.position.x, BRIDGE.position.y, BRIDGE.size.x, BRIDGE.size.y, PLANK)
	_r(BRIDGE.position.x, BRIDGE.position.y, BRIDGE.size.x, 1, Pal.c("ground_wet_edge"))
	for px: float in [2134.0, 2176.0, 2212.0, 2254.0]:
		_r(px, 210, 3, 58, POST)
	draw_colored_polygon(PackedVector2Array([
		Vector2(2112, 212), Vector2(2195, 186), Vector2(2278, 212), Vector2(2274, 216), Vector2(2116, 216)]), ROOF)
	for i: int in range(18):
		_r(2140 + i * 6, 218, 2, 5 + (i * 7) % 5, HEMP.lerp(WALL, 0.25))
	_r(2130, 274, 4, 40, POST)                      # 桥下斜撑，看得见悬空
	_r(2256, 274, 4, 40, POST)
	_npc(2284, 268, HEMP.lightened(0.05), false, false)   # 记事先生
	_house(2318, 268, 110, 0, 2, WALL, ROOF, 0)     # 磨刀铺
	_sign(2312, 214, "knife")
	_npc(2404, 268, INDIGO.darkened(0.1), true)     # 磨刀匠
	_r(2416, 254, 10, 10, STONE)                    # 砂轮
	# 上街（y=220）：灯笼铺（全村最亮）、守箱老人、出村寨门
	_house(2530, 220, 84, 0, 1, WALL_UP, ROOF, 0)
	_sign(2524, 166, "lantern")
	for i: int in range(4):
		_r(2536 + i * 12, 172 + (i % 2) * 3, 4, 6, Pal.c("shop_lamp_glow").darkened(0.25))
	_npc(2572, 220, INDIGO)                         # 灯笼匠
	_box(2630, 220, 14)
	_box(2648, 220, 11)
	_npc(2640, 220 - 14, HEMP.darkened(0.1), true, true)   # 守箱老人坐在自家没拆的箱笼上
	_gate(2668, 220, 56, 80)                        # 出村寨门：过了这里是往塔去的路


func _draw_road_dressing() -> void:
	# 栈道：木板面是实心地面（顶边亮线），下面是细长的撑柱，柱间看得见谷底
	_r(BOARDWALK.position.x, BOARDWALK.position.y, BOARDWALK.size.x, BOARDWALK.size.y, PLANK)
	_r(BOARDWALK.position.x, BOARDWALK.position.y, BOARDWALK.size.x, 1, Pal.c("ground_wet_edge"))
	var x: float = BOARDWALK.position.x + 30.0
	while x < BOARDWALK.end.x:
		_r(x, 241, 3, 300, POST.darkened(0.15))
		draw_line(Vector2(x + 1.5, 262.5), Vector2(x + 26.5, 241.5), POST.darkened(0.15), 1.0)
		x += 92.0
	# 路边没点的送行白灯笼杆：越往前越稀，把视线让给塔
	for lx: float in [2790.0, 2900.0, 3060.0, 3320.0]:
		_r(lx, 190, 2, 46, POST)
		_r(lx, 190, 8, 2, POST)
		_r(lx + 6, 193, 4, 6, LANTERN)
	# 栈道尽头落回山石：一块路碑，再往前塌方
	_r(3560, 214, 9, 22, STONE.lightened(0.1))
	_r(3556, 233, 17, 3, Pal.c("moss_dark"))


func _draw_shop() -> void:
	var wood: Color = Pal.c("shop_wood")
	var plaster: Color = Pal.c("shop_plaster")
	# 外壳：吊脚、屋顶。铺子按剖面画（像据点图里那样看得见屋里）。
	for lx: float in [44.0, 130.0, 216.0, 290.0]:
		_r(lx, 308, 4, 60, POST)
	_r(30, 300, 270, 8, wood)
	_r(30, 150, 10, 150, wood)
	_r(WINDOW_X, 150, 8, 72, wood)                  # 右墙：窗上
	_r(WINDOW_X, 270, 8, 46, wood)                  # 右墙：窗台以下
	_r(30, 204, 270, 8, wood)
	_r(40, 150, 252, 54, WALL)                      # 阁楼
	draw_colored_polygon(PackedVector2Array([
		Vector2(10, 152), Vector2(14, 156), Vector2(165, 112), Vector2(316, 156), Vector2(320, 152),
		Vector2(316, 162), Vector2(14, 162)]), ROOF)
	_sign(308, 200, "lock")
	# 屋里：土墙 + 油灯三阶暖光（色带，不做渐变）
	draw_rect(SHOP, plaster)
	var lamp: Vector2 = Vector2(196, 262)
	for b: Array in [[150.0, Color(0.42, 0.37, 0.30)], [96.0, Color(0.49, 0.43, 0.34)], [48.0, Color(0.56, 0.49, 0.38)]]:
		var rr: float = float(b[0])
		draw_rect(Rect2(lamp.x - rr, lamp.y - rr * 0.7, rr * 2.0, rr * 1.4).intersection(SHOP), b[1])
	# 排门板 + 一根门闩（画在后墙上，走不通：主角进出一直走窗）
	for i: int in range(5):
		_r(56 + i * 11, 226, 10, 74, wood.lightened(0.05))
	_r(52, 258, 60, 4, wood.darkened(0.2))
	# 墙上并排两道影子：她的（0 死时是满的）和猫的
	var shadow: Color = Color(0.10, 0.09, 0.08)
	_r(126, 240, 14, 34, shadow)
	_r(129, 230, 8, 10, shadow)
	_r(148, 262, 12, 8, shadow)
	_r(157, 257, 4, 5, shadow)
	# 修锁台、黄铜油灯、半拆的锁
	_r(170, 272, 60, 4, wood)
	_r(174, 276, 3, 24, wood)
	_r(224, 276, 3, 24, wood)
	_r(193, 264, 6, 8, Color(0.52, 0.40, 0.20))
	_r(195, 259, 2, 4, Pal.c("shop_lamp_glow"))
	_r(195, 258, 1, 1, Pal.c("peak_flame"))
	_r(208, 268, 6, 4, Color(0.46, 0.36, 0.18))
	# 灯芯（坐着修锁，占位色块）和猫「螺丝」
	_npc(160, 300, INDIGO.lerp(plaster, 0.15), true)
	_r(232, 294, 12, 6, Color(0.13, 0.12, 0.11))
	_r(242, 290, 4, 4, Color(0.13, 0.12, 0.11))
	# 地板顶边暖色反光线
	_r(40, 300, 252, 1, Color(0.50, 0.42, 0.32))
	# 窗台上的鞋印暗示“这里有人翻进翻出”
	_r(WINDOW_X, 270, 8, 1, Color(0.50, 0.42, 0.32))
