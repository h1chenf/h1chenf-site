extends RefCounted
## 样板 BOSS 的表：它会哪几招（MOVES）、怎么走（GAITS）、每一幕怎么想（ACTS）。新 BOSS 照这个样子填自己的。
## 脑子（mind/mind.gd）只读 ACTS 里的东西；MOVES、GAITS 是样板身子（mind/sample_boss.gd）自己用的，
## 真 BOSS 的招多半在它自己烘出来的动作数据里，不必长这样。
## 时间单位是格（1/60 秒），距离是米（从它站的地方量，正 = 它面朝的那边）。

## 招。n 一共几格；hit 那一刀：win 第几格到第几格刃是活的，reach 够到身前多远到多远，kind gold 架得住 / red 架不住，
##   glint 第几格亮预警，hold 能憋的话多憋几格（最少, 最多）；link 第几格能接下一招；step 起手时往前挪多少米；turn 回身的招。
const MOVES: Dictionary = {
	"ci": {"n": 60, "link": 44, "step": 0.5, "hit": {"win": [26, 32], "reach": [0.3, 2.4], "kind": "gold", "glint": 10, "hold": [8, 16]}},
	"pi": {"n": 70, "link": 50, "step": 0.3, "hit": {"win": [32, 38], "reach": [0.2, 2.0], "kind": "gold", "glint": 14}},
	"sao": {"n": 80, "link": 62, "step": 0.2, "hit": {"win": [40, 48], "reach": [0.2, 2.8], "kind": "red", "glint": 18}},
	"chong": {"n": 72, "link": 54, "step": 2.4, "hit": {"win": [30, 38], "reach": [0.4, 2.2], "kind": "gold", "glint": 12}},
	"hui": {"n": 56, "link": 40, "turn": true, "hit": {"win": [22, 28], "reach": [0.2, 2.4], "kind": "gold", "glint": 6}},
	"da": {"n": 96, "link": 78, "step": 0.4, "hit": {"win": [52, 60], "reach": [0.2, 2.6], "kind": "red", "glint": 26, "dmg": 2}},
	"tui": {"n": 30, "link": 22, "step": -1.6},
}

## 走法：一秒往前走多少米（负 = 往后退）。
const GAITS: Dictionary = {"stand": 0.0, "walk": 1.5, "back": -1.2}

## 血剩这么多就换下一幕。
const CUTS: Array = [0.66, 0.33]

const _START: Array = [
	{"m": "ci", "d": [1.0, 2.9], "w": 4.0},
	{"m": "pi", "d": [0.0, 2.3], "w": 4.0},
	{"m": "sao", "d": [0.4, 3.0], "w": 2.0, "cd": 240, "tag": "big"},
	{"m": "chong", "d": [2.6, 5.5], "w": 4.0, "beats": ["away"], "tag": "chase"},
	{"m": "da", "d": [0.6, 2.9], "w": 1.5, "cd": 420, "end": true, "tag": "big"},
]
const _BEHIND: Array = [{"m": "hui", "d": [-2.6, 0.0], "w": 4.0, "beats": ["through"]}]
const _BASE: Dictionary = {
	"stand": "stand", "walk": "walk", "back": "back", "turn": "turn", "hop": "tui",
	"band": [1.6, 3.0],                          # 踱步想离主角多近到多远
	"calm": [20, 50],                            # 两串之间踱几格（占上风时, 被压着时）
	"string": [2, 3],                            # 一串接几招（最少, 最多）
	"give": 3,                                   # 一串里被架开几次就露空子
	"ward": [2, 3], "riposte": "pi",             # 样板不挡刀，这两样用不上，留着是表的样子
	"start": _START,                             # 起手的招
	"N": _START,                                 # 一招走到能接的那一格，接什么（样板只有一个架子，叫 N）
	"leap": [{"m": "chong", "d": [1.5, 6.0], "w": 4.0}, {"m": "ci", "d": [1.0, 2.9], "w": 3.0}],      # 往后跃开以后扑回来
	"behind": {"N": _BEHIND},                    # 他到背后去了
	"foil": {"N": [{"m": "tui", "d": [-0.5, 2.5], "w": 3.0, "back": 1.8}, {"m": "pi", "d": [0.0, 2.3], "w": 2.0}]},      # 被架开以后借力换的招
	"press": {"N": [{"m": "tui", "d": [-0.5, 2.5], "w": 3.0, "back": 1.8}, {"m": "ci", "d": [1.0, 2.9], "w": 2.0}]},     # 缓过来抢回主动
}


## 每一幕 = 上面那张底表 + 这一幕的旋钮（旋钮有哪些、起步值多少，见 mind/mind.gd 的 DIAL）。
static func _act(more: Dictionary) -> Dictionary:
	var t: Dictionary = _BASE.duplicate(true)
	t.merge(more, true)
	return t


static var ACTS: Array = [
	# 第一幕只教：照固定的几句打，不针对、不憋、不用假动作
	_act({"dial": {"vary": 0.0, "memory": 0, "read": 0.0}, "phrases": [["ci", "pi"], ["pi", "sao"], ["chong", "ci"], ["sao"]]}),
	# 第二幕：记人、换题，能憋
	_act({"dial": {"forget": true, "read": 4.0, "read_gap": 2, "hold": 0.3}}),
	# 第三幕：加假动作；占上风多用大招，被压着多拉开
	_act({"dial": {"forget": true, "read": 6.0, "read_gap": 0, "hold": 0.4, "feint": 0.4},
		"feint": [{"m": "da", "d": [0.6, 2.9], "w": 1.0, "at": [10, 20], "to": "N"}],
		"mood": {"press": {"big": 2.0}, "reset": {"big": 0.3, "chase": 0.5}}}),
]
