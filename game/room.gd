extends Node2D
## 一个房间（rooms/<房间>.tscn 的根节点）。房间的范围、出口、镜头见 rooms.gd。
## 画面和碰撞交给 level.gd 按房间只搭这一段；落壁影这种属于房间的东西也在这里生，房间一换就跟着释放。

const Level: GDScript = preload("res://level.gd")
const Rooms: GDScript = preload("res://rooms.gd")
const Luobiying: GDScript = preload("res://luobiying.gd")
const OilRoom: GDScript = preload("res://oil/oil_room.gd")

const Lamps = preload("res://lamp/lamps.gd")
const Lamp: GDScript = preload("res://lamp/lamp.gd")
const Save = preload("res://save/save_system.gd")

@export var room_id: String = "kaichang"

var def: Dictionary
var level: Node2D
var enemy: Node2D = null
var oil: Node3D = null              # 12-17：油画房间（残亭）的画面；像素房间是 null
var foes: Array = []                # 12-17 除了 enemy 以外，这个房间里别的敌人（油画房间的洇影批量）
var lamps: Array[Node2D] = []       # 12-24：这个房间里的油灯（lamp/lamps.gd）
var cam_min: float
var cam_max: float


func _ready() -> void:
	def = Rooms.ROOMS[room_id]
	cam_min = float(def["cam_min"])
	cam_max = float(def["cam_max"])
	level = Level.new()
	level.room = def
	add_child(level)
	for id: String in Lamps.in_room(room_id):
		var l: Node2D = Lamp.new()
		l.setup(id, Save.is_lit(id))
		l.add_to_group("lamp")
		add_child(l)
		lamps.append(l)
	if (def["want"] as Array).has("luobiying"):
		enemy = Luobiying.new()
		enemy.wall_x = Level.WALL_X
		enemy.ground_y = Level.LOW_G
		enemy.min_x = Level.STAIR_BOT.x + 20.0
		enemy.max_x = Level.END_X - 20.0
		enemy.z_index = 4               # 主角后面一层；墙上的影子再往后（luobiying 里 -2）
		add_child(enemy)
	if bool(def.get("oil", false)):
		# 油画房间：画面是 oil_room.gd（3D 画层 + 自己的 2D 层），像素这边只留地面和墙（上面 level 搭的）
		oil = OilRoom.new()
		oil.X0_PX = float(def["oil_x0"])
		oil.GROUND_PX = Level.LOW_G
		add_child(oil)
		add_child(oil.crane_target)     # 12-17 濡墨鹤（oil/crane.gd）在像素世界里算招式和判定（player.gd 的刀、挨打都在这边）
		enemy = oil.crane_target        # main.gd 给它 player / fx，开打时显示主角血条
		for f: Node2D in oil.foes:      # 12-17 洇影批量：残亭往右两屏的杂兵 / 精英
			add_child(f)
			foes.append(f)


## 镜头高度（左上角 y），按主角 x。
func cam_y(px: float) -> float:
	var spec: Array = def["cam_y"]
	var y: float = float(spec[0])
	for i: int in range(1, spec.size()):
		var r: Array = spec[i]
		y += float(r[2]) * smoothstep(float(r[0]), float(r[1]), px)
	return y


## 主角走到出口了没有：返回 {to, dir}，没有就是空的。
func exit_at(px: float) -> Dictionary:
	for ex: Dictionary in def["exits"]:
		var d: int = int(ex["dir"])
		if (d > 0 and px >= float(ex["x"])) or (d < 0 and px <= float(ex["x"])):
			return ex
	return {}
