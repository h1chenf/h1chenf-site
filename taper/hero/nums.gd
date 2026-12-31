extends RefCounted
## 主角的手感数，从旧试玩版照抄，换成了米和秒（旧版 60 像素 = 1.75 米）。改手感只改这里。
## 写着“格”的是 1/60 秒。每一招的数不在这里，在 data/moves.json 和 moves.gd。

const WALK: float = 1.9833           ## 走，米每秒（旧 68）。地上走多快写在动作里，一样是这个数；这里只管半空
const RUN: float = 4.375             ## 跑（旧 150），同上
const GRAVITY: float = 28.5833       ## 往下拉多快（旧 980）
const FALL_MAX: float = 15.1667      ## 掉得最快（旧 520）
const JUMP: float = 9.9167           ## 起跳那一下往上多快（旧 340），能跳 1.80 米高
const CLIMB: float = 3.0             ## 翻出窗，在那头窗口往上颠一下的初速度，看得清是从窗里跳下来的
const SILL_NEAR: float = 0.95        ## 离窗台正中这么近按跳，当场就翻过去，不跳
const SILL_PAST: float = 0.01        ## 人在窗台上，离正中不到这么远的，算已经过去了：往回按跳就是平常的跳
const SILL_FAR: float = 2.0          ## 这么近、又按着窗那边，自己跑到跟前再翻；再远就是平常的跳
const SILL_GRAB: Vector2 = Vector2(0.5, 1.2)     ## 跳在半空、按着窗那边：离窗台这么近、比屋里的地高出不到这么多，也扒得住
const SILL_DROP: float = 0.07        ## 半空里扒住的，一格最多往下拉多少，拉到脚踩上窗台
const LAMP_NEAR: Vector2 = Vector2(0.28, 0.42)   ## 离灯这么近到这么远，站着伸手就碰得到。再远自己走过去；再近，手抬起来挡着脸，往后退半步
const LAMP_UNDER: float = 0.08       ## 差不多就在灯底下：脸朝哪边就朝哪边，不转身
const LAMP_STOP: int = 14            ## 走着、跑着过来的，用几格站住。手抬上去要二十几格，得停在它前头
const LAMP_BACK: float = 36.0        ## 往后退的，退一米多给这么多格：退二十八厘米正好迈两步
const LAMP_LEAN: Vector2 = Vector2(0.12, 0.15)   ## 左手比动作里最多多伸、少伸多少，再多胳膊就不像样了
const COYOTE: int = 5                ## 走出台子边还能跳的格数（旧 0.09 秒）
const JUMP_BUFFER: int = 6           ## 落地前、影穿收完前提前按跳，记几格（旧 0.1 秒）
const LEAVE_IN: PackedInt32Array = [2, 6]          ## 石阶跟前按上、按下：站着的、走着跑着的，各用几格揉进转身走进去那一段
const LEAVE_STOP: int = 12           ## 走着、跑着按的，用几格停住：边停边转
const STEPS: float = 1.3             ## 上下石阶，一格放几格的动作：人走多快不变，步子收小、迈密，一步两级
const DOUBLE_TAP: int = 17           ## 连按两下方向算跑（旧 0.28 秒）
const RUN_KEEP: int = 11             ## 连点跑着，松开方向这么多格里又按下，接着跑

const BODY: Vector2 = Vector2(0.35, 1.575)       ## 身子的碰撞框，宽和高（旧 12×54）
const HURT: Vector2 = Vector2(0.4083, 1.575)     ## 挨打的框（旧 14×54）
const BODY_GAP: float = 0.2917       ## 出刀往前冲，离敌人身子至少留多少（旧 10）

const HP: int = 3                    ## 裸影几滴血（旧版一样）
## 碎过几次，穿到壳的哪一段。只有这四段是用户定的；次数和裸影以外的数都是暂定，等试玩看普通玩家死几次再调，改这张表就行，别处不另外写。
## from 碎过几次起；hp 几滴血；dmg 每一刀乘几；open 架刀按下后几格里挡得住；cd 按空了过几格才能再架；
## push 架住后被震退的初速度；daze 架住人家，人家僵足了的几成。走跑跳闪每一段都一样，所以这里没有。
const SHELL: Array[Dictionary] = [
	{"name": "裸影", "from": 0, "hp": HP, "dmg": 1.0, "open": 6, "cd": 33, "push": 3.5, "daze": 0.4},       # 照旧版的裸影：架刀 0.11 秒，按空了等 0.55 秒，退半步
	{"name": "缝腕", "from": 1, "hp": 4, "dmg": 1.1, "open": 11, "cd": 18, "push": 0.0, "daze": 0.6},
	{"name": "裹躯", "from": 9, "hp": 6, "dmg": 1.4, "open": 12, "cd": 15, "push": 0.0, "daze": 0.8},
	{"name": "披衣", "from": 17, "hp": 9, "dmg": 1.8, "open": 13, "cd": 12, "push": 0.0, "daze": 1.0},      # 照旧版最重的那一段
]

const DODGE_TICKS: int = 13          ## 影穿这么多格里刀砍不到（旧 0.22 秒）
const DODGE_CD: int = 21             ## 影穿完歇多久（旧 0.35 秒）
const PERFECT: int = 9               ## 影穿开头这么多格里擦着刀算完美（旧 0.16 秒）
const GRAZE: float = 0.2917          ## 离刀这么近就算擦着（旧 10）
const CRIT: float = 2.5              ## 擦着刀躲开以后，下一刀伤害乘几
const DODGE_STRIKE: int = 9          ## 影穿完这么多格里按 J，穿过了敌人就出回马（旧 0.15 秒）
const HUIMA_REACH: float = 2.8       ## 回马：穿过去的敌人在身后这么近才回身（旧 96）

const PARRY_AGAIN: int = 7           ## 架中了，从碰上那一格起过几格能再架（0.12 秒，顿住的几格算在里头）
const PARRY_POSE: int = 13           ## 架刀姿势停几格（旧 0.22 秒）
const GUARD_UP: int = 3              ## 架刀那段动作里，第几格刀已经举起来了
const PUSH_DECAY: float = 12.3667    ## 震退每秒减多少（旧 424）
const SPARK: Vector3 = Vector3(0.47, 1.30, 1.52)       ## 架住那一下两把刀在哪碰上：身前多远，最低多高、最高多高
const RIPOSTE: int = 27              ## 架住后这么多格里按 J 是反击（旧 0.45 秒）
const RIPOSTE_MULT: float = 1.5

const SHEATHE: int = 180             ## 周围没敌人在打，自己也没动过刀，过几格把刀收回背上
const SWAY_OUT: int = 8               ## 站着会轻轻晃。正晃到一边就走开，差的那一点用几格化掉
const SEAM: float = 0.1              ## 走跑跳闪互相接，大多接得严丝合缝。没有正好接得上的，那一格身子平均跳了这么多米，就揉过去
const SEAM_TICKS: int = 6            ## 用几格揉
const SWAP: int = 10                 ## 刀一拿起来（或收好），左胳膊用几格换成拿着刀走（或空着手走）的样子
const HITCH: int = 10                ## 手搭上刀柄前几格，背着的刀开始往上蹿，迎着手去
const SETTLE: int = 16               ## 收好松了手，刀用几格落回平时背着的地方
const AWAY: float = 0.05             ## 身子转得比这个多（0 = 侧着，1 = 正背对镜头），手先不搭刀柄、不松刀柄

const PLUNGE: Vector2 = Vector2(1.75, 13.4167)   ## 断岳往前、往下多快（旧 60、460）
const RISE: float = 7.1458           ## 惊鸿把人挑起来多快（旧 245）
const HANG: int = 7                  ## 踏云砍中在空中顿几格（旧 0.12 秒）

const BUFFER_ACT: int = 9            ## 影穿、架刀提前按，记几格（旧 0.15 秒）
const BUFFER_SKILL: int = 15         ## 技能提前按（旧 0.25 秒）
const BUFFER_HIT: int = 12           ## 闪避、硬直、架刀的时候提前按 J（旧 0.2 秒）
const BUFFER_JUMP: int = 13          ## 踩着地出招、挨打、架刀的时候提前按跳。踏云落地收刀要 12 格，正好盖住
const HURT_TICKS: int = 18           ## 挨打僵多久（旧 0.3 秒）
const SAFE_AFTER_HURT: int = 48      ## 挨打后多久不再挨（旧 0.8 秒）
const HURT_PUSH: float = 4.03        ## 挨打往后退的初速度，一共退 0.66 米（和旧版一样远）
const HURT_HOP: float = 3.5          ## 人在半空挨打，往上颠一下的初速度（旧 120）。踩着地的不颠，脚在地上滑
const HURT_REACH: float = 5.0        ## 半空里挨打，离落地还有几格腿就往下伸
const HURT_STEP: float = 0.1         ## 换成挨打的样子，身子要挪的路每这么多米给一格（最少三格，最多赶在顿住的那几格里换完）

const STOP_CREEP: float = 0.35       ## 砍中顿住的那几格里，招式还走几成
const STOP_HEAVY: int = 1            ## 重刀多顿几格；暴击、砍死、打瘫也各多这么多
const STOP_MAX: int = 7
const STOP_PARRY: int = 5
const STOP_HURT: int = 5


## 碎过 deaths 次，穿的是哪一段。
static func shell(deaths: int) -> Dictionary:
	var out: Dictionary = SHELL[0]
	for row: Dictionary in SHELL:
		if deaths >= int(row["from"]):
			out = row
	return out
