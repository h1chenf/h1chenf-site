extends Node3D
## 歇着的背架：一副空背架蒙着旧毯子歇在路边，远看是个人低着头坐在那儿，毯子从背后一直拖到地上。隔一阵来一口大风，朝着人的半幅整个掀起来，底下只有几根木头，然后落回去，又像个人。
## 原点在架子当中的地上，脸朝左，站在平地上：平时只露前头两条腿，后头两根边框让毯子盖着，拖在地上的那一截拿石头压着。人从它跟前走过去。
##
## 新工程残石古亭那套房间（taper/rooms/film/）里：python3 tools/art/props/into_room.py rest --to <仓库>，引擎导入一遍，然后
##   var p: Node3D = Rest.put(kit)                # kit = 那间房的 Kit
##   p.position = Vector3(12.0, 0.0, -1.0)
##   add_child(p)
## 平时自己来风，every 是隔几秒（默认 16，忽长忽短）。要掐着人走到跟前那一下掀，叫 p.blow()，最多等五秒；every = 0 就只听 blow() 的。
## 声音接这两个信号：lifted（毯子起来那一下）、fell（拍回架子上那一下）。
## 摆的规矩（主美 12-30 定的）：一间房只摆一副；身后要亮，两条腿当中、腿跟身子当中都透得见天；下一间是墙底下那个空壳，坐的朝向、低头的样子是照着它摆的，别翻。风从右往左，跟雨、草一个方向。

signal lifted
signal fell

const S_CLOTH: Shader = preload("shade/dry_cloth.gdshader")
const S_DROP: Shader = preload("shade/dry_drop.gdshader")
const Drop: GDScript = preload("drop.gd")
const SIZE: Vector2 = Vector2(3.0, 2.325)     ## 毯子铺平了多大
const THREAD: float = 0.0023                   ## 一根毛线多粗
const THROUGH: float = 0.042                   ## 太阳那边透过来几成
const SKY: float = 0.110                       ## 身后的天透过来几成
const CALM: Vector2 = Vector2(136.0, 205.0)    ## 没风的那一段：在这两格当中来回走
const UP: float = 30.0                         ## 第几格掀起来
const DOWN: float = 78.0                       ## 第几格拍回去
const HEM: Array[Vector3] = [Vector3(-0.505, 0.335, 0.135), Vector3(-0.418, 0.345, 0.168), Vector3(-0.202, 0.423, 0.208)]      ## 下摆最低的几处，没风的时候从这儿滴

@export var every: float = 16.0                ## 隔几秒来一口大风，0 = 不自己来

var skins: Array[ShaderMaterial] = []
var _cloth: ShaderMaterial
var _at: float = CALM.x
var _way: float = 1.0
var _wait: float = 6.0
var _due: bool = false
var _held: bool = false
var _taps: Array[MeshInstance3D] = []


## load_ = 打开 .glb 的函数（套名 -> 场景），pic = 打开贴图的函数（贴图名, 是不是凹凸 -> 贴图），move = 打开 .res 的函数（名字 -> 贴图）
func build(load_: Callable, pic: Callable, move: Callable) -> void:
	var at: Texture2D = move.call("zc_rest_move")
	var turn: Texture2D = move.call("zc_rest_turn")
	var box: Dictionary = at.get_meta("box")
	var scene: Node = load_.call("zc_rest_cloth")
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		var c: MeshInstance3D = MeshInstance3D.new()
		c.name = n
		c.mesh = m.mesh
		c.layers = 3
		c.custom_aabb = box[n]
		c.add_to_group("件")
		var s: ShaderMaterial = ShaderMaterial.new()
		if n == "zc_rest_drop":
			s.shader = S_DROP
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			s.shader = S_CLOTH
			s.set_shader_parameter("albedo_tex", pic.call(n + "_alb", false))
			s.set_shader_parameter("normal_tex", pic.call(n + "_nor", true))
			s.set_shader_parameter("arm_tex", pic.call(n + "_arm", false))
			s.set_shader_parameter("weave_tex", pic.call("zc_dry_weave", false))
			s.set_shader_parameter("size", SIZE)
			s.set_shader_parameter("thread", THREAD)
			s.set_shader_parameter("weave_bump", 0.55)
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
			_cloth = s
		s.set_shader_parameter("move_tex", at)
		s.set_shader_parameter("turn_tex", turn)
		s.set_shader_parameter("rows", int(at.get_meta("rows")))
		s.set_shader_parameter("frames", float(at.get_meta("frames")))
		s.set_shader_parameter("fps", float(at.get_meta("fps")))
		c.set_surface_override_material(0, s)
		skins.append(s)
		add_child(c)
	scene.free()
	for i: int in HEM.size():
		var d: MeshInstance3D = Drop.new()
		d.down = HEM[i].y - 0.01
		d.every = [2.3, 4.1, 5.6][i]
		d.loose = 0.35
		d.splash = 0.35
		d.fat = 0.0038
		d.position = HEM[i]
		_taps.append(d)
		add_child(d)
	glow(1.0)
	_show(_at)


## 毯子透过来的光整个乘几：天比残石古亭那间亮就往下调
func glow(k: float) -> void:
	_cloth.set_shader_parameter("through", THROUGH * k)
	_cloth.set_shader_parameter("sky", SKY * k)


## 叫一口大风来。正静着就走完手头这一段再来，最多等五秒
func blow() -> void:
	_due = true
	_way = 1.0


## 停在一圈里的哪一格（0 到 209，拍照用），-1 = 照常动
func hold(frame: float) -> void:
	_held = frame >= 0.0
	if _held:
		_show(frame)


func _show(f: float) -> void:
	for s: ShaderMaterial in skins:
		s.set_shader_parameter("still", f)
	for d: MeshInstance3D in _taps:                 # 毯子掀着的时候，这几处底下没有布
		d.visible = f >= CALM.x and f <= CALM.y


func _process(delta: float) -> void:
	if _held:
		return
	var was: float = _at
	_at += _way * delta * 15.0
	if every > 0.0 and not _due:
		_wait -= delta
		if _wait <= 0.0:
			blow()
	var calm: bool = was >= CALM.x and was <= CALM.y
	if calm and not _due:                        # 静着：在没风的那一段里来回走，看不出是一圈
		if _at > CALM.y:
			_at = CALM.y
			_way = -1.0
		elif _at < CALM.x:
			_at = CALM.x
			_way = 1.0
	if _at >= 210.0:
		_at -= 210.0
	if was < UP and _at >= UP:
		lifted.emit()
	if was < DOWN and _at >= DOWN:
		fell.emit()
	if was < CALM.x and _at >= CALM.x and _way > 0.0:      # 风过了
		_due = false
		_wait = every * randf_range(0.6, 1.5)
	_show(_at)


## 残石古亭那套房间里摆一副：连架子
static func put(kit: Object, wet: float = 0.5) -> Node3D:
	var d: Node3D = new()
	d.name = "歇着的背架"
	d.build(func(n: String) -> Node: return (load("%smodels/%s.glb" % [kit.DIR, n]) as PackedScene).instantiate(),
		func(n: String, _nor: bool) -> Texture2D: return kit.tex(n.left(-4), n.right(3)) if n != "zc_dry_weave" else load("%stex/zc_dry_weave.png" % kit.DIR),
		func(n: String) -> Texture2D: return load("%smodels/%s.res" % [kit.DIR, n]))
	d.add_child(kit.scan("zc_pack_rest", "", wet))
	return d
