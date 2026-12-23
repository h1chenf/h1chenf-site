extends "res://oil/oil_room.gd"
## 入火世界的一处（FirePlace）当游戏里的一间房。主角的操作、物理、招式还是 player.gd 那一套，照残亭（oil_room.gd）的办法叠在画面上。
## 像素世界里只有一条平地和两头两道墙；人走到哪、镜头怎么跟，都写在这一处的 场景.json 的 walk 里：
##   x     人能走到哪两头（米）              cam    平时用哪个镜头
##   pan   镜头左右能挪到哪两头（米）        lead   镜头比人多看前头几米
##   into  true = 往画面里头走：往左按就是往前，镜头跟着往里推，画他的背影
##   push  {from, to, cam}：人从 from 走到 to，镜头推到另一个
##   gate  {x, mat}：雾门。关着时人过不去；open_gate() 开

const Place: GDScript = preload("res://fire/place.gd")
const FOLLOW: float = 3.4                  # 镜头跟人多紧：每秒追上去的快慢
const OPEN_SECONDS: float = 3.2            # 雾门散开要几秒；散到一半人就能过

var dir: String = ""                       # 这一处放在哪个文件夹（room.gd 照 rooms.gd 的 fire 给）
var place: Node3D
var w: Dictionary = {}
var c: Dictionary = {}                     # 现在的镜头
var gone: float = 0.0                      # 往画面里推了多远（米）
var push_t: float = 0.0
var gate: float = 1.0                      # 雾门开了几成
var opening: bool = false
var wall: StaticBody2D = null
var shade: Sprite2D
var back: MeshInstance3D = null            # 背影
var _rows: Dictionary = {}


func _ready() -> void:
	place = Place.new()
	add_child(place)
	place.open(dir)
	w = place.spec["walk"]
	if place.has_node("主角"):
		place.get_node("主角").hide()        # 出图时站着比大小的那个
	S = {"cam": {"view_w_game": SW / 3.0 / PX_PER_M, "view_w_duel": SW / 3.0 / PX_PER_M}, "play_y": 0.0, "floor_front_y": -30.0}
	hero_meta = _json("hero/hero.json")
	_noise = tex("brush_noise")
	c = (place.spec["camera"][w["cam"]] as Dictionary).duplicate()
	var e: WorldEnvironment = WorldEnvironment.new()
	e.environment = place.world()
	add_child(e)
	if w.get("into", false):
		_build_back()
	if w.has("gate"):
		gate = 0.0
		_wall.call_deferred()
	_build_2d()
	layout_overlay()


func place_camera() -> void:
	place.aim(c, Vector3(cam_x + shake_m.x, gone, shake_m.y))
	cam = place.cam


func project(p: Vector3) -> Vector2:
	var q: Vector3 = p - cam.position
	var k: float = float(c["f"]) / -q.z * SW / 1344.0
	return Vector2(SW * 0.5 + q.x * k, SH * 0.5 + (float(c["yh"]) - 384.0) * SW / 1344.0 - q.y * k)


func _build_2d() -> void:
	ui = CanvasLayer.new()
	ui.layer = 2
	add_child(ui)
	root2d = Node2D.new()
	root2d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	ui.add_child(root2d)
	shade = Sprite2D.new()                     # 脚下一小片影子，人才踩得住地
	var g: GradientTexture2D = GradientTexture2D.new()
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.gradient = Gradient.new()
	g.gradient.set_color(0, Color(0, 0, 0, float(w.get("shade", 0.5))))
	g.gradient.set_color(1, Color(0, 0, 0, 0))
	shade.texture = g
	root2d.add_child(shade)
	hero_refl = Sprite2D.new()                 # 残亭那边要用到这个名字；这几处的地都不照人
	hero_refl.region_enabled = true
	hero = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	hero.visible = back == null
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://oil/shaders/hero_figure.gdshader")
	for k: Array in [["noise_tex", _noise], ["edge_eat", 4.8], ["rim_px", 6.0], ["noise_scale", 0.005]]:
		m.set_shader_parameter(k[0], k[1])
	hero.material = m
	root2d.add_child(hero)
	var hr: ShaderMaterial = ShaderMaterial.new()
	hr.shader = preload("res://oil/shaders/hero_reflect.gdshader")
	hero_refl.material = hr
	hero_refl.visible = false
	hero.add_child(hero_refl)
	sparks = Node2D.new()
	sparks.draw.connect(_draw_sparks)
	root2d.add_child(sparks)


func layout_overlay() -> void:
	place_camera()
	var o: Vector2 = project(Vector3.ZERO)
	_ppm = project(Vector3.RIGHT).x - o.x
	var s: float = _ppm / float(hero_meta["px_per_m"])
	var face: float = float(player.actor.facing) if player != null else 1.0
	hero_refl.visible = false
	if back != null:
		var at: Vector3 = Vector3(0, hero_z, -_way())
		back.position = at
		_pose_back()
		shade.position = project(Vector3(0, 0, at.z))
		_ppm = float(c["f"]) / (cam.position.z - at.z) * SW / 1344.0
	else:
		hero.position = project(Vector3(hero_x, hero_z, 0))
		hero.scale = Vector2(s * face, s)
		shade.position = project(Vector3(hero_x, 0, 0))
	shade.scale = Vector2(1.5, 0.16) * _ppm / 64.0 * (1.0 - 0.5 * minf(hero_z, 1.0))
	sparks.queue_redraw()


func _way() -> float:        # 往画面里走了几米
	return float(w["x"][1]) - hero_x


func step_camera(delta: float, snap: bool = false) -> void:
	var t: float = 1.0 if snap else 1.0 - exp(-delta * FOLLOW)
	if w.get("into", false):
		gone = lerpf(gone, _way(), t)
		return
	if w.has("push"):
		var q: Dictionary = w["push"]
		push_t = lerpf(push_t, smoothstep(float(q["from"]), float(q["to"]), hero_x), 1.0 if snap else 1.0 - exp(-delta * 2.4))
		var a: Dictionary = place.spec["camera"][w["cam"]]
		var b: Dictionary = place.spec["camera"][q["cam"]]
		for k: String in a:
			c[k] = lerpf(float(a[k]), float(b[k]), push_t)
		# 推近的时候地要一直在画面里同一个高度附近，所以远近按倒数走，不是匀着走
		c["D"] = 1.0 / lerpf(1.0 / float(a["D"]), 1.0 / float(b["D"]), push_t)
	var want: float = clampf(hero_x + float(w.get("lead", 0.0)), float(w["pan"][0]), float(w["pan"][1]))
	want = lerpf(want, 0.0, push_t)
	cam_x = lerpf(cam_x, want, t)


func _process(delta: float) -> void:
	clock += delta
	_sync_hero()
	if opening and gate < 1.0:
		gate = minf(gate + delta / OPEN_SECONDS, 1.0)
		if gate > 0.5 and wall != null:
			wall.queue_free()
			wall = null
	if w.has("gate"):
		place.mat(w["gate"]["mat"]).set_shader_parameter("open", smoothstep(0.0, 1.0, gate))
	step_camera(delta)
	layout_overlay()


func set_rain(_on: bool) -> void:
	pass


# ---------------- 雾门 ----------------
## 条件够了就叫这个：雾散开，人能进。条件是什么还没定。
func open_gate() -> void:
	opening = true


func _wall() -> void:
	wall = StaticBody2D.new()
	wall.collision_layer = 1
	var r: RectangleShape2D = RectangleShape2D.new()
	r.size = Vector2(40, 600)
	var s: CollisionShape2D = CollisionShape2D.new()
	s.shape = r
	s.position = Vector2(X0_PX + (float(w["gate"]["x"]) + float(S["cam"]["view_w_game"]) * 0.5) * PX_PER_M - 20.0, GROUND_PX - 200.0)
	wall.add_child(s)
	get_parent().add_child(wall)


# ---------------- 背影 ----------------
func _build_back() -> void:
	var d: String = dir.get_base_dir() + "/主角_背/"
	var t: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(d + "表.json"))
	_rows = t["clips"]
	var n: int = int(t["points"])
	var img: Image = Image.create_from_data(n, int(t["rows"]), false, Image.FORMAT_RGBAH, FileAccess.get_file_as_bytes(d + "姿势.bin"))
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	var v: PackedVector3Array = PackedVector3Array()
	v.resize(n)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = FileAccess.get_file_as_bytes(d + "三角.bin").to_int32_array()
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = preload("res://fire/shade/walker.gdshader")
	m.set_shader_parameter("pose", ImageTexture.create_from_image(img))
	back = MeshInstance3D.new()
	back.mesh = mesh
	back.material_override = m
	back.extra_cull_margin = 16384.0
	add_child(back)


func _pose_back() -> void:
	if player == null or player.actor.loco == null:
		return
	var l: RefCounted = player.actor.loco
	var name_: String = l.clip()
	var k: float = float(l.id - l.at(name_, 0)) * 0.5
	var loop: bool = name_ in ["walk", "run", "idle"]
	if not _rows.has(name_):
		name_ = "idle"
		k = 0.0
	var r: Array = _rows[name_]
	var i: int = int(k)
	var j: int = (i + 1) % int(r[1]) if loop else mini(i + 1, int(r[1]) - 1)
	(back.material_override as ShaderMaterial).set_shader_parameter("row", Vector3(float(r[0]) + i, float(r[0]) + j, k - i))


## 这间要用的图：只有主角的（场地自己的贴图装的时候一起读）。
static func art_list() -> PackedStringArray:
	var names: PackedStringArray = PackedStringArray(["oil/art/brush_noise"])
	names.append_array(SkillBook.oil_art())
	names.append_array(HeroLoco.oil_names())
	var anims: Dictionary = ArtCache.table("res://oil/art/hero/hero.json")["anims"]
	for q: String in anims:
		names.append_array(ArtCache.paged(ART + "hero/" + q, anims[q]))
	return names
