extends RefCounted
## 拍修锁铺屋里那一格，给 things.py 用。屋里换了样子才要重拍：
##   godot --path taper --rendering-driver opengl3 -- --script=<仓库>/tools/taper/map/draw/shot_shop.gd --out=<仓库>/tools/taper/map/draw/in/shop.png
## 用的是地图自己那套取景（map.gd 的 _shot），所以跟他站在屋里时印出来的一样。不带他。


func run(m: Node3D) -> void:
	m.hero.pad.ghost = true
	m.enter_room("shop")
	for i: int in 30:
		await m.get_tree().physics_frame
	m.cam.snap()
	await m.get_tree().process_frame
	for v: Node in m.hero.find_children("*", "VisualInstance3D", true, false):
		(v as VisualInstance3D).layers = m.map.BIT
	var from: Vector2 = m.map.SHOP["from"]
	var wide: Vector2 = m.map.SHOP["box"].size / m.map.ROOMY
	var a: Vector2 = m.cam.unproject_position(Vector3(from.x, from.y, 0.0))
	var one: float = m.cam.unproject_position(Vector3(from.x + 1.0, from.y, 0.0)).x - a.x
	var s: SubViewport = m.map._shot(Rect2(a, wide * one), Vector2i((wide * 150.0).round()), 1, m.cam.position.z + 12.0)
	for i: int in 3:
		await m.get_tree().process_frame
	await RenderingServer.frame_post_draw
	s.get_texture().get_image().save_png(m.args["out"])
	print("拍好了 ", s.size)
	m.get_tree().quit()
