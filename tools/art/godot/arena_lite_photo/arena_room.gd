extends "res://oil/oil_room.gd"
## 轻量场地（ArenaLite）当游戏里的一间房。主角的操作、物理、招式还是 player.gd 那一套，照残亭（oil_room.gd）的办法叠在画面上；
## 残亭的远景板、雨、鹤都不要，换成一座真的 3D 场地。
##
## 像素世界里只有一条平地和两头两道墙：墙在哪、镜头能左右挪多少，都写在场地自己的 场地.json 里（walk、pan）。
## 人从一头走到另一头，镜头跟着从最左挪到最右，走到哪头那头就露出来。

const Arena: GDScript = preload("res://arena/arena.gd")
const FOLLOW: float = 5.6                  # 镜头跟人多紧：每秒追上去的快慢

var dir: String = ""                       # 场地放在哪个文件夹（room.gd 照 rooms.gd 的 arena 给）
var model: String = ""                     # 里头的 glb 叫什么
var arena: Node3D
var wide: float = 1.0                      # 镜头前一米，画面有多宽（米）
var walk: Array = [-9.0, 9.0]
var pan: Array = [0.0, 0.0]


func _ready() -> void:
	arena = Arena.new()
	add_child(arena)
	arena.open(dir, model)
	walk = arena.table["walk"]
	pan = arena.table["pan"]
	wide = float(arena.table["camera"]["wide"])
	S = {"cam": {"view_w_game": SW / 3.0 / PX_PER_M, "view_w_duel": SW / 3.0 / PX_PER_M}, "play_y": 0.0, "floor_front_y": -30.0}
	hero_meta = _json("hero/hero.json")
	_noise = tex("brush_noise")
	cam = Camera3D.new()
	add_child(cam)
	cam.current = true
	var e: WorldEnvironment = WorldEnvironment.new()
	e.environment = arena.world()
	add_child(e)
	_build_2d()
	layout_overlay()


func place_camera() -> void:
	arena.aim(cam, cam_x + shake_m.x)
	cam.position.y += shake_m.y


func project(p: Vector3) -> Vector2:
	var v: Vector3 = cam.global_transform.affine_inverse() * p
	return Vector2((0.5 + v.x / -v.z / wide) * SW, SH * 0.5 - v.y / -v.z / wide * SW)


func _build_2d() -> void:
	ui = CanvasLayer.new()
	ui.layer = 2
	add_child(ui)
	root2d = Node2D.new()
	root2d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	ui.add_child(root2d)
	hero_refl = _figure(preload("res://oil/shaders/hero_reflect.gdshader"), {"fade_px": 190.0, "strength": 0.5, "ink": Vector3(0.42, 0.44, 0.52)})
	hero_refl.flip_v = true
	hero = _figure(preload("res://oil/shaders/hero_figure.gdshader"), {"edge_eat": 4.8, "rim_px": 6.0, "noise_scale": 0.005})
	sparks = Node2D.new()
	sparks.draw.connect(_draw_sparks)
	root2d.add_child(sparks)


func _figure(shader: Shader, set_: Dictionary) -> Sprite2D:
	var s: Sprite2D = Sprite2D.new()
	s.centered = false
	s.region_enabled = true
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("noise_tex", _noise)
	for k: String in set_:
		m.set_shader_parameter(k, set_[k])
	s.material = m
	root2d.add_child(s)
	return s


func layout_overlay() -> void:
	place_camera()
	var o: Vector2 = project(Vector3.ZERO)
	_ppm = project(Vector3.RIGHT).x - o.x
	var s: float = _ppm / float(hero_meta["px_per_m"])
	var face: float = float(player.actor.facing) if player != null else 1.0
	hero.position = project(Vector3(hero_x, hero_z, 0))
	hero.scale = Vector2(s * face, s)
	hero_refl.position = project(Vector3(hero_x, -hero_z, 0))
	hero_refl.scale = Vector2(s * face, s)
	(hero_refl.material as ShaderMaterial).set_shader_parameter("clip_y", SH)
	sparks.queue_redraw()


func step_camera(delta: float, snap: bool = false) -> void:
	var t: float = clampf((hero_x - float(walk[0])) / (float(walk[1]) - float(walk[0])), 0.0, 1.0)
	var want: float = lerpf(float(pan[0]), float(pan[1]), t)
	cam_x = want if snap else lerpf(cam_x, want, 1.0 - exp(-delta * FOLLOW))


func _process(delta: float) -> void:
	_sync_hero()
	step_camera(delta)
	layout_overlay()


## 这间要用的图：只有主角的（场地自己的贴图跟着 glb 一起装）。
static func art_list() -> PackedStringArray:
	var names: PackedStringArray = PackedStringArray(["oil/art/brush_noise"])
	names.append_array(SkillBook.oil_art())
	names.append_array(HeroLoco.oil_names())
	var anims: Dictionary = ArtCache.table("res://oil/art/hero/hero.json")["anims"]
	for a: String in anims:
		names.append_array(ArtCache.paged(ART + "hero/" + a, anims[a]))
	return names
