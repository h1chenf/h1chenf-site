extends RefCounted
## 12-16 分段：像《空洞骑士》那样，世界切成一个个房间，一个房间一个场景（rooms/<房间>.tscn，根节点是 room.gd）。
## 走到出口：黑一下 → 换房间 → 亮起来。同一时间内存里只有一个房间的近景、碰撞和敌人。
##
## 房间都用同一套世界坐标（level.gd 那套，34px ≈ 1 米），相邻两个房间在出入口那一小段重叠：
##   · 换房间时主角不用传送，原地接着走（黑场里保持原来的方向和跑/走）；
##   · 远景（backdrop.gd：天、云、喀斯特峰林、针塔）和雨不属于任何房间，按世界坐标卷动，
##     所以黑场前后山和塔在画面里的位置完全一样，换的只是近处；
##   · 镜头每个房间有自己的范围和高度，换房间时在黑场里直接跳到新房间的取景（不滑过去）。
##   · 主角（血、缝腕、朝向）不属于房间，一直在。敌人属于房间：出了房间再回来，落壁影回到墙上。
##
## 每个房间的字段：
##   x0 / x1        碰撞地面搭到哪；两头外侧各一道看不见的墙（防止黑场时走出去）
##   cam_min / cam_max   镜头左上角 x 的范围：镜头走到房间边就停，主角自己走出画面
##   cam_y          镜头高度：[基准, [x 起, x 止, 升降], ...]，按主角 x 平滑过渡
##   layers         用 level.gd LAYERS 里的哪几层；strips = 路面倒影 / 苔草檐灯 / 前景松枝那三张通长图要不要
##                  （level.gd 的 LAYERS 加了新层，要在这里分给它出现的房间；没分到任何房间的，自检会报出来）
##   exits          出口：主角往 dir 方向（1 右、-1 左）走过 x → 换到 to 房间
##   want           房间里要生的东西（现在只有落壁影）
## 灯（level.gd LAMPS）和地面折线（GROUND）按房间的 x 范围自动分，不用在这里写。

const START: String = "kaichang"
const RESPAWN_ROOM: String = "kaichang"      # 灰盒里死了从台阶口（Level.RESPAWN，崖边路上）重来 = 回到开场房间，再走下台阶进崖脚房间
const PREFETCH_DIST: float = 240.0           # 离出口这么近（约三分之一屏）就在后台先解下一个房间的图

const ROOMS: Dictionary = {
	"kaichang": {
		"name": "雨谷开场（灯芯家窗下 → 寄居巷 → 村落 → 寨门 → 崖边路 → 下崖台阶上半段）",
		"x0": 48.0, "x1": 3560.0,
		"cam_min": 37.0, "cam_max": 3160.0,
		# 寄居巷 0 → 村子 -40 → 崖边路 -80；下台阶时镜头不再跟下去，主角从画面下沿走出去
		"cam_y": [0.0, [1000.0, 1200.0, -40.0], [2710.0, 2910.0, -40.0]],
		"layers": ["alley_back", "road_back", "village_back", "hill_back", "alley_front", "village_front", "road_front", "village_over", "village_fg"],
		"strips": true,
		"exits": [{"x": 3420.0, "dir": 1, "to": "luobiying"}],     # 下到台阶中段，脚已经走出画面下沿
		"want": [],
	},
	"luobiying": {
		"name": "崖脚（下崖台阶 → 崖脚塌方 → 石崖 → 落壁影的残墙 → 空寨坡入口）",
		"x0": 3240.0, "x1": 4700.0,
		"cam_min": 3330.0, "cam_max": 4070.0,      # 镜头最左 = 台阶顶在画面左边上：台阶从左上角下来
		"cam_y": [30.0],                           # = 崖脚地面 330 - 崖边路 220 - 80，和原来下到崖脚后的镜头一样高
		"layers": ["road_back", "hill_back", "road_front"],
		"strips": true,
		"exits": [{"x": 3335.0, "dir": -1, "to": "kaichang"}],    # 走回台阶顶、从画面左边出去
		"want": ["luobiying"],
	},
}


static func scene_path(id: String) -> String:
	return "res://rooms/%s.tscn" % id


## 这个房间要用到的全部图（给 art_cache.gd 预读和清理用）。
static func art_of(id: String) -> PackedStringArray:
	var d: Dictionary = ROOMS[id]
	var names: PackedStringArray = PackedStringArray(d["layers"])
	if names.has("hill_back"):
		names.append("terrace")
	if bool(d.get("strips", false)):
		names.append_array(PackedStringArray(["paving", "trim", "canopy"]))
	return names
