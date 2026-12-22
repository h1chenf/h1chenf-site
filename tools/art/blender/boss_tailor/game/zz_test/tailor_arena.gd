extends "res://oil/oil_room.gd"
## 云端试打裁缝用的场地：借残亭那一屏，把鹤和杂兵换成她。真正的场地（针塔二层风廊）以后另做，不会用这个。

const OilRoom: GDScript = preload("res://oil/oil_room.gd")
const Tailor: GDScript = preload("res://boss/tailor/tailor.gd")
const TailorData: GDScript = preload("res://boss/tailor/tailor_data.gd")
const TailorView: GDScript = preload("res://boss/tailor/tailor_view.gd")
const VIEW_MIN: float = 10.6               # 两个人挨得近时画面多宽（米）
const VIEW_MAX: float = 15.5
const FOG: Array = [[-3.2, -11.0], [3.0, 11.0]]      # 两头的石墙和主角一样黑，墙前面铺一层雾把人托出来（从哪米到哪米）
const FOG_TOP: float = 4.4
const SHIFT: float = 20.0 / 34.285714               # 整场往右挪一点，左边让开画的尽头

var _fogs: Array[Node2D] = []


## 进门前要备好的图：借来的那一屏和主角，加上她的。
static func art_list() -> PackedStringArray:
	return OilRoom.art_list() + TailorData.art_list()


func _ready() -> void:
	super()
	for v: Node2D in [crane_view] + foe_views:
		root2d.remove_child(v.front)
		root2d.remove_child(v)
		v.front.free()
		v.free()
	for f: Node2D in [crane_target] + foes:
		f.free()
	foes = []
	foe_views = []
	var t: Node2D = Tailor.new()
	t.setup(X0_PX, GROUND_PX, 2.6 + SHIFT)
	t.arena_min_m = -8.2 + SHIFT                     # 主角能走到的边再往里收 0.8 米：缩在墙角的人她也够得着
	t.arena_max_m = 5.0 + SHIFT
	crane_target = t
	crane_view = TailorView.new()
	crane_view.foe = t
	crane_view.room = self
	root2d.add_child(crane_view)
	root2d.move_child(crane_view, hero_refl.get_index() + 1)
	root2d.add_child(crane_view.front)
	root2d.move_child(crane_view.front, sparks.get_index() + 1)
	for e: Array in FOG:
		var fog: Node2D = Node2D.new()
		var fm: ShaderMaterial = ShaderMaterial.new()
		fm.shader = preload("res://oil/shaders/ground_haze.gdshader")
		fm.set_shader_parameter("noise_tex", _noise)
		fm.set_shader_parameter("mist_color", MIST)
		fm.set_shader_parameter("len_m", absf(float(e[1]) - float(e[0])))
		fm.set_shader_parameter("density", 0.62)
		fog.material = fm
		fog.draw.connect(_draw_fog.bind(fog, float(e[0]), float(e[1])))
		root2d.add_child(fog)
		root2d.move_child(fog, hero_refl.get_index())
		_fogs.append(fog)
	layout_overlay()


func _draw_fog(n: Node2D, a: float, b: float) -> void:
	var py: float = S["play_y"]
	var c: Color = Color.WHITE
	n.draw_polygon(PackedVector2Array([project(B(a, py, FOG_TOP)), project(B(b, py, FOG_TOP)), project(B(b, py, 0.0)), project(B(a, py, 0.0))]),
			PackedColorArray([c, c, c, c]), PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))


func layout_overlay() -> void:
	super()
	for f: Node2D in _fogs:
		(f.material as ShaderMaterial).set_shader_parameter("t", clock)
		f.queue_redraw()


## 镜头把两个人都框进来：挨得近就推近，她跳起来、滑远了就拉开。
func step_camera(delta: float, snap: bool = false) -> void:
	var gw: float = float(S["cam"]["view_w_game"])
	var dw: float = float(S["cam"]["view_w_duel"])
	var bx: float = crane_target.oil_x()
	var top: float = (GROUND_PX - crane_target.hurt_rect().position.y) / PX_PER_M
	if crane_target.clip["name"] == "zhui2":        # 坠裁要跳到六米多高，镜头先让开，不等她跳
		top = maxf(top, 6.8)
	var vw: float = clampf(maxf(absf(hero_x - bx) + 7.0, (top + 0.7) / 0.85 * 16.0 / 9.0), VIEW_MIN, VIEW_MAX)
	var want: float = (gw - vw) / (gw - dw)
	zoom_t = want if snap else lerpf(zoom_t, want, 1.0 - exp(-delta * (5.5 if want < zoom_t else 1.8)))
	vw = lerpf(gw, dw, zoom_t)
	var x: float = lerpf(hero_x, bx, 0.45)
	cam_x = clampf(x if snap else lerpf(cam_x, x, 1.0 - exp(-delta * 3.5)), -8.8 + vw * 0.5, 10.5 - vw * 0.5)
