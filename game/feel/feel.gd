extends RefCounted
## 打击手感（12-22）：新旧开关、分级表、每一刀算轻算重。
##   开关    游戏里按 F3 在新旧两套之间切。旧的一套是 12-22 以前的代码，原样留着；F4 单独关掉临时的打击声。
##   数值    feel/分级表.json，改完存盘切回游戏就生效。
##   敌人    挨打怎么反应在 feel/body.gd；新敌人和 BOSS 怎么接，看它开头。
##   主角    砍中、架住、停顿、提前按在 feel/strike.gd；镜头、声音、手柄震动在 feel/impact.gd。

const PATH: String = "res://feel/分级表.json"
const TICK: float = 60.0

## 程序里的名字 → 表里的中文名（技能的中文名在它自己的 act.json 里）
const NAMES: Dictionary = {
	"fushuan": "伏闩", "xuanwei": "悬帷", "jiansan": "缄伞", "luobiying": "落壁影", "fulong": "负笼",
	"qingdan": "倾担", "zhidu": "滞渡", "crane": "濡墨鹤",
	"duanshui": "断水", "nilin": "逆鳞", "zhezhu": "折竹", "jinghong": "惊鸿", "chuanlin": "穿林",
	"lueying": "掠影", "huima": "回马", "tayun": "踏云", "duanyue": "断岳",
}

static var on: bool = not OS.get_cmdline_user_args().has("--old-feel")
static var sound: bool = true
## 正在落下的这一刀（feel/strike.gd 在调敌人的 take_hit 之前填好，之后清掉）：
##   heavy 算不算重刀，kind 轻/重/挑/拽，crit 影穿后的暴击，move 招名，at 砍在哪（像素世界），
##   spray 刀往哪边走（x 朝砍的方向为正，y 朝上为正），far 飞多远（只有“拽”会改），push 技能 act.json 里写的力道（米，可没有）
static var hit: Dictionary = {}

static var _table: Dictionary = {}
static var _stamp: int = 0


static func table() -> Dictionary:
	if _table.is_empty():
		load_table()
	return _table


## 重读分级表。返回空 = 没问题；不空 = 哪里写错了（这时还用上一次对的那份）。
static func load_table() -> String:
	var stamp: int = FileAccess.get_modified_time(PATH)
	if stamp == _stamp and not _table.is_empty():
		return ""
	_stamp = stamp
	var js: JSON = JSON.new()
	if js.parse(FileAccess.get_file_as_string(PATH)) != OK or not js.data is Dictionary or not (js.data as Dictionary).has("级别"):
		var why: String = "分级表.json 第 %d 行附近写错了，先用上一次的数" % (js.get_error_line() + 1)
		push_warning(why)
		return why
	_table = js.data
	return ""


## 按路径取一个数：num("停顿/架住", 6)。表里没写就用后面那个。
static func num(path: String, dflt: float) -> float:
	var v: Variant = table()
	for k: String in path.split("/"):
		if not v is Dictionary or not (v as Dictionary).has(k):
			return dflt
		v = v[k]
	return float(v) if v is float or v is int else dflt


static func cn(id: String) -> String:
	return str(NAMES.get(id, id))


## 这只敌人是哪一级（表里没写的算小怪）。
static func tier_of(id: String) -> String:
	return str((table().get("敌人", {}) as Dictionary).get(cn(id), "小怪"))


## 某一级的规则。
static func rules(tier: String) -> Dictionary:
	return (table()["级别"] as Dictionary).get(tier, {})


## 第 seg 刀算 轻 / 重 / 挑 / 拽。title：技能的中文名（九招不用给）。
static func kind_of(move: String, title: String, seg: int, mult: float) -> String:
	var all: Dictionary = table().get("招式", {})
	var v: Variant = all.get(title if title != "" else cn(move), null)
	if v is Array:
		return str(v[clampi(seg, 0, (v as Array).size() - 1)]) if not (v as Array).is_empty() else "轻"
	if v is String:
		return v
	return "重" if mult >= 1.5 else "轻"


static func is_heavy(kind: String) -> bool:
	return kind == "重" or kind == "拽"
