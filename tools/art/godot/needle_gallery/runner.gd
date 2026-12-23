class_name GalleryRunner
extends Sprite3D
## 试看用的主角：借 game/loco 里现成的跑和站，只为看清这条廊跑起来什么样，不进游戏。
## 图的存法见 tools/art/blender/anim/oil_pages.py：灰度，0–64 = 边上盖住多少，再往上都是实的。原点在脚底，纯黑不受光。

const FROM := "../../../../game/loco/"
const CLIPS: PackedStringArray = ["run", "idle"]
const INK := Color(0.045, 0.045, 0.05)
const LOOK := """shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform sampler2D cell : filter_linear_mipmap, repeat_disable;
uniform vec3 ink : source_color;
void fragment() {
	ALBEDO = ink;
	ALPHA = min(texture(cell, UV).r * 4.0, 1.0);
}"""
## 地上的倒影：同一张图上下翻过来，画在地底下，越往下越淡。隔着地看不看深度，出了楼板边就不画
const TWIN := """shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, depth_test_disabled;
uniform sampler2D cell : filter_linear_mipmap, repeat_disable;
uniform vec3 ink : source_color;
varying vec3 at;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 d = at - CAMERA_POSITION_WORLD;
	float z = CAMERA_POSITION_WORLD.z - d.z * CAMERA_POSITION_WORLD.y / d.y; // 从镜头看过去，落在地面哪里
	ALBEDO = ink;
	ALPHA = min(textureLod(cell, UV, 1.5).r * 4.0, 1.0) * 0.5 * exp(1.4 * at.y) * step(z, 4.84);
}"""
const TICK := 60.0
const SPEED := 4.375        ## 跑一秒几米：图上的脚就是按这个速度踩的，改了脚会打滑

var _cells := {}        # 段 → [[图, 脚离左边几像素, 脚离底边几像素], ...]，一格一个 tick
var _shade := Sprite3D.new()
var _twin := Sprite3D.new()


## 没有 game/loco 就不放人，返回 false
func open() -> bool:
	var dir := ProjectSettings.globalize_path("res://").path_join(FROM).simplify_path() + "/"
	if not FileAccess.file_exists(dir + "loco.json"):
		return false
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "loco.json"))
	var pages := {}
	for c: Array in d["clips"]:
		if not c[0] in CLIPS:
			continue
		var out := []
		for i in range(int(c[1]), int(c[1]) + mini(int(c[2]), 60)):
			var r: Array = d["oil"]["rects"][int(d["img"][i])]
			if not pages.has(r[0]):
				pages[r[0]] = Image.load_from_file("%soil_%d.png" % [dir, int(r[0])])
			out.append([_cell((pages[r[0]] as Image).get_region(Rect2i(r[1], r[2], r[3], r[4]))), r[5], r[4] - r[6]])
		_cells[c[0]] = out
	for s: Sprite3D in [self, _twin]:
		s.centered = false
		s.pixel_size = 1.0 / float(d["oil"]["px_per_m"])
		var m := ShaderMaterial.new()
		m.shader = Shader.new()
		m.shader.code = LOOK if s == self else TWIN
		m.render_priority = 2 if s == self else 0
		m.set_shader_parameter("ink", INK)
		s.material_override = m
	_twin.flip_v = true
	add_child(_twin)
	var g := GradientTexture2D.new()        # 脚下一小团影子
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(0.5, 0.0)
	g.gradient = Gradient.new()
	g.gradient.set_color(0, Color(INK, 0.55))
	g.gradient.set_color(1, Color(INK, 0.0))
	_shade.texture = g
	_shade.axis = Vector3.AXIS_Y
	_shade.pixel_size = 1.1 / 64.0
	_shade.position.y = 0.01
	_shade.render_priority = 1
	add_child(_shade)
	return true


## clip 放到第几秒，脸朝左还是朝右
func pose(clip: String, time: float, left: bool) -> void:
	var all: Array = _cells[clip]
	var c: Array = all[int(time * TICK) % all.size()]
	for s: Sprite3D in [self, _twin]:
		s.texture = c[0]
		s.flip_h = left
		(s.material_override as ShaderMaterial).set_shader_parameter("cell", c[0])
		s.offset = Vector2(c[1] - c[0].get_width() if left else -c[1], -c[2] if s == self else c[2] - c[0].get_height())


func _cell(im: Image) -> ImageTexture:
	im.convert(Image.FORMAT_L8)
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)
