extends RefCounted
## 主角的手感数，从旧试玩版照抄，换成了米和秒（旧版 60 像素 = 1.75 米）。改手感只改这里。
## 写着“格”的是 1/60 秒。每一招的数不在这里，在 data/moves.json 和 moves.gd。

const WALK: float = 1.9833           ## 走，米每秒（旧 68）。地上走多快写在动作里，一样是这个数；这里只管半空
const RUN: float = 4.375             ## 跑（旧 150），同上
const GRAVITY: float = 28.5833       ## 往下拉多快（旧 980）
const FALL_MAX: float = 15.1667      ## 掉得最快（旧 520）
const JUMP: float = 9.9167           ## 起跳那一下往上多快（旧 340），能跳 1.80 米高
const CLIMB: float = 3.0             ## 翻出窗，在那头窗口往上颠一下的初速度，看得清是从窗里跳下来的
const COYOTE: int = 5                ## 走出台子边还能跳的格数（旧 0.09 秒）
const JUMP_BUFFER: int = 6           ## 落地前提前按跳，记几格（旧 0.1 秒）
const DOUBLE_TAP: int = 17           ## 连按两下方向算跑（旧 0.28 秒）
const RUN_KEEP: int = 11             ## 连点跑着，松开方向这么多格里又按下，接着跑

const BODY: Vector2 = Vector2(0.35, 1.575)       ## 身子的碰撞框，宽和高（旧 12×54）
const HURT: Vector2 = Vector2(0.4083, 1.575)     ## 挨打的框（旧 14×54）
const BODY_GAP: float = 0.2917       ## 出刀往前冲，离敌人身子至少留多少（旧 10）

const HP: int = 3                    ## 裸影几滴血（旧版一样）
## 死过几次起、有几滴血，暂时照旧版那张表：裸影、缝腕、裹躯、披衣、完人壳。只搬了血，跟着壳变的伤害、架刀还没搬
const SHELL: Array[Array] = [[0, HP], [1, 4], [2, 5], [6, 7], [12, 9]]

const DODGE_TICKS: int = 13          ## 影穿这么多格里刀砍不到（旧 0.22 秒）
const DODGE_CD: int = 21             ## 影穿完歇多久（旧 0.35 秒）
const PERFECT: int = 9               ## 影穿开头这么多格里擦着刀算完美（旧 0.16 秒）
const GRAZE: float = 0.2917          ## 离刀这么近就算擦着（旧 10）
const CRIT: float = 2.5              ## 擦着刀躲开以后，下一刀伤害乘几
const DODGE_STRIKE: int = 9          ## 影穿完这么多格里按 J，穿过了敌人就出回马（旧 0.15 秒）
const HUIMA_REACH: float = 2.8       ## 回马：穿过去的敌人在身后这么近才回身（旧 96）

const PARRY_OPEN: int = 6            ## 架刀按下后几格里挡得住（旧裸影 0.11 秒）
const PARRY_CD: int = 33             ## 架刀按空了，过几格才能再架（旧 0.55 秒）
const PARRY_AGAIN: int = 7           ## 架中了，从碰上那一格起过几格能再架（0.12 秒，顿住的几格算在里头）
const PARRY_POSE: int = 13           ## 架刀姿势停几格（旧 0.22 秒）
const GUARD_UP: int = 3              ## 架刀那段动作里，第几格刀已经举起来了
const PARRY_PUSH: float = 3.5        ## 架住后被震退的初速度（旧 120）
const PUSH_DECAY: float = 12.3667    ## 震退每秒减多少（旧 424）
const SPARK: Vector3 = Vector3(0.47, 1.30, 1.52)       ## 架住那一下两把刀在哪碰上：身前多远，最低多高、最高多高
const RIPOSTE: int = 27              ## 架住后这么多格里按 J 是反击（旧 0.45 秒）
const RIPOSTE_MULT: float = 1.5

const SHEATHE: int = 180             ## 周围没敌人在打，自己也没动过刀，过几格把刀收回背上
const SWAY_OUT: int = 8               ## 站着会轻轻晃。正晃到一边就走开，差的那一点用几格化掉
const SWAP: int = 10                 ## 刀一拿起来（或收好），左胳膊用几格换成拿着刀走（或空着手走）的样子

const PLUNGE: Vector2 = Vector2(1.75, 13.4167)   ## 断岳往前、往下多快（旧 60、460）
const RISE: float = 7.1458           ## 惊鸿把人挑起来多快（旧 245）
const HANG: int = 7                  ## 踏云砍中在空中顿几格（旧 0.12 秒）

const BUFFER_ACT: int = 9            ## 影穿、架刀提前按，记几格（旧 0.15 秒）
const BUFFER_SKILL: int = 15         ## 技能提前按（旧 0.25 秒）
const BUFFER_HIT: int = 12           ## 闪避、硬直里提前按 J（旧 0.2 秒）
const HURT_TICKS: int = 18           ## 挨打僵多久（旧 0.3 秒）
const SAFE_AFTER_HURT: int = 48      ## 挨打后多久不再挨（旧 0.8 秒）
const HURT_PUSH: float = 4.03        ## 挨打往后退的初速度，一共退 0.66 米（和旧版一样远）
const HURT_HOP: float = 3.5          ## 挨打身子往上颠一下的初速度（旧 120）

const STOP_CREEP: float = 0.35       ## 砍中顿住的那几格里，招式还走几成
const STOP_HEAVY: int = 1            ## 重刀多顿几格；暴击、砍死、打瘫也各多这么多
const STOP_MAX: int = 7
const STOP_PARRY: int = 5
const STOP_HURT: int = 5


## 死过 deaths 次，满血几滴。
static func blood(deaths: int) -> int:
	var out: int = HP
	for row: Array in SHELL:
		if deaths >= int(row[0]):
			out = int(row[1])
	return out
