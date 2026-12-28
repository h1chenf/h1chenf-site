extends MeshInstance3D
## 裁缝身上的线：吊着她的几根（一幕剪掉一根）、招里甩出去绷着的、被架飞的刃拖着的，还有弹在地上的粉线。
## 一根线就是一条正对镜头的细带子，每一格重排一遍。线平时是黑的，要出刀绷紧了才亮一下；粉线是白的，是在告诉人刀从哪儿过。
## 只看她（tailor.gd、act1.gd）这会儿放到哪一格、人在哪，打架的事不管。

const Data: GDScript = preload("res://foes/tailor/data.gd")
const Pose: GDScript = preload("res://foes/tailor/pose.gd")
const BLACK: Color = Color(0.035, 0.045, 0.05, 0.95)
const TAUT: Color = Color(0.86, 0.88, 0.80, 1.0)       ## 绷紧那一下
const CHALK: Color = Color(0.90, 0.88, 0.80, 0.9)
const TOP: float = 13.0                                ## 线头吊在多高，在镜头外头
const WIDE: float = 0.011                              ## 线多粗（米）：平时那个镜头里正好一个像素多一点
const BEHIND: float = -0.30                            ## 线都在她身后一点

var _im: ImmediateMesh = ImmediateMesh.new()
var _hang: float = INF                                 # 吊她的那几根，上头那端在哪：人走快了它落在后面一点
var _any: bool = false


func _init() -> void:
	mesh = _im
	extra_cull_margin = 20.0
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	material_override = m


## 坐标都换成她脚下为原点、朝右为正：这个节点跟着她走，不跟着她翻。
func show_lines(foe: Node3D) -> void:
	_im.clear_surfaces()
	_any = false
	var at: float = foe.position.x
	var face: float = float(foe.facing)
	var pose: Pose = foe.pose
	var c: Dictionary = foe.clip
	_hang = at if _hang == INF or absf(at - _hang) > 5.0 else lerpf(_hang, at, 0.10)
	var from: float = foe.origin
	if str(c.get("ref", "")) == "root":                # 她被主角挡住、没走够的时候，线跟着少走
		from = at - face * float(c["root"][clampi(int(foe.tf), 0, int(c["n"]) - 1)])
	var col: Color = BLACK.lerp(TAUT, foe.warn())
	for l: Dictionary in Data.lines(c, int(foe.tf)):
		var pts: PackedVector2Array = PackedVector2Array()
		var chalk: bool = l["chalk"]
		for i: int in l["pts"].size():
			var q: Vector2 = l["pts"][i]
			if int(l["tie"][i]) > 0:                   # 系在手上、刃上的，手和刃这会儿真在哪就画到哪
				var t: Vector3 = pose.tied(int(l["tie"][i]), l["spot"][i])
				pts.append(Vector2(face * t.x, t.y))
				continue
			var x: float = q.x
			if foe.aim != 0.0:
				x += foe.aim * (1.0 if chalk else Pose.drift(q.x - (at - foe.origin) * face))
			pts.append(Vector2(from - at + face * x, q.y))
		if pts.size() < 2:
			continue
		if chalk:
			_ribbon(pts, 0.075, Color(CHALK, 0.18))
			_ribbon(pts, 0.016, CHALK)
		else:
			if pts[-1].y > TOP - 0.2 and int(l["tie"][-1]) == 0:
				pts[-1].x += _hang - at
			_ribbon(pts, WIDE, col)
	if not bool(c.get("own", false)):
		_ropes(foe, pose, face, at)
	if not foe.flown.is_empty():
		var h: Vector3 = pose.gp[pose.hand[0]]
		_ribbon(PackedVector2Array([Vector2(face * h.x, h.y), Vector2(float(foe.flown["x"]) - at, float(foe.flown["y"]))]), WIDE, BLACK)
	if _any:
		_im.surface_end()


## 身上还剩的几根：右腕、左腕、后腰。
func _ropes(foe: Node3D, pose: Pose, face: float, at: float) -> void:
	var back: int = pose.bone("spine")
	var tie: Array[Vector3] = [pose.gp[pose.hand[0]], pose.gp[pose.hand[1]], pose.gp[back] + pose.gq[back] * Vector3(-0.16, 0.04, 0.0)]
	for i: int in mini(int(foe.fight["ropes"][foe.phase - 1]), 3):
		var p: Vector2 = Vector2(face * tie[i].x, tie[i].y)
		_ribbon(PackedVector2Array([p, Vector2(p.x + _hang - at, TOP)]), WIDE, BLACK)


## 一条细带子：每一段一个方块，接头处按两段的平均方向错开，拐弯不断。
func _ribbon(pts: PackedVector2Array, wide: float, col: Color) -> void:
	var n: int = pts.size()
	var side: PackedVector2Array = PackedVector2Array()
	for i: int in n:
		var d: Vector2 = (pts[mini(i + 1, n - 1)] - pts[maxi(i - 1, 0)]).normalized()
		side.append(Vector2(-d.y, d.x) * wide * 0.5)
	if not _any:
		_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		_any = true
	for i: int in n - 1:
		for v: Vector2 in [pts[i] - side[i], pts[i] + side[i], pts[i + 1] + side[i + 1], pts[i] - side[i], pts[i + 1] + side[i + 1], pts[i + 1] - side[i + 1]]:
			_im.surface_set_color(col)
			_im.surface_add_vertex(Vector3(v.x, v.y, BEHIND))
