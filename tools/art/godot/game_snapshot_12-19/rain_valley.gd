extends Node2D
## 屏幕坐标雨幕 + 世界坐标落点。云雾与静火位于独立层。
const Level: GDScript = preload("res://level.gd")
const Palette: GDScript = preload("res://palette.gd")
const SPOUTS: Array[Vector2] = [
	Vector2(65,102),Vector2(187,101),Vector2(228,116),Vector2(273,110),Vector2(301,109),Vector2(326,108),Vector2(353,113),
	Vector2(700,98),Vector2(740,98),Vector2(910,98),Vector2(981,105),Vector2(1158,137),Vector2(1224,123),
	Vector2(1336,178),Vector2(1457,178),Vector2(1562,144),Vector2(1665,171),
	Vector2(1980,171),Vector2(2137,97),Vector2(2189,59),Vector2(2320,59),Vector2(2467,115),
]
var camera: Vector2
var count: int = 455
var speed: float = 1.
var _clock: float = 0.
var _streaks: Array[Vector4] = []
var _hits: Array[Vector3] = []
var _light: Color = Palette.c("white_tower")
var _gold: Color = Palette.c("shop_lamp_glow")

func _ready() -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 15921
	for i: int in range(count):
		var depth: float = pow(rng.randf(), 2.0)
		_streaks.append(Vector4(rng.randf()*720., rng.randf()*410.,depth,rng.randf_range(0.80,1.18)))
	for i: int in range(414):
		var x: float = rng.randf_range(72.,3456.)
		if (x>1695. and x<1958.) or (x>2373. and x<2470.):
			continue
		_hits.append(Vector3(roundf(x),Level.floor_at(x)+float(rng.randi_range(0,23)),rng.randf()))

func _process(delta: float) -> void:
	_clock = fmod(_clock+delta*speed,4096.)
	queue_redraw()

func _splash(p: Vector2, t: float, energy: float) -> void:
	var c: Color = Color(_light,energy*(1.-t))
	var w: int = 1+int(t*7.)
	draw_rect(Rect2(p.x-w,p.y,1.+w*.56,1),c)
	draw_rect(Rect2(p.x+w*.5,p.y,1.+w*.56,1),c)
	if t<.45:
		var h: float = roundf(3.*sin(t*7.))
		draw_rect(Rect2(p.x-w,p.y-h,1,1),c)
		draw_rect(Rect2(p.x+w-1,p.y-h+1,1,1),c)
	else:
		draw_rect(Rect2(p.x-2,p.y+1,4,1),Color(_light,c.a*.51))

func _draw() -> void:
	# 舞台上沿的雨不穿过廊桥和寨门。远雨低反差，近雨加短亮头。
	for d: Vector4 in _streaks:
		var dist: float = _clock*(145.+d.z*322.)*d.w
		var y: float = floorf(fposmod(d.y+dist,410.))-26.
		var x: float = floorf(fposmod(d.x-dist*.069-camera.x*(.18+.72*d.z),720.))-38.
		if x < 0. or x > 641.:
			continue
		var wx: float = camera.x+x
		var wy: float = camera.y+y
		if (wx>1672. and wx<1978. and wy>159.) or (wx>2378. and wx<2472. and wy>110.):
			continue
		var l: float = floorf(4.+d.z*13.)
		var alpha: float = (.12+d.z*.275)*(.60 if wy>Level.floor_at(wx)-85. else 1.0)
		var col: Color = Color(_light,alpha)
		if wx>73. and wx<171. and wy>177. and wy<267.:
			col = Color(_gold,alpha)
		draw_rect(Rect2(x,y,1,floorf(l*.59)),Color(col,alpha*.54))
		draw_rect(Rect2(x-1.,y+floorf(l*.59),1,ceilf(l*.41)),col)
	for i: int in range(SPOUTS.size()):
		var p: Vector2 = SPOUTS[i]
		var start: Vector2 = p-camera
		if start.x<0. or start.x>640.:
			continue
		var extent: float = Level.floor_at(p.x)-p.y
		var phase: float = fposmod(_clock*(.91+float(i%4)*.11)+float(i)*.43,1.)
		var h: float = roundf(phase*phase*extent)
		draw_rect(Rect2(start.x,start.y,1,maxf(1.,h-1.)),Color(_light,.11))
		draw_rect(Rect2(start.x,start.y,1,8.+floorf(phase*8.)),Color(_light,.28))
		draw_rect(Rect2(start.x,start.y+h,1,3),Color(_light,.58))
		draw_rect(Rect2(start.x,start.y+h+4.,1,1),Color(_light,.33))
		if phase<.29:
			_splash(Vector2(start.x,start.y+extent+1.),phase/.29,.82)
	for hit: Vector3 in _hits:
		var x: float = hit.x-camera.x
		if x<0. or x>640.:
			continue
		var t: float = fposmod(_clock*(.68+hit.z*.36)+hit.z*19.,1.)
		if t<.276:
			_splash(Vector2(x,hit.y-camera.y),t/.276,.52)
