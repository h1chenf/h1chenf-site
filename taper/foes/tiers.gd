extends RefCounted
## 敌人分几级，每一级挨了刀怎么样。数从旧试玩版的 feel/分级表.json 搬来，秒换成了格（1/60 秒），长度还是米。
## 主角自己顿几格在 hero/nums.gd。改手感的数只改这两处。

enum { SHIVER, STAGGER, LAUNCH }     ## 颤一下接着打；僵住、招断了；飞出去

## light 轻刀、heavy 重刀；front_ 开头的是砍在它硬的那一面；busy 是它正出着招的时候挨重刀。
##   do 怎么反应　n 僵几格　back 退多远　far 飞多远　down 倒地几格
## parried 被架住僵几格　tough 挨几点伤害死（不管它写着几滴血）
## full 失衡攒到多少瘫　fall 瘫几格　hurt 瘫着伤害乘几　more 每瘫一次，下一次多攒几成。有 full 的打不飞、不后退。
const RULES: Dictionary[String, Dictionary] = {
	"小怪": {
		"light": {"do": STAGGER, "n": 15, "back": 0.35},
		"heavy": {"do": LAUNCH, "far": 2.0, "down": 48},
		"parried": 48, "tough": 3.5,
	},
	"重甲小怪": {
		"light": {"do": STAGGER, "n": 15, "back": 0.3},
		"heavy": {"do": LAUNCH, "far": 1.3, "down": 48},
		"front_light": {"do": SHIVER},
		"front_heavy": {"do": STAGGER, "n": 30, "back": 0.45},
		"parried": 36,
	},
	"精英": {
		"light": {"do": SHIVER},
		"heavy": {"do": STAGGER, "n": 18, "back": 0.0},
		"busy": {"do": SHIVER},
		"parried": 30, "full": 20.0, "fall": 120, "hurt": 1.5, "more": 0.0,
	},
	"BOSS": {
		"light": {"do": SHIVER},
		"heavy": {"do": SHIVER},
		"parried": 18, "full": 40.0, "fall": 180, "hurt": 1.5, "more": 0.25,
	},
}

## 攒失衡：挨轻刀、重刀、被架住、挨暴击各加多少；停手这么多格以后开始退，每格退多少。
const GAIN: Dictionary[String, float] = {"light": 1.0, "heavy": 3.0, "parried": 5.0, "crit": 5.0}
const GAIN_QUIET: int = 180
const GAIN_FADE: float = 0.05

const PARRIED_BARE: float = 0.4      ## 主角是裸影的时候，架住人家只僵这几成。壳越厚越长，壳搬过来再接
const STOP_FLY: float = 2.0          ## 挨砍的顿几格：飞出去的
const STOP_STAY: float = 4.0         ## 没飞的
