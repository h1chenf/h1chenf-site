class_name Walk
extends Node3D
## 一间房和里头的人：装房间，镜头跟着人走，走到头接下一间。
## 用户定的（12-25）：平时和战斗镜头一直正对侧面，不转，只平移。长焦、往下看一点，照新工程 taper/camera/follow_cam.gd。
## 路和雾用重打光那条串 tools/art/godot/underground 的，它那条会转的镜头路不用。

const Stage := preload("res://stage.gd")
const PACE := 4.4            ## 跑起来每秒几米
const ASPECT := 9.0 / 16.0
enum { RUN, WALK, STAND }

const ROOMS := ["空壳静海", "针尖黑湖", "蜡根桥"]            # 栈道和石阶的路朝镜头里头拐，正对侧面拍不成
## 走到头接哪一间、从第几米开始。三间接成一圈是为了一直往右能不停走，不是地图上真这么连
const LINKS := {
	"空壳静海": {"left": ["蜡根桥", 999.0], "right": ["针尖黑湖", 0.0]},
	"针尖黑湖": {"left": ["空壳静海", 999.0], "right": ["蜡根桥", 0.0]},
	"蜡根桥": {"left": ["针尖黑湖", 999.0], "right": ["空壳静海", 0.0]},
}
## 一个地方一个主色（显示值，只看颜色不看亮暗）。都是我先挑的，用户没定
const TINT := {
	"空壳静海": Color(0.70, 0.90, 1.00),
	"针尖黑湖": Color(0.70, 1.00, 0.95),
	"蜡根桥": Color(1.00, 0.86, 0.72),
}
## 濡墨鹤站在第几米
const FOES := {"空壳静海": [20.0, 46.0], "蜡根桥": [27.0]}            # 黑湖里它身后大多太黑，不放

const GUEST := ["空壳静海", 12.6]            ## 裁缝站在哪一间第几米：开头那几步就碰得到

var stage: Stage
var room := ""
var cam: Camera3D
var world: Environment
var hero: MeshInstance3D
var shade: MeshInstance3D
var ink: MeshInstance3D
var earth: MeshInstance3D            ## 压平以后垫在地面底下的一片，桥那间自己有剖面，不用
var foes: Array[Foe] = []
const WIDE := 10.5 * 16.0 / 9.0            ## 平时一屏横着装下多少米
const FOOT_AT := 0.30                    ## 脚在画面从下往上三成的地方，推拉时也在那儿
const LEAD := 0.55                        ## 往脸朝的那边多看多少米
const BACK := Vector3(0, 0, -1)            ## 正对侧面：镜头一直朝这边看
## 纵深两档：镜头退多远（米）、往下看多少（弧度）。退得越远，远近的东西越一起动，地面的顶面越看不见
const DEPTH := [["几乎压平", 200.0, 0.0], ["留一点", 29.8, 0.055]]
const NEAR := 10.0                        ## 这几间的雾和灯是照镜头离人十米调的，退出去的那一截不算
## 人跟前几米以外的不画：退出去以后镜头和人当中隔着别的石头
const FRONT := {"空壳静海": 15.5, "针尖黑湖": 15.5, "蜡根桥": 9.0}
const ENDS := {"蜡根桥": [-28.6, 28.9]}            ## 画面左右到这里为止，再往外是没做的
var deep := 1
var lead := LEAD
var zoom := 1.0                            # 镜头推近几倍，main.gd 的 _zoom 在推拉
var guest: Guest            ## 只有她站的那一间才有
var way: Dictionary = {}
var foot: Array = []
var lights: Array[Vector4] = []            ## 这间房所有的灯：在哪、线照着多远
var went := 0.0
var facing := 1.0
var gait := STAND
var clock := 0.0


func _init() -> void:
	cam = Camera3D.new()
	cam.near = 0.25
	cam.far = 900.0
	cam.projection = Camera3D.PROJECTION_FRUSTUM
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	add_child(cam)
	world = Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	var w := WorldEnvironment.new()
	w.environment = world
	add_child(w)
	ink = MeshInstance3D.new()
	ink.mesh = QuadMesh.new()
	ink.extra_cull_margin = 16000.0
	ink.layers = Stage.INK_LAYER
	ink.material_override = _shader("ink", -100)
	cam.add_child(ink)
	ink.position = Vector3(0, 0, -1)
	hero = MeshInstance3D.new()
	var q := QuadMesh.new()            # 一格 528×400 像素，一米 205.7 像素，脚在 (288, 384)
	q.size = Vector2(528, 400) / 205.714
	q.center_offset = Vector3((264.0 - 288.0) / 205.714, (384.0 - 200.0) / 205.714, 0)
	hero.mesh = q
	hero.layers = 1 | Stage.HERO_LAYER
	hero.material_override = _shader("hero", -90)
	hero.material_override.set_shader_parameter("tex", Stage.picture("res://stage", "人_刀"))
	add_child(hero)
	shade = MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(1.35, 0.85)
	shade.mesh = p
	shade.material_override = _shader("foot", -95)
	add_child(shade)
	earth = MeshInstance3D.new()
	earth.layers = Stage.WATER_LAYER
	earth.material_override = _shader("earth", 0)
	add_child(earth)


static func _shader(name: String, order: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shader/%s.gdshader" % name)
	m.render_priority = order
	return m


func enter(to: String, metre: float, dir := 1.0) -> void:
	if stage:
		stage.free()
	for f in foes:
		f.free()
	foes.clear()
	if guest:
		guest.free()
		guest = null
	room = to
	stage = Stage.new()
	add_child(stage)
	stage.open("res://stage", room)
	if stage.mats.has("火苗"):            # 火苗原来近乎白，压成一个颜色以后分不出是灯，调暖一点
		stage.mats["火苗"].set_shader_parameter("core", Vector3(1.0, 0.84, 0.56))
		stage.mats["火苗"].set_shader_parameter("halo", Vector3(1.0, 0.76, 0.48))
	way = stage.info["way"]
	foot = way["foot"].map(_v)
	earth.mesh = _section() if room != "蜡根桥" else null
	lights.clear()
	for f: Array in stage.info.get("flames", []):
		lights.append(Vector4(f[0], f[1] + 0.2, f[2], 2.6 * sqrt(maxf(f[3], 0.3))))
	if lights.is_empty():            # 没有明火的房间，灯在雾灯的表里；负的是冷光，不算
		for h: Array in stage.info.get("haze", []):
			if h[3] > 0.0:
				lights.append(Vector4(h[0], h[1], h[2], 2.4))
	for u: float in FOES.get(room, []):
		var f := Foe.new()
		f.setup(self, u)
		foes.append(f)
		add_child(f)
	if room == GUEST[0]:
		guest = Guest.new()
		add_child(guest)
		guest.setup(self, GUEST[1])
	went = clampf(metre, 0.0, long())
	lead = dir * LEAD
	follow(dir)


## 贴着路往下切的一片，立在人跟前十四米，两头各多出去二十米
func _section() -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var line: Array = [foot[0] - Vector3(20, 0, 0)] + foot + [foot[-1] + Vector3(20, 0, 0)]
	for p: Vector3 in line:
		for down: float in [0.0, 12.0]:
			v.append(Vector3(p.x, p.y - 0.3 - down, 14.0))
			uv.append(Vector2(0, down))
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLE_STRIP, a)
	return m


func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func on(a: Array, u: float) -> Vector3:
	var x := clampf(u / float(way["step"]), 0.0, a.size() - 1.001)
	return (a[int(x)] as Vector3).lerp(a[int(x) + 1], x - int(x))


func _num(k: String, u: float) -> float:
	var a: Array = way[k]
	var x := clampf(u / float(way["step"]), 0.0, a.size() - 1.001)
	return lerpf(a[int(x)], a[int(x) + 1], x - int(x))


func long() -> float:
	return (foot.size() - 1) * float(way["step"])


## 世界里一点在画面的哪里，左上 0,0 右下 1,1。相机自带的 unproject_position 不认偏轴镜头，量出来是歪的
func seen(p: Vector3) -> Vector2:
	var q := cam.global_transform.affine_inverse() * p
	var a := (Vector2(q.x, q.y) * cam.near / -q.z - cam.frustum_offset) / cam.size
	return Vector2(0.5 + a.x, 0.5 - a.y / ASPECT)


## 走一步。返回要进的隔壁 [哪一间, 第几米, 脸朝哪边]，不进就是空的
func step(dt: float, dir: float, slow: bool) -> Array:
	clock += dt
	went += dir * dt * (PACE * 0.42 if slow else PACE) / maxf(along(went).x, 0.5)            # 路往里外拐的地方，横着走的快慢不变
	gait = STAND if dir == 0.0 or went < 0.0 or went > long() else WALK if slow else RUN
	var over := went
	lead = lerpf(lead, facing * LEAD, 1.0 - exp(-3.0 * dt))
	follow(signf(dir))
	for f in foes:
		f.live(dt)
	if guest:
		guest.live(dt)
	var link: Dictionary = LINKS[room]
	if over > long() and link.has("right"):
		return [link["right"][0], link["right"][1], 1.0]
	if over < 0.0 and link.has("left"):
		return [link["left"][0], link["left"][1], -1.0]
	return []


## 镜头、雾、挡路的崖、人，都摆到第 went 米
func follow(dir := 0.0) -> void:
	went = clampf(went, 0.0, long())
	if dir != 0.0:
		facing = dir
	var f := on(foot, went)
	var back: float = DEPTH[deep][1]
	var tilt: float = DEPTH[deep][2]
	var wide := WIDE / zoom
	var to := Vector3(0, -sin(tilt), -cos(tilt))
	var x := f.x + lead
	if ENDS.has(room):
		x = clampf(x, ENDS[room][0] + wide * 0.5, ENDS[room][1] - wide * 0.5)
	var at := Vector3(x, f.y, f.z) + Vector3(0, cos(tilt), -sin(tilt)) * (0.5 - FOOT_AT) * wide * ASPECT - to * back
	var eye := at + to * (back - NEAR)
	_mood()
	cam.near = back - FRONT[room]
	cam.look_at_from_position(at, at + to, Vector3.UP)
	cam.size = cam.near * wide / back
	earth.visible = deep == 0
	earth.position.z = f.z
	stage.set_all("skip", Vector4(to.x, to.y, to.z, back - NEAR))
	(ink.material_override as ShaderMaterial).set_shader_parameter("skip", Vector4(to.x, to.y, to.z, back - NEAR))
	stage.reflect_from(cam, back / wide, ASPECT)
	stage.glow(eye, to)
	stage.part(eye, to, NEAR, 1.0)
	if way.has("cut"):
		stage.set_all("cut", Vector4(f.x, f.y, f.z, _num("cut", went)))
		stage.set_all("cut_dir", Vector2(0, -1))
	_place()
	_near_lamps(eye, to)


func _mood() -> void:
	stage.walk = 1.0
	stage.air(stage.info.get("fog", {}))
	stage.air(stage.info.get("fog_walk", {}))
	for name: String in stage.info.get("mats_walk", {}):
		var c: Dictionary = stage.info["mats_walk"][name]
		for key: String in c:
			stage.mats[name].set_shader_parameter(key, stage._value("", c[key]))
	var v: Array = stage.info.get("void_walk", stage.info.get("void", [0, 0, 0]))
	world.background_color = Color(v[0], v[1], v[2]).linear_to_srgb()


func _place() -> void:
	hero.position = on(foot, went)
	if way.has("wet"):
		_ripple()
	hero.rotation = Vector3(0, atan2(cam.position.x - hero.position.x, cam.position.z - hero.position.z), 0)
	var cell := 36 + int(clock * 4.5) % 12            # 图上头 18 格是跑，再 18 格是走，后 12 格是站着喘气
	if gait != STAND:
		cell = gait * 18 + posmod(int(floorf(went * facing / (2.6 if gait == RUN else 1.75) * 18.0)), 18)
	var m := hero.material_override as ShaderMaterial
	m.set_shader_parameter("cell", float(cell))
	m.set_shader_parameter("flip", 0.0 if facing > 0.0 else 1.0)
	var ahead := along(went)
	var side := ahead.cross(Vector3.UP).normalized()
	shade.transform = Transform3D(Basis(ahead, side.cross(ahead), side), hero.position + Vector3(0, 0.05, 0))
	shade.visible = hero.visible and hero.position.y > float(way.get("wet", -1000.0))


## 路在第几米往哪边走
func along(u: float) -> Vector3:
	return (on(foot, u + 0.6) - on(foot, u - 0.6)).normalized()


func _ripple() -> void:
	var drops: Array[Vector4] = []
	var last := floorf(went / 1.3)
	for i in 6:
		var u := (last - i) * 1.3
		var at := on(foot, maxf(u, 0.0))
		drops.append(Vector4(at.x, at.z, (went - u) / PACE, 1.0 if u > 0.0 and at.y < float(way["wet"]) else 0.0))
	stage.lake.set_shader_parameter("drops", drops)


## 镜头跟前的二十四盏灯，告诉描线那一片。排在末尾的先收小，换灯的时候线不会一跳
func _near_lamps(at: Vector3, ahead: Vector3) -> void:
	var pick := []
	for l in lights:
		var d := Vector3(l.x, l.y, l.z) - at
		if d.dot(ahead) > 0.0:
			pick.append([d.length(), l])
	pick.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var o := PackedVector4Array()
	o.resize(24)
	var far: float = pick[24][0] if pick.size() > 24 else 1e9
	for i in mini(24, pick.size()):
		o[i] = pick[i][1]
		o[i].w *= clampf((far - pick[i][0]) / 1.5, 0.02, 1.0)
	(ink.material_override as ShaderMaterial).set_shader_parameter("lamps", o)


## 离一个地方最近的灯：[往哪边, 什么颜色多亮]
func lamp_at(p: Vector3) -> Array:
	var best := 0.0
	var dir := Vector3(0.4, 0.8, 0.4)
	for l in lights:
		var d := Vector3(l.x, l.y, l.z) - p
		var k := l.w / (1.0 + d.length_squared() * 0.35)
		if k > best:
			best = k
			dir = d
	return [dir.normalized(), Vector3(1.0, 0.82, 0.58) * minf(best, 1.6)]


## 四个钮拧到哪，这里照着变。pixel：像素画法一格几个小点，0 是打光 3D
func dress(k: Knobs, block: int) -> void:
	ink.visible = k.line > 0
	var m := ink.material_override as ShaderMaterial
	m.set_shader_parameter("full", 1.0 if k.line == 2 else 0.0)
	m.set_shader_parameter("away", Vector2(30, 80) if k.line == 2 else Vector2(16, 42))
	m.set_shader_parameter("cell", float(maxi(block, 1)))
	(hero.material_override as ShaderMaterial).set_shader_parameter("edge", 0.85 if k.line > 0 else 0.0)
	for f in foes:
		f.mat.set_shader_parameter("body", k.body)
	if guest:
		guest.dress(k.body)
