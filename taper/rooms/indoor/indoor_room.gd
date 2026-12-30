extends "res://rooms/film/film_room.gd"
## 修锁铺屋里的打光样间（试验）：同一间屋、同样的家具，只换光，给用户挑。只在云端出图，不连着第一章，rooms/shop/ 和残石古亭一行没动。
## 左右多宽、灯和台子在哪、右头那扇窗多高，照第一章修锁铺屋里的数（tools/taper/world/shop.py）；顶抬高了，见 indoor_set.gd。
## 房子长什么样还没定，墙和家具都用最素的。灯芯和猫没放，怪也没有。
##   …… -- --room=indoor --light=1|2|3 --script=res://rooms/film/shoot.gd ……      光是哪一种，见 indoor_set.gd 的 LIGHTS

const Indoor: GDScript = preload("res://rooms/indoor/indoor_set.gd")


var _cast: Array[Array] = []         # [主角的网格, 原来投不投影子]


func _init() -> void:
	super()
	title = "修锁铺屋里的光（试验）"
	left = -7.0
	right = 7.0
	spawn = Vector2(1.9, 0.0)
	sights = []
	stops = [[1, -3.5], [1, -1.2], [1, 1.5], [1, 3.6]]


func build() -> void:
	super()
	solid(Rect2(-14.0, 0.0, 14.0 - Indoor.HALF + 0.2, 12.0))
	solid(Rect2(Indoor.HALF, 0.0, Indoor.THICK, Indoor.SILL))
	# 屋里只有后墙外头、右墙外头、屋顶破洞底下下雨；剖开的这一面前头不下
	var drops: GPUParticles3D = look.rain.drops
	var hole: bool = stage.how.has("hole")
	drops.position.z = -6.2 if hole else -15.5            # 没破洞：只下在后墙外头
	(drops.process_material as ParticleProcessMaterial).emission_box_extents = Vector3(8.0, 0.4, 6.4) if hole else Vector3(12.0, 0.4, 10.6)
	# 设定：他自己就是影子，照不出影子来（docs/02）。屋里墙近，不关掉就看得见
	for m: MeshInstance3D in main.hero.figure.find_children("*", "MeshInstance3D", true, false):
		_cast.append([m, m.cast_shadow])
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _new_stage() -> Node3D:
	var s: Indoor = Indoor.new()
	s.pick = int(main.args.get("light", "1"))
	return s


func _exit_tree() -> void:
	super()
	for q: Array in _cast:
		if is_instance_valid(q[0]):
			q[0].cast_shadow = q[1]
