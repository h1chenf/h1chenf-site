extends RefCounted
## 招式表。每招的格数、位移、判定、伤害、从第几格起接哪一招，都在 data/moves.json。
## 那张表是工具从动作总包里挑出来的，别手改：换哪一版改 tools/taper/pick_moves.py 再跑一遍。

const DATA: String = "res://hero/data/moves.json"
## 每一段第几格响什么：脚踩下去、滑出去、刀砍进地里、线绷紧、从地上站起来。跟着动作一起重算，别手改，见 tools/taper/cues.py。
const CUES: String = "res://hero/data/cues.json"
## 普通的招怎么按，屏幕上的按键说明照这个写。{} 里是动作名，显示的时候换成键。
const HOW: Dictionary[String, String] = {
	"pi": "{attack}", "liao": "{attack}", "ci": "{attack}",
	"jinghong": "{up}+{attack}", "chuanlin": "{down}+{attack}", "lueying": "跑着 {attack}", "huima": "闪过敌人再 {attack}",
	"tayun": "空中 {attack} {attack}", "duanyue": "空中 {down}+{attack}",
}
## 平砍：地上按 J 就这三个轮着出，按一下换下一个。快慢、往前走多远、框、伤害一格不差，只是动作不一样。
## 每个有两版：站着起手的（就叫 pi）、接在前一个后面的（pijie）。劈还有一版 pi_back：刀背着就按了，手过右肩拔出来直接劈。
const SLASH: PackedStringArray = ["pi", "liao", "ci"]
## 技能：各有一个键，动作名就是招名。
const SKILLS: PackedStringArray = ["chansi", "fanyao", "chuanzhen", "huifeng", "liebei", "yishan", "feisuo", "huizhen"]
const AIR: PackedStringArray = ["jinghong", "tayun", "jingyun", "duanyue"]
## 刀还背着就放技能，右胳膊怎么把刀拔出来（blade.gd 里的哪一段），看那一招起手把刀摆在哪：front 摆在身前，high 举在身后上方，别的都是拖在身后。
const OUT: Dictionary[String, String] = {"chuanlin": "front", "huima": "front", "chuanzhen": "front", "feisuo": "front", "huizhen": "front",
	"lueying": "high", "tayun": "high", "duanyue": "high"}
## 有特写的招：砍中了（回针是架住了）镜头就推近，到第几格放开。名字对着 camera/follow_cam.gd 的 MOMENTS。
const CLOSE: Dictionary[String, Array] = {"yishan": ["一闪砍中", 58], "huizhen": ["回针架住还手", 100]}

var loco_start: int = 0
var loco_back: int = 0               ## 空着手走跑跳的那一套从第几格起。和拿着刀的那一套一格对一格
var _all: Dictionary[String, Dictionary] = {}
var _doors: Dictionary[String, Array] = {}
var _loco_lift: PackedFloat32Array = []


func _init() -> void:
	var clips: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA))["clips"]
	var cues: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(CUES))
	for id: String in clips:
		_add(id, clips[id])
		_all[id]["cues"] = cues["clips"].get(id, [])
		_all[id]["swing"] = not id in cues["no_swing"]


## lift = 这一格人离地多高：空中的招、走跑跳、翻窗看表里的 lift，地上的招看脚（foot）。
## 里头除了表里的数，还有几样玩法用的：
##   chain  从第几格起能接下一刀
##   next、until、late   平砍：到第 until 格还在架势里，再按 J 从刀停住的地方接 next；过了就是站着起手的 late
##   grab   刀背着起手的：第几格手搭上刀柄   drop   收刀：第几格送进扣里。0 = 没有这回事   slide  那时候刀顺着自己往上蹿了几米
##   rise   第几格离地                  land  第几格脚沾地：人没落下来就停在前一格等
##   gate   [从, 到] 这几格里再按 J 才出第二刀，过了就收
##   plunge、slam   断岳：贯落从哪起来回放、落地从哪接
##   sill   翻窗：窗台在哪、第几格手撑上去、第几格出窗。怎么用见 hero.gd 的 _over_sill
##   lamp   点灯：第几格手碰到、停到第几格，那时候指头在身前多远、离地多高。怎么用见 hero.gd 的 _to_lamp
##   like   上下石阶那几段：at = 每一格照的是走跑那张表的第几个编号，ease = 头几格从站着的样子揉过去。刀还在手里的，右胳膊从拿着刀的那一套里借
##   cues   第几格响什么：[第几格, 哪一样, 再大小几分贝]      swing  要不要平常那种挥刀声，飞梭的风声自己有一套
func _add(id: String, c: Dictionary) -> void:
	var m: Dictionary = {"id": c.get("as", id), "title": c["title"], "start": int(c["start"]), "n": int(c["n"]),
		"adv": PackedFloat32Array(c.get("adv", [])), "lift": PackedFloat32Array(c.get("lift" if id == "loco" or id in AIR or c.has("sill") else "foot", [])),
		"hits": c.get("hits", []), "free": int(c.get("free", c["n"])), "lead": int(c.get("lead", 0)),
		"through": c.get("through", []), "safe": c.get("safe", []), "turn": int(c.get("turn", -1)), "air": id in AIR,
		"blend": int(c.get("blend", 5)), "grab": int(c.get("grab", 0)), "drop": int(c.get("drop", 0)),
		"slide": float(c.get("slide", 0.0))}
	for x: String in ["guard", "gap", "rope", "thread", "riposte", "land", "sill", "lamp", "like"]:
		if c.has(x):
			m[x] = c[x]
	if c.has("next_air"):
		m["chain"] = int(c["next_air"]["at"])
		_doors["%s>%s" % [id, c["next_air"]["clip"]]] = [int(c["next_air"]["at"]), int(c["next_air"]["from"])]
	if c.has("next"):
		m["chain"] = int(c["next"]["at"])
		m["next"] = c["next"]["clip"]
		m["until"] = int(c["next"]["until"])
		m["late"] = c["next"]["late"]
	if id == "jinghong":
		m["rise"] = int(c["launch"]["t"])
	if c.has("again"):
		m["gate"] = [int(c["again"]["from"]), int(c["again"]["by"])]
	if c.has("plunge"):
		m["plunge"] = int(c["plunge"]["from"])
		m["slam"] = int(c["plunge"]["land"])
	var e: Dictionary = c.get("enter", {})
	for from: String in e:
		_doors["%s>%s" % [from, id]] = [int(e[from][0]), int(e[from][1])]
	_all[id] = m
	if id == "loco":
		loco_start = m["start"]
		_loco_lift = m["lift"]
	elif id == "loco_back":
		loco_back = m["start"]


# ---------------- 问 ----------------

func ids() -> Array[String]:
	return _all.keys()


## 玩家认得的十七招：平砍三个、别的六招、八个技能。
func known() -> PackedStringArray:
	return PackedStringArray(HOW.keys()) + SKILLS


## 平砍上一下出的是 last，这一下轮到哪个。
func slash_after(last: String) -> String:
	return SLASH[(SLASH.find(last) + 1) % SLASH.size()]


## 刀背着的时候出这一招，右胳膊怎么把刀拔出来：blade.gd 里的哪一段。
func way_out(id: String) -> String:
	return OUT.get(id, "trail")


## 走跑跳、架刀、挨打也在里头：loco、guard、hurt。
func get_move(id: String) -> Dictionary:
	return _all.get(id, {})


## 两招是同一条动作线上的：[前一招第几格起能接, 接到后一招第几格]，不是就空着。
func door(from: String, to: String) -> Array:
	return _doors.get("%s>%s" % [from, to], [])


## 正好在岔口那一格接过去：前后是同一个姿势，不用揉。
func seamless(from: String, to: String, at: int, enter: int) -> bool:
	var d: Array = door(from, to)
	return not d.is_empty() and absi(at - int(d[0])) <= 1 and enter == int(d[1])


func loco_lift(k: int) -> float:
	return _loco_lift[k] if k < _loco_lift.size() else 0.0
