extends AnimatableBody3D
## 一口漂着的箱子：没人的时候跟着水一起一伏；人踩上去先放平、再往下坐，坐到盖子跟水面一般齐就停住（主美 12-30 定的），脚踩哪头哪头再低一点；人走了浮回来，多晃两下才歇。
## 只当零件放在这儿，没进任何房间。整个文件搬过去就能用，不靠看样台里别的东西：
##   var b: AnimatableBody3D = Afloat.new()
##   b.build("zc_raft_strap", 打开的 glb 场景, 水面多高)      # 场景里的网格会挪到 b 底下，料子自己另外上
##   add_child(b)
##   b.position = Vector3(x, 水面多高, 0)
## 人是 CharacterBody3D，原点在脚底。出文件的样子已经是歪着漂的（贴图里的水印子、绿毛都照那个歪法画的），所以这里先把它扳平，再照现在的歪法摆。
## 自检：godot --headless --path stage --script res://afloat_check.gd -- <模型文件夹>

## yaw、pitch、roll 是 boats/raft_*.py 里 k.pose 写的那三个数（度）；lids 一块能站的盖子一行：[当中的 x, z, 半长, 半宽, 离水面多高]；
## sit 踩上去往下坐多少（盖子到水面）；slow 多沉，越大起得越慢；tail 垂在水里的那截（_b）：[接在箱子上的那头, 漂在水上的那头]
const BOXES: Dictionary = {
	"zc_raft_strap": {"rest": [12.0, 1.5, 7.5], "lids": [[0.0, 0.0, 0.576, 0.426, 0.180]], "sit": 0.180, "slow": 1.0, "tail": [Vector3(-0.572, 0.051, -0.172), Vector3(-0.922, -0.002, -0.122)]},
	"zc_raft_rope": {"rest": [-16.0, -6.5, 6.0], "lids": [[0.0, 0.0, 0.670, 0.520, 0.200]], "sit": 0.200, "slow": 1.25},
	"zc_raft_iron": {"rest": [20.0, -8.0, 6.5], "lids": [[0.0, 0.0, 0.410, 0.310, 0.140]], "sit": 0.140, "slow": 0.85},
	"zc_raft_pair": {"rest": [10.0, 1.8, 6.0], "lids": [[-0.50, 0.0, 0.450, 0.405, 0.215], [0.468, 0.012, 0.385, 0.355, 0.150]], "sit": 0.150, "slow": 1.6},
}
const THICK: float = 0.30            ## 碰撞盒多厚
const TALL: float = 0.60             ## 盖子上头多高以内的人算是要落到这口箱子上
const LEAN: float = 3.2              ## 踩在最边上，那头再歪多少度
const BOB: float = 0.012             ## 没人的时候上下浮多少（米）
const ROCK: Vector2 = Vector2(0.9, 1.3)    ## 没人的时候顺着长、横着各晃多少度

var water: float = 0.0
var held: bool = false               ## 这一格有没有人踩着
var set_: Dictionary
var _look: Node3D                    ## 网格都在它底下，扳平了的
var _tail: Node3D
var _over: Area3D
var _now: Vector3                    ## 现在：x 顺着长的歪（度），y 往下坐了多少（米，负的是低），z 横着的歪（度）
var _v: Vector3
var _t: float = 0.0
var _fall: float = 0.0               ## 头顶上那个人往下掉得多快


func build(name_: String, scene: Node, water_y: float = 0.0) -> void:
	set_ = BOXES[name_]
	name = name_
	water = water_y
	sync_to_physics = false
	_look = Node3D.new()
	_look.basis = _turn(set_["rest"][1], set_["rest"][2]).inverse()
	add_child(_look)
	_tail = Node3D.new()
	_tail.top_level = true
	add_child(_tail)
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		m.get_parent().remove_child(m)
		m.owner = null
		m.transform = Transform3D.IDENTITY
		(_tail if set_.has("tail") and str(m.name).ends_with("_b") else _look).add_child(m)
	scene.free()
	_over = Area3D.new()
	add_child(_over)
	for q: Array in set_["lids"]:
		add_child(_box(q, THICK, q[4] - THICK * 0.5))
		_over.add_child(_box(q, TALL, q[4] + TALL * 0.5 - 0.06))
	_now = Vector3(set_["rest"][1], 0.0, set_["rest"][2])
	_t = float(name_.hash() % 1000) * 0.037          # 两口挨着漂的别一起一伏
	_place()


func _box(q: Array, tall: float, y: float) -> CollisionShape3D:
	var c: CollisionShape3D = CollisionShape3D.new()
	var s: BoxShape3D = BoxShape3D.new()
	s.size = Vector3(q[2] * 2.0, tall, q[3] * 2.0)
	c.shape = s
	c.position = Vector3(q[0], y, q[1])
	return c


func _physics_process(delta: float) -> void:
	_t += delta
	var foot: float = 0.0
	var was: bool = held
	held = false
	var above: Array[Node3D] = _over.get_overlapping_bodies()
	for b: Node3D in above:
		var who: CharacterBody3D = b as CharacterBody3D
		if who == null:
			continue
		if who.is_on_floor():
			held = true
			foot = to_local(who.global_position).x
		else:
			_fall = maxf(_fall, minf(-who.velocity.y, 10.0))
	if held and not was:
		_v.y -= 0.12 + _fall * 0.16                   # 跳下来的比走上来的砸得深
	if held or above.is_empty():
		_fall = 0.0
	var half: float = _reach()
	var calm: float = 0.25 if held else 1.0
	var want: Vector3 = Vector3(0.0, -float(set_["sit"]), 0.0) if held else Vector3(set_["rest"][1], 0.0, set_["rest"][2])
	want.x += -LEAN * clampf(foot / half, -1.0, 1.0) if held else 0.0
	want += Vector3(ROCK.x * sin(_t * 1.31), BOB * sin(_t * 1.87), ROCK.y * sin(_t * 0.97 + 1.0)) * calm
	var stiff: float = (7.5 if held else 4.2) / float(set_["slow"])
	var hold: float = 1.05 if held else 0.60          # 踩着的时候沉过头一点就稳，松开了要晃几下
	_v += ((want - _now) * stiff * stiff - _v * stiff * hold) * delta
	_now += _v * delta
	_place()


func _reach() -> float:
	return set_["lids"].map(func(q: Array) -> float: return absf(q[0]) + q[2]).max()


func _place() -> void:
	basis = _turn(_now.x, _now.z)
	position.y = water + _now.y
	if set_.has("tail"):
		_drag()


func _turn(pitch: float, roll: float) -> Basis:
	return Basis(Vector3.UP, -deg_to_rad(set_["rest"][0])) * Basis(Vector3.BACK, deg_to_rad(pitch)) * Basis(Vector3.RIGHT, deg_to_rad(roll))


## 漂在水上的那截：远的那头留在水面上，近的那头跟着箱子走
func _drag() -> void:
	var near: Vector3 = set_["tail"][0]
	var far: Vector3 = set_["tail"][1]
	var home: Vector3 = Vector3(position.x, water, position.z)
	var to: Vector3 = transform * (_look.basis * near) - home
	var d: Vector3 = (near - far).normalized()
	var s: float = (to - far).length() / (near - far).length() - 1.0          # 差的那一两厘米靠抻一抻补上，接头才不张嘴
	var q: Basis = Basis(Quaternion(d, (to - far).normalized())) * Basis(Vector3.RIGHT + d * d.x * s, Vector3.UP + d * d.y * s, Vector3.BACK + d * d.z * s)
	var up: Transform3D = get_parent_node_3d().global_transform if get_parent_node_3d() != null else Transform3D.IDENTITY
	_tail.transform = up * Transform3D(q, home + far - q * far)
