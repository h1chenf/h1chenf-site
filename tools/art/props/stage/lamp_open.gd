extends Node3D
## 没有罩子的两盏灯：枯灰岗的破缸灯（"jar"，zc_lamp_jar）、雾涧吊桥桥头的铜盆灯（"basin"，zc_lamp_basin）。原点都在脚下那块地面上，朝左；要朝右就整个 scale.x = -1。
##   build(which, one, pic)：one = 摆一件、穿好料子交出来的函数（件名 -> Node3D）；pic = 打开贴图的函数（路径里的名字 -> 贴图），只要 <件名>_glow 那一张
##   lit：0 灭着，1 点着，窜一下、暗一下也是改它
##   fire：火苗当中，在自己的坐标里。照亮四周的那盏 OmniLight 归房间管，摆到 to_global(fire) 上，要开影子：缸口、豁口漏光，铜盆挡住右边那一半，都是影子做出来的。
##   灯跟前那一团亮（潮气让火照着，往一边淡下去）脚本自己带着，房间不用再给它添雾、添直射的灯：打成一道光柱就像探照灯了（主美定的）。
##   房间那盏 OmniLight 的 light_volumetric_fog_energy 要写 0：不然它把后头几米外的雾也照亮，亮的那团飘到灯的上头去，盆沿的影子还在雾里切出一道硬边。
##   缸和盆自己不吃房间里那盏灯（离得太近会白成一片），上头那层暖是另外盖上去的：照得到、照不到、弹回来的都先烘好了（glow.py，火苗挪了要重烘）。
##
## 新工程残石古亭那套房间里：python3 tools/art/props/into_room.py jar（或者 basin） --to <仓库>，引擎导入一遍，然后
##   var l: Node3D = LampOpen.put(kit, "basin", 0.35)
##   l.position = Vector3(3.05, 0, -0.75)
##   add_child(l)
##   l.lit = 1.0                                  # 点着；0 = 灭着
##   灯.position = l.to_global(l.fire)            # 房间自己那盏 OmniLight，开影子，light_volumetric_fog_energy = 0

const S_GLOW: Shader = preload("shade/lamp_glow.gdshader")
const S_FLAME: Shader = preload("shade/lamp_flame.gdshader")
const S_AIR: Shader = preload("shade/lamp_air.gdshader")
## wick 灯芯的头，flame 火苗多大，soft 火当成多大一团（越大近处越不冒白），power 那层暖多亮，gleam 湿面、铜面上的反光
## air 那一团亮：多亮；reach 一共多宽多高；toward 往哪边去；back 背着的那边剩几成；far 不写 = 挨着火苗小小一团，写了 = 往 toward 那边平平地铺出去几米（铜盆灯照对岸那种）
const LAMPS: Dictionary = {
	"jar": {"model": "zc_lamp_jar", "wick": Vector3(-0.305, 0.262, 0.085), "flame": Vector2(0.074, 0.150), "soft": 0.17, "power": 0.22, "gleam": 0.10, "air": 0.50, "reach": Vector2(6.0, 4.0), "toward": Vector2(-1.0, 0.25), "back": 0.25},
	"basin": {"model": "zc_lamp_basin", "wick": Vector3(-0.364, 1.191, 0.115), "flame": Vector2(0.084, 0.170), "soft": 0.16, "power": 0.13, "gleam": 0.45, "air": 0.86, "reach": Vector2(9.0, 4.4), "toward": Vector2(-1.0, 0.0), "back": 0.0, "far": 4.0, "tint": Color(1.0, 0.74, 0.30)},
}

var fire: Vector3
var lit: float = 0.0: set = _light
var _glow: Array[ShaderMaterial] = []
var _flame: MeshInstance3D


func build(which: String, one: Callable, pic: Callable) -> void:
	var k: Dictionary = LAMPS[which]
	fire = k["wick"] + Vector3(0, k["flame"].y * 0.42, 0)
	var body: Node3D = one.call(k["model"])
	add_child(body)
	for m: MeshInstance3D in body.find_children("*", "MeshInstance3D", true, false):
		var skin: ShaderMaterial = (m.get_active_material(0) as ShaderMaterial).duplicate()
		skin.set_shader_parameter("no_fire", 1.0)
		var warm: ShaderMaterial = ShaderMaterial.new()
		warm.shader = S_GLOW
		for q: String in ["albedo_tex", "normal_tex", "arm_tex"]:
			warm.set_shader_parameter(q, skin.get_shader_parameter(q))
		warm.set_shader_parameter("fire", fire)
		warm.set_shader_parameter("glow_tex", pic.call(k["model"] + "_glow"))
		warm.set_shader_parameter("gleam", k["gleam"])
		warm.set_shader_parameter("power", k["power"])
		skin.next_pass = warm
		m.set_surface_override_material(0, skin)
		_glow.append(warm)
	_flame = MeshInstance3D.new()
	var face: QuadMesh = QuadMesh.new()
	face.size = k["flame"]
	face.center_offset = Vector3(0, k["flame"].y * 0.46, 0)
	_flame.mesh = face
	var burn: ShaderMaterial = ShaderMaterial.new()
	burn.shader = S_FLAME
	_flame.set_surface_override_material(0, burn)
	_flame.position = k["wick"]
	_flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_flame)
	_glow.append(burn)
	var air: MeshInstance3D = MeshInstance3D.new()
	var pane: QuadMesh = QuadMesh.new()
	pane.size = k["reach"]
	air.mesh = pane
	var mist: ShaderMaterial = ShaderMaterial.new()
	mist.shader = S_AIR
	mist.set_shader_parameter("size", k["reach"])
	mist.set_shader_parameter("toward", k["toward"])
	mist.set_shader_parameter("back", k["back"])
	mist.set_shader_parameter("far", k.get("far", 0.0))
	mist.set_shader_parameter("warm", k.get("tint", Color(1.0, 0.64, 0.30)))
	mist.set_shader_parameter("power", k["air"])
	air.set_surface_override_material(0, mist)
	air.position = fire + Vector3(0, 0, -0.35)
	air.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(air)
	_glow.append(mist)
	_light(lit)


func hold(v: float) -> void:
	lit = v


## 残石古亭那套房间里摆一盏：kit = 那间房的 Kit（rooms/film/kit.gd）
static func put(kit: Object, which: String, wet: float = 0.35) -> Node3D:
	var l: Node3D = new()
	l.name = {"jar": "破缸灯", "basin": "铜盆灯"}[which]
	l.build(which, func(n: String) -> Node3D:
			var hold_it: Node3D = Node3D.new()
			hold_it.add_child(kit.scan(n, "", wet))
			return hold_it,
		func(n: String) -> Texture2D: return kit.tex(n.trim_suffix("_glow"), "glow"))
	return l


func _light(v: float) -> void:
	lit = v
	for m: ShaderMaterial in _glow:
		m.set_shader_parameter("on", v)
	if _flame != null:
		_flame.visible = v > 0.01
