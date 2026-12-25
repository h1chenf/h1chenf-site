extends RefCounted
## 尺寸和时间的口径，全工程只有这一份。
##
## 世界用米和秒。X 往右，Y 往上，Z 朝着看的人；打斗都在 Z = 0 这个面上。
## 动作按“格”算，一格 1/60 秒。旧试玩版里 60 像素 = 1.75 米。

const TICK: float = 1.0 / 60.0
const HERO_HEIGHT: float = 1.75
## 旧版 1 像素是多少米。搬旧数的时候用，新写的东西直接写米。
const OLD_PX: float = 1.75 / 60.0
