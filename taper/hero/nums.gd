extends RefCounted
## 主角的手感数，从旧试玩版照抄，换成了米和秒（旧版 60 像素 = 1.75 米）。改手感只改这里。

const WALK: float = 1.9833           ## 走，米每秒（旧 68）
const RUN: float = 4.375             ## 跑（旧 150）
const GRAVITY: float = 28.5833       ## 往下拉多快（旧 980）
const FALL_MAX: float = 15.1667      ## 掉得最快（旧 520）
const JUMP: float = 9.9167           ## 起跳那一下往上多快（旧 340），能跳 1.72 米高
const COYOTE: float = 0.09           ## 走出台子边还能跳的时间
const JUMP_BUFFER: float = 0.1       ## 落地前提前按跳，记多久
const DOUBLE_TAP: float = 0.28       ## 连按两下方向算跑

const BODY: Vector2 = Vector2(0.35, 1.575)       ## 身子的碰撞框，宽和高（旧 12×54）
