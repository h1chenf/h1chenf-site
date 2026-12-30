extends MeshInstance3D
## 一处漏：一颗水珠攒大了掉下去，砸开几颗，再攒下一颗。接漏的一溜、毯子的下摆、挂着的箱子、石轮上头的牛角都用它。
##   var d := Drop.new(); d.down = 2.4; d.every = 2.1; add_child(d); d.position = 从哪儿掉
## 掉的样子在 shade/drop.gdshader 里，这儿只管什么时候掉。声音接 hit：碰着东西那一下。

signal hit(at: Vector3)                     ## 砸在哪儿（世界里的）

const S_DROP: Shader = preload("shade/drop.gdshader")
const G: float = 9.8

var down: float = 2.0                       ## 往下多少米碰着东西
var every: float = 2.0                      ## 几秒一滴；0 = 不自己滴，等 let_go()
var loose: float = 0.12                     ## 早晚差几成：漏雨不像钟
var splash: float = 1.0
var fat: float = 0.0042
var pull: Vector3 = Vector3(0, -G, 0)       ## 露天的写 (-1.6, -9.8, 0)，让风带着走
var pool: ShaderMaterial = null             ## 底下那盆水（shade/pool.gdshader），没有就不起圈
var at_pool: Vector2 = Vector2.ZERO         ## 砸在那盆水的哪儿（那片水面自己的坐标）
var _s: ShaderMaterial = ShaderMaterial.new()
var _since: float = -1.0
var _gap: float = 1.0
var _down: bool = false
var _hit: Vector4 = Vector4(0, 0, 99, 0)
var _was: Vector4 = Vector4(0, 0, 99, 0)
var _held: bool = false


func _ready() -> void:
	mesh = _ball()
	layers = 3
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3(-0.4, -down - 0.1, -0.4), Vector3(0.8, down + 0.5, 0.8))
	add_to_group("件")
	_s.shader = S_DROP
	set_surface_override_material(0, _s)
	for k: Array in [["down", down], ["fat", fat], ["splash", splash], ["pull", pull]]:
		_s.set_shader_parameter(k[0], k[1])
	_gap = every
	_since = -randf() * maxf(every, 0.1)
	_show()


## 让挂着的这颗现在就掉
func let_go() -> void:
	_since = 0.0
	_down = false
	_s.set_shader_parameter("seed", randf() * 100.0)


func falling() -> bool:
	return _since >= 0.0


## 停在松手以后第几秒（拍照用；负的 = 还挂着，-99 = 照常动）
func hold(sec: float) -> void:
	_held = sec > -90.0
	if _held:
		var land: float = sqrt(2.0 * down / G)
		_since = sec
		_hit = Vector4(at_pool.x, at_pool.y, sec - land, 1.0 if sec > land else 0.0)
		_show()


func light(k: float, skyline: float = 1000.0) -> void:
	_s.set_shader_parameter("light_", 0.34 * k)
	_s.set_shader_parameter("skyline", skyline)


func _process(delta: float) -> void:
	if _held:
		return
	var land: float = sqrt(2.0 * down / G)
	_since += delta
	_hit.z += delta
	_was.z += delta
	if _since >= land and not _down:
		_down = true
		_was = _hit
		_hit = Vector4(at_pool.x, at_pool.y, _since - land, 1.0)
		hit.emit(global_position + Vector3(0, -down, 0))
	if _down and _since > land + 0.45:           # 溅起来的都落回去了，攒下一颗
		if every > 0.0:
			_gap = maxf(every * randf_range(1.0 - loose, 1.0 + loose) - land - 0.45, 0.05)
			_since = -_gap
			_down = false
	elif _since >= 0.0 and _since < delta and not _down:
		_s.set_shader_parameter("seed", randf() * 100.0)
	_show()


func _show() -> void:
	_s.set_shader_parameter("since", _since if every > 0.0 or _since >= 0.0 else -9.0)
	_s.set_shader_parameter("hang", smoothstep(-minf(_gap, 1.4), -0.05, _since) if _since < 0.0 else 0.0)
	if pool != null:
		pool.set_shader_parameter("hit", _hit)
		pool.set_shader_parameter("was", _was)


static var _one: ArrayMesh = null


static func _ball() -> ArrayMesh:              # 七颗小圆球，一共四百来个三角，大家共用一份
	if _one != null:
		return _one
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k: int in 7:
		var n: int = 8 if k == 0 else 5
		var m: int = 6 if k == 0 else 4
		for i: int in m:
			for j: int in n:
				var c: Array[Vector3] = []
				for e: Vector2i in [Vector2i(i, j), Vector2i(i, j + 1), Vector2i(i + 1, j + 1), Vector2i(i + 1, j)]:
					var b: float = PI * e.x / m
					var a: float = TAU * e.y / n
					c.append(Vector3(sin(b) * cos(a), cos(b), sin(b) * sin(a)))
				for v: Vector3 in [c[0], c[1], c[2], c[0], c[2], c[3]]:
					st.set_normal(v)
					st.set_uv(Vector2(k, 0))
					st.add_vertex(v)
	_one = st.commit()
	return _one
