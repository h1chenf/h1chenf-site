extends RefCounted
## 记性：这一场里，主角最近几回是怎么应付她的刀的。脑子照它“换题”：同一个办法用多了，她就挑专治这个办法的招。
## 每次重打都是一个新的脑子，记性从空的开始；每一幕要不要忘，由那一幕的旋钮 forget 定。
##
## 记的是看得见的结果，不是按键：
##   parry    架住了          through  影穿到她背后去了        away  影穿闪开了（没到背后）
##   jump     跳起来躲过去了
## 挨了刀不记：那不是他选的办法，记进来只会把几成几成冲淡。
## 身子（BOSS 自己的脚本）看见了就叫 mind.saw("parry", 这一刀的记号)。同一个记号只记一回。

var size: int = 6                            # 只记最近几回；0 = 不记
var need: int = 3                            # 攒够几回才算数
var seen: Array[String] = []                 # 新的在后
var _noted: String = ""


func saw(what: String, key: String = "") -> void:
	if size <= 0:
		return
	if key != "" and key == _noted:
		return
	_noted = key
	seen.append(what)
	while seen.size() > size:
		seen.pop_front()


## 最近这几回里，他有几成是这么应付的。不够 need 回，一律算 0。
func likes(what: String) -> float:
	if size <= 0 or seen.size() < need:
		return 0.0
	var n: int = 0
	for q: String in seen:
		if q == what:
			n += 1
	return float(n) / float(seen.size())


func forget() -> void:
	seen.clear()
	_noted = ""
