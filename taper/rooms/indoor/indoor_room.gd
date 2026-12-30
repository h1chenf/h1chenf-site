extends "res://rooms/film/film_room.gd"
## 修锁铺屋里的打光样间（试验）：用户 12-30 定的底子“三样合起来”搭在这儿。只在云端出图，不连着第一章，rooms/shop/ 和残石古亭一行没动。
## 左右多宽、顶多高、灯和台子在哪、右头那扇窗多高，照第一章修锁铺屋里的数（tools/taper/world/shop.py）；通后屋的方口是为了光加的。
## 房子长什么样还没定，墙和家具都用最素的。灯芯和猫没放，怪也没有。
##   …… -- --room=indoor --script=res://rooms/film/shoot.gd ……      加 --light=1|2|3 看定以前试的那三种，见 indoor_set.gd 的 LIGHTS

const Indoor: GDScript = preload("res://rooms/indoor/indoor_set.gd")


var _cast: Array[Array] = []         # [主角的、墨点的网格, 原来投不投影子]


func _init() -> void:
	super()
	title = "修锁铺屋里的光（试验）"
	process_priority = 10
	left = -7.0
	right = 7.0
	spawn = Vector2(1.9, 0.0)
	sights = []
	stops = [[1, -3.5], [1, -1.2], [1, 1.5], [1, 3.6]]


func build() -> void:
	super()
	solid(Rect2(-14.0, 0.0, 14.0 - Indoor.HALF + 0.2, 12.0))
	solid(Rect2(Indoor.HALF, 0.0, Indoor.THICK, Indoor.SILL))
	solid(Rect2(Indoor.HALF + Indoor.THICK - 0.1, 0.0, 0.2, 12.0))         # 跳得上窗台，出不去：外头的街只是布景，比屋里低半米，踩上去是悬空的
	if stage.how.has("rear"):
		solid(Rect2(-14.0, Indoor.TALL - 0.2, 30.0, 6.0))            # 头顶碰得到的是檩子底下，比画的顶低一拳头，跳起来脑袋才不会插进顶里
	# 屋里只有后墙外头、右墙外头、屋顶破洞底下下雨；剖开的这一面前头不下
	var drops: GPUParticles3D = look.rain.drops
	var hole: bool = stage.how.has("hole")
	drops.position.z = -6.2 if hole else -15.5            # 没破洞：只下在后墙外头
	(drops.process_material as ParticleProcessMaterial).emission_box_extents = Vector3(8.0, 0.4, 6.4) if hole else Vector3(12.0, 0.4, 10.6)
	# 设定：他自己就是影子，照不出影子来（docs/02）。屋里墙近，不关掉就看得见
	var still: Array[Node] = main.hero.figure.find_children("*", "MeshInstance3D", true, false)
	# 墨点那两堆（fx/ink.gd）空着也照画，五万面，投影子的灯还要各画六遍，占了这间一多半的面数
	for ink: Node in main.get_tree().get_nodes_in_group("ink"):
		still.append_array(ink.find_children("*", "MultiMeshInstance3D", true, false))
	for m: GeometryInstance3D in still:
		_cast.append([m, m.cast_shadow])
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## 后屋要虚：别的房间从人身后五米半才开始虚，这里从前墙背后就开始。排在 look.gd 后头改，不动那份公用的。
func _process(_dt: float) -> void:
	if stage.how.has("rear"):
		var a: CameraAttributesPractical = main.cam.attributes
		a.dof_blur_far_distance = main.cam.position.z + 4.8
		a.dof_blur_far_transition = 7.0


func _new_stage() -> Node3D:
	var s: Indoor = Indoor.new()
	s.pick = int(main.args.get("light", "0"))
	return s


func _exit_tree() -> void:
	super()
	for q: Array in _cast:
		if is_instance_valid(q[0]):
			q[0].cast_shadow = q[1]
