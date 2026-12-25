extends RefCounted
## 油灯都在哪（12-24）。画和点灯在 lamp/lamp.gd，记在存档里的是这里的键名，定了就别改。
##   name 选档页上写的地名；room 在哪个房间（rooms.gd）；x 灯座正中的世界 x；stand 复生时人站在灯的哪边、离多远（像素）
## 加一盏灯：在这里写一行就行，房间会自己摆出来、备好图。现在只有像素房间有灯的图，残亭那种油画房间还没有。

const Level: GDScript = preload("res://level.gd")

const ALL: Dictionary = {
	"yakou": {"name": "崖口", "room": "kaichang", "x": 3127.0, "stand": 24.0},
	"yajiao": {"name": "空寨坡口", "room": "luobiying", "x": 4570.0, "stand": 24.0},
}
const HOME: String = ""                      # 一盏都没点过、第 1 次碎：灯芯家窗下
const HOME_NAME: String = "灯芯家窗下"


static func in_room(room: String) -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	for id: String in ALL:
		if ALL[id]["room"] == room:
			out.append(id)
	return out


static func has(id: String) -> bool:
	return ALL.has(id)


static func title(id: String) -> String:
	return str(ALL[id]["name"]) if ALL.has(id) else HOME_NAME


static func room_of(id: String) -> String:
	return str(ALL[id]["room"])


static func foot(id: String) -> Vector2:
	var x: float = float(ALL[id]["x"])
	return Vector2(x, Level.floor_at(x))


## 复生时人站的地方。
static func stand(id: String) -> Vector2:
	var x: float = float(ALL[id]["x"]) + float(ALL[id]["stand"])
	return Vector2(x, Level.floor_at(x))
