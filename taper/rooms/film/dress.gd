extends RefCounted
## 资产库的件（zc_ 开头）在房间里怎么穿：照看样台那样，主美点头时看的就是这一身。kit.scan("zc_…") 自己来查，房间不用管。
## 从整个名字往短里找，开头对得上、最长的那一行算数；一行都对不上的照 PLAIN。新件跟它那一类穿得不一样，在这儿加一行。
## 数是从各条串的看样清单（tools/art/props/stage/specs/）里收来的。里头的名字就是着色器里的名字，另有三样：
##   as       leaf 镂空的草叶　plant 草木（跟着风动、淋雨、背光透亮）　moss 青苔　grime 接缝的暗写在点色的红里　rope 同 grime，绳头还跟着风飘；不写就是石头、木头、铁这些实在的
##   shadow   false = 不投影子
##   much     带骨架的那几件多爱动，不写 = 1
## 崖自己带的那层雾（haze 开头的、key_gain、sheen）跟它摆在哪儿有关，不写在这儿，摆的时候放进 scan 的 more。

const PLAIN: Dictionary = {"wet": 0.45}
const ROCK: Dictionary = {"wet": 0.6, "grain_bump": 0.7, "grain_tone": 0.55}          # 崖身、水岸：大片的石头，近看靠细粒
const CAVE: Dictionary = {"wet": 0.6, "grain_bump": 0.6, "grain_tone": 0.5}
const DRY: Dictionary = {"wet": 0.35, "grain_bump": 0.6, "grain_tone": 0.5}
const WAY: Dictionary = {"wet": 0.5}
const GREEN: Dictionary = {"as": "plant", "wet": 0.35, "sway": 1.0, "shadow": false}
const TUFT: Dictionary = {"as": "leaf", "wet": 0.5, "shadow": false}
const ROPE: Dictionary = {"as": "rope", "wet": 0.45}         # 吊桥、栈道、梯子、栏杆那一路，点色都是一个写法

const KINDS: Dictionary[String, Dictionary] = {
	# 崖壁和水岸
	"zc_brow": ROCK, "zc_cliff": ROCK, "zc_fall_a": ROCK, "zc_fall_b": ROCK, "zc_rise": ROCK, "zc_drop": ROCK, "zc_lean": ROCK, "zc_shore": ROCK, "zc_toe": ROCK,          # zc_fallen_… 是倒树，不是石头
	"zc_cliff_h": {"wet": 0.5, "grain_bump": 0.7, "grain_tone": 0.55}, "zc_mouth": {"wet": 0.5, "grain_bump": 0.7, "grain_tone": 0.55},
	"zc_far": {"wet": 0.6, "grain_bump": 0.7, "grain_tone": 0.55, "shadow": false},
	"zc_back": {"wet": 0.4, "shadow": false}, "zc_under": {"wet": 0.6, "shadow": false},
	"zc_shore_b": {"wet": 0.6}, "zc_mud": {"wet": 0.6},
	# 洞口和地底
	"zc_cavewall": CAVE, "zc_column": CAVE, "zc_drip": CAVE, "zc_mite": CAVE, "zc_rim": CAVE, "zc_roof": CAVE, "zc_skylight": CAVE, "zc_well": CAVE,
	# 洞里水退干的那几屏：地和这四面壁只在那儿摆过，都比别处干
	"zc_cavefloor": {"wet": 0.25, "grain_bump": 0.6, "grain_tone": 0.5}, "zc_cavewall_flake": DRY, "zc_cavewall_flute": DRY, "zc_cavewall_post": DRY, "zc_cavewall_socket": DRY,
	# 路和独木桥；吊桥、栈道、梯子、栏杆、废梯井
	"zc_road": WAY, "zc_dirt": WAY, "zc_step": WAY, "zc_stair": WAY, "zc_slab": WAY, "zc_hop": WAY, "zc_log": WAY, "zc_beam": WAY, "zc_verge": WAY,
	"zc_pave": WAY, "zc_brink": WAY, "zc_pier": WAY, "zc_inner": WAY, "zc_foot": WAY,
	"zc_sling": ROPE, "zc_sling8": {"as": "rope", "wet": 0.45, "much": 1.5}, "zc_ladder": ROPE, "zc_gallery": ROPE, "zc_fence": ROPE, "zc_shaft": ROPE,
	# 灯和家什
	"zc_lamp_lash": {"wet": 0.45, "shadow": false}, "zc_lamp_post": {"wet": 0.45, "lift": 0.6}, "zc_book": {"wet": 0.0}, "zc_blade": {"wet": 0.0},
	# 草木、青苔。zc_dock_a 是酸模，别的 zc_dock_… 是码头
	"zc_calamus": GREEN, "zc_dock_a": GREEN, "zc_float": GREEN, "zc_litter": GREEN, "zc_reed": GREEN, "zc_rush": GREEN, "zc_sward": GREEN, "zc_teasel": GREEN, "zc_thistle": GREEN, "zc_umbel": GREEN,
	"zc_typha": {"as": "plant", "wet": 0.35, "sway": 0.8, "shadow": false}, "zc_fern": {"as": "plant", "wet": 0.35, "sway": 0.6, "shadow": false}, "zc_lotus": {"as": "plant", "wet": 0.35, "sway": 0.35, "shadow": false},
	"zc_moss": {"as": "moss", "wet": 0.35, "shadow": false}, "zc_grass": TUFT,
}


## 这一件怎么穿。给的是新的一份，拿去随便改。
static func of(name_: String) -> Dictionary:
	if name_.ends_with("_tuft"):                 # 长在石头、墙上的草，跟着那件石头一起出的
		return TUFT.duplicate()
	var how: Dictionary = PLAIN
	var most: int = 0
	for k: String in KINDS:
		if k.length() > most and name_.begins_with(k):
			how = KINDS[k]
			most = k.length()
	how = how.duplicate()
	if how.get("as", "") == "plant" and name_.ends_with("_far"):      # 远处用的那份，叶子上不画水往下淌
		how["near"] = 0.0
	return how
