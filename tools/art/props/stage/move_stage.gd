extends "res://dry_stage.gd"
## 看会动的家什用的看样台：别的跟 dry_stage.gd 一样，多认几种件，都是拿它们自己的脚本装的，跟进游戏一个样。
##   items：{"live": "rest"（蒙着毯子的背架）、"leak"（接漏的一溜）、"wheel"（石轮）、"hung"（挂在崖外的箱子）, "at": 原点, "models": 文件夹, "tex": 文件夹, "lib_tex": 资产库的贴图, "wet": 淋湿几成}
##   shots："beat" 停在哪一刻：毯子是一圈里的第几格，水滴是松手以后第几秒，石轮是曲柄转到几弧度，箱子是第几秒。几样一屏的写成 {"rest": 52, "leak": 0.4}；不写就是各自歇着的样子
##          "roof"：水从多高掉下来

const LIVE: Dictionary = {"rest": preload("res://rest.gd"), "leak": preload("res://leak.gd"), "wheel": preload("res://wheel.gd"), "hung": preload("res://hung.gd")}
const CALM: Dictionary = {"rest": 0.0, "leak": 0.62, "wheel": 0.90, "hung": 3.0}
var live: Dictionary[Node3D, String] = {}


func _put(it: Dictionary) -> void:
	if not it.has("live"):
		super._put(it)
		return
	var kind: String = it["live"]
	var d: Node3D = LIVE[kind].new()
	var tex: String = it["tex"]
	var dir: String = it["models"]
	var one: Callable = func(n: String) -> Node3D: return _one(it, dir.path_join(n + ".glb"))
	if kind == "rest":
		d.build(func(n: String) -> Node: return _glb(dir.path_join(n + ".glb")),
			func(n: String, nor: bool) -> Texture2D: return _tex((str(it.get("lib_tex", tex)) if n == "zc_dry_weave" else tex).path_join(n + ".png"), nor),
			func(n: String) -> Texture2D: return ResourceLoader.load(dir.path_join(n + ".res")))
		d.add_child(one.call("zc_pack_rest"))
	else:
		d.build(one)
	if it.has("roof"):
		d.roof = float(it["roof"])
	var at: Array = it["at"]
	d.position = Vector3(at[0], at[1], at[2])
	add_child(d)
	live[d] = kind


func _one(it: Dictionary, glb: String) -> Node3D:      # 借 main.gd 摆一件、穿好料子，再摘下来交给脚本
	var n: int = get_child_count()
	super._put({"glb": glb, "tex": it["tex"], "wet": it.get("wet", 0.5), "damp": 1})
	var c: Node3D = get_child(n)
	remove_child(c)
	return c


func _aim(s: Dictionary) -> void:
	for d: Node3D in live:
		var beat: Variant = s.get("beat", CALM)
		d.hold(float(beat.get(live[d], CALM[live[d]])) if beat is Dictionary else float(beat))
	super._aim(s)
