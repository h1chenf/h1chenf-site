extends Node3D
## 所有房间的底子。新房间：在 rooms/<名字>/ 里写一个 <名字>_room.gd，extends 这个文件，
## 填 left、right、spawn，在 build() 里用 solid() 摆能站的地方，在 populate() 里用 put() 摆敌人，别的随便加。
## 主角倒下重来的时候房子不动，敌人全换新的，populate() 会再叫一次。
## 人走到哪儿要让他看清场景，就往 sights 里放一块，镜头会慢慢拉远。有必要才放，平时不放。
## 用 `-- --room=<名字>` 直接进那一间。

var title: String = ""
var left: float = -10.0              ## 镜头最左、最右能看到哪
var right: float = 10.0
var floor_min: float = 0.0           ## 最低的一块地有多高，镜头不会再往下
var grade: float = 0.0               ## 这间最陡的坡，往前一米高低差多少。他冲得多快，脚都照它按在坡上
var far: float = 400.0               ## 镜头看得见多远
var spawn: Vector2 = Vector2.ZERO
var solids: Array[Rect2] = []        ## 能站的方块：position 是左下角，y 往上
var hint: PackedStringArray = []     ## 这间怎么玩，写在按键说明最上面，一格一句。键名写 {parry} 这样，照按键表填
var sights: Array[Rect2] = []        ## 要看景的地方，写法同上：脚在里面，镜头就拉远
var vista: Rect2 = Rect2()           ## 见塔的那一处，写法同上：画面慢慢放到最大，整座塔露出来。全章只有崖边路有
var kept: bool = false               ## 第一章路上的房间：倒下回最后用过的灯边，打赢了记进存档。单独试打的房间不用，倒下回门口
var near: bool = false               ## 小屋子：镜头平时就用近的那一档。飞宇还没点头，只有修锁铺屋里用，别处先别填
## 画框：这间房停得住的几个画面，从左到右挨着排，{"from" 人走到哪儿算进来, "to" 走到哪儿算出去, "x" 镜头正中对着哪, "view" 一屏竖着几米}。
## 有台阶的画框再写个 "y"，镜头就照那个高低钉住，人往下走画面不跟着沉。
## 填了它，人在一个画框里走，镜头就不动；走出去了，镜头横着移到下一个画框，停住。空着就照旧跟着人。怎么移见 camera/follow_cam.gd。
var frames: Array[Dictionary] = []
## 静下来往里切的地方：{"from", "to" 站在这两头中间, "x" 切进去以后正中对着哪, "views" 一下一下切到几米高}。
## 人在这儿站住不动，镜头顺着一根轴一下一下切近，不推；一动就慢慢退回画框。只给没有怪、要人停下来看的地方。空着就没有。
var hush: Dictionary = {}
var origin: Vector3 = Vector3.ZERO   ## 这间房的原点在第一章那张地图上哪儿（怎么量见 world/world.gd）。单独的一间不用填
## 通到别处的口子，走过去或者按一下就换房间，人在地图上还是原来那个左右：
##   {"to": 哪间, "x": 走过这儿, "dir": 1 往右出去、-1 往左}；再写个 "in"，换过去就站在那间的那儿，黑场里跳过一截路
##     再写个 "sweep": 哪块石头，换的时候不黑一下，是那块黑石头横着扫过去（名字见 ui/sweep.gd），只给没有怪的地方
##     或者写个 "cut": true，不黑也不扫，等他一脚踩下去直接切，只给两边是同一处景、镜头只近一档或远一档的地方
##   {"to": 哪间, "x": 正中, "key": "up" 往里上石阶、"down" 往外下石阶}
## 窗这种两边对不上左右的：翻出去的再写 "at": 外头那扇窗在那间的哪儿；从外头按上翻进来的再写 "face": 朝哪边翻，从那间的 sill 上跨下来
var ways: Array[Dictionary] = []
var sill: Vector2 = Vector2.INF      ## 翻得过去的窗台：正中在左右哪儿、台面多高。走到跟前按跳，手撑着翻过去（hero.gd 的 _over_sill）；外头是另一间的，再在 ways 里写一条带 "at" 的
## 从左到右 [从哪儿起, 是哪种地方]，雨、脚步、风和水声照它换，不填就没有雨：
##   street 巷子街上，open 没遮挡，ledge 崖边、没遮挡、风大，eaves 有顶没墙，indoor 屋里
##   boards 露天的木板，deck 有顶的木桥，底下有雨水淌走，stage 裁缝的戏台：大理石地，雨在墙外头听不见，只有屋子自己的动静
##   shore 挨着一大片水的石板路，雨有一半落在水面上，shore_eaves 水边的亭子跟前：头顶滴着檐水，脚下还是湿石板
var airs: Array[Array] = []
var flames: PackedFloat32Array = []  ## 一直烧着、走到跟前听得见的灯火，在房间里的左右。能点的灯不用写在这儿
var places: Array[Array] = []        ## 从左到右 [从哪儿起, 叫什么]，写在按键说明里，说起来知道是哪儿


func build() -> void:
	pass


func populate() -> void:
	pass


## 敌人放在脚踩的这一点上。
func put(foe: Node3D, at: Vector2) -> void:
	foe.position = Vector3(at.x, at.y, 0.0)
	foe.ground_y = at.y
	add_child(foe)


## 这会儿镜头要不要为这间房推近、拉远（名字见 camera/follow_cam.gd 的 MOMENTS），平时是空的。
func moment() -> String:
	return ""


## 人在 x 这儿，这地方叫什么。
func place(x: float) -> String:
	return _along(places, x)


## 人在 x 这儿，是哪种地方。
func air(x: float) -> String:
	return _along(airs, x)


func _along(list: Array[Array], x: float) -> String:
	var out: String = ""
	for p: Array in list:
		if x >= float(p[0]):
			out = p[1]
	return out


## 这儿的地有多高。上下石阶换房间用。
func height(_x: float) -> float:
	return 0.0


## 从 from 到 to 这一段有没有石阶。没有的话脚下当是平的（hero/soles.gd）。
func stairs(_from: float, _to: float) -> bool:
	return false


## x 这儿踩的是哪一级：左边到哪、右边到哪、石面多高。
func tread(x: float) -> Vector3:
	return Vector3(-INF, INF, height(x))


## 顺着路面从 x 走 by 米（往右是正的），走到哪。
func along(x: float, by: float) -> float:
	return x + by


## 脚在这儿，要不要看景。slack = 往外放宽多少米。
func in_sight(foot: Vector2, slack: float = 0.0) -> bool:
	return in_vista(foot, slack) or sights.any(func(r: Rect2) -> bool: return r.grow(slack).has_point(foot))


func in_vista(foot: Vector2, slack: float = 0.0) -> bool:
	return vista.has_area() and vista.grow(slack).has_point(foot)


## 一块实心的地。返回碰撞体；样子由 dress_solid 管，换画风的房间改那个就行。
func solid(r: Rect2, z_back: float = -5.0, z_front: float = 1.3) -> StaticBody3D:
	solids.append(r)
	var b: StaticBody3D = StaticBody3D.new()
	var s: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(r.size.x, r.size.y, 2.0)
	s.shape = box
	b.add_child(s)
	b.position = Vector3(r.get_center().x, r.get_center().y, 0.0)
	add_child(b)
	dress_solid(b, r, z_back, z_front)
	return b


func dress_solid(b: StaticBody3D, r: Rect2, z_back: float, z_front: float) -> void:
	var m: MeshInstance3D = MeshInstance3D.new()
	var box: BoxMesh = BoxMesh.new()
	box.size = Vector3(r.size.x, r.size.y, z_front - z_back)
	var mat: ShaderMaterial = ShaderMaterial.new()
	mat.shader = preload("res://look/ground.gdshader")
	mat.set_shader_parameter("top", r.end.y)
	m.mesh = box
	m.material_override = mat
	m.position.z = (z_front + z_back) * 0.5
	b.add_child(m)


## 远处：几层山，只有大形，全靠雾分前后。人身后那一带留空。
func backdrop() -> void:
	var far: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(700.0, 400.0)
	far.mesh = q
	far.position.z = -220.0
	far.material_override = paint(preload("res://look/mist.gdshader"))
	add_child(far)
	ridge(-24.0, 5.2, 3.4, 9.0, 3)
	ridge(-42.0, 11.0, 7.0, 13.0, 11)
	ridge(-70.0, 19.0, 13.0, 24.0, 29)


## 一层喀斯特的峰：三两座挤成一簇，簇和簇之间空开，坡面有点歪、不光滑。
func ridge(z: float, high: float, vary: float, gap: float, seed_: int) -> void:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_
	var rough: FastNoiseLite = FastNoiseLite.new()
	rough.seed = seed_
	rough.frequency = 0.9 / gap
	rough.fractal_octaves = 3
	var peaks: Array[Vector4] = []            # 中心、高、左坡宽、右坡宽
	var x: float = -110.0
	while x < 125.0:
		var top: float = high + rng.randf_range(-vary, vary)
		for k: int in rng.randi_range(1, 3):
			peaks.append(Vector4(x, top * rng.randf_range(0.55, 1.0) if k > 0 else top,
				gap * rng.randf_range(0.22, 0.6), gap * rng.randf_range(0.22, 0.6)))
			x += gap * rng.randf_range(0.25, 0.45)
		x += gap * rng.randf_range(0.5, 1.5)
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n: int = 1800
	var prev: Vector2 = Vector2.ZERO
	for i: int in n + 1:
		var px: float = lerpf(-110.0, 125.0, float(i) / n)
		var y: float = high * (0.16 + 0.10 * rough.get_noise_1d(px * 0.6 + 400.0))
		for p: Vector4 in peaks:
			var t: float = absf(px - p.x) / (p.z if px < p.x else p.w)
			y = maxf(y, p.y / (1.0 + pow(t, 3.2)))
		y *= 1.0 + 0.09 * rough.get_noise_1d(px * 3.0)
		var now: Vector2 = Vector2(px, y)
		if i > 0:
			for v: Vector2 in [Vector2(prev.x, -12.0), prev, now, Vector2(prev.x, -12.0), now, Vector2(now.x, -12.0)]:
				st.add_vertex(Vector3(v.x, v.y, 0.0))
		prev = now
	var m: MeshInstance3D = MeshInstance3D.new()
	m.mesh = st.commit()
	m.position.z = z
	m.material_override = paint(preload("res://look/silhouette.gdshader"))
	add_child(m)


func paint(s: Shader) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = s
	return m
