extends "res://oil/foes/foe_view.gd"
## 裁缝的画面：照 tailor.gd 现在的“哪段动作、第几格、朝向、位置”，把 3D 身子摆好、渲出来，贴在画面里。
## 身上吊着的线也在这儿画：第几幕还剩几根（fight.ropes），招里自己画了线的（own）就不另外画。搂着的裙子画在她那块小画布里，才分得清前后。
## 墨点、地上的墨渍、顺着刀甩出去的墨丝沿用 foe_view.gd（别的敌人也是它）；这里多画的是她的线、粉线、预警、被架飞的刃。
## 房间要给的东西和别的敌人一样：project()、B()、_ppm、S["play_y"]、tex()、clock。

const Data: GDScript = preload("res://boss/tailor/tailor_data.gd")
const Pose: GDScript = preload("res://boss/tailor/tailor_pose.gd")
const Figure: GDScript = preload("res://boss/tailor/tailor_body.gd")
const Sound: GDScript = preload("res://boss/tailor/tailor_sound.gd")
const RED: Color = Color(0.88, 0.34, 0.30)          # docs/08 vfx_crimson：架不住、要闪
const CHALK: Color = Color(0.80, 0.80, 0.78)
const FALL: float = 40.0                            # 被架飞的刃在地上躺多久（格），之后顺着线飞回手里
const BACK: float = 14.0
const TOP: float = 13.0                             # 线头吊在多高
const ROPE: Color = Color(0.70, 0.72, 0.76)

var pose: RefCounted
var figure: Node
var sound: Node
var back: Node2D                                    # 线和粉线，画在她身后
var _blend: float = 8.0
var _marks: Array = []
var _fall: Dictionary = {}
var _fresh: bool = true
var _led: bool = false                              # 上一格是不是在提着舞伴走
var _from: float = 0.0                              # 画面自己换动作的那一刻，foe.since 走到哪了
var _rope_x: float = INF                            # 吊她的那几根线，上头那端在哪：人走快了它落在后面一点
var _veil: Vector4 = Vector4.ZERO                   # 画面上哪两段被大白幕挡着（她吊在幕后头的时候）
var thread: Color = INK                             # 招里那些线什么颜色：台上暗，得用亮的


func _ready() -> void:
	_rng.seed = 7
	if not Data.ready():
		return
	pose = Pose.new()
	figure = Figure.new()
	add_child(figure)
	sound = Sound.new()
	sound.foe = foe
	add_child(sound)
	var noise: Texture2D = room.tex("brush_noise")
	refl = Sprite2D.new()
	refl.material = _mat("res://boss/tailor/tailor_reflect.gdshader", noise)
	add_child(refl)
	stains = Node2D.new()
	stains.material = _mat("res://oil/shaders/ink_stain.gdshader", noise)
	stains.draw.connect(_draw_stains)
	add_child(stains)
	back = Node2D.new()
	back.draw.connect(_draw_back)
	add_child(back)
	body = Sprite2D.new()
	body.material = _mat("res://boss/tailor/tailor_figure.gdshader", noise)
	add_child(body)
	front = Node2D.new()
	front.draw.connect(_draw_front)
	for s: Sprite2D in [refl, body]:
		s.texture = figure.texture()


func _mat(path: String, noise: Texture2D) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = load(path)
	m.set_shader_parameter("noise_tex", noise)
	return m


func _s(x: float, z: float) -> Vector2:
	return room.project(room.B(x, _py + foe.depth, foe.floor_z + z))


func layout(clip_y: float) -> void:
	if pose == null:
		return
	_py = float(room.S["play_y"])
	_ppm = room._ppm * float(room.S["cam"]["dist"]) / (float(room.S["cam"]["dist"]) + foe.depth)
	_pose_now()
	_partners()
	var size: Vector2 = get_viewport().get_visible_rect().size
	var fine: float = float(get_viewport().get_texture().get_width()) / size.x   # 画布比坐标小的时候（录短片），她也跟着少渲
	figure.size_to(Vector2i((size * fine).round()))
	var foot: Vector2 = _s(foe.shown_x(), 0.0) + Vector2(float(foe.body.jolt) * _ppm, 0.0)
	figure.aim(foot * fine, _ppm * fine, foe.facing)
	figure.show_pose(pose)
	_shine()
	var mid: Vector2 = size * 0.5
	body.position = foot + (mid - foot).rotated(float(foe.body.lean) * 0.35)
	body.rotation = float(foe.body.lean) * 0.35
	body.scale = Vector2(float(foe.facing), 1.0) / fine
	refl.position = Vector2(mid.x, 2.0 * foot.y - mid.y)
	refl.scale = Vector2(float(foe.facing), -1.0) / fine
	var m: ShaderMaterial = body.material
	m.set_shader_parameter("fine", fine)
	m.set_shader_parameter("flash", clampf(foe.flash / 0.055, 0.0, 1.0))
	m.set_shader_parameter("dissolve", foe.melt)
	m.set_shader_parameter("top_y", foot.y - 2.7 * _ppm)
	m.set_shader_parameter("bot_y", foot.y)
	m.set_shader_parameter("ground_y", foot.y + 0.03 * _ppm)
	_veil = room.veil() if room.has_method("veil") else Vector4.ZERO
	m.set_shader_parameter("veil", _veil)
	var r: ShaderMaterial = refl.material
	r.set_shader_parameter("foot_y", foot.y)
	r.set_shader_parameter("clip_y", clip_y)
	r.set_shader_parameter("fade_px", 0.55 * _ppm)
	r.set_shader_parameter("strength", 0.40 * (1.0 - foe.melt))
	refl.visible = foe.floor_z == 0.0
	var home: float = foe.shown_x()
	_rope_x = home if _rope_x == INF or absf(home - _rope_x) > 5.0 else lerpf(_rope_x, home, 0.10)
	stains.queue_redraw()
	front.queue_redraw()
	back.queue_redraw()


## 摆好现在这一格的姿势：换过动作就带着原来的劲接过去；被架住、挨刀晃一下；踩实的脚钉在地上；飞出去的刃自己掉。
func _pose_now() -> void:
	var c: Dictionary = foe.clip
	var f: float = foe.tf
	var gone: float = foe.gone()
	var step: float = foe.went
	foe.went = 0.0
	var lead: float = foe.book.leading() if foe.book != null else -1.0
	if lead >= 0.0:                                 # 提着舞伴走：身子换成这一段，别的都还当她站着
		c = Data.J["clips"]["zhi1"]
		f = lead
		gone = 0.0
	if not foe.cuts.is_empty():
		var flips: int = 0
		for q: Array in foe.cuts:
			flips += int(q[0])
			_blend = float(q[1])
		foe.cuts.clear()
		_from = 0.0
		if not _fresh:
			if flips % 2 == 1:
				pose.flip()
			pose.hand_over(c, f, gone)
			_blend = clampf(pose.far / 0.13, _blend, maxf(_blend * 1.8, 9.0))
			if c.has("let"):
				_blend = minf(_blend, float(c["let"]))
	elif (lead >= 0.0) != _led:
		pose.hand_over(c, f, gone)
		_from = foe.since
		_blend = 10.0
	_led = lead >= 0.0
	_fresh = false
	pose.keep()
	pose.take(c, f, gone, foe.since - _from, _blend, foe.aim)
	var recoil: Dictionary = Data.J["clips"][foe.RECOIL[foe.phase]]
	pose.press(recoil, 10.0, sin(foe.nudge * PI) * 0.26)
	pose.press(recoil, 10.0, sin(foe.flinch * PI) * 0.18, false)
	pose.pin(c, clampi(int(f + 0.0001), 0, int(c["n"]) - 1), foe.shown_x(), float(foe.facing), step, foe.state == "step" and float(foe.clip.get("pace", 0.0)) == 0.0)
	pose.grip(foe.shown_x(), float(foe.facing), step, c)
	if not _fall.is_empty():
		_falling()


## 搂着跳的那件裙子、踩着上去的那两件：动作表里写了它们每一格在哪，画在她的小画布里。
func _partners() -> void:
	var list: Array = foe.clip.get("gown", []) if foe.book != null and foe.book.lends() else []
	var now: Array = list[clampi(foe._tick(), 0, list.size() - 1)] if not list.is_empty() else []
	for i: int in range(2):
		if i >= now.size():
			figure.lend(i, "").hide()
			continue
		var g: Node3D = figure.lend(i, foe.book.lent(i))
		g.show()
		var q: Array = now[i]
		g.put(float(q[0]), float(q[1]), float(q[2]))
		g.yaw = float(q[3])
		g.fwd = float(q[4])
		g.side = float(q[5])
		g.flare = float(q[6])
		g.size = 0.86
		g.mat.set_shader_parameter("mirror", float(foe.facing))
		g.mat.set_shader_parameter("origin", Vector3(foe.shown_x(), foe.floor_z, -foe.depth))
		g.settle(get_process_delta_time())


## 被架飞的刃：翻着跟头掉在地上，躺一会儿，再顺着线飞回手里。
func _falling() -> void:
	var t: float = float(_fall["t"])
	var hold: Transform3D = pose.blade[0]
	var x: float = (float(_fall["x"]) - foe.shown_x()) * float(foe.facing)
	var at: Transform3D = Transform3D(Basis(Vector3(0, 0, 1), float(_fall["a"])), Vector3(x, float(_fall["z"]), 0.0))
	if t > FALL:
		var u: float = clampf((t - FALL) / BACK, 0.0, 1.0)
		u = u * u
		at = Transform3D(Basis(at.basis.get_rotation_quaternion().slerp(hold.basis.get_rotation_quaternion(), u)), at.origin.lerp(hold.origin, u))
	pose.blade[0] = at
	pose.blade_on[0] = true
	if t > FALL + BACK:
		_fall = {}


## 刃上的光：出这一刀之前慢慢亮起来，刃一过去就灭。
func _shine() -> void:
	var h: Dictionary = foe.warned()
	var c: Color = GOLD if str(h.get("kind", "gold")) == "gold" else RED
	var src: String = {"body": "RL", "hands": ""}.get(h.get("src", ""), h.get("src", ""))
	for i: int in range(2):
		figure.glint(i, foe.warn() * 0.30 if src.contains("RL"[i]) else 0.0, c)


func _process(delta: float) -> void:
	super(delta)
	if pose == null:
		return
	for g: Dictionary in _marks:
		g["age"] += delta
	_marks = _marks.filter(func(g: Dictionary) -> bool: return float(g["age"]) < 0.42)
	if not _fall.is_empty():
		_fall["t"] += delta * 60.0
		if float(_fall["z"]) <= 0.04:                 # 落地：顺势躺平
			var flat: float = PI * (roundf(float(_fall["a"]) / PI - 0.5) + 0.5)
			_fall["a"] = lerpf(float(_fall["a"]), flat, 1.0 - exp(-delta * 26.0))
		elif float(_fall["t"]) < FALL:
			_fall["vz"] -= 14.0 * delta
			_fall["x"] += float(_fall["vx"]) * delta
			_fall["z"] = maxf(float(_fall["z"]) + float(_fall["vz"]) * delta, 0.04)
			_fall["a"] += float(_fall["w"]) * delta
			if float(_fall["z"]) <= 0.04:
				_burst(float(_fall["x"]), 0.03, 8, 1.6, false, 0.0, 0.6, 0.013)


## 墨点落在台面上。镜头几乎贴着台面看，小的一滴压扁了不到半个像素，好多滴排在一起成了脚底下一道黑虚线：小的落地就没了，只留大块的。
func _stain(x: float, w: float, d: float, a: float, life: float) -> void:
	if w >= 0.12:
		super._stain(x, w, maxf(d, 0.2), a, life)


func _spawn(e: Dictionary) -> void:
	match str(e["n"]):
		"glint":
			_marks.append({"x": float(e["x"]), "z": float(e["z"]), "age": 0.0, "c": RED if bool(e.get("red", false)) else GOLD, "on": e.get("on", "")})
		"drop":
			var o: Vector3 = pose.blade[0].origin
			var y: Vector3 = pose.blade[0].basis.y
			_fall = {"t": 0.0, "x": foe.shown_x() + o.x * float(foe.facing), "z": maxf(o.y, 0.3), "a": atan2(-y.x, y.y), "vx": -1.2 * float(foe.facing), "vz": 2.6, "w": 16.0}
			_burst(float(_fall["x"]), float(_fall["z"]), 10, 2.4, false, 0.0, 0.8, 0.012)
		"slice":                                     # 砍在她架起来的刃上：没有墨，火星由主角那边画
			if not foe._last_front:
				super(e)
		"snip":
			_burst(float(e["x"]), float(e["z"]), 10, 1.4, true, 0.0, 0.8, 0.012)
		"return":
			_burst(float(e["x"]), float(e["z"]), 6, 1.0, true, 0.0, 0.8, 0.010)
		_:
			super(e)


# ---------------- 线、粉线、预警 ----------------

func _draw_back() -> void:
	if pose == null or foe.clip.is_empty():
		return
	var c: Dictionary = foe.clip
	var from: float = foe.origin_x()
	var face: float = float(foe.facing)
	if str(c.get("ref", "")) == "root" or not (c.get("gown", []) as Array).is_empty():       # 线头拴在裙子上的，她被人挡住没走够，线也跟着少走
		from = foe.shown_x() - face * float(c["root"][clampi(int(foe.tf), 0, int(c["n"]) - 1)])
	for l: Dictionary in Data.lines(c, int(foe.tf)):
		var pts: PackedVector2Array = PackedVector2Array()
		for i: int in range(l["pts"].size()):
			var q: Vector2 = l["pts"][i]
			if int(l["tie"][i]) > 0:                 # 系在手上、刃上的线头，手和刃这会儿真在哪就画到哪
				var at: Vector3 = pose.tied(int(l["tie"][i]), l["spot"][i])
				pts.append(_s(foe.shown_x() + face * at.x, at.y))
				continue
			var x: float = q.x
			if foe.aim != 0.0:
				x += foe.aim * (1.0 if bool(l["chalk"]) else Pose.drift(q.x - foe.gone()))
			pts.append(_s(from + face * x, q.y))
		if pts.size() < 2 or _veiled(pts[0].x):
			continue
		if bool(l["chalk"]):
			back.draw_polyline(pts, Color(CHALK, 0.16), maxf(0.075 * _ppm, 3.0), true)
			back.draw_polyline(pts, Color(CHALK, 0.85), maxf(0.013 * _ppm, 1.4), true)
		else:
			if q_top(l):                             # 吊到台顶的：上头那端落在人后面一点
				pts[pts.size() - 1].x += (_rope_x - foe.shown_x()) * _ppm
			back.draw_polyline(pts, Color(thread, 0.92), maxf(0.009 * _ppm, 1.2), true)
	if foe.book != null and not bool(c.get("own", false)):
		_draw_ropes()
	if not _fall.is_empty():
		var h: Vector3 = pose.gp[pose.hand[0]]
		back.draw_line(_s(foe.shown_x() + face * h.x, h.y), _s(float(_fall["x"]), float(_fall["z"])), Color(INK, 0.9), maxf(0.008 * _ppm, 1.1), true)


func _veiled(x: float) -> bool:
	return (x > _veil.x and x < _veil.y) or (x > _veil.z and x < _veil.w)


func q_top(l: Dictionary) -> bool:
	return (l["pts"][l["pts"].size() - 1] as Vector2).y > TOP - 0.2 and int(l["tie"][l["pts"].size() - 1]) == 0


## 身上还剩的几根线：右腕、左腕、后腰，剪一根少一根。
func _draw_ropes() -> void:
	var n: int = int(foe.fight["ropes"][foe.phase - 1])
	var face: float = float(foe.facing)
	var spine: int = pose.bone("spine")
	var from: Array = [pose.gp[pose.bone("hand_R")], pose.gp[pose.bone("hand_L")], pose.gp[spine] + pose.gq[spine] * Vector3(-0.16, 0.04, 0.0)]
	for i: int in range(mini(n, 3)):
		var p: Vector3 = from[i]
		var a: Vector2 = _s(foe.shown_x() + face * p.x, p.y)
		var b: Vector2 = _s(_rope_x + face * p.x, TOP)
		back.draw_line(a, b, Color(ROPE, 0.78), maxf(0.009 * _ppm, 1.2), true)


func _draw_front() -> void:
	super()
	if pose == null:
		return
	if foe.sealed != "":
		_draw_cut_threads()
	for g: Dictionary in _marks:
		var e: float = sin(clampf(float(g["age"]) / 0.42, 0.0, 1.0) * PI)
		var c: Color = g["c"]
		c.a = clampf(e * 1.3, 0.0, 1.0)
		var p: Vector2 = _s(float(g["x"]), float(g["z"]))
		var k: int = "RLO".find(str(g["on"])) if str(g["on"]) != "" else -1
		if k >= 0:                                   # 亮在刃尖（合剪亮在铆钉）上，跟着刃走
			var t: Transform3D = pose.blade[k % 2]
			var q: Vector3 = t.origin + (t.basis.y.normalized() * 0.95 * pose.blade_size[k % 2] if k < 2 else Vector3.ZERO)
			p = _s(foe.shown_x() + float(foe.facing) * q.x, q.y)
		var r: float = (0.12 + 0.26 * e) * _ppm
		var w: float = maxf(0.014 * _ppm, 1.3)
		front.draw_colored_polygon(PackedVector2Array([p + Vector2(-r, 0), p + Vector2(0, -w), p + Vector2(r, 0), p + Vector2(0, w)]), c)
		front.draw_colored_polygon(PackedVector2Array([p + Vector2(0, -r * 0.7), p + Vector2(w, 0), p + Vector2(0, r * 0.7), p + Vector2(-w, 0)]), c)
		front.draw_circle(p, w * 1.6, c)


## 从主角腕上剪下来的黑线，挂在她右手那片刃的护手上。
func _draw_cut_threads() -> void:
	var t: Transform3D = pose.blade[0]
	var o: Vector3 = t.origin - t.basis.y.normalized() * 0.30
	var face: float = float(foe.facing)
	for k: int in range(3):
		var pts: PackedVector2Array = PackedVector2Array()
		for i: int in range(9):
			var u: float = float(i) / 8.0
			var sway: float = sin(room.clock * 2.1 + k * 1.7 + u * 2.6) * 0.05 * u
			pts.append(_s(foe.shown_x() + face * (o.x + (k - 1) * 0.03 + sway - 0.08 * u), o.y - u * (0.34 + 0.09 * k)))
		front.draw_polyline(pts, Color(INK, 0.95), maxf(0.010 * _ppm, 1.2), true)
