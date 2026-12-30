extends RefCounted
## 能点的油灯。名字记在存档里，定了别改；room 是哪间房，x 是灯笼正中在地图上的左右，say 是选档那页怎么叫它。
## 灯杆、灯笼本身在地图的网格里（tools/taper/world/props.py 的 lamp），加一盏：那边摆好出一遍，这里写一行。没写在这里的灯一直亮着，点不了。

const ALL: Dictionary[String, Dictionary] = {
	"yakou": {"room": "village", "x": 107.0, "say": "崖边路"},
	"yajiao": {"room": "cliff", "x": 149.5, "say": "崖脚"},
}
const HOME: String = "shop"          ## 一盏都没点过，从哪间房的 spawn 醒
const HOME_SAY: String = "修锁铺"
const REACH: float = 4.0             ## 离灯多近按得到。站得远的自己走过去点。写着“点灯”的地方都得按得动（ui/teach.gd 的 NEAR）
const TASSEL: float = -0.42          ## 伸手碰的是灯笼底下那根穗子：比灯笼正中低这么多
const STAND: float = 0.7             ## 醒来站在灯右边这么远，脸朝右
