extends "res://rooms/room.gd"
## 修锁铺屋里，他醒来的地方（docs/02 序章）。灯芯坐在台子边低头缝东西，猫蹲在灯跟前；左边的门闩着，唯一的出口是右边那扇撑开半扇的窄窗，跳过窗台就出去了。
## 屋子、人、影子是一整块网格，tools/taper/world/shop.py 出的，别手改；灯照得多亮在 lamp.gdshader 里算。
## 墙上只有她和猫两道影子。他自己就是影子，照不出影子来，别给他补。
## 他碎过以后，屋里跟着变（docs/02「两只钟」），都在 wear() 里：她的影子少一条，台上多一张纸条；再往后她的影子越来越淡，猫的一直是满的。

const HALF: float = 4.4              ## 半边多宽。这几个数和 shop.py 开头的一样
const TALL: float = 2.9
const ROOF: float = 2.7              ## 头碰得到的顶，比画的低一截：他跳起来身子是伸直的，比碰撞框高，不留这一截半个头就插进顶里
const SILL: float = 0.70
const STREET: float = -0.5
const SCENE: PackedScene = preload("res://rooms/shop/shop.scn")
const HER: PackedFloat32Array = [1.0, 1.0, 0.52, 0.13]                      ## 他穿到哪一段壳，她的影子还剩几成。选档那一页也照这张（ui/title.gd）

var _all: Node3D                     # 屋子、人、影子那一整块
var _her: ShaderMaterial             # 她的影子
var _note: Node3D                    # 她写给自己的纸条


func _init() -> void:
	title = "修锁铺"
	left = -7.0
	right = 7.0
	near = true
	kept = true
	floor_min = STREET
	spawn = Vector2(1.9, 0.0)
	origin = Vector3(6.4, 0.5, -5.0)
	places = [[-99.0, "修锁铺"]]
	airs = [[-99.0, "indoor"]]
	ways = [{"to": "village", "x": HALF + 0.05, "dir": 1, "at": Vector2(10.1, 1.20)}]
	sill = Vector2(HALF + 0.045, SILL)
	hint = ["屋里随便挥刀、闪避，先试试手", "门闩着，只有右边那扇窗出得去：到窗下 {jump}，翻过窗台"]


func build() -> void:
	solid(Rect2(-14.0, -8.0, 14.0 + HALF + 0.5, 8.0))                        # 楼板
	solid(Rect2(-14.0, 0.0, 14.0 - HALF + 0.2, 12.0))                        # 左墙，门在这头
	solid(Rect2(HALF, 0.0, 0.5, SILL))                                       # 窗台
	solid(Rect2(-14.0, ROOF, 30.0, 6.0))                                     # 顶
	solid(Rect2(HALF + 0.5, -8.0, 12.0, 8.0 + STREET))                       # 外头的街
	var all: Node3D = SCENE.instantiate()
	_all = all
	add_child(all)
	var lamp: Vector3 = (all.get_node("lamp_0") as Marker3D).position
	flames = [lamp.x]
	var room_: ShaderMaterial = _paint(preload("res://rooms/shop/lamp.gdshader"), {"lamp": lamp, "pane": Vector3(HALF, 1.55, 0.0)})
	var flat: ShaderMaterial = _paint(preload("res://rooms/shop/lamp.gdshader"), {"lit": 0.0})
	var shade: Shader = preload("res://rooms/shop/shade.gdshader")
	for m: Array in [["room", room_], ["flat", flat], ["note", flat], ["her", flat], ["cat", flat], ["shade_floor", _paint(shade, {"ink": Color(0.075, 0.062, 0.050)})], ["shade_cat", _paint(shade, {})], ["light_floor", _paint(shade, {"ink": Color(0.46, 0.53, 0.60)})],
			["shade_her", _paint(shade, {"fade": Vector2(0.85, 1.55), "low": 0.0})]]:
		(all.get_node(m[0] as String) as MeshInstance3D).material_override = m[1]
	_her = (all.get_node("shade_her") as MeshInstance3D).material_override
	_note = all.get_node("note")
	wear(0)
	var halo: MeshInstance3D = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(3.6, 3.6)
	halo.mesh = q
	halo.position = lamp + Vector3(0.0, 0.0, 0.12)
	halo.material_override = _paint(preload("res://rooms/shop/halo.gdshader"), {})
	all.add_child(halo)


## 他碎过没有，屋里看得出来。step 是壳的第几段（hero/nums.gd 的 SHELL）：缝腕起，她的影子上少一条，锁底下压着一张她写给自己的纸条；裹躯起，影子整个比猫的淡。
func wear(step: int) -> void:
	_her.set_shader_parameter("less", float(step > 0))
	_her.set_shader_parameter("strong", HER[step])
	_note.visible = step > 0


## 墨落在哪儿：楼板、窗台、外头的街。
func height(x: float) -> float:
	return 0.0 if x < HALF else (SILL if x < HALF + 0.16 else STREET)         # 画出来的窗台就这么宽；碰撞的多垫出去一截，是给翻窗的人踩的


func dress_solid(_b: StaticBody3D, _r: Rect2, _z_back: float, _z_front: float) -> void:
	pass


func _paint(s: Shader, with: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = s
	for k: String in with:
		m.set_shader_parameter(k, with[k])
	return m
