extends Node2D
## 路边的一盏油灯（12-24）：小石龛里一盏黄铜油灯。没点时是冷的，点亮以后龛里一团暖光。
## 走到跟前按 E：第一次点亮，以后歇脚，都回满血并存盘（main.gd 的 use_lamp）。复生时灯火晃一下（sway）。
## 灯在哪见 lamps.gd；图是 art/lamp.png，左半张没点、右半张点着（仓库 tools/art/blender/lamp）。

const ArtCache: GDScript = preload("res://art_cache.gd")
const Palette: GDScript = preload("res://palette.gd")
const Lamps = preload("res://lamp/lamps.gd")
const ART: String = "lamp"
const REACH: float = 30.0                    # 离灯多近按得到（像素，约 0.9 米）
const FLAME: Vector2 = Vector2(5, -25)       # 火苗在灯座脚底往上多少
const POOL: Vector2 = Vector2(116, 96)       # 光圈大小
const ENERGY: float = 0.26

var id: String = ""
var lit: bool = false
var _body: Sprite2D
var _fire: Sprite2D                          # 点着的那半张，盖在没点的上面，亮起来时淡入
var _glow: ColorRect
var _mat: ShaderMaterial
var _on: float = 0.0                         # 0 没点 → 1 点亮
var _sway: float = -1.0                      # 晃到哪儿了（秒），-1 = 没在晃


func setup(id_: String, lit_: bool) -> void:
	id = id_
	lit = lit_
	_on = 1.0 if lit else 0.0
	position = Lamps.foot(id)


func _ready() -> void:
	z_index = 3                              # 主角（5）后面
	_glow = ColorRect.new()
	_glow.size = POOL
	_glow.position = (FLAME - POOL * 0.5).round()
	_glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/lamplight.gdshader")
	_mat.set_shader_parameter("source", Palette.c("shop_lamp_glow"))
	_mat.set_shader_parameter("phase", position.x)
	_mat.set_shader_parameter("flicker", 0.038)
	_glow.material = _mat
	_body = _half(0)
	_fire = _half(1)
	add_child(_glow)
	_show()


func _half(i: int) -> Sprite2D:
	var s: Sprite2D = Sprite2D.new()
	s.texture = ArtCache.tex(ART)
	var w: int = s.texture.get_width() / 2
	var h: int = s.texture.get_height()
	s.region_enabled = true
	s.region_rect = Rect2(i * w, 0, w, h)
	s.centered = false
	s.position = Vector2(-w / 2, -h + 4)     # 图最下面 4 行是埋进路面的
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(s)
	return s


func near(x: float) -> bool:
	return absf(x - position.x) <= REACH


func light() -> void:
	lit = true


## 灯火晃一下：有人在这盏灯旁回来了，或者歇了一下。
func sway() -> void:
	_sway = 0.0


## 现在照得多亮（0–1）。主角身上的暖边也用它。
func power() -> float:
	var k: float = _on
	if _sway >= 0.0:
		k *= 1.0 - 0.55 * exp(-_sway * 4.0) * absf(cos(_sway * 11.0))
	return k


func _process(delta: float) -> void:
	if lit and _on < 1.0:
		_on = minf(_on + delta / 0.45, 1.0)
	if _sway >= 0.0:
		_sway += delta
		if _sway > 1.2:
			_sway = -1.0
	_show()


func _show() -> void:
	var k: float = roundf(power() * 8.0) / 8.0       # 一档档变，和别的灯一样
	_fire.modulate.a = minf(k * 1.6, 1.0)
	_glow.visible = k > 0.0
	_mat.set_shader_parameter("energy", ENERGY * k)
