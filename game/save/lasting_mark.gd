extends RefCounted
## 收针的永久印记（12-24 只留接口）：记在三个存档槽位以外，删档清不掉。给收针以后重开进假开局、入火世界尽头分哪种样子用。
## 收针怎么触发还没定（docs/05 J-5），所以现在没有地方会写它，也不往电脑上存任何东西：查，永远是没有；写，只在这次开着的游戏里算数。
## 以后接上真的存盘，只改这一个文件，用它的地方不用动。

static var _marked: bool = false


static func has() -> bool:
	return _marked


static func leave() -> void:
	_marked = true


## 隐藏 BOSS 打赢以后清掉；试玩时也用它手动清。
static func clear() -> void:
	_marked = false
