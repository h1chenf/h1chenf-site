extends Node3D
## 没有罩子的两盏灯：枯灰岗的破缸灯（"jar"，zc_lamp_jar）、雾涧吊桥桥头的铜盆灯（"basin"，zc_lamp_basin）。原点都在脚下那块地面上，朝左；要朝右就整个 scale.x = -1。
##   build(which, one, pic)：one = 摆一件、穿好料子交出来的函数（件名 -> Node3D）；pic = 打开贴图的函数（路径里的名字 -> 贴图），只要 <件名>_glow 那一张
##   lit：0 灭着，1 点着，窜一下、暗一下也是改它
##   fire：火苗当中，在自己的坐标里。照亮四周的那盏 OmniLight 归房间管，摆到 to_global(fire) 上，要开影子：缸口、豁口漏光，铜盆挡住右边那一半，都是影子做出来的。
##   haze：灯跟前那团潮气该挪到哪边（离火苗多远）。光是一团，往外淡下去，别拿一盏直射的灯去打，那样像探照灯（主美定的）。
##   缸和盆自己不吃房间里那盏灯（离得太近会白成一片），上头那层暖是另外盖上去的：照得到、照不到、弹回来的都先烘好了（glow.py，火苗挪了要重烘）。

const S_GLOW: Shader = preload("shade/lamp_glow.gdshader")
const S_FLAME: Shader = preload("shade/lamp_flame.gdshader")
## wick 灯芯的头，flame 火苗多大，soft 火当成多大一团（越大近处越不冒白），power 那层暖多亮，gleam 湿面、铜面上的反光
const LAMPS: Dictionary = {
	"jar": {"model": "zc_lamp_jar", "wick": Vector3(-0.305, 0.262, 0.085), "flame": Vector2(0.074, 0.150), "soft": 0.17, "power": 0.22, "gleam": 0.10, "haze": Vector3(-0.9, 0.1, -2.9)},
	"basin": {"model": "zc_lamp_basin", "wick": Vector3(-0.340, 1.196, 0.108), "flame": Vector2(0.084, 0.170), "soft": 0.16, "power": 0.13, "gleam": 0.45, "haze": Vector3(-1.2, 0.0, -2.9)},
}

var fire: Vector3
var haze: Vector3
var lit: float = 0.0: set = _light
var _glow: Array[ShaderMaterial] = []
var _flame: MeshInstance3D


func build(which: String, one: Callable, pic: Callable) -> void:
	var k: Dictionary = LAMPS[which]
	fire = k["wick"] + Vector3(0, k["flame"].y * 0.42, 0)
	haze = k["haze"]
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
	_light(lit)


func hold(v: float) -> void:
	lit = v


func _light(v: float) -> void:
	lit = v
	for m: ShaderMaterial in _glow:
		m.set_shader_parameter("on", v)
	if _flame != null:
		_flame.visible = v > 0.01
