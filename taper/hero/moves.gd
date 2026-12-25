extends RefCounted
## 招式表。每招的格数、位移、判定、伤害在 data/moves.json（动作数据旁边的那张表，工具导出来的，别手改）；
## 哪一招接哪一招、从第几格接，是玩法，写在这里。
## 重排过的十七招有新旧两版，use 里记着现在用哪一版。折竹、断岳用户锁过版，只有旧版。

const DATA: String = "res://hero/data/moves.json"
const VER: Dictionary[String, String] = {"old": "旧版", "new": "新版"}
## 名目、怎么按。顺序就是“你挑哪个”里的顺序。
const LIST: Array[Array] = [
	["duanshui", "断水", "J"], ["nilin", "逆鳞", "J J"], ["jinghong", "惊鸿", "W+J"], ["chuanlin", "穿林", "S+J"],
	["lueying", "掠影", "跑着 J"], ["tayun", "踏云", "空中 J J"], ["huima", "回马", "闪过木桩再 J"],
	["chansi", "缠丝", "U"], ["fanyao", "翻鹞", "I"], ["chuanzhen", "穿针", "O"], ["huifeng", "回风", "H"], ["liebei", "裂碑", "N"],
	["yishan", "一闪", "M"], ["feisuo", "飞梭", "Y"], ["jianzhu", "剪烛", "G"], ["huizhen", "回针", "P，等木桩抡"], ["yaozhu", "摇烛", "B"],
	["zhezhu", "折竹", "J J J"], ["duanyue", "断岳", "空中 S+J"],
]
const LOCKED: PackedStringArray = ["zhezhu", "duanyue"]
const SKILLS: PackedStringArray = ["chansi", "fanyao", "chuanzhen", "huifeng", "liebei", "yishan", "feisuo", "jianzhu", "huizhen", "yaozhu"]
## 接在后面的招：再按 J 接哪一招。从第几格起能接、接到第几格，在 moves.json 的 next、next_air、enter 里。
const NEXT: Dictionary[String, String] = {"duanshui": "nilin", "nilin": "zhezhu"}
const AIR: PackedStringArray = ["jinghong", "tayun", "jingyun", "duanyue"]

var use: Dictionary[String, String] = {}
var loco_start: int = 0
var _all: Dictionary[String, Dictionary] = {}        # "招/版" → 招
var _doors: Dictionary[String, Array] = {}
var _titles: Dictionary[String, String] = {}
var _how: Dictionary[String, String] = {}
var _loco_lift: PackedFloat32Array = []


func _init() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	for row: Array in LIST:
		_titles[row[0]] = row[1]
		_how[row[0]] = row[2]
		use[row[0]] = "old" if row[0] in LOCKED else "new"
	var clips: Dictionary = d["clips"]
	for k: String in clips:
		_add(k, clips[k])
	for k: String in clips:
		_add_doors(k, clips[k])


## 每招一份，键是“招/版”。lift = 这一格人离地多高：空中的招和走跑跳看表里的 lift，地上的招看脚（foot）。
## 里头除了表里的数，还有几样玩法用的：
##   chain  从第几格起能接下一刀        next  再按 J 接哪一招
##   rise   第几格离地                  land  第几格脚沾地：人没落下来就停在前一格等
##   gate   [从, 到, 跳不跳] 这几格里再按 J 才出第二刀，过了就收；跳 = 直接跳到“到”的下一格
##   plunge、slam   断岳：贯落从哪起来回放、落地从哪接
func _add(k: String, c: Dictionary) -> void:
	var id: String = c.get("move", k)
	var m: Dictionary = {"id": id, "ver": c["ver"], "key": _key(k), "title": _titles.get(family(id), id), "start": int(c["start"]), "n": int(c["n"]),
		"adv": PackedFloat32Array(c.get("adv", [])), "lift": PackedFloat32Array(c.get("lift" if k == "loco" or id in AIR else "foot", [])), "hits": c.get("hits", []),
		"free": int(c.get("free", c["n"])), "lead": int(c.get("lead", 0)), "through": c.get("through", []), "safe": c.get("safe", []),
		"turn": int(c.get("turn", -1)), "air": id in AIR, "blend": int(c.get("blend", 5))}
	for x: String in ["guard", "gap", "rope", "thread", "riposte", "land", "back"]:
		if c.has(x):
			m[x] = c[x]
	if NEXT.has(id):
		m["next"] = NEXT[id]
	if c.has("next") or c.has("next_air"):
		m["chain"] = int(c.get("next", c.get("next_air"))["at"])
	if c.has("launch") and id == "jinghong":
		m["rise"] = int(c["launch"]["t"])
	if c.has("again"):
		var g: Dictionary = c["again"]
		m["gate"] = [int(g["from"]), int(g["by"]) - (1 if g.has("go") else 0), g.has("go")]
	if c.has("plunge"):
		m["plunge"] = int(c["plunge"]["from"])
		m["slam"] = int(c["plunge"]["land"])
	_all[m["key"]] = m
	if k == "loco":
		loco_start = m["start"]
		_loco_lift = m["lift"]


## 同一条动作线上岔出来的：前一招放到第几格，正好是后一招的第几格。
func _add_doors(k: String, c: Dictionary) -> void:
	for x: String in ["next", "next_air"]:
		if c.has(x):
			_doors["%s>%s" % [_key(k), _key(c[x]["clip"])]] = [int(c[x]["at"]), int(c[x]["from"])]
	var e: Dictionary = c.get("enter", {})
	for from: String in e:
		_doors["%s/%s>%s" % [from, c["ver"], _key(k)]] = [int(e[from][0]), int(e[from][1])]


func _key(k: String) -> String:
	var i: int = k.rfind("_")
	return k + "/base" if i < 0 or k == "parry_break" else k.substr(0, i) + "/" + k.substr(i + 1)


# ---------------- 问 ----------------

func skills() -> PackedStringArray:
	return SKILLS


## 要用户挑新旧的十七招。
func judged() -> PackedStringArray:
	var out: PackedStringArray = []
	for row: Array in LIST:
		if not row[0] in LOCKED:
			out.append(row[0])
	return out


## 惊鸿接踏云是单独一整段，算在踏云名下。
func family(id: String) -> String:
	return "tayun" if id == "jingyun" else id


func title(id: String) -> String:
	return _titles.get(id, "断水")


func how(id: String) -> String:
	return _how[id]


## 这一招现在该用的那一版。折竹接在新版逆鳞后面时，前几格是专门接的。
func pick(id: String, before: Dictionary = {}) -> Dictionary:
	if id == "zhezhu" and before.get("key", "") == "nilin/new":
		return _all["zhezhu/jie"]
	return _all["%s/%s" % [id, use.get(family(id), "old")]]


func get_move(id: String, ver: String) -> Dictionary:
	return _all.get("%s/%s" % [id, ver], {})


## 走跑跳、架刀、挨打这些不分新旧的。
func clip(id: String) -> Dictionary:
	return _all[id + "/base"]


func swap(id: String) -> void:
	id = "duanshui" if id == "" else id
	if not id in LOCKED:
		use[id] = "old" if use[id] == "new" else "new"


func version_say(id: String) -> String:
	id = "duanshui" if id == "" else id
	return "旧版（你锁过，只有这版）" if id in LOCKED else VER[use[id]]


## 两招是同一条动作线上的：[前一招第几格起能接, 接到后一招第几格]，不是就空着。
func door(a: Dictionary, b: Dictionary) -> Array:
	return _doors.get("%s>%s" % [a["key"], b["key"]], [])


## 正好在岔口那一格接过去：前后是同一个姿势，不用揉。
func seamless(a: Dictionary, b: Dictionary, at: int, from: int) -> bool:
	var d: Array = door(a, b)
	return not d.is_empty() and absi(at - int(d[0])) <= 1 and from == int(d[1])


## 惊鸿离地后再按 J：两招都是新版就接那一整段连着的，不然接单独的踏云。
func after_jinghong(m: Dictionary) -> Array:
	if m["ver"] == "new" and use["tayun"] == "new":
		return ["jingyun", 22]
	return ["tayun", 0]


func loco_lift(k: int) -> float:
	return _loco_lift[k] if k < _loco_lift.size() else 0.0
