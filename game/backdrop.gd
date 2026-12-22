extends CanvasLayer
## 远景每层以世界像素对齐。保留原针塔模型和 8 km 视差，云只穿塔腰。
const Level: GDScript = preload("res://level.gd")
const LAYERS: Array[Array] = [
	["cloudlight", 0.003, -54, 0],
	["far_tower", 0.0075, -770, -35],
	["veil", 0.011, -124, -6],
	["karst1", 0.014, 0, 0],
	["karst2", 0.033, 0, 0],
	["karst3", 0.065, 0, 0],
	["veil", 0.082, -35, 80],
	["karst4", 0.097, 0, 0],
	["karst5", 0.150, 0, 0],
]
var _sprites: Array[Sprite2D] = []
var _time: float = 0.0

func _ready() -> void:
	layer = -10
	var textures: Dictionary = {}
	for entry: Array in LAYERS:
		var s: Sprite2D = Sprite2D.new()
		var id: String = entry[0]
		if not textures.has(id):
			textures[id] = Level.load_tex(id)
		s.texture = textures[id]
		s.centered = false
		s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		if id == "far_tower":
			s.scale = Vector2(1.25, 1.25)
			var mat: ShaderMaterial = ShaderMaterial.new()
			mat.shader = preload("res://shaders/needle.gdshader")
			mat.set_shader_parameter("ivory",preload("res://palette.gd").c("white_tower"))
			mat.set_shader_parameter("fire",preload("res://palette.gd").c("peak_flame"))
			s.material = mat
		if id == "veil" and entry[3] > 0:
			s.modulate.a = 0.44
		add_child(s)
		_sprites.append(s)

func _process(delta: float) -> void:
	_time += delta

func scroll(cam_left: float, cam_top: float) -> void:
	var origin: Vector2 = Vector2(cam_left - Level.CAM_MIN, cam_top)
	for i: int in range(_sprites.size()):
		var entry: Array = LAYERS[i]
		var drift: float = 0.0
		if entry[0] == "veil":
			drift = 26.0 * sin(_time * 0.046 + float(i))
		var offset: Vector2 = Vector2(float(entry[2])+drift, float(entry[3]))
		_sprites[i].position = (offset - origin * float(entry[1])).round()
