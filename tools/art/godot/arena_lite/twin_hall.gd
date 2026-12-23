class_name TwinHall
extends ArenaLite
## 白蜡双拱大殿：光已经烘在图里；地面的倒影由地底下另一个镜头现画，镜头左右滑、人走动，倒影都跟着。
##
## 横着两屏：人走 z = 0 这条线，x 在 ±WALK 以内；镜头用 frame() 摆，跟着人左右滑，最多滑 PAN 米。
## 烘过第二套光的（图0暗.png 起的几张在），能一半亮、一半只剩蜡烛，用 lights() 换。

## 镜头停在正中时在哪；往上仰多少；焦距 ÷ 画面宽
const EYE := Vector3(0, 1.4261, 8.0403)
const TILT := deg_to_rad(19.6)
const LENS := 511.0 / 1344.0
const PAN := 9.0        ## 镜头从正中往左右各能滑几米
const WALK := 16.25        ## 人左右各能走到哪，再往外是蜡坝
const FLOOR := 1 << 1        ## 地面和矮台单独一层，地底下的镜头不看它们
const HIGH := 1 << 2        ## 云、塔尖这些高处的，倒影里照不到，也不画
const BELOW := 1 << 3        ## 只给地底下的镜头看的：矮台的边
const UP := Vector2(-0.02, 0.36)        ## 倒影要看多低到多高（每米远抬高几米）
const SIDE := 1.27        ## 倒影要看多宽（每米远往旁边几米）
## 半透明的件从远到近怎么画。引擎按每件的正中排，又高又宽的件会排错：正中那束线该画在光柱前头，不然被冲淡
const ORDER: Array[String] = ["线_后", "线_高处_后", "尽头的雾", "天窗的白", "光柱", "线_高处_中", "线_中", "烛晕", "线_高处_前", "线_前"]

const SWAP := 0.9        ## 两个影子换边，光换过去要几秒

## 倒影画多细：1 = 和屏幕一样，0 = 不要倒影（最省）
@export_range(0.0, 1.0) var mirror_scale := 0.75

## 有没有第二套光（天光收掉、只剩蜡烛）
var night := false

var _mirror: SubViewport
var _below: Camera3D
var _floor: Array[ShaderMaterial] = []
var _edge := 0.0        ## 明暗的分界现在在哪（x）
var _side := 1.0        ## 现在哪边暗：右边 1，左边 -1，正在换就在中间
var _want := 1.0
var _stand := PackedVector4Array([Vector4.ZERO, Vector4.ZERO, Vector4.ZERO])


func open(dir: String, model: String) -> void:
	_mats["天"] = _mat("twin_sky")
	super(dir, model)
	_mats["天"].set_shader_parameter("fog", fog)
	_mats["天"].set_shader_parameter("fog_start", fog_start)
	_mats["天"].set_shader_parameter("fog_half", fog_half)
	for k: String in ["光团", "光柱"]:        # 天窗漏下来的光不再隔一层雾，不然天窗发灰
		_mats[k].set_shader_parameter("fog", _v3(view["air"][k]))
	if view.has("night"):
		_second(dir, view["night"])
	for n: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		var turn := ORDER.find_custom(func(head: String) -> bool: return n.name.begins_with(head))
		if turn >= 0:
			n.sorting_use_aabb_center = false        # 每件的原点都在同一处，先后就只看下面这个数
			n.sorting_offset = turn * 100.0
		if n.name.begins_with("地_") or n.name.begins_with("矮台"):
			var dais := n.name.begins_with("矮台")
			if dais:        # 台子自己也要映在地上，但不能照着自己的倒影画，另放一份普通的
				var twin := n.duplicate() as MeshInstance3D
				twin.layers = BELOW
				n.add_sibling(twin)
			n.layers = FLOOR
			for s in n.mesh.get_surface_count():
				var m := _mat("twin_dais" if dais else "twin_floor")
				if dais:
					m.set_shader_parameter("room", view.get("bar_room", 1.0))
				else:
					m.set_shader_parameter("room", view.get("room", {}).get("地_", 1.0))
					for k: String in ["tex", "night", "top"]:
						m.set_shader_parameter(k, (n.get_surface_override_material(s) as ShaderMaterial).get_shader_parameter(k))
				n.set_surface_override_material(s, m)
				_floor.append(m)
				_mats["地%d" % _floor.size()] = m        # 整场压暗的时候一起压
		elif n.name.begins_with("高处") or n.name.begins_with("线_高处"):
			n.layers = HIGH
	if mirror_scale > 0.0:
		_dig()


## 第二套光：每张图旁边那张“几倍”，和雾、天窗、光柱在暗的那套里是什么颜色
func _second(dir: String, d: Dictionary) -> void:
	var i := 0
	while _mats.has("图%d" % i):
		if not ResourceLoader.exists("%s/图%d暗.png" % [dir, i]):
			return
		_mats["图%d" % i].set_shader_parameter("night", load("%s/图%d暗.png" % [dir, i]))
		_mats["图%d" % i].set_shader_parameter("top", d["top"])
		i += 1
	night = true
	_mats["天"].set_shader_parameter("night", _v3(d["sky"]))
	_mats["天"].set_shader_parameter("night_fog", _v3(d["fog"]))
	for k: String in d["air"]:
		_mats[k].set_shader_parameter("night", _v3(d["air"][k]))
	for k: String in ["光团", "光柱"]:
		_mats[k].set_shader_parameter("night_fog", _v3(d["air"][k]))


## 地底下的镜头
func _dig() -> void:
	_mirror = SubViewport.new()
	_mirror.name = "倒影"
	_mirror.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_mirror)
	_below = Camera3D.new()
	_below.projection = Camera3D.PROJECTION_FRUSTUM
	_below.keep_aspect = Camera3D.KEEP_WIDTH
	_below.cull_mask = 0xFFFFF & ~(FLOOR | HIGH)
	_below.environment = Environment.new()        # 倒影里不要晕光
	_below.environment.background_mode = Environment.BG_COLOR
	_below.environment.background_color = Color(fog.x, fog.y, fog.z).linear_to_srgb()
	_mirror.add_child(_below)
	for m in _floor:
		m.set_shader_parameter("mirror", _mirror.get_texture())
		m.set_shader_parameter("mirrored", 1.0)


func _mat(shader: String) -> ShaderMaterial:
	var m := super({"baked": "twin_baked", "flame": "twin_flame", "thread": "twin_thread", "bars": "twin_bars", "air": "twin_air"}.get(shader, shader))
	var d: Dictionary = view.get("night", {})
	if shader in ["thread", "air"]:
		m.set_shader_parameter("behind", behind)
		m.set_shader_parameter("night_behind", d.get("behind", 0.09))
	if shader == "bars":
		m.set_shader_parameter("room", view.get("bar_room", 1.0))
	if shader in ["baked", "thread", "bars", "air", "twin_floor", "twin_dais"]:
		m.set_shader_parameter("fog", fog)
		m.set_shader_parameter("fog_start", fog_start)
		m.set_shader_parameter("fog_half", fog_half)
	for k: String in ["cool", "warm"]:
		if d.has(k):
			m.set_shader_parameter(k, _v3(d[k]))
	if d.has("fog"):
		m.set_shader_parameter("night_fog", _v3(d["fog"]))
	return m


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or _below == null:
		return
	var wide := int(get_viewport().get_visible_rect().size.x * mirror_scale)
	_mirror.size = Vector2i(wide, maxi(int(wide * (UP.y - UP.x) / (2.0 * SIDE)), 2))
	_below.near = 0.3
	_below.far = cam.far
	_below.size = 2.0 * SIDE * _below.near
	_below.frustum_offset = Vector2(0, (UP.x + UP.y) * 0.5 * _below.near)
	# 镜头照着地面翻下去：位置上下反，平着朝镜头朝的方向看
	var at := cam.global_position * Vector3(1, -1, 1)
	var ahead := -cam.global_basis.z * Vector3(1, 0, 1)
	_below.look_at_from_position(at, at + ahead.normalized(), Vector3.UP)
	# 投影自己算：锁宽度的时候，get_camera_projection() 给的和引擎真画的对不上
	var look := Projection.create_frustum(-SIDE * _below.near, SIDE * _below.near, UP.x * _below.near, UP.y * _below.near, _below.near, _below.far)
	for m in _floor:
		m.set_shader_parameter("mirror_eye", at)
		m.set_shader_parameter("mirror_view", look * Projection(_below.global_transform.affine_inverse()))


## 换光。much：天光收掉多少，0 = 全亮，1 = 只剩蜡烛。
## 打双影时只收一半：at 是分界在哪（两个影子正当中的 x）；side 是哪边暗，右边 1、左边 -1，换边时让它慢慢从 1 走到 -1。
## whole：另外那一半也跟着收几成，1 = 整间一起收，不管分界
func lights(much: float, at := 0.0, side := 1.0, whole := 0.0) -> void:
	for m: ShaderMaterial in _mats.values():
		m.set_shader_parameter("dusk", much if night else 0.0)
		m.set_shader_parameter("edge", at)
		m.set_shader_parameter("dark_side", side)
		m.set_shader_parameter("halves", 1.0 - whole)


## 打双影时每帧叫一次：黑的站亮的半边，白的站暗的半边，分界在他们正当中。
## 分界慢慢跟着挪；他们换了边，光也慢慢换过去。两个人贴在一起的时候先不换，免得来回跳。
func follow(black: Vector3, white: Vector3, dt: float) -> void:
	var gap := white.x - black.x
	if absf(gap) > 0.8:
		_want = signf(gap)
	_edge = lerpf(_edge, (black.x + white.x) * 0.5, 1.0 - exp(-dt * 5.0))
	_side = move_toward(_side, _want, dt * 2.0 / SWAP)
	lights(1.0, _edge, smoothstep(-1.0, 1.0, _side) * 2.0 - 1.0)


## 人站在哪，脚下就压一块浅影子。最多三个（主角和两个影子）：i 是第几个，tall 是多高，deep 是影子多深，0 = 不要了
func shade(i: int, at: Vector3, tall := 1.75, deep := 0.5) -> void:
	_stand[i] = Vector4(at.x, at.z, tall * 0.42, deep * clampf(1.0 - at.y / tall, 0.0, 1.0))        # 跳起来影子就淡
	for m in _floor:
		m.set_shader_parameter("stand", _stand)


## 这间该怎么摆镜头。x：镜头横着滑到哪（一般就是人的 x，超过 ±PAN 就停住）
static func frame(cam: Camera3D, x := 0.0) -> void:
	cam.projection = Camera3D.PROJECTION_PERSPECTIVE
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.fov = rad_to_deg(2.0 * atan(0.5 / LENS))
	cam.near = 0.3
	cam.far = 400.0
	cam.cull_mask = 0xFFFFF & ~BELOW
	cam.position = EYE + Vector3(clampf(x, -PAN, PAN), 0, 0)
	cam.rotation = Vector3(TILT, 0, 0)
