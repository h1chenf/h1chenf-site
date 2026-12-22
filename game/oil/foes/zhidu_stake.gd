extends Node2D
## 滞渡二阶段钉在石板缝里的断桩：单独挨刀（3 刀砍断 → 缆绳断，船侧翻）。
## 只管判定（和 player.gd 的敌人接口一样：hurt_rect / is_hittable / take_hit / active_attacks）；
## 画面在 zhidu_extra.gd 里跟船一起画。

const PX_PER_M: float = 34.285714

var boat: Node2D = null
var px: float = 0.0              # 桩脚（像素世界 x）
var ground_y: float = 330.0
var hp: int = 3
var cut: bool = false            # 砍断了（或者船死了）
var flash: float = 0.0
var wobble: float = 0.0


func _ready() -> void:
	add_to_group("enemy")


func _physics_process(delta: float) -> void:
	flash = maxf(flash - delta, 0.0)
	wobble = maxf(wobble - delta * 3.0, 0.0)


func is_dead() -> bool:
	return cut


func is_combat() -> bool:
	return false


func is_hittable() -> bool:
	return not cut and boat != null and int(boat.get("phase")) == 2 and not bool(boat.call("is_dead"))


func hurt_rect() -> Rect2:
	## 桩露在地面上那一截：约 0.5 米宽 × 1.1 米高（桩头斜着，往船那边偏一点）
	var w: float = 0.5 * PX_PER_M
	var h: float = 1.1 * PX_PER_M
	return Rect2(px - w * 0.5, ground_y - h, w, h)


func take_hit(_dmg: float, dir: int, _crit: bool) -> void:
	if cut:
		return
	hp -= 1
	flash = 0.09
	wobble = 1.0
	if boat != null:
		boat.call("stake_hit", dir)
	if hp <= 0:
		cut = true
		if boat != null:
			boat.call("cut_rope")


func active_attacks() -> Array:
	return []


func on_parried(_by: Node) -> void:
	pass


func on_perfect_dodged() -> void:
	pass
