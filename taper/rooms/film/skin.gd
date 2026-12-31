extends RefCounted
## 换皮：主角、敌人、墨点、引线的着色器是照 Compatibility 写的（写多少屏幕上就是多少），到 Forward+ 里黑会发灰。
## 这里只换材质上的 shader，uniform 名字照旧，所以挨刀发白、化墨都照常。敌人倒下重来会换新的，所以每一格扫一遍。
## 出这间房时 restore() 全换回去。hero/、foes/、look/、fx/ 里的文件一个不动。

const FLAT: Shader = preload("res://look/silhouette.gdshader")
const MELT: Shader = preload("res://look/melting.gdshader")
const BODY: Shader = preload("res://rooms/film/shade/body.gdshader")
const BODY_MELT: Shader = preload("res://rooms/film/shade/melt.gdshader")
const INK: Shader = preload("res://rooms/film/shade/ink.gdshader")
const COAT: Shader = preload("res://rooms/film/shade/coat.gdshader")
const REAL: Dictionary[String, float] = {"sword": 1.6, "thread": 0.3, "shell": 1.0}  ## 主角身上的真东西：网格名字里带这几个字的，照它自己的颜色画，照得亮，比他浅。数是光照上去反多亮：刀是铁；她那根线平时是黑的，反多了像一截弹簧；壳是缝上去的旧麻布、旧皮，灯那侧照样留一条暖边
const DRY: float = 0.8               ## 壳上天光反出来的亮去掉几成。不去的话，长衣背后的褶子一条一条发亮，比他身后的雾还亮
const HIS: String = "strap"          ## 背刀的带子绕到壳外头去了，跟壳是一块网格，可它还是他身上那一条，照样压黑
const DEEP: float = 0.10             ## 他自己（身子、衣服、头发）的底色压到几成
const STAR: Color = Color(2.6, 1.55, 0.55)       ## 金芒在这间换成檐下那盏灯的颜色，画面里才只有一种火；亮过 1 才起光晕
const BURST: float = -0.04           ## 敌人挨刀，轮廓往外炸开四厘米（见 shade/body.gdshader）。负的：鹤那份网格的法线全是朝里的，量过
const BACK: Array[float] = [0.7, 0.42, 0.2]      ## 挨完以后一格一格收回来，还剩几成
## 主角碎开的片子（fx/shards.gdshader）：怎么裂、怎么飞照它原样，那边改了这边自己跟着，只换这几句。灰模那份写的是雾里的灰，在这儿片子会忽然发白；
## 换成一块黑，跟他身上一样。还换成实心的：前后分得清，虚化不会把它也糊掉，地上的影子跟着一起碎。
const CHIPS: Array[Array] = [
	["#include \"res://look/fog.gdshaderinc\"", ""],
	["render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;", "render_mode unshaded, cull_disabled;"],
	["ALBEDO = into_mist(tint, heart.z, SCREEN_UV);", "ALBEDO = vec3(0.0015);"],
	["ALPHA = smoothstep(0.3, 0.7, texture(body, where).a);", "if (texture(body, where).a < 0.5) {\n\t\tdiscard;\n\t}"],
]

static var _chip: Shader             # 换好的那份，几间房共用，只编一回
static var _posed: bool = false      # 照着他空拍过没有，开一次游戏拍一回就够

var main: Node3D
var sheen: float = 0.42              ## 人身上反光多强，0 = 纯影子
var _done: Array = []                # [材质（只是指着，不攥着，敌人没了它也跟着没）, 原来的 shader]
var _gold: Color
var _known: Dictionary[int, Array] = {}          # 敌人的编号 → 它身上的网格
var _torn: Dictionary[int, int] = {}             # 正炸着毛边的材质（编号）→ 收到第几格了，0 = 还在挨
var _worn: Array[MeshInstance3D] = []            # 主角身上照贴图画的那几块网格
var _eyes: Array[Camera3D] = []                  # 拍他身影的那台，出门把空气还给它


func _init(m: Node3D) -> void:
	main = m
	_gold = main.ink._gold.albedo_color
	main.ink._gold.albedo_color = Color(STAR, _gold.a)
	dress(main.hero.figure)
	_break()
	sweep()


## 主角的模型自己带着贴图，就照贴图画，一块网格一份料子；没带就什么也不做，还是一身黑影（现在这副就没带）。
## 模型里的材质照 glTF 的老规矩：底色一张，法线一张，三合一一张（红 = 缝里暗多少，绿 = 多糙，蓝 = 是不是铁）。
## 有法线图的网格，文件里得带切线，不然凹凸是反的。
## 新老两副身子都挂在他身上、换着看的时候，新的那几块写个记号（meta 叫 new）：只管带记号的，老的还是一身黑影。
func dress(who: Node3D) -> void:
	var parts: Array[Node] = who.find_children("*", "MeshInstance3D", true, false)
	var fresh: Array[Node] = []
	fresh.assign(parts.filter(func(x: Node) -> bool: return x.has_meta("new")))
	if not fresh.is_empty():
		parts = fresh
	if not parts.any(func(x: MeshInstance3D) -> bool: return _own(x, 0).albedo_texture != null):
		return
	for x: MeshInstance3D in parts:
		var real: String = ""
		for k: String in REAL:
			if k in str(x.name):
				real = k
		for i: int in x.mesh.get_surface_count():
			var own: BaseMaterial3D = _own(x, i)
			x.set_surface_override_material(i, _coat(own, "" if own.resource_name == HIS else real))
		x.material_override = null           # 它压着别的材质，得先拿掉
		_worn.append(x)


## 这块网格在模型文件里是什么材质。没写的给一份白的。
func _own(x: MeshInstance3D, i: int) -> BaseMaterial3D:
	var m: BaseMaterial3D = x.mesh.surface_get_material(i) as BaseMaterial3D
	return m if m != null else StandardMaterial3D.new()


## real = 是哪一样真东西，空的就是他自己。
func _coat(own: BaseMaterial3D, real: String) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = COAT
	m.set_shader_parameter("real", float(real != ""))
	m.set_shader_parameter("ink", own.albedo_color.srgb_to_linear().get_luminance() * (1.0 if real != "" else DEEP))
	if real != "":
		m.set_shader_parameter("gloss", REAL[real])
	m.set_shader_parameter("thin", float(real == "sword"))
	m.set_shader_parameter("dry", DRY * float(real == "shell"))
	m.set_shader_parameter("rough", own.roughness)
	m.set_shader_parameter("iron", own.metallic)
	m.set_shader_parameter("sheen", sheen)
	for q: Array in [["alb_tex", own.albedo_texture], ["nor_tex", own.normal_texture], ["arm_tex", own.roughness_texture]]:
		if q[1] != null:
			m.set_shader_parameter(q[0], q[1])
	return m


## 主角碎开的片子换成这儿的黑。拍他身影的那台镜头只要一个轮廓，给它一份空的空气：不然它把雾、反光、暗缝全算一遍，倒下那一格白白慢一截。
func _break() -> void:
	var s: Node3D = main.get("shards")
	if s == null:
		return                               # 这份游戏里还没有碎开
	for x: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
		var m: ShaderMaterial = x.material_override as ShaderMaterial
		if m == null or not m.shader.resource_path.ends_with("shards.gdshader"):
			continue
		if _chip == null:
			_chip = Shader.new()
			_chip.code = chips(m.shader.code)
		_done.append([weakref(m), m.shader])
		m.shader = _chip
	for c: Camera3D in s.find_children("*", "Camera3D", true, false):
		c.environment = Environment.new()
		_eyes.append(c)
		if not _posed:
			_pose(s, c)
	_posed = true


## 拍他身影用的着色器，头一回拍才现编：在飞宇电脑上，开游戏头一回碎开，那一格停 57 毫秒。开门的时候先照着他空拍一张，不给人看，编的那一下就落在开门里头了。
## fx/shards.gd 自己开头也空拍过一张，那会儿他还不在它认的那一层里，拍了个空，编不着。真碎开的时候它会把镜头重新摆过，这里摆在哪儿不碍事。
func _pose(s: Node3D, c: Camera3D) -> void:
	for x: MeshInstance3D in main.hero.figure.find_children("*", "MeshInstance3D", true, false):
		if not "sword" in x.name:
			x.layers |= s.LAYER
	c.size = 4.0
	c.global_transform = Transform3D(Basis.IDENTITY, main.hero.global_position + Vector3(0.0, 1.0, 40.0))
	(c.get_viewport() as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE


## 灰模那份换掉几句。哪一句找不着了就原样还回去：那边改过，CHIPS 要跟着改，自检会报。
static func chips(from: String) -> String:
	var out: String = from
	for q: Array in CHIPS:
		if not q[0] in out:
			return from
		out = out.replace(q[0], q[1])
	return out


## 扫一遍，把还是旧 shader 的换掉。每一格叫一次，很便宜：只看几个网格的材质。
func sweep() -> void:
	_change(main.hero.figure.ink, BODY)
	_change(main.thread.material_override, INK)
	for c: Node in main.ink.get_children():
		if c is MultiMeshInstance3D:
			_change(c.material_override, INK)
	var alive: Dictionary[int, bool] = {}
	for f: Node in main.foes():
		var id: int = f.get_instance_id()
		alive[id] = true
		if not _known.has(id):
			_known[id] = f.find_children("*", "MeshInstance3D", true, false)
		for x: Variant in _known[id]:
			if not is_instance_valid(x):
				continue
			var m: ShaderMaterial = x.material_override as ShaderMaterial
			if m != null:
				_change(m, BODY_MELT if m.shader == MELT else BODY)
				_tear(m, signf(f.global_position.x - main.hero.position.x))
	for id: int in _known.keys():
		if not alive.has(id):
			_known.erase(id)
	if _done.size() > 64:                    # 敌人倒下重来换过好多回：已经没了的材质不用再记着
		_done = _done.filter(func(q: Array) -> bool: return q[0].get_ref() != null)


## 挨刀的那几格灰模是把 tint 调亮，这里认的就是它：亮着就炸开，暗下去以后几格收回来。几块网格共用一份材质，一格只算一回。
func _tear(m: ShaderMaterial, away: float) -> void:
	var id: int = m.get_instance_id()
	var tint: Variant = m.get_shader_parameter("tint") if m.shader == BODY else null
	if tint is Vector3 and tint.x > 0.15:
		_torn[id] = 0
	elif not _torn.has(id):
		return
	var tick: int = Engine.get_physics_frames()
	if m.get_meta("torn", -1) == tick:
		return
	m.set_meta("torn", tick)
	var k: int = _torn[id]
	m.set_shader_parameter("burst", BURST if k == 0 else (BURST * BACK[k - 1] if k <= BACK.size() else 0.0))
	m.set_shader_parameter("roll", float(tick % 97))
	m.set_shader_parameter("away", away)
	_torn[id] = k + 1
	if k > BACK.size():
		_torn.erase(id)


func _change(m: Material, to: Shader) -> void:
	var sm: ShaderMaterial = m as ShaderMaterial
	if sm == null or (sm.shader != FLAT and sm.shader != MELT):
		return
	_done.append([weakref(sm), sm.shader])
	sm.shader = to
	if to != INK:
		sm.set_shader_parameter("sheen", sheen)


func set_sheen(v: float) -> void:
	sheen = v
	for q: Array in _done:
		var m: ShaderMaterial = q[0].get_ref() as ShaderMaterial
		if m != null and m.shader in [BODY, BODY_MELT]:
			m.set_shader_parameter("sheen", v)
	for x: MeshInstance3D in _worn:
		for i: int in x.mesh.get_surface_count():
			x.get_surface_override_material(i).set_shader_parameter("sheen", v)


func restore() -> void:
	for x: MeshInstance3D in _worn:
		if is_instance_valid(x):
			for i: int in x.mesh.get_surface_count():
				x.set_surface_override_material(i, null)
			x.material_override = main.hero.figure.ink
	_worn.clear()
	for q: Array in _done:
		var m: ShaderMaterial = q[0].get_ref() as ShaderMaterial
		if m != null:
			m.shader = q[1]
	_done.clear()
	_known.clear()
	for c: Camera3D in _eyes:
		if is_instance_valid(c):
			c.environment = null
	_eyes.clear()
	if is_instance_valid(main) and is_instance_valid(main.ink):
		main.ink._gold.albedo_color = _gold
