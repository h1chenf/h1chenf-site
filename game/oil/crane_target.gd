extends Node2D
## 濡墨鹤在像素世界里站的那一块（12-17）：油画房间（oil_room.gd）的鹤是画出来的，主角的刀判定还在像素世界里算，
## 所以在鹤脚下放这么一个“挨刀的身子”，进 enemy 组，player.gd 的挥刀判定照常打得到它。
## 现在只会挨刀（发 hit，让画面里的鹤抖一下）：没有血、不会死、不出招。主角走不过去，是 rooms.gd 里房间右头那道墙挡着。

signal hit

const HALF_W: float = 12.0        # 鹤的身子和腿（像素世界，34.29px = 1 米）
const HEIGHT: float = 105.0       # 鹤高约 3 米

var hits: int = 0                 # 自检用


func _ready() -> void:
	add_to_group("enemy")


func is_hittable() -> bool:
	return true


func is_combat() -> bool:
	return false


func is_dead() -> bool:
	return false


## 世界坐标（和 player.gd 的 attack_rect 一样：房间在原点，position 就是世界坐标）
func hurt_rect() -> Rect2:
	return Rect2(position.x - HALF_W, position.y - HEIGHT, HALF_W * 2.0, HEIGHT)


func active_attacks() -> Array:
	return []


func take_hit(_dmg: float, _dir: int, _crit: bool) -> void:
	hits += 1
	hit.emit()
