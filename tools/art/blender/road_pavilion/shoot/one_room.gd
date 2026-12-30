extends "res://rooms/film/film_room.gd"
## 只在云端拍图用，不交。残石古亭那片地、水、雨、雾、光，中间那座房子随便换：--what=名字 → rooms/one/<名字>.glb 和 .json。
const One: GDScript = preload("res://rooms/one/one_set.gd")


func _init() -> void:
	super()
	title = "同一个地方，换一座房子"


func build() -> void:
	main = get_parent()
	main.picks.keep = false
	_help = main.hud.help
	main.hud.help = false
	solid(Rect2(left - 14.0, -8.0, right - left + 28.0, 8.0))
	solid(Rect2(left - 14.0, 0.0, 14.4, 24.0))
	solid(Rect2(right - 0.4, 0.0, 14.4, 24.0))
	stage = One.new()
	stage.name = "布景"
	stage.what = str(main.args.get("what", "pavilion"))
	add_child(stage)
	stage.build()
	for g: Node in stage.find_children("*", "GeometryInstance3D", true, false):
		if g.layers == 1:
			g.layers = 3
	skin = Coat.new(main)
	look = Look.new()
	look.name = "渲染开关"
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 2
	add_child(layer)
	layer.add_child(look)
	look.start(main, stage)
	main.hero.parried.connect(_on_parried)
