extends Node3D
## 敌人的底子。主角、脑子、镜头、练功房只认这里写的这几样；新敌人 extends 这个文件，把要改的写一遍：
##   hurts()      砍得到的几块，名字 → 框。写在前面的先算，一刀只算一块。空的 = 这会儿砍不到
##   attacks()    这一格正在打人的框：{id, rect, dmg, heavy, from_x}。同一个 id 只打中一次（自己这边不重就行），heavy = 架不住
##   wounded(hit) 挨了一刀，自己那边怎么办：掉血、换动作
##   on_parried() 被架住了　on_dodged() 被擦着刀躲开了
##   live(rate)   走一格。砍中的停顿里 rate 不到 1，慢慢往前蹭，不定住
##   moment()     这会儿镜头该不该推近、拉远（名字见 camera/follow_cam.gd 的 MOMENTS），平时是空的
##   turns()      血剩几成的时候换打法，屏幕底下那排针脚在这儿打叉（ui/stitches.gd）。从头到尾一个打法的不用写
##   bar()        练功房里排成一条的那段动作，见 lab/lab.gd
##   cue()        这会儿在哪段动作的第几格，声音照着表响，见 core/sound.gd 的 follow
## 刀砍在它架起来的刃上：wounded 里把 hit["dmg"] 清零、写上 hit["warded"] = true，主角和画面就当磕了一下，不溅墨。

const Body: GDScript = preload("res://foes/body.gd")
const Tiers: GDScript = preload("res://foes/tiers.gd")
const Nums: GDScript = preload("res://hero/nums.gd")

signal fell                          ## 倒下，没了
signal noted(what: String)           ## 想记一笔的事：core/picks.gd 数次数，写进给用户看的文本

var player: CharacterBody3D          ## 主角。放敌人的时候 main 给
var ground_y: float = 0.0
var facing: int = -1
var full: float = 1.0                ## 满血多少
var hp: float = 1.0
var body: Body                       ## 挨打的身体；木桩没有
var slow: Array = [0.5, 13]          ## 精英、BOSS 被砍死、打瘫那一下的慢镜：放到几成快、慢几个物理帧


func _init() -> void:
	add_to_group("foe")


func hurts() -> Dictionary[String, Rect2]:
	return {}


func attacks() -> Array[Dictionary]:
	return []


func wounded(_hit: Dictionary) -> void:
	pass


func on_parried() -> void:
	pass


func on_dodged() -> void:
	pass


func live(_rate: float) -> void:
	pass


func moment() -> String:
	return ""


func turns() -> PackedFloat32Array:
	return []


## 慢镜：上一格到这一格之间，走了几成。要慢着给人看的敌人才写。
func between(_k: float) -> void:
	pass


func bar() -> Dictionary:
	return {}


## who 表里哪一张、clip 哪一段、t 第几格、n 一共几格，没放完就换了算被打断（0 = 长短没个准，换了不算）。空的 = 没有声音。
func cue() -> Dictionary:
	return {}


## 按 E 叫它动一下，只有木桩理。
func poke(_hero_x: float) -> void:
	pass


func dead() -> bool:
	return hp <= 0.0


## 正打着：醒了，还没倒。
func fighting() -> bool:
	return false


func step() -> void:
	live(Nums.STOP_CREEP if body != null and body.tick() else 1.0)


## 挨了一刀，主角砍中的那一格叫。hit：dmg 伤害、heavy 重刀、kind 轻重挑拽、crit 暴击、dir 往哪边打、at 砍在哪、part 砍中哪一块、
## stop 主角顿几格、push 力道几米（-1 = 这一招没写）；拽的还有 far，往回飞多远。
## 打完在里头写上 kill 砍死了、broke 打瘫了，主角和镜头要看。
func take_hit(hit: Dictionary) -> void:
	var was_dead: bool = dead()
	var stood: bool = body != null and body.broken <= 0.0
	if body != null:
		hit["dmg"] = float(hit["dmg"]) * body.hurts_more(full)
	wounded(hit)
	hit["kill"] = dead() and not was_dead
	hit["broke"] = stood and body.broken > 0.0 and not hit["kill"]
	if body == null:
		return
	var flies: bool = not body.big() and (body.airborne() or hit["kill"])
	var amp: float = 0.10 if hit["kill"] or hit["broke"] else (0.07 if hit["heavy"] else 0.035)
	body.freeze(minf(hit["stop"], Tiers.STOP_FLY if flies else Tiers.STOP_STAY), amp * (0.7 if body.big() else 1.0))
