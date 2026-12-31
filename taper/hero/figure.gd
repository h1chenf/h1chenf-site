extends Node3D
## 看得见的主角：一副带骨架的模型，每一格把 31 根骨头摆成数据里那一格的样子。
## 朝左就是整个镜像（和旧版把图左右翻过来是一回事，剪影一样）。
## 刀在手里就照数据里的摆；背着（held 是 false）就一直跟着胸口走，不管那一格数据里把它放在哪。

const MODEL: String = "res://hero/data/hero.glb"
const TABLE: String = "res://hero/data/moves.json"
const POSES: String = "res://hero/data/poses.bin.gz"
const PER_BONE: int = 7              ## 位置 xyz、朝向 xyzw
const Soles: GDScript = preload("res://hero/soles.gd")
const FEET: PackedStringArray = ["shin_R", "foot_R", "shin_L", "foot_L", "chest", "head", "hand_R", "farm_L"]
const LEG: PackedStringArray = ["thigh_", "shin_", "foot_", "toe_"]
const ARM: PackedStringArray = ["shoulder_", "uarm_", "farm_", "hand_"]
const ROLL: float = 1.0              ## 断招的时候，身子跟下一段差这么多弧度，就接着翻过去，不折回来
const ACROSS: Vector3 = Vector3(-1.0, 1.0, 1.0)          ## 掉头的时候画面左右一翻：原来屏幕上那个地方，照新的朝向算在哪
const ROLL_MOST: float = 4.2         ## 接着翻要翻这么多，就算了，抄近路
const ROLL_STEP: float = 0.42        ## 接着翻，一格最多转多少
const ON_GROUND: float = 0.05        ## 脚尖低过这么高，算踩着地
const BACKSTEP: float = -0.7          ## 腿能往身后伸多远：大腿、小腿连成的那条线，离身子往下的方向多少弧度
const BACKSTEP_OFF: float = 0.8      ## 再往后，膝盖就得弯着，最多再过这么多
const TIPTOE: float = 0.1            ## 踮脚踮到顶：脚尖比小腿那条线还往前这么多弧度
const HEEL_UP: float = 0.7           ## 揉的时候留在身后的那只脚，脚跟最多踮起来这么多弧度，再不够胯才往下坐
const RISE: float = 0.015            ## 揉的时候胯坐下去了，一格最多起来这么多
const STAND: float = 0.045           ## 蹲着就换动作，身子一格最多撑起来这么多：再快就是弹起来的，不是腿撑的
const STAND_TICKS: int = 10          ## 最多几格撑完
const TOE_DOWN: float = 3.0          ## 迈的时候脚尖往下垂：脚抬高一米，垂这么多弧度
const SCUFF: float = 0.005           ## 揉到半道，抬着的脚鞋底最多比地低这么多，再低就把脚踝提上去
const LEVEL: float = 0.01            ## 人在半空，比起跳的地低不到这么多，还算在那块地上头：落地前一格常常差着一丝
const DIP: float = 0.02              ## 半空里，动作自己把鞋底放得比起跳的地低这么一点，不管
const SKIM: float = 0.015            ## 刚落地先踩住的那只脚，贴着地挪过去：最多抬这么高
const UNHURRIED: int = 12            ## 揉的格数到这么多，脚就一只一只好好迈：踩着的钉死，抬起来才挪、才转，落稳了才轮到另一只
const BLADE: float = 1.068           ## 刀从握着的地方到刀尖多长
const SWEEP: float = 0.6             ## 刀尖贴着地绕的时候，一格最多转多少（弧度）
const RAISED: float = 1.2            ## 刀柄高过这么多米，算是举着
const ASIDE: float = 0.8             ## 刀从背后递到身前，路上刀尖往旁边让开多少（刀长的几成）
const SWING: float = 0.45            ## 换动作的时候刀尖要转的弯大，就多给几格：平均一格最多转多少（弧度）
const SAVES: float = 0.8             ## 照原样揉过去，比直接奔揉完那一格的样子多绕这么多（弧度），就不绕了
const LOOSE: float = 0.15            ## 刀柄离手这么远，就是飞出去了、还牵在线上
enum { RIGHT, BOTH, LEFT, UNDER }     ## 盖上来的胳膊换哪边。UNDER 也是右胳膊，只是垫在底下，上头还要再盖
const LEAN: float = 0.10             ## 背着刀掉头，刀竖起来的时候刀尾往外仰一点
const SINK: float = 0.10             ## 那时候再往下放多少米：柄正好转到脖子后头，不放低就顶着头
const KEEP: float = 0.07             ## 急停转身胯压得低，背着的刀尖快扎进地里了，顺着自己往上提，最多提多少米
const FLIP: float = 1.0              ## 拿着刀跑，那一圈里有两处小臂一格拧半圈、手腕反着抵掉：转得比这个多，两格中间就没有样子可插，右胳膊和刀停在前一格，不然刀会乱甩
const GRIP: float = 0.1              ## 背着的刀往上蹿到这么多米，就正好在手来搭的那个位置上了
const SLACK: float = 6.0             ## 刀一拔走，背上托刀的那片薄皮用几格塌下去贴着背；刀插回来，也用这么多格撑起来
const STONE: float = 0.03            ## 石阶上，手里的刀离石棱至少多高
const RAISE: float = 0.08            ## 让石阶把刀抬起来、放下去，一格最多转多少（弧度）
const ELBOW: float = 0.8             ## 抬指着身前的刀，小臂跟着抬几成，剩下的归手腕；拖在身后的只转手腕
const ELBOW_IN: float = 0.1          ## 刀从身前到了身后，或者反过来，小臂跟着抬的那几成一格最多添减多少
const HEART: float = 0.1              ## 心口比胸口那块骨头的根高多少米
const PERK: float = 1.3              ## 指着身前的，刀尖多抬几成：正好让开的话刀是平着的，像从胯上戳出来一根棍子

var ink: ShaderMaterial
var up: float = 0.0                  ## 画的时候整个人抬高多少。半空里的招，动作自己带着高度，要减掉
var on_ground: bool = true           ## 人踩在地上。跳起来以后脚不用管蹭不蹭地
var hitch: float = 0.0               ## 背着的刀顺着自己往上蹿了几米，见 blade.gd
var held: bool = true                ## 刀在手里；不在就背在背上
var soles: Soles = Soles.new()       ## 石阶上腿怎么踩
var slant: bool = false              ## 背着的刀照旧斜挎着，背对镜头也不竖起来：上下石阶是慢慢转过去的，竖着像条尾巴拖在两腿中间。侧过身来自己就作废
var to_go: float = 0.0               ## 画完这一格，人还要接着往右挪几米（负的是往左）：脚照挪完的地方迈，不贴着地跟着滑。只管下一次 show_frame
var part: float = 0.0                ## 石阶上走跑放得快，落在两格中间：往第 toward 格走了几成。只管下一次 show_frame
var toward: int = 0
var nudge: Vector2 = Vector2.ZERO    ## 左手比动作里多往前、往上伸几米（点灯）。只管下一次 show_frame

var model: Node3D                    ## 看得见的那副模型
var _sk: Skeleton3D
var _body: MeshInstance3D            # 能握拳的那块
var _holder: MeshInstance3D          # 背上托刀的薄皮，它的一个形状是塌下去的样子。老模型没有
var _slack: float = 0.0              # 塌了几成
var _d: PackedFloat32Array
var _n: int = 0                      # 几根骨头
var _at: PackedInt32Array = []       # 数据里第几根 → 引擎里第几根（引擎会自己重排）
var _step: int = 0                   # 一格几个数
var _face: int = 1
var _pos: Array[Vector3] = []
var _rot: Array[Quaternion] = []
var _last_pos: Array[Vector3] = []   # 上一格的样子，慢镜里要两格之间的
var _last_rot: Array[Quaternion] = []
var _last_face: int = 1
var _shown_pos: Array[Vector3] = []  # 真画出来的：平地上就是上面那一份，石阶上腿和胯另摆过
var _shown_rot: Array[Quaternion] = []
var _before_pos: Array[Vector3] = []             # 上一格真画出来的
var _before_rot: Array[Quaternion] = []
var _leg_long: float = 0.0
var _hips: int = 0
var _rolling: float = 0.0            # 断招那一格，身子正往哪边转、多快
var _roll: float = 0.0               # 头朝下断了招，还要接着翻多少
var _roll_n: int = 0                 # 用几格翻完
var _was_pos: Array[Vector3] = []    # 接招时从哪个姿势揉过来
var _was_rot: Array[Quaternion] = []
var _was_face: int = 1
var _ways: Dictionary = {}           # 揉的时候，每根骨头往哪边转过去的（见 _turn）
var _spun: bool = false              # 换动作的头一格就掉了头，刀还在屏幕上原来的地方：给足格数赶
var _was_up: float = 0.0
var _was_y: float = 0.0              # 接招的时候身子（管碰撞的那个）多高
var _was_down: bool = true           # 接招的时候脚踩着地
var _last_up: float = 0.0
var _was_blade: Quaternion           # 那时候刀朝哪、刀柄在哪（相对这个人的根）
var _was_hilt: Vector3 = Vector3.ZERO
var _loose: bool = false             # 那时候刀不在手里握着，飞在外头
var _mix: int = 0                    # 身子揉了几格、一共揉几格
var _mix_n: int = 0
var _arm: int = 0                    # 右胳膊和刀赶了几格、一共赶几格，最多准它几格
var _arm_n: int = 0
var _most: int = 0
var _there: bool = true              # 换动作那会儿，右胳膊已经跟上了，没在赶
var _armed: bool = false             # 开始揉的时候刀在手里：右胳膊和刀另外赶，不跟身子一起揉
var _went: float = 0.0               # 右胳膊和刀已经去了几成，路上要不要往旁边让
var _round: float = 0.0
var _arm_pos: Array[Vector3] = []    # 右胳膊这会儿到哪了（一节相对一节）
var _arm_rot: Array[Quaternion] = []
var _blade: Quaternion               # 刀这会儿朝哪、刀柄在哪（相对这个人的根）：身子揉着在拧，刀不许被胸口带着甩
var _grip: Vector3 = Vector3.ZERO
var _palm: Vector3 = Vector3.ZERO    # 正举着手掉头：右手这会儿在哪（相对这个人的根）
var _hauled: bool = false            # 画面左右一翻的那一格起，右手从屏幕上原来那儿平着挪过来，肘跟着弯，不一节一节转
var _ahead: bool = false             # 不跟着新动作一格一格绕，直接奔揉完那一格的样子去：那一格胳膊什么样、刀朝哪、刀柄在哪
var _end_pos: Array[Vector3] = []
var _end_rot: Array[Quaternion] = []
var _end: Transform3D
var _drift: int = 0                  # 站着晃的时候走开，差的那一点还剩几格化完、一共几格
var _drift_n: int = 0
var _off_pos: Array[Vector3] = []
var _off_rot: Array[Quaternion] = []
var _leg: Array[PackedInt32Array] = []           # 右腿、左腿：大腿、小腿、脚、脚尖，在引擎里第几根
var _hilt: int = 0                               # 刀、右手、胸口在引擎里第几根
var _hand: int = 0
var _chest: int = 0
var _right: PackedInt32Array = []                # 右肩、大臂、小臂、手、刀，在引擎里第几根
var _left: PackedInt32Array = []                 # 左大臂、小臂、手，在引擎里第几根
var _chain: PackedInt32Array = []                # 从根到刀这一串骨头，各是数据里第几根
var _spine: int = 0
var _carry: Transform3D                          # 背着的时候，刀在胸口的哪儿、朝哪
var _upright: Transform3D                        # 人转到正背对镜头的时候，刀顺着脊梁竖着，在哪儿、朝哪
var _guard: float = 0.0                          # 护手离刀柄握着的地方多远
var _across: Vector3                             # 胸口自己看，右边是哪头
var _to_chest: Quaternion                        # 站直的时候，胸口比脊骨多转了多少
var _tall: float = 0.0                           # 背着刀掉头，刀竖起来几成了
var _turns: Array[Dictionary] = [{}, {}, {}, {}]           # 盖胳膊：每根骨头从底下那个姿势转到盖上来的，上一格是往哪边转的。RIGHT、BOTH、LEFT、UNDER 各记各的
var _laid: Array[Vector2i] = [Vector2i(-9, -9), Vector2i(-9, -9), Vector2i(-9, -9), Vector2i(-9, -9)]        # 上一回盖的是第几格、那是走到第几格的时候
var _shown: int = 0                              # 一共画了几格
var _aim: float = 0.0                            # 刀从上往下看指着哪（弧度，0 = 前，正的 = 朝镜头），是第几格量的，还差一截没绕到
var _aimed: int = -9
var _late: bool = false
var _tilt: Vector3 = Vector3.ZERO                # 让着石阶，手里的刀正抬着：绕哪根轴、多少弧度
var _elbow: float = NAN                          # 小臂正跟着抬几成，NAN = 刀没抬着
var _arms: Array[PackedInt32Array] = []          # 右胳膊连刀、左胳膊：各是数据里第几根
var _fist: Vector2 = Vector2.ONE                 # 右拳、左拳握了几成
var _was_held: bool = true                       # 这一格、上一格画的时候，刀在不在手里
var _last_held: bool = true
var _drawn_x: float = 0.0                        # 上一格画的时候，人在哪，踩没踩着地
var _drawn_y: float = 0.0
var _drawn_down: bool = true
var _floor: float = 0.0              # 上一回踩着地的时候，人站的那个点多高
var _stood: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]      # 开始揉的时候，两只脚在哪（x 是房间里的）
var _set: Array[Quaternion] = [Quaternion.IDENTITY, Quaternion.IDENTITY]          # 那时候脚掌朝哪、脚尖在哪
var _tip: Array[float] = [0.0, 0.0]
var _down: Array[bool] = [false, false]          # 那时候踩没踩着地
var _sunk: Array[float] = [0.0, 0.0]             # 那时候鞋底已经比地低多少（负的），没低 = 0
var _sat: float = 0.0                            # 揉的时候胯正坐下去多少
var _low: float = 0.0                            # 那时候胯离地多高
var _stand_n: int = 0                            # 从蹲着撑起来，要用几格
var _bent: float = 0.0                           # 这一格还差多少没撑起来
var _under: Array[PackedVector3Array] = []       # 右脚、左脚的鞋底：脚跟（记在脚上）、脚掌和脚尖（记在脚尖那根上）
var _lands: Array[bool] = [false, false]         # 那时候抬着，新动作里踩着地
var _span: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]       # 揉到几成起迈，到几成落下
var _lift: Array[float] = [0.0, 0.0]             # 迈的时候抬多高
var _high: Array[float] = [0.0, 0.0]             # 那时候鞋底比人站的那个点高多少
var _first: int = -1                             # 从半空落下来的，先一把伸下去踩住的是哪只；-1 = 不是落下来的
var _marks: Dictionary[int, PackedVector3Array] = {}
var _bottom: Dictionary[int, float] = {}         # 第几格里鞋底最低的那一点多高


func _init() -> void:
	ink = ShaderMaterial.new()
	ink.shader = preload("res://look/silhouette.gdshader")
	wear(MODEL)
	_n = _sk.get_bone_count()
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(TABLE))
	var names: Array = table["bones"]
	assert(names.size() == _n)
	for nm: String in names:
		_at.append(_sk.find_bone(nm))
	_hilt = _sk.find_bone("sword")
	_hand = _sk.find_bone("hand_R")
	_chest = _sk.find_bone("chest")
	_spine = _sk.find_bone("spine")
	_hips = _sk.find_bone("hips")
	_guard = table["blade"][0]
	hang(table["carry"])
	for side: String in ["R", "L"]:
		var a: PackedInt32Array = []
		for nm: String in ARM:
			a.append(names.find(nm + side))
		_arms.append(a)
		var l: PackedInt32Array = []
		for nm: String in LEG:
			l.append(_sk.find_bone(nm + side))
		_leg.append(l)
		var foot: Transform3D = _sk.get_bone_global_rest(l[2])          # 骨架自己站直的时候，鞋底是平贴着地的
		var toe: Transform3D = _sk.get_bone_global_rest(l[3])
		var ball: Vector3 = Vector3(toe.origin.x, 0.0, toe.origin.z)
		var way: Vector3 = ball.direction_to(Vector3(foot.origin.x, 0.0, foot.origin.z))
		_under.append(PackedVector3Array([foot.affine_inverse() * (ball + way * Soles.HEEL), toe.affine_inverse() * ball, toe.affine_inverse() * (ball - way * Soles.TOE)]))
	_arms[0].append(names.find("sword"))
	for k: int in _arms[0]:
		_right.append(_at[k])
	for k: int in _arms[1].slice(1):
		_left.append(_at[k])
	for a: Array in [_arm_pos, _arm_rot, _end_pos, _end_rot]:
		a.resize(_right.size())
	var up_from: int = _hilt
	while up_from >= 0:
		_chain.insert(0, _at.find(up_from))
		up_from = _sk.get_bone_parent(up_from)
	_step = _n * PER_BONE + 2
	_d = FileAccess.get_file_as_bytes(POSES).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP).to_float32_array()
	for a: Array in [_pos, _rot, _off_pos, _off_rot]:
		a.resize(_n)
	read(0, _pos, _rot)
	_last_pos = _pos.duplicate()
	_last_rot = _rot.duplicate()
	_leg_long = (_pos[_leg[0][1]].length() + _pos[_leg[0][2]].length()) * 0.998
	_apply(_pos, _rot)
	_before_pos = _shown_pos
	_before_rot = _shown_rot


## 放一副模型进来，换上它，涂成一身黑影。骨头的名字、次序、长短得跟动作数据里的一样。
func wear(path: String) -> void:
	model = (load(path) as PackedScene).instantiate()
	add_child(model)
	_sk = model.find_children("*", "Skeleton3D", true, false)[0]
	_holder = model.find_child("m_holder", true, false)
	for x: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		x.material_override = ink
		x.custom_aabb = AABB(Vector3(-5, -2, -5), Vector3(10, 6, 10))
		if x.get_blend_shape_count() >= 2:
			_body = x


## 背着的刀挂在胸口的哪儿：位置 xyz、朝向 xyzw。
func hang(c: Array) -> void:
	_carry = Transform3D(Basis(Quaternion(c[3], c[4], c[5], c[6]).normalized()), Vector3(c[0], c[1], c[2]))
	var rest: Quaternion = _sk.get_bone_global_rest(_chest).basis.get_rotation_quaternion().inverse()
	_to_chest = _sk.get_bone_global_rest(_spine).basis.get_rotation_quaternion().inverse() * rest.inverse()
	_across = rest * Vector3.BACK
	var mid: Callable = func(v: Vector3) -> Vector3: return v - _across * v.dot(_across)
	var down: Vector3 = (mid.call(_carry.basis.y) as Vector3 + rest * Vector3.LEFT * LEAN).normalized()
	_upright = Transform3D(Basis(_across, down, _across.cross(down)), mid.call(_carry * Vector3(0.0, _guard, 0.0)) as Vector3 + rest * Vector3.DOWN * SINK - down * _guard)


func frames() -> int:
	return _d.size() / _step


func read(f: int, pos: Array[Vector3], rot: Array[Quaternion]) -> void:
	var i: int = f * _step
	for b: int in _at:
		pos[b] = Vector3(_d[i], _d[i + 1], _d[i + 2])
		rot[b] = Quaternion(_d[i + 3], _d[i + 4], _d[i + 5], _d[i + 6])
		i += PER_BONE


## 画着的人朝哪边。
func face() -> int:
	return _face


## 刀柄正举在肩膀上下。
func raised() -> bool:
	return _global(_hilt).origin.y + up > RAISED


## 刀尖已经朝着上头、身后，或者正从肩膀后头往外提。to = 这就要朝哪边：掉过头去，原来在身后的刀正好到了身前。
func cocked(to: int) -> bool:
	var g: Transform3D = _global(_hilt)
	var way: Vector3 = g.basis.y.normalized()
	var ahead: float = float(_face * to)
	return way.y > 0.3 or way.x * ahead < -0.2 or (raised() and g.origin.x * ahead < 0.0)


## 第 f 格的刀：在哪、朝哪。
func _blade_at(f: int) -> Transform3D:
	var t: Transform3D = Transform3D.IDENTITY
	for b: int in _chain:
		t *= Transform3D(Basis(_turn_of(f, b)), _place_of(f, b))
	return t


## 换房间，人整个挪了 by 米：记着的脚印跟着挪，不然揉到一半腿会往旧房间那头伸。
func carry(by: Vector3) -> void:
	_drawn_x += by.x
	_drawn_y += by.y
	_floor += by.y
	soles.carry(Vector2(by.x, by.y))
	for s: int in 2:
		_stood[s].x += by.x
		_tip[s] += by.x


## 招在画里的半空断了，身子（管碰撞的那个）抬上去 by 米：画着的人还在原处。
func lifted(by: float) -> void:
	up -= by
	_drawn_y += by
	_drawn_down = false


## 换到另一段动作：从现在的样子用 n 格揉过去。手里的刀要转的弯大，右胳膊会多用几格，最多 most 格。两个都是 0 = 一下就换过去。
func blend(n: int, most: int = 8) -> void:
	_was_up = up
	_was_y = _drawn_y
	_was_down = _drawn_down
	_was_pos = _pos.duplicate()
	_was_rot = _rot.duplicate()
	var g: Array[Transform3D] = _globals(_pos, _rot)
	_was_blade = g[_hilt].basis.get_rotation_quaternion()
	_was_hilt = g[_hilt].origin
	_loose = _was_hilt.distance_to(g[_hand].origin) > LOOSE
	for s: int in 2:
		var at: Vector3 = g[_leg[s][2]].origin
		_stood[s] = Vector3(_drawn_x + _face * at.x, at.y + _was_up, at.z)
		_set[s] = g[_leg[s][2]].basis.get_rotation_quaternion()
		_tip[s] = _drawn_x + _face * g[_leg[s][3]].origin.x
		_down[s] = g[_leg[s][3]].origin.y + _was_up < ON_GROUND
		_high[s] = _lowest(s, g[_leg[s][2]], g[_leg[s][3]]) + _was_up
		_sunk[s] = minf(0.0, _high[s] + _drawn_y - _floor) if _drawn_y >= _floor - LEVEL else 0.0          # 从高处掉下来的，起跳那块地在头顶上，不算陷着
	_first = -1
	_was_face = _face
	_sat = 0.0
	_low = g[_hips].origin.y + _was_up
	_stand_n = 0
	_spun = false
	_ways.clear()
	_mix = 0
	_mix_n = n
	_there = _arm >= _arm_n
	_arm = 0
	_arm_n = 0
	_most = maxi(most, n)
	_drift = 0
	_rolling = angle_difference(_lean(_last_pos, _last_rot), _lean(_pos, _rot)) if _last_face == _face else 0.0


## 身子还要几格揉完。
func mixing() -> int:
	return maxi(_mix_n - _mix, 0)


## 站着会轻轻晃，走开的那一段却是从第 to 格的站法起的：正晃到第 from 格就走，差的那一点别一下跳过去，加在后头 n 格上慢慢化掉。
func drift(from: int, to: int, n: int) -> void:
	read(to, _off_pos, _off_rot)
	var p: Array[Vector3] = _off_pos.duplicate()
	var r: Array[Quaternion] = _off_rot.duplicate()
	read(from, p, r)
	for b: int in _n:
		_off_pos[b] = p[b] - _off_pos[b]
		_off_rot[b] = (r[b] * _off_rot[b].inverse()).normalized()
	_drift = n
	_drift_n = n


## 走一格，每一格都换（用户定的，不隔格）。
## to_up = 这一格要抬高多少。和姿势一起揉：旧姿势里还带着旧的高度，一个马上换、一个慢慢换，人就会蹿一截。
## over = 盖在身子上的胳膊，一段一段往上盖：[动作数据里第几格, 盖几成, 换哪边（RIGHT、UNDER 右胳膊和刀、BOTH 两条都换、LEFT 只换左胳膊）]。
## last = 这一段放到第几格为止，揉的时候刀要往前看几格。负的 = 看不准，别往前看。
## 揉的时候，手里有刀，刀尖就走最近的那条弧过去，手跟着刀（一节一节揉的话，小臂翻个面，刀能被带着甩一圈）；空着手一节一节揉。
func show_frame(f: int, to: int, to_up: float = 0.0, over: Array[Array] = [], last: int = -1) -> void:
	_mix += 1
	_shown += 1
	_last_face = _face
	_last_up = up
	_last_held = _was_held
	_was_held = held
	_slack = move_toward(_slack, float(held), 1.0 / SLACK)
	_face = to
	var p: Array[Vector3] = _last_pos
	var r: Array[Quaternion] = _last_rot
	_last_pos = _pos
	_last_rot = _rot
	_pos = p
	_rot = r
	scale.x = float(to)
	up = to_up
	read(f, _pos, _rot)
	if part > 0.0:
		var p2: Array[Vector3] = _pos.duplicate()
		var r2: Array[Quaternion] = _rot.duplicate()
		read(toward, p2, r2)
		var flips: bool = _rot[_right[2]].angle_to(r2[_right[2]]) > FLIP
		for b: int in _n:
			if flips and b in _right:
				continue
			_pos[b] = _pos[b].lerp(p2[b], part)
			_rot[b] = _rot[b].slerp(r2[b], part)
	if _drift > 0:
		_drift -= 1
		var w: float = smoothstep(0.0, 1.0, float(_drift) / float(_drift_n))
		for b: int in _n:
			_pos[b] += _off_pos[b] * w
			_rot[b] = Quaternion.IDENTITY.slerp(_off_rot[b], w) * _rot[b]
	_fist = _fists(f)
	_drawn_x = global_position.x - position.x
	_drawn_y = global_position.y - position.y
	if on_ground:
		_floor = _drawn_y
	if _was_face != to and _mix < maxi(_mix_n, _most):
		_turn_was(to)
	if _mix == 1:
		_roll_n = 0
		if _was_face == to and _mix_n > 0:
			_roll_on()
	elif to != _last_face:
		_roll = -_roll
	if to != _last_face:
		_tilt *= Vector3(1.0, -1.0, -1.0)   # 画面左右一翻，刀在屏幕上还得抬向原来那边
	# 走着走着掉头，转到一半左右一翻，身子两边对得上，右手和刀要是还没跟上那段动作（正赶着、或者胳膊单独放着）就对不上：从屏幕上原来那儿重新赶
	var again: bool = _mix > 1 and to != _last_face and held == _last_held and (_arm < _arm_n and held or not over.is_empty())
	if _mix == 1 or again:
		_armed = held or again
	if _armed:                              # 刀在手里：先把胳膊要去的样子拼好，再从原来那儿赶过去
		var on: bool = false                # 正拔着、正收着，整条胳膊都归它：跟着胸口走就接得上，不用重新赶，赶就慢半拍，后头得追
		for o: Array in over:
			on = on or (o[2] == RIGHT and o[1] >= 1.0 and _goes_on(o[0], RIGHT))
			_lay(o[0], o[1], o[2])
		if _mix == 1 or again:
			_plan(f, last if over.is_empty() else -1, again, not over.is_empty())
			if on and _there and not again and not _spun:
				_arm_n = 0
		_arm += 1
	var mixed: bool = _mix < _mix_n or _arm < _arm_n
	if _mix < _mix_n and _was_face == to:
		var goal: Array[Transform3D] = _globals(_pos, _rot)
		var k: float = smoothstep(0.0, 1.0, float(_mix) / float(_mix_n))
		var from: float = _was_up + (_was_y - _drawn_y if _was_down and not on_ground else 0.0)         # 刚蹬起来：身子一格就上去了，脚还踩着地，旧姿势不跟着蹿
		up = lerpf(from, to_up, k)
		for b: int in _n:
			if not _armed or not b in _right:
				_pos[b] = _was_pos[b].lerp(_pos[b], k)
				_rot[b] = _turn(_ways, b, _was_rot[b], _rot[b], k)
		_roll_back()
		if on_ground:                       # 身子先摆好，再从这儿把脚放到地上去：倒过来，腿就跟着身子一起甩到头顶上了
			_tread(goal, to_up)
		elif _drawn_y >= _floor - LEVEL:    # 蹬起来了，地在人底下：脚照样不许从地里带过去
			_shallow(_globals(_pos, _rot), goal, to_up, [Vector3.INF, Vector3.INF], _floor - _drawn_y)
	else:
		_roll_back()
	_bent = 0.0
	if on_ground and _was_down and _mix_n > 1 and _roll_n == 0:
		_stand_up()
	if not _armed:                          # 刀还背着：手得赶在搭上刀柄那一格到位，盖上去的胳膊不等身子揉完
		for o: Array in over:
			_lay(o[0], o[1], o[2])
	elif _arm < _arm_n:
		_bring(_pace(float(_arm) / float(_arm_n)))
	if nudge != Vector2.ZERO:
		var arm: Array[Transform3D] = _globals(_pos, _rot)
		_reach(arm, _left, arm[_left[2]].origin + Vector3(nudge.x, nudge.y, 0.0))
		nudge = Vector2.ZERO
	to_go = 0.0
	if held:
		_clear(on_ground and (mixed or not over.is_empty()))
	else:
		_sling()
	_drawn_down = on_ground
	_before_pos = _shown_pos
	_before_rot = _shown_rot
	if not _step_on(f, last):
		_apply(_pos, _rot)
	part = 0.0


## 石阶上：照真的石面把胯放低、把两条腿重摆一遍。底下那一份姿势不动，接招、挑格子都还照平地的来。
func _step_on(f: int, last: int) -> bool:
	var root: Vector2 = Vector2(_drawn_x, _drawn_y)
	var near: bool = soles.near(root)
	if not near and _tilt == Vector3.ZERO:
		return false
	var g: Array[Transform3D] = _globals(_pos, _rot)
	if not near:                            # 几步蹿出去了，刀还没放下来
		var arms: Array[Quaternion] = _rot.duplicate()
		_off_stone(g, arms)
		_apply(_pos.duplicate(), arms)
		return true
	var lift: Vector3 = Vector3(0.0, up, 0.0)
	var feet: Array[PackedVector3Array] = []
	for l: PackedInt32Array in _leg:         # 脚踩哪一级，照身子撑起来以后的样子挑：半道上挑的，过几格又得换一级
		feet.append(PackedVector3Array([g[l[0]].origin + lift + Vector3(0.0, _bent, 0.0), g[l[2]].origin + lift, g[l[3]].origin + lift]))
	soles.fit(f, part, last, root, _face, on_ground, feet, _leg_long)
	var pos: Array[Vector3] = _pos.duplicate()
	var rot: Array[Quaternion] = _rot.duplicate()
	pos[_hips] += g[_sk.get_bone_parent(_hips)].basis.inverse() * Vector3(0.0, soles.hips, 0.0)
	for b: int in _n:
		g[b].origin.y += soles.hips
	for s: int in 2:
		var to: Vector2 = soles.ankles[s]
		var foot: int = _leg[s][2]
		var toe: int = _leg[s][3]
		g[foot].basis = Basis(Vector3.BACK, -soles.tips[s]) * g[foot].basis
		_reach(g, _leg[s], Vector3((to.x - _drawn_x) * _face, to.y - _drawn_y - up, feet[s][1].z), rot)
		rot[toe] = (g[foot].basis.inverse() * Basis(Vector3.BACK, -soles.toes[s]) * g[toe].basis).get_rotation_quaternion()
	_off_stone(g, rot)
	_apply(pos, rot)
	return true


## 手里的刀要伸进石阶里了，把刀尖抬到刚好让开石棱：朝哪边指着还朝哪边，只抬高低。朝上走，刀指着前头；跑着往下，刀拖在身后，身后的石阶高。
## 只管走、跑、站，出招和闪不管：招怎么挥照编好的来，抬着的慢慢放回去。
func _off_stone(g: Array[Transform3D], rot: Array[Quaternion]) -> void:
	var way: Vector3 = g[_hilt].basis.y.normalized()
	var axis: Vector3 = way.cross(Vector3.UP)
	var want: float = 0.0
	if held and soles.plain and axis.length() > 0.05:
		axis = axis.normalized()
		if _in_stone(g, Vector3.ZERO):
			var low: float = 0.0
			want = 1.3
			for i: int in 9:                  # 一半一半地试，找到刚好让开的那一点
				var mid: float = (low + want) * 0.5
				if _in_stone(g, axis * mid):
					low = mid
				else:
					want = mid
	_tilt = _tilt.move_toward(axis * want * lerpf(1.0, PERK, maxf(axis.z, 0.0)), RAISE)          # 刀从身前甩到身后，抬的那边也跟着换：一点一点换过去
	if _tilt == Vector3.ZERO:
		_elbow = NAN
		return
	var share: float = _forearm(_tilt)
	_elbow = share if is_nan(_elbow) else move_toward(_elbow, share, ELBOW_IN)
	var farm: int = _right[2]
	var fore: Quaternion = _spin(_tilt * _elbow) * g[farm].basis.get_rotation_quaternion()
	rot[farm] = g[_right[1]].basis.get_rotation_quaternion().inverse() * fore
	rot[_hand] = fore.inverse() * _spin(_tilt) * g[_hand].basis.get_rotation_quaternion()


## 刀这么抬（绕哪根轴、多少弧度），小臂跟着抬几成：指着身前的才跟，拖在身后的只转手腕。
func _forearm(by: Vector3) -> float:
	return ELBOW * maxf(by.normalized().z, 0.0)


func _spin(by: Vector3) -> Quaternion:
	return Quaternion(by.normalized(), by.length()) if by != Vector3.ZERO else Quaternion.IDENTITY


## 刀这么抬，还伸不伸进石阶：看石棱连成的那条斜线，不看一级一级的，走着刀才不跟着石阶一颠一颠。
func _in_stone(g: Array[Transform3D], by: Vector3) -> bool:
	var all: Quaternion = _spin(by)
	var elbow: Vector3 = g[_right[2]].origin
	var hand: Vector3 = g[_hand].origin
	var hilt: Vector3 = elbow + _spin(by * _forearm(by)) * (hand - elbow) + all * (g[_hilt].origin - hand)
	var way: Vector3 = all * g[_hilt].basis.y.normalized() * BLADE
	for i: int in range(2, 7):
		var p: Vector3 = hilt + way * (i / 6.0)
		if _drawn_y + up + p.y < soles.ground.height(_drawn_x + _face * p.x) + STONE:
			return true
	return false


## 头朝下的时候断了招：一节一节揉过去，身子会从半道折过来，一格就翻正了。照刚才转的方向接着翻完，几格里慢下来。
func _roll_on() -> void:
	var by: float = angle_difference(_lean(_was_pos, _was_rot), _lean(_pos, _rot))
	if absf(by) < ROLL:
		return
	if by * _rolling < 0.0 and TAU - absf(by) < ROLL_MOST:
		by -= signf(by) * TAU
	_was_rot[_hips] = _about(by) * _was_rot[_hips]
	_roll = by
	_roll_n = maxi(ceili(1.5 * absf(by) / ROLL_STEP), _mix_n)


## 还没翻完的，从摆好的样子往回转这么多。
func _roll_back() -> void:
	if _mix < _roll_n:
		_rot[_hips] = _about(-_roll * pow(1.0 - float(_mix) / float(_roll_n), 1.5)) * _rot[_hips]


## 身子在屏幕上往哪边倒：从胯到胸口，弧度。
func _lean(pos: Array[Vector3], rot: Array[Quaternion]) -> float:
	var g: Array[Transform3D] = _globals(pos, rot)
	var v: Vector3 = g[_chest].origin - g[_hips].origin
	return atan2(v.y, v.x)


## 整个身子在屏幕上转 a 弧度，胯骨要怎么转。
func _about(a: float) -> Quaternion:
	var q: Quaternion = _global(_sk.get_bone_parent(_hips)).basis.get_rotation_quaternion()
	return (q.inverse() * Quaternion(Vector3.BACK, a) * q).normalized()


## 换动作的头一格：右胳膊和刀从哪儿起。
## 刀尖要转多大的弯，就给它几格。半道掉了头的，手也要从那头过来，最少五格；头一格就掉头的、刀飞在外头的，给足。
## 新动作头几格自己也在挥刀，跟着它一格一格绕太远的话，就直接奔揉完那一格的样子去。
## again = 不是换动作，是掉头掉到一半、画面左右一翻的那一格，刀还没赶到：从上一格的样子重新赶。胳膊正单独放着（拔刀、收刀）的，手举在肩膀上，见 _haul。
func _plan(f: int, last: int, again: bool, laid: bool) -> void:
	var goal: Array[Quaternion] = _rot.duplicate()
	var place: Array[Vector3] = _pos.duplicate()
	var there: Transform3D = _global(_hilt)
	var to: Vector3 = there.basis.y.normalized()
	var most: int = maxi(_most, 8) if again else _most
	_blade = _was_blade
	_grip = Vector3(_was_hilt.x, _was_hilt.y + _was_up - up, _was_hilt.z)
	_hauled = again and laid
	if again:
		var g: Array[Transform3D] = _globals(_last_pos, _last_rot)
		var rise: Vector3 = Vector3(0.0, _last_up - up, 0.0)
		_loose = not held or g[_hilt].origin.distance_to(g[_hand].origin) > LOOSE
		_grip = (g[_hilt].origin + rise) * ACROSS
		_palm = (g[_hand].origin + rise) * ACROSS
		_blade = _trail(_pos, _rot, g[_hilt].basis.get_rotation_quaternion(), _grip, _palm)
	else:
		for b: int in _right:
			_pos[b] = _was_pos[b]
			_rot[b] = _was_rot[b]
	for k: int in _right.size():
		_arm_pos[k] = _pos[_right[k]]
		_arm_rot[k] = _rot[_right[k]]
	_pos = place
	_rot = goal
	_went = 0.0
	var from: Vector3 = (_blade * Vector3.UP).normalized()
	var wide: float = from.angle_to(to)
	_arm = 0
	_arm_n = most if _loose or _spun or _hauled else clampi(maxi(ceili(wide / SWING), 5 if again else 0), 0 if again else _mix_n, most)
	_ahead = false
	var end: int = mini(f + most - 1, last)
	if wide > SAVES and end > f:                # 本来就差不多接得上的，老老实实照编好的走
		var round_trip: float = wide
		var was: Vector3 = to
		for i: int in range(f + 1, end + 1):
			var next: Vector3 = _blade_at(i).basis.y.normalized()
			round_trip += was.angle_to(next)
			was = next
		if round_trip - from.angle_to(was) > SAVES:
			_ahead = true
			_arm_n = most
			_end = _blade_at(end)
			there = _end
			to = was
			wide = from.angle_to(to)
			for k: int in _right.size():
				_end_pos[k] = _place_of(end, _arms[0][k])
				_end_rot[k] = _turn_of(end, _arms[0][k])
	var hung: bool = from.y < -0.3 and from.x < 0.25 and to.y < 0.0 and to.x > 0.0         # 尖朝下、垂在背后的刀递到身前：柄在右肩、尖在左胯，直着递要从腰里穿，整个从人右边让过去
	_round = smoothstep(0.4, 1.0, wide + _grip.distance_to(there.origin) * 2.0) if hung else smoothstep(1.7, 2.6, wide) * smoothstep(-0.7, -0.2, (from + to).normalized().z)        # 本来就在那儿的不用让。别的，本来就从人左边绕过去的，别再往右边让


## 几格里赶完一大段路，中间那格最急。慢起慢停只留一半，匀一点，刀一格挪得就少。
func _pace(t: float) -> float:
	return lerpf(t, smoothstep(0.0, 1.0, t), 0.5)


## 右胳膊和刀往要去的样子去，一共去了 w 成。每一格都从上一格到了的地方往前赶，不从头算：要去的地方自己也在动，从头算的话，刀绕哪边走会突然变卦。
## 直接奔揉完那一格去的，快到的时候再慢慢换成跟着这一格的样子，接上就没有缝。
func _bring(w: float) -> void:
	var part: float = (w - _went) / (1.0 - _went)
	if _hauled:
		_haul(part)
		_went = w
		return
	var near: float = w * w if _ahead else 1.0
	var to: Transform3D = _global(_hilt)
	var turn: Quaternion = to.basis.get_rotation_quaternion()
	var hilt: Vector3 = to.origin
	if _ahead:
		turn = _end.basis.get_rotation_quaternion().slerp(turn, near)
		hilt = _end.origin.lerp(hilt, near)
	for k: int in _right.size():
		var b: int = _right[k]
		var p: Vector3 = _pos[b]
		var r: Quaternion = _rot[b]
		if _ahead:
			p = _end_pos[k].lerp(p, near)
			r = _end_rot[k].slerp(r, near)
		_pos[b] = _arm_pos[k].lerp(p, part)
		_rot[b] = _arm_rot[k].slerp(r, part)
	_blade = _swing({}, _blade, turn, part)
	if _loose:                              # 飞在外头的刀直着收回手里，胳膊自己走自己的
		_grip = _grip.lerp(hilt, part)
		var hand: Transform3D = _global(_hand)
		_pos[_hilt] = hand.affine_inverse() * _grip
		_rot[_hilt] = (hand.basis.get_rotation_quaternion().inverse() * _blade).normalized()
	else:
		_rot[_hand] = (_global(_right[2]).basis.get_rotation_quaternion().inverse() * _blade * _rot[_hilt].inverse()).normalized()
	_went = w
	for k: int in _right.size():
		_arm_pos[k] = _pos[_right[k]]
		_arm_rot[k] = _rot[_right[k]]
	_aside(sin(PI * w) * _round)


## 手正举在肩膀上（拔刀、收刀）掉头：左右一翻，那个肩膀到了另一边，手还在屏幕上原来的地方。手平着挪过去，肘跟着弯；一节一节转过去的话，胳膊会伸直了从头顶上甩过去。
## 刀在手里，手跟着刀柄走；刀背着，手自己走。
func _haul(part: float) -> void:
	var g: Array[Transform3D] = _globals(_pos, _rot)
	if not held and not _loose:             # 正挪着，刀放回背上了：手不再跟刀柄，从这会儿的地方自己走
		_loose = true
		_palm = _globals(_last_pos, _last_rot)[_hand].origin + Vector3(0.0, _last_up - up, 0.0)
	if _loose:
		_palm = _palm.lerp(g[_hand].origin, part)
		_reach(g, _right.slice(1), _palm)
		return
	_blade = _swing({}, _blade, g[_hilt].basis.get_rotation_quaternion(), part)
	_grip = _grip.lerp(g[_hilt].origin, part)
	var hand: Quaternion = (_blade * _rot[_hilt].inverse()).normalized()
	_reach(g, _right.slice(1), _grip - hand * _pos[_hilt])
	_rot[_hand] = (_global(_right[2]).basis.get_rotation_quaternion().inverse() * hand).normalized()


## pos、rot 那个身子已经掉过头了，右手还伸在屏幕上原来的地方，刀也还指着原来那边。够不着就伸直到最近的地方。回来的是刀朝哪。
## blade = 掉头前刀朝哪；grip、palm = 刀柄和手在哪，照掉过头的算。刀飞在外头的，手待在它自己的地方，不去够刀。
func _trail(pos: Array[Vector3], rot: Array[Quaternion], blade: Quaternion, grip: Vector3, palm: Vector3) -> Quaternion:
	var g: Array[Transform3D] = _globals(pos, rot)
	var way: Vector3 = (blade * Vector3.UP).normalized() * ACROSS
	var turned: Quaternion = (Quaternion(g[_hilt].basis.y.normalized(), way) * g[_hilt].basis.get_rotation_quaternion()).normalized()
	var hand: Quaternion = turned * rot[_hilt].inverse()
	_reach(g, _right.slice(1), palm if _loose else grip - hand * pos[_hilt], rot)
	if not _loose:
		rot[_hand] = _globals(pos, rot)[_right[2]].basis.get_rotation_quaternion().inverse() * hand
	return turned


func _fists(f: int) -> Vector2:
	var i: int = (f + 1) * _step - 2
	return Vector2(_d[i], _d[i + 1])


## 这条胳膊上一格也盖着，放的是同一段，接着往下走。
func _goes_on(f: int, which: int) -> bool:
	return _laid[which].y == _shown - 1 and (which == BOTH or f - _laid[which].x in [0, 1])


## 把第 f 格的胳膊盖上来，盖 w 成，which = 换哪边。胳膊的数都是相对胸口的，底下的身子在走、在跳都接得上。
func _lay(f: int, w: float, which: int) -> void:
	var on: bool = _goes_on(f, which)
	_laid[which] = Vector2i(f, _shown)
	if not on or w >= 1.0 or w <= 0.0:
		_turns[which].clear()               # 全盖上、全没盖的时候往哪边转都一样：等再混起来，重新挑近的那边
	for a: int in [[0], [0, 1], [1], [0]][which]:
		var p: Array[Vector3] = []
		var r: Array[Quaternion] = []
		for b: int in _arms[a]:
			p.append(_place_of(f, b))
			r.append(_turn_of(f, b))
		_cover(_turns[which], a, p, r, w, held and which in [RIGHT, UNDER])
		_fist[a] = lerpf(_fist[a], _fists(f)[a], w)


## 一条胳膊从现在的样子往 p、r（每根骨头相对上一根在哪、朝哪）去，去了 w 成。kept 记着往哪边转。
## 肩、大臂、小臂一节一节转过去。blade = 手里有刀：刀尖从原来指着的地方直接转到要指的地方，手跟着刀走；一节一节转的话刀会被胳膊带着甩一圈。
func _cover(kept: Dictionary, a: int, p: Array[Vector3], r: Array[Quaternion], w: float, blade: bool) -> void:
	var was: Quaternion = Quaternion.IDENTITY              # 手相对胸口：底下那个姿势、要去的姿势、盖完的
	var goal: Quaternion = Quaternion.IDENTITY
	var now: Quaternion = Quaternion.IDENTITY
	for k: int in ARM.size():
		var e: int = _at[_arms[a][k]]
		was *= _rot[e]
		goal *= r[k]
		_pos[e] = _pos[e].lerp(p[k], w)
		if k < ARM.size() - 1:
			_rot[e] = _turn(kept, e, _rot[e], r[k], w)
			now *= _rot[e]
		elif blade:
			var edge: Quaternion = _swing(kept, was * _rot[_hilt], goal * r[-1], w)
			var hand: Quaternion = edge * _turn(kept, e, _rot[_hilt].inverse(), r[-1].inverse(), w)
			_pos[_hilt] = _pos[_hilt].lerp(p[-1], w)
			_rot[_hilt] = (hand.inverse() * edge).normalized()
			_rot[e] = (now.inverse() * hand).normalized()
		else:
			_rot[e] = (now.inverse() * _turn(kept, e, was, goal, w)).normalized()


func _place_of(f: int, b: int) -> Vector3:
	var i: int = f * _step + b * PER_BONE
	return Vector3(_d[i], _d[i + 1], _d[i + 2])


func _turn_of(f: int, b: int) -> Quaternion:
	var i: int = f * _step + b * PER_BONE + 3
	return Quaternion(_d[i], _d[i + 1], _d[i + 2], _d[i + 3])


## 从 a 往 b 转 w 成。两头差得快有半圈的时候，抄近路是往哪边转，底下的胳膊一甩就会变：一开始往哪边，就一直往哪边，不然会猛地翻过去。
func _turn(kept: Dictionary, e: int, a: Quaternion, b: Quaternion, w: float) -> Quaternion:
	var turn: Quaternion = a.inverse() * b
	if turn.dot(kept.get(e, Quaternion.IDENTITY)) < 0.0:
		turn = -turn
	kept[e] = turn
	return (a * (Quaternion.IDENTITY.slerp(turn, w) if turn.w > 0.0 else Quaternion.IDENTITY.slerpni(turn, w))).normalized()          # slerpni 碰上只差一两度的就不转了


## 刀从 a 往 b 转 w 成：刀尖走最近的那条弧，刀刃翻面另外算，两样不搅在一起。
func _swing(kept: Dictionary, a: Quaternion, b: Quaternion, w: float) -> Quaternion:
	var arc: Quaternion = Quaternion((a * Vector3.UP).normalized(), (b * Vector3.UP).normalized())
	if arc.dot(kept.get("arc", Quaternion.IDENTITY)) < 0.0:
		arc = -arc
	kept["arc"] = arc
	var rest: Quaternion = (arc * a).inverse() * b
	var roll: float = 2.0 * atan2(rest.y, rest.w)
	roll -= TAU * roundf((roll - float(kept.get("roll", 0.0))) / TAU)
	kept["roll"] = roll
	return (Quaternion.IDENTITY.slerpni(arc, w) * a * Quaternion(Vector3.UP, roll * w)).normalized()


## 刀背在背上：右手怎么动，它都贴在背后不动。
func _sling() -> void:
	var spine: Transform3D = _global(_spine)
	var back: float = _aback(spine)
	slant = slant and back > 0.0
	_tall = move_toward(_tall, 0.0 if slant else back, 1.0 if _last_held else 0.5)
	var t: Transform3D = _global(_hand).affine_inverse() * _on_back(_global(_chest), spine)
	_pos[_hilt] = t.origin
	_rot[_hilt] = t.basis.get_rotation_quaternion()


## 背着的刀在哪。刀长，从肩胛搭到胯后头：挂在胸口后头，朝向照整条脊背，不照胸口。跑起来胸口左右拧、往前压，刀跟着拧的话，侧面看刀尖来回甩，像条尾巴。
## 掉头掉到正背对镜头那一格，画面左右一翻，斜背着的刀会从一边一下跳到另一边：快转到那儿时让它顺着脊梁竖起来，转过去再斜回来。
## 手伸过来的时候刀往上蹿，迎着手去，竖起来的、提起来的都不算了。朝向还是照脊背：照胸口的话，背着直接劈那几格胸口一拧，刀尖就从肚子前头穿出来。
func _on_back(chest: Transform3D, spine: Transform3D) -> Transform3D:
	var back: Transform3D = Transform3D(Basis(spine.basis.get_rotation_quaternion() * _to_chest), chest.origin)
	var at: Transform3D = back * _carry.interpolate_with(_upright, _tall)
	if on_ground:
		at = _slid(at, clampf(0.01 - up - (at * (Vector3.UP * BLADE)).y, 0.0, KEEP))
	if hitch > 0.0:
		at = _slid(at, hitch).interpolate_with(_slid(back * _carry, hitch), smoothstep(0.0, GRIP, hitch))
	return at


## 上一格画出来的，身子转到正对（正背对）镜头几成了。上下石阶是慢慢转过去的，刀一直斜挎着，不算。
func away() -> float:
	return 0.0 if slant else _aback(_global(_spine))


## 脊背转到正对（正背对）镜头几成了：背着的刀照这个竖起来。
func _aback(spine: Transform3D) -> float:
	return smoothstep(0.18, 0.50, absf((spine.basis.get_rotation_quaternion() * _to_chest * _across).x))


## 刀顺着自己往柄那头挪 by 米。
func _slid(blade: Transform3D, by: float) -> Transform3D:
	return blade.translated_local(Vector3.DOWN * by)


## 这一格里某根骨头相对这个人的根在哪、朝哪。
func _global(b: int) -> Transform3D:
	var t: Transform3D = Transform3D(Basis(_rot[b]), _pos[b])
	var up: int = _sk.get_bone_parent(b)
	while up >= 0:
		t = Transform3D(Basis(_rot[up]), _pos[up]) * t
		up = _sk.get_bone_parent(up)
	return t


## 招里转过身的，收招时朝向翻过来，动作数据里也跟着转回去：剪影是同一个，只是左右手、前后脚对调。把旧姿势绕竖轴转半圈，就能照常揉。
## 转完胯还差得远，那是真的背对着翻过来，见 _tumble。
func _turn_was(to: int) -> void:
	_ways.erase(_hips)                      # 左右一翻，胯往哪边转、身子往哪边翻都反过来
	_rolling = -_rolling
	if (Quaternion(Vector3.UP, PI) * _was_rot[_hips]).angle_to(_rot[_hips]) > 1.6:
		_tumble(to)
		return
	var half: Quaternion = Quaternion(Vector3.UP, PI)
	for s: int in 2:
		_stood[s].z = -_stood[s].z
		_set[s] = half * _set[s]
	_was_face = to
	_was_blade = half * _was_blade
	_was_hilt = half * _was_hilt
	var root: int = _sk.get_bone_parent(_hips)
	for b: int in _n:
		if _sk.get_bone_parent(b) == root:
			_was_pos[b] = half * _was_pos[b]
			_was_rot[b] = half * _was_rot[b]


## 一格就掉头：旧姿势绕身子自己的长轴一拧，前胸后背对调，膝盖、手肘朝向新的前头；头、两只手、两只脚在屏幕上还在原来的地方，再照常揉。
## 正头朝下、斜着的时候断了招，也不会一格就站直了；差得多的，_roll_on 照刚才转的方向接着翻完。手里有刀，刀也还指着原来那边。
func _tumble(to: int) -> void:
	var lean: float = _lean(_was_pos, _was_rot)
	var was: Array[Transform3D] = _globals(_was_pos, _was_rot)
	_was_face = to
	_ways.clear()
	_was_rot[_hips] = _about(PI - 2.0 * lean) * _was_rot[_hips]
	var root: Quaternion = was[_sk.get_bone_parent(_hips)].basis.get_rotation_quaternion()          # 根那根骨头自己横着，胯离它多远要转到画面里再翻
	_was_pos[_hips] = root.inverse() * (root * _was_pos[_hips] * ACROSS)
	var g: Array[Transform3D] = _globals(_was_pos, _was_rot)
	_reach(g, _left, was[_left[2]].origin * ACROSS, _was_rot)
	if not held and was[_right[2]].origin.y < was[_right[0]].origin.y:          # 空着的右手也一样。正举过肩膀去够背后刀柄的不管：留在原处就到了脸前头，还得再绕一大圈
		_reach(g, _right, was[_right[2]].origin * ACROSS, _was_rot)
	var swung: PackedFloat32Array = _swung(was)
	for s: int in 2:
		var l: PackedInt32Array = _leg[s]
		var ankle: Quaternion = _was_rot[l[2]]
		_reach(g, l, _in_step(g, l, was[l[2]].origin * ACROSS), _was_rot)
		_was_rot[l[2]] = _heeled(l, was[l[2]].basis) if _was_down and _down[s] else ankle
	_drape(swung, _swung(_globals(_was_pos, _was_rot)), _was_rot)
	if held and _mix == 1:
		_spun = true
		_was_hilt *= ACROSS
		_was_blade = _trail(_was_pos, _was_rot, _was_blade, _was_hilt, was[_hand].origin * ACROSS)


## 两条大腿照这个身子算，往前摆了多少弧度：顺着身子往下 = 0。
func _swung(g: Array[Transform3D]) -> PackedFloat32Array:
	var up_way: Vector3 = g[_chest].origin - g[_hips].origin
	var out: PackedFloat32Array = []
	for l: PackedInt32Array in _leg:
		var a: Vector3 = g[l[1]].origin - g[l[0]].origin
		out.append(angle_difference(atan2(-up_way.y, -up_way.x), atan2(a.y, a.x)))
	return out


## 掉过头来，脚还想待在屏幕上原来的地方 to：踢到身前的，到了身后腿掰不过去，够得着哪儿就放哪儿，膝盖弯着往回收。
func _in_step(g: Array[Transform3D], l: PackedInt32Array, to: Vector3) -> Vector3:
	var down: Vector3 = g[_hips].origin - g[_chest].origin
	var hip: Vector3 = g[l[0]].origin
	var way: Vector3 = to - hip
	var a: float = angle_difference(atan2(down.y, down.x), atan2(way.y, way.x))
	if a > BACKSTEP:
		return to
	var far: float = Vector2(way.x, way.y).length() * lerpf(1.0, 0.5, minf((BACKSTEP - a) / BACKSTEP_OFF, 1.0))
	var by: float = atan2(down.y, down.x) + maxf(a, BACKSTEP - BACKSTEP_OFF)
	return Vector3(hip.x + cos(by) * far, hip.y + sin(by) * far, to.z)


## 掉过头来，踩着地的那只脚：脚掌照旧贴着地，只是脚尖掉了头。原来踮在身后、脚尖冲着地的，现在到了身前，小腿一换方向脚尖就朝后了：把脚尖往前抬到顺着小腿为止。
func _heeled(l: PackedInt32Array, foot: Basis) -> Quaternion:
	var g: Array[Transform3D] = _globals(_was_pos, _was_rot)
	var shin: Vector3 = g[l[2]].origin - g[l[1]].origin
	var toe: Vector3 = foot * _was_pos[l[3]]
	var bent: float = angle_difference(atan2(shin.y, shin.x), atan2(toe.y, toe.x))
	return (g[l[1]].basis.get_rotation_quaternion().inverse() * Quaternion(Vector3.BACK, maxf(TIPTOE - bent, 0.0)) * foot.get_rotation_quaternion()).normalized()


## 揉的时候脚不许蹭着地挪。踩着地的要挪就抬起来迈过去，两只都要挪就先迈远的那只；原来抬着、这就要踩下去的，先到地方再落。
## goal = 新动作这一格的样子，to_up = 它要抬高多少。
func _tread(goal: Array[Transform3D], to_up: float) -> void:
	var neat: bool = _mix_n >= UNHURRIED
	var to: Array[Vector3] = []
	for s: int in 2:
		var at: Vector3 = goal[_leg[s][2]].origin
		to.append(Vector3(_drawn_x + to_go + _face * at.x, at.y + to_up, at.z))
	if _mix == 1:
		var far: Array[float] = [absf(to[0].x - _stood[0].x), absf(to[1].x - _stood[1].x)]
		if neat:                                # 脚跟没动、脚掌要转过去的，也得抬起来转
			for s: int in 2:
				far[s] = maxf(far[s], absf(_drawn_x + to_go + _face * goal[_leg[s][3]].origin.x - _tip[s]))
		_plan_steps(goal, to_up, far, neat)
	var g: Array[Transform3D] = _globals(_pos, _rot)
	var t: float = float(_mix) / float(_mix_n)
	var spots: Array[Vector3] = [Vector3.INF, Vector3.INF]
	var done: Array[float] = [1.0, 1.0]
	for s: int in 2:
		var u: float = clampf((t - _span[s].x) / (_span[s].y - _span[s].x), 0.0, 1.0)
		if s == _first:
			done[s] = smoothstep(0.0, 1.0, u)
			spots[s] = _stood[s].lerp(to[s], done[s])
			spots[s].y = lerpf(to[s].y, _stood[s].y, (1.0 - u) * (1.0 - u)) + minf(_lift[s], SKIM) * sin(PI * u)
		elif _down[s]:
			done[s] = smoothstep(0.1, 0.95, u) if neat else smoothstep(0.0, 1.0, u)
			spots[s] = _stood[s].lerp(to[s], done[s])
			spots[s].y += _lift[s] * sin(PI * u)
			if neat:
				_sole(g, goal, s, done[s], -TOE_DOWN * _lift[s] * sin(PI * u))
		elif _lands[s]:
			done[s] = smoothstep(0.0, 0.75, u)
			spots[s] = _stood[s].lerp(to[s], done[s])
			spots[s].y = lerpf(_stood[s].y, to[s].y, smoothstep(0.125, 1.0, u))
			if neat:                            # 离落脚的地方还远的，路上再抬一抬，不贴着地扫过去
				spots[s].y += maxf(_lift[s] - (_stood[s].y - to[s].y) * 0.5, 0.0) * sin(PI * minf(u / 0.75, 1.0))
				_sole(g, goal, s, done[s], 0.0)
		else:
			continue
		spots[s].x = (spots[s].x - _drawn_x) * _face
		spots[s].y -= up
	if neat:
		_tiptoe(g, spots)
		_crouch(g, spots)
	_shallow(g, goal, to_up, spots, 0.0)
	if neat:
		_hem(g)


## 两只脚摆到 spots（INF = 照揉出来的不动）。跑着、闪着接别的动作，抬着的脚从身子底下带过去，脚尖是朝下的：半道不许扎进地里。
## ground = 地比人站的那个点高多少，蹬起来了是负的。
func _shallow(g: Array[Transform3D], goal: Array[Transform3D], to_up: float, spots: Array[Vector3], ground: float) -> void:
	for s: int in 2:
		var foot: Transform3D = g[_leg[s][2]]
		var toe: int = _leg[s][3]
		var at: Vector3 = foot.origin if spots[s] == Vector3.INF else spots[s]
		var low: float = _lowest(s, foot, foot * Transform3D(Basis(_rot[toe]), _pos[toe])) + at.y - foot.origin.y + up - ground
		var deep: float = minf(_sunk[s], _lowest(s, goal[_leg[s][2]], goal[toe]) + to_up - ground) - SCUFF - low
		if deep > 0.0:
			spots[s] = at + Vector3(0.0, deep, 0.0)
		if spots[s] != Vector3.INF:
			_reach(g, _leg[s], spots[s])


## 揉的头一格定好：哪只脚先迈、哪只后迈，各抬多高。far = 两只脚各要挪多远。
func _plan_steps(goal: Array[Transform3D], to_up: float, far: Array[float], neat: bool) -> void:
	var slow: bool = _mix_n >= 6            # 两三格就揉完的，来不及一只一只迈
	var least: float = 0.02 if neat else 0.04
	for s: int in 2:
		_lands[s] = slow and not _down[s] and goal[_leg[s][3]].origin.y + to_up < ON_GROUND
		_span[s] = Vector2(0.0, 1.0) if _down[s] else Vector2(0.0, 0.8)
		_lift[s] = 0.0 if far[s] < least else (minf(0.028 + far[s] * 0.08, 0.08) if neat else clampf(0.02 + far[s] * 0.2, 0.03, 0.08))
	if slow and _down[0] and _down[1] and minf(far[0], far[1]) > least:
		var first: int = 0 if far[0] >= far[1] else 1
		if to_go != 0.0 and absf(far[0] - far[1]) < 0.02:
			first = 0 if (_stood[0].x - _stood[1].x) * to_go > 0.0 else 1         # 一样远：人往哪边挪，那边的脚先走
		_span[first] = Vector2(0.0, 0.52 if neat else 0.6)
		_span[1 - first] = Vector2(0.48 if neat else 0.4, 1.0)
	for s: int in 2:
		if neat and _lands[s] and _down[1 - s] and far[1 - s] > least:            # 抬着的先落稳，踩着的再挪；谁的路远，谁多占几格
			var part: float = clampf(far[s] / (far[s] + far[1 - s]), 0.45, 0.72)
			_span[s] = Vector2(0.0, part)
			_span[1 - s] = Vector2(part - 0.1, 1.0)
	_first = -1
	if slow and not _was_down:              # 从半空落下来的：身子慢慢揉，离地近的那只脚先一把伸下去踩住，不然人都站到地上了，两只脚还悬着
		for s: int in 2:
			var heel: float = _lowest(s, goal[_leg[s][2]], goal[_leg[s][3]]) + to_up          # 跨着落下来是脚跟先碰地，脚尖还翘着：看鞋底，不看脚尖
			if heel < SKIM and (_first < 0 or _high[s] < _high[_first]):
				_first = s
		if _first >= 0:
			_span[_first] = Vector2(0.0, 0.6)
			if _down[1 - _first]:
				_span[1 - _first] = Vector2(0.4, 1.0)


## 脚掌跟着迈的那一步转，不跟着身子揉：踩着的时候一点不拧。by = 转了几成，tip = 脚尖再往上抬多少弧度（负的是往下垂）。
func _sole(g: Array[Transform3D], goal: Array[Transform3D], s: int, by: float, tip: float) -> void:
	var foot: int = _leg[s][2]
	var toe: int = _leg[s][3]
	g[foot].basis = Basis(Vector3.BACK, tip) * Basis(_set[s].slerp(goal[foot].basis.get_rotation_quaternion(), by))
	_rot[toe] = _was_rot[toe].slerp((goal[foot].basis.inverse() * goal[toe].basis).get_rotation_quaternion(), by)


## 脚和脚尖摆成这样，鞋底最低到哪。
func _lowest(s: int, foot: Transform3D, toe: Transform3D) -> float:
	return minf((foot * _under[s][0]).y, minf((toe * _under[s][1]).y, (toe * _under[s][2]).y))


## 脚踝在 to，胯要放低多少这条腿才够得着。负的 = 够得着，还有富余。
func _short(g: Array[Transform3D], s: int, to: Vector3) -> float:
	var hip: Vector3 = g[_leg[s][0]].origin
	var long: float = (hip.distance_to(g[_leg[s][1]].origin) + g[_leg[s][1]].origin.distance_to(g[_leg[s][2]].origin)) * 0.996
	var side: float = Vector2(to.x - hip.x, to.z - hip.z).length()
	return hip.y - to.y - sqrt(maxf(long * long - side * side, 0.0))


## 人往前去了，留在身后的那只脚够不着：先踮脚跟，脚掌前头照旧贴着地，脚踝抬起来往前送，够得着就不再踮。不然整个人往下一蹲，那只脚一迈开又猛地弹起来。
func _tiptoe(g: Array[Transform3D], spots: Array[Vector3]) -> void:
	for s: int in 2:
		if spots[s] == Vector3.INF or spots[s].x > g[_leg[s][0]].origin.x or _short(g, s, spots[s]) <= 0.0:
			continue
		var foot: int = _leg[s][2]
		var toe: int = _leg[s][3]
		var ball: Vector3 = spots[s] + g[foot].basis * _pos[toe]
		var at: Callable = func(a: float) -> Vector3: return ball + (spots[s] - ball).rotated(Vector3.BACK, -a)
		var a: float = HEEL_UP
		if _short(g, s, at.call(a)) < 0.0:
			var less: float = 0.0
			for i: int in 10:
				var mid: float = (less + a) * 0.5
				if _short(g, s, at.call(mid)) < 0.0:
					a = mid
				else:
					less = mid
		var flat: Quaternion = g[foot].basis.get_rotation_quaternion() * _rot[toe]
		spots[s] = at.call(a)
		g[foot].basis = Basis(Vector3.BACK, -a) * g[foot].basis
		_rot[toe] = (g[foot].basis.get_rotation_quaternion().inverse() * flat).normalized()


## 两脚叉开了，腿不够长，脚就踩不到地：把胯放低一点。身后那只脚一迈开就够得着了，胯慢慢起来，不猛地弹起来，揉完正好站直。
func _crouch(g: Array[Transform3D], spots: Array[Vector3]) -> void:
	var low: float = maxf(_sat - maxf(RISE, _sat / float(maxi(_mix_n - _mix + 1, 1))), 0.0)
	for s: int in 2:
		if spots[s] != Vector3.INF:
			low = maxf(low, _short(g, s, spots[s]))
	_sat = low
	_pos[_hips] += g[_sk.get_bone_parent(_hips)].basis.inverse() * Vector3(0.0, -low, 0.0)
	for b: int in _n:
		g[b].origin.y -= low


## 蹲着（跳下来还没站直）就出招、架刀：胳膊和刀照旧几格就到，身子是腿撑起来的，得多用几格，不然整个人往上一弹。脚留在原处，膝盖弯着。
func _stand_up() -> void:
	if _mix > 1 and _mix >= _stand_n:
		return
	var g: Array[Transform3D] = _globals(_pos, _rot)
	var at: float = g[_hips].origin.y + up
	if _mix == 1:
		var goal: float = _low + (at - _low) / smoothstep(0.0, 1.0, 1.0 / float(_mix_n))
		_stand_n = mini(ceili(1.5 * (goal - _low) / STAND), STAND_TICKS)
		if _stand_n <= _mix_n:
			_stand_n = 0
	if _mix >= _stand_n:
		return
	var down: float = at - lerpf(_low, at, smoothstep(0.0, 1.0, float(_mix) / float(_stand_n)))
	if down <= 0.0:
		return
	_bent = down
	var feet: PackedVector3Array = [g[_leg[0][2]].origin, g[_leg[1][2]].origin]
	_pos[_hips] += g[_sk.get_bone_parent(_hips)].basis.inverse() * Vector3(0.0, -down, 0.0)
	for b: int in _n:
		g[b].origin.y -= down
	for s: int in 2:
		_reach(g, _leg[s], feet[s])
	_hem(g)
	var tip: float = g[_hilt].origin.y + g[_hilt].basis.y.normalized().y * BLADE + up + down
	var keep: Vector3 = Vector3(0.0, clampf(minf(tip, 0.05) - tip + down, 0.0, down), 0.0)
	if held and keep.y > 0.0:               # 刀尖正贴着地带过去：手留高一点，刀尖不跟着身子扎进地里
		var both: bool = g[_hand].origin.distance_to(g[_left[2]].origin) < LOOSE * 2.0
		_reach(g, _right.slice(1), g[_hand].origin + keep)
		if both:
			_reach(g, _left, g[_left[2]].origin + keep)


## 腿照落脚的地方重摆过了，四片下摆跟着大腿撩一撩，不然膝盖从衣服前头顶出来。
func _hem(g: Array[Transform3D]) -> void:
	_drape(_swung(g), _swung(_globals(_pos, _rot)), _rot)


## 大腿从 was 摆到了 now（_swung），四片下摆跟着撩：前头那片跟着靠前的腿，后头那片跟着靠后的腿。各跟几成，是照走路那一圈量的。
func _drape(was: PackedFloat32Array, now: PackedFloat32Array, rot: Array[Quaternion]) -> void:
	var g: Array[Transform3D] = _globals(_pos, rot)
	var by: Dictionary[String, float] = {
		"skirt_F1": 0.85 * (maxf(now[0], now[1]) - maxf(was[0], was[1])), "skirt_B1": 0.3 * (minf(now[0], now[1]) - minf(was[0], was[1])),
		"skirt_R1": 0.5 * (now[0] - was[0]), "skirt_L1": 0.7 * (now[1] - was[1])}
	for nm: String in by:
		var b: int = _sk.find_bone(nm)
		var on: Quaternion = g[_sk.get_bone_parent(b)].basis.get_rotation_quaternion()
		rot[b] = on.inverse() * Quaternion(Vector3.BACK, by[nm]) * on * rot[b]


## 刀从背后递到身前，或者一下转大半圈，路上往人右边让开一点（w 几成），不然要从身子里穿过去。
func _aside(w: float) -> void:
	if w <= 0.0:
		return
	var g: Transform3D = _global(_hilt)
	var way: Vector3 = g.basis.y.normalized()
	var turn: Quaternion = Quaternion(way, (way + Vector3(0.0, 0.0, ASIDE * w)).normalized())
	_rot[_hilt] = _global(_hand).basis.get_rotation_quaternion().inverse() * turn * g.basis.get_rotation_quaternion()


## 刀从身后揉到身前，会从正下方过，刀尖要扎进地里：把刀往人侧面放平一点，剪影里只是短了一截。mixed = 这一格是揉出来的，不是照数据摆的。
## 刀快竖直的时候，往哪边歪一点点偏差就会变：一格最多转 SWEEP，慢慢绕过去，不许从人这边一下翻到那边。
func _clear(mixed: bool) -> void:
	var g: Transform3D = _global(_hilt)
	var way: Vector3 = g.basis.y.normalized()
	var down: float = (0.03 - up - g.origin.y) / BLADE
	var low: bool = mixed and way.y < down and down > -1.0
	var aim: float = atan2(way.z, way.x)
	var off: float = wrapf(_aim - aim, -PI, PI) if _aimed == _shown - 1 and _last_face == _face and (low or _late) else 0.0
	off = move_toward(off, 0.0, SWEEP) * (1.0 - smoothstep(-0.2, 0.4, way.y))         # 刀抬过了腰就不拖着绕了
	_late = absf(off) > 0.01
	_aim = aim + off
	_aimed = _shown
	if not low and not _late:
		return
	var y: float = maxf(way.y, down) if mixed else way.y
	var flat: float = sqrt(maxf(1.0 - y * y, 0.0))
	var to: Vector3 = Vector3(cos(_aim) * flat, y, sin(_aim) * flat)
	var hand: Quaternion = _global(_hand).basis.get_rotation_quaternion()
	_rot[_hilt] = hand.inverse() * Quaternion(way, to.normalized()) * g.basis.get_rotation_quaternion()


## 把一条腿伸到 to：胯不动，膝盖原来朝腿的哪一边弯，跟着腿转过去还朝那一边，脚掌的朝向不变。够不着就伸直到最近的地方。
## 胳膊也用它（_trail）：手一下从身前换到身后，肘不跟着转，原来朝下的还朝下。
func _reach(g: Array[Transform3D], leg: PackedInt32Array, to: Vector3, rot: Array[Quaternion] = _rot) -> void:
	var hip: Vector3 = g[leg[0]].origin
	var knee: Vector3 = g[leg[1]].origin
	var foot: Vector3 = g[leg[2]].origin
	var up: float = hip.distance_to(knee)
	var low: float = knee.distance_to(foot)
	var way: Vector3 = (to - hip).normalized()
	var far: float = clampf(hip.distance_to(to), absf(up - low) + 0.01, (up + low) * 0.998)
	var was: Vector3 = way if leg[2] == _hand else (foot - hip).normalized()          # 不能直接照新的方向量：腿一抬，那条线转到了大腿前头，膝盖就往后折了
	var bend: Vector3 = (knee - hip) - was * (knee - hip).dot(was)
	if bend.length() < 0.01:                # 伸得笔直：膝盖朝脚尖那边弯，手肘朝身后弯
		bend = g[leg[3]].origin - foot if leg.size() > 3 else Vector3.LEFT
		bend -= was * bend.dot(was)
	bend = Quaternion(was, way) * bend
	var c: float = clampf((up * up + far * far - low * low) / (2.0 * up * far), -1.0, 1.0)
	var new_knee: Vector3 = hip + way * up * c + bend.normalized() * up * sqrt(1.0 - c * c)
	var thigh: Quaternion = Quaternion((knee - hip).normalized(), (new_knee - hip).normalized()) * g[leg[0]].basis.get_rotation_quaternion()
	var shin: Quaternion = Quaternion((foot - knee).normalized(), (hip + way * far - new_knee).normalized()) * g[leg[1]].basis.get_rotation_quaternion()
	rot[leg[0]] = g[_sk.get_bone_parent(leg[0])].basis.get_rotation_quaternion().inverse() * thigh
	rot[leg[1]] = thigh.inverse() * shin
	rot[leg[2]] = shin.inverse() * g[leg[2]].basis.get_rotation_quaternion()


## 慢镜：上一格到这一格之间，走了几成。
func between(k: float) -> void:
	if _last_face != _face:
		return
	for b: int in _n:
		_sk.set_bone_pose_position(b, _before_pos[b].lerp(_shown_pos[b], k))
		_sk.set_bone_pose_rotation(b, _before_rot[b].slerp(_shown_rot[b], k))
	if not _last_held:                          # 背着的刀跟着胸口补，不跟着右手补
		_stick()


## 骨架这会儿什么样，背着的刀就照它贴。
func _stick() -> void:
	var t: Transform3D = _sk.get_bone_global_pose(_hand).affine_inverse() * _on_back(_sk.get_bone_global_pose(_chest), _sk.get_bone_global_pose(_spine))
	_sk.set_bone_pose_position(_hilt, t.origin)
	_sk.set_bone_pose_rotation(_hilt, t.basis.get_rotation_quaternion())


## 换了一副模型（look.gd）：照这会儿的样子摆好，背着的刀贴到它自己背上。
func again() -> void:
	_apply(_shown_pos, _shown_rot)
	if not _was_held:
		_stick()


func _apply(pos: Array[Vector3], rot: Array[Quaternion]) -> void:
	_shown_pos = pos
	_shown_rot = rot
	for b: int in _n:
		_sk.set_bone_pose_position(b, pos[b])
		_sk.set_bone_pose_rotation(b, rot[b])
	if _body != null:
		_body.set_blend_shape_value(0, _fist.x)
		_body.set_blend_shape_value(1, _fist.y)
	if _holder != null:
		_holder.set_blend_shape_value(0, _slack)


## 右脚（0）、左脚（1）的脚掌现在离人站的地方多高。
func toe(s: int) -> float:
	return _sk.get_bone_global_pose(_leg[s][3]).origin.y + up


## 一只一只好好迈着的，下一次画出来有没有一只刚好踩下去。挪了不到十厘米的不算。
func steps() -> bool:
	return _mix_n >= UNHURRIED and range(2).any(func(s: int) -> bool: return _lift[s] > 0.036 and _mix + 1 == ceili(_span[s].y * _mix_n))


## 某根骨头现在在哪（相对这个人的根，已经算上朝向）。
func bone_at(bone_name: String) -> Vector3:
	var o: Vector3 = _sk.get_bone_global_pose(_sk.find_bone(bone_name)).origin
	return Vector3(o.x * _face, o.y, o.z)


## 画着的他，心口在世界里的哪儿：胸口那块骨头往上一点。桥晃的时候模型会上下挪，所以照骨架自己的位置算。
func heart() -> Vector3:
	return _sk.global_transform * (_sk.get_bone_global_pose(_chest) * Vector3(0.0, HEART, 0.0))


## 刀这会儿在世界里的哪儿、朝哪：原点在手握着的地方，y 朝刀尖。
func blade() -> Transform3D:
	return _sk.global_transform * _sk.get_bone_global_pose(_hilt)


## 刀的网格要不带骨架单独画，照刀那根骨头看该怎么摆。
func bound(blade_mesh: MeshInstance3D) -> Transform3D:
	for i: int in blade_mesh.skin.get_bind_count():
		if blade_mesh.skin.get_bind_name(i) == &"sword":
			return blade_mesh.skin.get_bind_pose(i)
	return Transform3D.IDENTITY


## 一格里几个要紧的点在哪：比姿势像不像用。
func marks(f: int) -> PackedVector3Array:
	if not _marks.has(f):
		var p: Array[Vector3] = []
		var r: Array[Quaternion] = []
		p.resize(_n)
		r.resize(_n)
		read(f, p, r)
		_marks[f] = _measure(p, r)
	return _marks[f]


## 半空里要放第 f 格、抬高 rise：头碰着了顶，或者掉头掉到一半又拧回来，人已经不高了，姿势却还是刚蹬起来那样腿往下伸着。
## 脚要是伸到起跳那块地底下去了，就再抬高些，正好踩着。人掉到那块地下头去了的（从台子边上出去的），不管。
func clear_of_floor(f: int, rise: float) -> float:
	var over: float = 0.0 if on_ground else global_position.y - position.y - _floor
	if over < -LEVEL:
		return rise
	if not _bottom.has(f):
		var p: Array[Vector3] = []
		var r: Array[Quaternion] = []
		p.resize(_n)
		r.resize(_n)
		read(f, p, r)
		var g: Array[Transform3D] = _globals(p, r)
		_bottom[f] = minf(_lowest(0, g[_leg[0][2]], g[_leg[0][3]]), _lowest(1, g[_leg[1][2]], g[_leg[1][3]]))
	return maxf(rise, -over - _bottom[f] - DIP)


## 从第 a 格一下换到第 b 格，身子在画面上跳了多远：头、胸口、两条腿，平均几米。a 是怎么动过来的，b 又要怎么动下去，照哪一样走、或者在两样中间，都不算跳。
## 两条腿对调着能对上的，也算对上：画出来是一个影子。turned = 这一格左右翻了个面。
## up_at = a 的前一格、a、b、b 的后一格，画的时候人各抬高多少；没有前一格、后一格的写 NAN。
func jolt(a: int, b: int, turned: bool, up_at: Vector4) -> float:
	var side: Vector2 = Vector2(-1.0 if turned else 1.0, 1.0)
	var least: float = INF
	for swap: int in [0, 2]:
		var sum: float = 0.0
		for i: int in 6:
			var j: int = (i + swap) % 4 if i < 4 else i
			var p: Vector2 = _spot(a, i, up_at.y)
			var q: Vector2 = _spot(b, j, up_at.z)
			var far: Vector2 = q - p * side
			var came: Vector2 = Vector2.ZERO if is_nan(up_at.x) else (p - _spot(a - 1, i, up_at.x)) * side
			var goes: Vector2 = Vector2.ZERO if is_nan(up_at.w) else _spot(b + 1, j, up_at.w) - q
			sum += far.distance_to(Geometry2D.get_closest_point_to_segment(far, came, goes))
		least = minf(least, sum / 6.0)
	return least


## 从现在画着的样子换到第 f 格，挪得最远的那一处要挪几米（只看侧面）。手甩得快些不要紧，折六成算。to = 换过去脸朝哪边。
func far(f: int, to: int) -> float:
	var now: PackedVector3Array = _measure(_pos, _rot)
	var out: float = 0.0
	for i: int in now.size():
		out = maxf(out, Vector2(now[i].x * _face * to, now[i].y + up).distance_to(_spot(f, i, 0.0)) * (1.0 if i < 6 else 0.6))
	return out


## 第 f 格里第 i 个要紧的点，从侧面看在哪。
func _spot(f: int, i: int, rise: float) -> Vector2:
	var at: Vector3 = marks(f)[i]
	return Vector2(at.x, at.y + rise)


## 每根骨头相对这个人的根在哪、朝哪。
func _globals(p: Array[Vector3], r: Array[Quaternion]) -> Array[Transform3D]:
	var g: Array[Transform3D] = []
	for b: int in _n:
		var t: Transform3D = Transform3D(Basis(r[b]), p[b])
		var up: int = _sk.get_bone_parent(b)
		g.append(g[up] * t if up >= 0 else t)
	return g


func _measure(p: Array[Vector3], r: Array[Quaternion]) -> PackedVector3Array:
	var g: Array[Transform3D] = _globals(p, r)
	var out: PackedVector3Array = []
	for nm: String in FEET:
		out.append(g[_sk.find_bone(nm)].origin)
	return out


## 这些格里哪一格最像现在画着的样子。mirror = 朝向要翻过来比。
func nearest(list: PackedInt32Array, base: int, mirror: bool) -> int:
	var now: PackedVector3Array = _measure(_pos, _rot)
	if mirror:
		# 镜像以后左右脚对调着看才对得上，这里只比剪影：前后和高低
		for i: int in now.size():
			now[i].x = -now[i].x
	var best: int = list[0]
	var least: float = INF
	for f: int in list:
		var m: PackedVector3Array = marks(base + f)
		var e: float = 0.0
		for i: int in now.size():
			var d: Vector3 = m[i] - now[i]
			e += d.x * d.x + d.y * d.y + d.z * d.z * (0.0 if mirror else 0.3)
			if e >= least:
				break
		if e < least:
			least = e
			best = f
	return best
