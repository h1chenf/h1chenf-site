extends "res://oil/oil_room.gd"
## 云端试打裁缝用的场地：借残亭那一屏，把鹤和杂兵换成她。真正的场地（针塔二层风廊）以后另做，不会用这个。

const Tailor: GDScript = preload("res://boss/tailor/tailor.gd")
const TailorView: GDScript = preload("res://boss/tailor/tailor_view.gd")
const VIEW_MIN: float = 10.6               # 两个人挨得近时画面多宽（米）
const VIEW_MAX: float = 15.5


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
	t.setup(X0_PX, GROUND_PX, 4.0)
	t.arena_min_m = -8.2                     # 主角能走到的边再往里收 0.8 米：缩在墙角的人她也够得着
	t.arena_max_m = 9.3
	crane_target = t
	crane_view = TailorView.new()
	crane_view.foe = t
	crane_view.room = self
	root2d.add_child(crane_view)
	root2d.move_child(crane_view, hero_refl.get_index() + 1)
	root2d.add_child(crane_view.front)
	root2d.move_child(crane_view.front, sparks.get_index() + 1)
	layout_overlay()


## 镜头把两个人都框进来：挨得近就推近，她跳起来、滑远了就拉开。
func step_camera(delta: float, snap: bool = false) -> void:
	var gw: float = float(S["cam"]["view_w_game"])
	var dw: float = float(S["cam"]["view_w_duel"])
	var bx: float = crane_target.oil_x()
	var top: float = (GROUND_PX - crane_target.hurt_rect().position.y) / PX_PER_M
	var vw: float = clampf(maxf(absf(hero_x - bx) + 7.0, (top + 0.7) / 0.85 * 16.0 / 9.0), VIEW_MIN, VIEW_MAX)
	var want: float = (gw - vw) / (gw - dw)
	zoom_t = want if snap else lerpf(zoom_t, want, 1.0 - exp(-delta * 2.2))
	vw = lerpf(gw, dw, zoom_t)
	var x: float = clampf(lerpf(hero_x, bx, 0.45), -9.4 + vw * 0.5, 10.5 - vw * 0.5)
	cam_x = x if snap else lerpf(cam_x, x, 1.0 - exp(-delta * 3.5))
