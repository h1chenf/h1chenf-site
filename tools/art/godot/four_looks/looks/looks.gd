class_name Looks
extends RefCounted
## 有哪几种画面。加一种候选就在 ALL 里加一条，别处不用改：
##   name   屏幕角上写的名字
##   mats   料子 → looks/ 里哪个 shader；"贴图" 管四张大贴图，没写的料子这种画面里不画
##   pens   data/ 里的哪一份笔画（没有就不写）
##   size   画面固定渲多高，再放大到窗口（像素画法用；不写就跟窗口一样大）
##   parked 停下的，不进按键切换；--look 名字 还能点名打开

const ALL: Array[Dictionary] = [
	{name = "打了光的 3D", mats = {贴图 = "baked", 线 = "thread", 雾片 = "air", 火 = "flame", 玻璃 = "glass"}},
	{name = "炭笔白粉", mats = {火 = "flame"}, pens = "stage_3", parked = true},
	{name = "刮蜡收色", mats = {火 = "flame"}, pens = "stage_4", parked = true},
]


static func live() -> Array[Dictionary]:
	return ALL.filter(func(l: Dictionary) -> bool: return not l.get("parked", false))


static func named(n: String) -> Dictionary:
	for l in ALL:
		if l.name == n:
			return l
	return {}
