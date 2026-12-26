extends "res://rooms/skylight/base.gd"
## 裁缝的戏台，照用户挑的“天光”画。她住在针塔半腰的风廊里：塔顶的火在头顶上，看不见，看得见的是它抽出来的光丝，一绺一绺垂下来，落进脚底下的云海。
## 塔楼、幕、裁衣台、十四件裙子、八音盒、弦轮都是现成的戏台模型；原来封死的后厅拆了，换成一排敞着的尖拱，外头就是天。
## 能打的地方左右各七米半，两头是塔楼的墙。

const Tailor: GDScript = preload("res://foes/tailor/tailor.gd")
const HALF: float = 7.7                           ## 从正中到两边的墙
const GOWNS: Dictionary[String, Array] = {        ## 每件裙子：抬高多少、化进气里多少、多透
	"A": [1.75, 0.05, 1.0], "B": [2.0, 0.10, 1.0], "C": [2.2, 0.10, 0.9], "D": [2.1, 0.10, 1.0], "E": [3.3, 0.10, 0.9],
	"F": [0.6, 0.30, 1.0], "G": [0.0, 0.30, 1.0], "J": [2.2, 0.34, 0.9], "K": [2.6, 0.32, 1.0],
	"H": [2.4, 0.42, 1.0], "I": [2.0, 0.52, 1.0], "L": [3.0, 0.42, 1.0], "M": [2.0, 0.56, 1.0], "N": [2.0, 0.64, 1.0],
}


func _init() -> void:
	title = "裁缝的戏台（天光）"
	art = "res://rooms/loom/art/"
	left = -11.6
	right = 11.6
	spawn = Vector2(-5.4, 0.0)


func build() -> void:
	solid(Rect2(-24.0, -8.0, 48.0, 8.0))
	solid(Rect2(-20.0, 0.0, 20.0 - HALF, 24.0))
	solid(Rect2(HALF, 0.0, 20.0 - HALF, 24.0))
	_sky()
	_stage()
	_hung()


func populate() -> void:
	put(Tailor.new(), Vector2(3.4, 0.0))


func _sky() -> void:
	var lo: Texture2D = tex("sky_lo")
	var hi: Texture2D = tex("sky_hi")
	card(Vector4(-92.0, 92.0, -26.0, 44.0), -230.0, wear("sky", "sky", -40, {"lo": lo, "hi": hi, "box": Vector4(-92.0, 92.0, -26.0, 44.0), "fire": Vector2(0.0, 84.0), "bend": 1.364, "pace": 0.07}))
	card(Vector4(-20.0, 20.0, -3.2, 1.0), -15.9, wear("spill", "mist", -12, {"dense": 0.55, "big": 7.0, "pace": 0.035, "low": Vector3(0.62, 0.69, 0.58), "high": Vector3(0.90, 0.84, 0.62)}))


func _stage() -> void:
	var grain: Texture2D = tex("res://rooms/town/art/grain.webp")
	var near: Texture2D = tex("front")
	put_mesh("front", wear("front", "scroll", 0, {"scroll": near, "grain": grain, "far_range": Vector2(-6.0, 20.0), "plane": 0.0, "wind": 0.05}))
	glass = {"plan": tex("marble"), "plan_box": Vector4(-16.0, 16.0, -2.5, 15.5), "plane": 0.0, "grain": grain, "strong": 1.5}
	put_mesh("floor", wear("ground", "marble", -5, {"plan": tex("marble"), "scroll": near, "lo": tex("sky_lo"), "hi": tex("sky_hi")}))
	# 幕后头挡一片黑：幕和塔楼之间有条缝，漏得见天
	for side: float in [-1.0, 1.0]:
		card(Vector4(minf(side * 7.3, side * 26.0), maxf(side * 7.3, side * 26.0), -0.02, 24.0), -5.0, wear("behind", "iron", 0, {"grain": grain, "dark": Vector3(0.125, 0.170, 0.165), "bounce": Vector3(0.125, 0.170, 0.165)}))


func _hung() -> void:
	var grain: Texture2D = tex("res://rooms/town/art/grain.webp")
	for n: String in GOWNS:
		var q: Array = GOWNS[n]
		var g: MeshInstance3D = put_mesh("gown_" + n, null)
		var b: AABB = g.mesh.get_aabb()
		g.material_override = wear("gown_" + n, "gown", 0, {"grain": grain, "gone": q[1], "thin": q[2], "foot": b.position.y, "head": b.end.y})
		g.position.y = q[0]
	for n: String in ["box", "wheel", "cords"]:
		put_mesh(n, wear(n, "iron", 0, {"grain": grain}))
