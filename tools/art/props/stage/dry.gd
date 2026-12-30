extends Node3D
## 晒坪上晾着没收的三块旧布，连绳子、夹子、三根木桩。原点是左边歪着那根桩的脚，往右 9.1 米、往里 1.2 米。
## 布跟着一圈 14 秒的风走：停着，来一阵大的，喘口气，再来一小阵，慢慢停下。不算骨头，不占处理器。
##
## 看样台里：dry_stage.gd 会用。新工程残石古亭那套房间（taper/rooms/film/）里：python3 tools/art/props/into_room.py dry --to <仓库>，引擎导入一遍，然后
##   var d: Node3D = Dry.put(kit)                # kit = 那间房的 Kit
##   d.position = Vector3(20.0, 0.0, -2.3)       # 人走在 z 0 的话，摆在他身后两米三往里。地要平
##   add_child(d)
## 规矩（主美 12-30 定的）：布透着天光的地方 2.8 到 3.5 格，褶子里 1.2 到 2，哪儿都别过 4；不许发白，白布挂着像办丧事。换了天、换了太阳，拿 d.glow(几倍) 往回调。
## 背后要有天光，别贴着崖壁或者墙挂；一间房只挂一处，别成排。
## 风从右往左，跟雨、草一个方向。左右翻过来用的话风也跟着反了，别翻。

const S_CLOTH: Shader = preload("shade/dry_cloth.gdshader")
const S_BITS: Shader = preload("shade/dry_bits.gdshader")
const S_DROP: Shader = preload("shade/dry_drop.gdshader")

## 布多宽多长，一根线多粗，透过来几成（太阳那边、身后的天）
const SHEET: Dictionary = {
	"zc_dry_a": {"size": Vector2(4.30, 2.36), "thread": 0.0017, "bump": 0.62, "through": 0.088, "sky": 0.175},
	"zc_dry_b": {"size": Vector2(2.26, 1.72), "thread": 0.0013, "bump": 0.50, "through": 0.088, "sky": 0.175},
	"zc_dry_c": {"size": Vector2(1.72, 1.62), "thread": 0.0010, "bump": 0.40, "through": 0.096, "sky": 0.186},
}
const POSTS: Dictionary = {"zc_dry_post_lean": Vector3.ZERO, "zc_dry_post_fork": Vector3(4.42, 0.0, -1.15), "zc_dry_post_snap": Vector3(9.06, 0.0, -0.25)}

var skins: Array[ShaderMaterial] = []          ## 会动的那几样的材质
var _cloth: Dictionary[String, ShaderMaterial] = {}


## load_ = 打开 .glb 的函数（套名 -> 场景），pic = 打开贴图的函数（贴图名, 是不是凹凸 -> 贴图），move = 打开 .res 的函数（名字 -> 贴图）
func build(load_: Callable, pic: Callable, move: Callable) -> void:
	var at: Texture2D = move.call("zc_dry_move")
	var turn: Texture2D = move.call("zc_dry_turn")
	var box: Dictionary = at.get_meta("box")
	var scene: Node = load_.call("zc_dry")
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var n: String = str(m.name)
		var c: MeshInstance3D = MeshInstance3D.new()
		c.name = n
		c.mesh = m.mesh
		c.layers = 3
		c.custom_aabb = box[n]
		c.add_to_group("件")
		var s: ShaderMaterial = ShaderMaterial.new()
		if n == "zc_dry_drop":
			s.shader = S_DROP
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		else:
			s.shader = S_CLOTH if SHEET.has(n) else S_BITS
			s.set_shader_parameter("albedo_tex", pic.call(n + "_alb", false))
			s.set_shader_parameter("normal_tex", pic.call(n + "_nor", true))
			s.set_shader_parameter("arm_tex", pic.call(n + "_arm", false))
		if SHEET.has(n):
			var q: Dictionary = SHEET[n]
			s.set_shader_parameter("weave_tex", pic.call("zc_dry_weave", false))
			s.set_shader_parameter("size", q["size"])
			s.set_shader_parameter("thread", q["thread"])
			s.set_shader_parameter("weave_bump", q["bump"])
			c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
			_cloth[n] = s
		s.set_shader_parameter("move_tex", at)
		s.set_shader_parameter("turn_tex", turn)
		s.set_shader_parameter("rows", int(at.get_meta("rows")))
		s.set_shader_parameter("frames", float(at.get_meta("frames")))
		s.set_shader_parameter("fps", float(at.get_meta("fps")))
		c.set_surface_override_material(0, s)
		skins.append(s)
		add_child(c)
	scene.free()
	glow(1.0)


## 布透过来的光整个乘几：天比残石古亭那间亮就往下调
func glow(k: float) -> void:
	for n: String in _cloth:
		_cloth[n].set_shader_parameter("through", float(SHEET[n]["through"]) * k)
		_cloth[n].set_shader_parameter("sky", float(SHEET[n]["sky"]) * k)


## 停在一圈里的哪一格（0 到 209），-1 = 照常动
func hold(frame: float) -> void:
	for s: ShaderMaterial in skins:
		s.set_shader_parameter("still", frame)


## 晚几秒起：两间房都挂的话错开
func late(sec: float) -> void:
	for s: ShaderMaterial in skins:
		s.set_shader_parameter("late", sec)


## 残石古亭那套房间里摆一副：连三根木桩
static func put(kit: Object, wet: float = 0.45) -> Node3D:
	var d: Node3D = new()
	d.name = "晾着的布"
	d.build(func(n: String) -> Node: return (load("%smodels/%s.glb" % [kit.DIR, n]) as PackedScene).instantiate(),
		func(n: String, _nor: bool) -> Texture2D: return kit.tex(n.left(-4), n.right(3)) if n != "zc_dry_weave" else load("%stex/zc_dry_weave.png" % kit.DIR),
		func(n: String) -> Texture2D: return load("%smodels/%s.res" % [kit.DIR, n]))
	for n: String in POSTS:
		var p: MeshInstance3D = kit.scan(n, "", wet)
		p.position = POSTS[n]
		d.add_child(p)
	return d
