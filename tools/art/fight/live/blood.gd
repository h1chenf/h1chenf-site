extends Control
## 左上角几滴血：用粉笔点的，大小和位置照 taper/ui/hud.gd。
var main: Node3D
const PAPER: Color = Color(0.863, 0.863, 0.831)


func _init(m: Node3D) -> void:
	main = m
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _draw() -> void:
	var r: float = 13.0
	for i: int in main.hero.Nums.HP:
		var c: Vector2 = Vector2(48.0 + r + i * r * 3.0, 64.0)
		var drop: PackedVector2Array = [c + Vector2(0.0, -r * 2.1)]
		for k: int in 19:
			drop.append(c + Vector2.from_angle(lerpf(-0.55, PI + 0.55, k / 18.0)) * r)
		if i < main.hero.hp:
			draw_colored_polygon(drop, Color(PAPER, 0.85))
		drop.append(drop[0])
		draw_polyline(drop, Color(PAPER, 0.85 if i < main.hero.hp else 0.4), 2.0, true)
