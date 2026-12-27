extends RefCounted
## 倾担的表：它怎么挑招。脑子是 mind/mind.gd（所有 BOSS、精英共用），倾担的身子是 foes/qingdan/qingdan.gd。
## 换秤（把墨从一头倒到另一头）是它自己的机关，写在 qingdan.gd 里，不归这张表管：隔几招换一回、他贴在脚下就换、他绕到够不着的地方就换。
## 距离是米（从它脚下量，正 = 重囊那边），时间是格（1/60 秒）。旋钮有哪些、起步值多少，见 mind/mind.gd 的 DIAL。

const NEAR: float = 0.45             ## 比这近就是贴在它脚下，重囊砸不着
const FAR: float = 4.0               ## 夯地的墨浪涌到 4.6 米，这么远以内才夯
const WHIP: float = 2.9              ## 他在背后这么近才抽

const _BASE: Dictionary = {
	"stand": "idle", "walk": "walk", "back": "idle", "turn": "huancheng",        # 它不会转身，要回头只能换秤
	"band": [NEAR, FAR],
	"calm": [24, 54],                            # 一招打完歇几格再出手（占上风时, 被压着时）
	"string": [1, 1],                            # 一回只出一招，不连
	"give": 1,
	"ward": [9, 9], "riposte": "",               # 不挡刀，这两样用不上
	"start": [{"m": "hangnang", "d": [NEAR, FAR], "w": 6.0}],
	"N": [], "leap": [],
	"behind": {"N": [{"m": "choubian", "d": [-WHIP, 0.0], "w": 6.0, "beats": ["through", "jump"]}]},       # 他在轻的那头：抽鞭，架得住
	"foil": {"N": []}, "press": {"N": []},
}


static func _half(dial: Dictionary) -> Dictionary:
	var t: Dictionary = _BASE.duplicate(true)
	t["dial"] = dial
	return t


## 前半场只记他怎么应付，不针对；半血以后，他老往背后穿，它是等着的，人一过去就抽。
## react：没料到的时候，他到背后去了要过这么多格才抽（0.4 到 0.7 秒，和以前打完一招歇的时间一样长）。
static var ACTS: Array = [
	_half({"react": [24.0, 42.0], "read": 0.0}),
	_half({"react": [18.0, 36.0], "read": 3.0}),
]
