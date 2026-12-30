extends "res://main.gd"
## 看布用的看样台：别的跟 main.gd 一样，多认一种件。
##   items：{"dry": true, "at": 左边那根桩的脚, "models": 文件夹, "tex": 文件夹}（只有布、绳、夹子；木桩照平常的件另写）
##   shots："beat"：停在一圈里的哪一格（0 = 没风，不写就是 0；-1 = 照常动）；"glow"：布透过来的光乘几

const Dry: GDScript = preload("res://dry.gd")
var hung: Array[Node3D] = []


func _put(it: Dictionary) -> void:
	if not it.has("dry"):
		super._put(it)
		return
	var d: Node3D = Dry.new()
	var tex: String = it["tex"]
	d.build(func(n: String) -> Node: return _glb(str(it["models"]).path_join(n + ".glb")),
		func(n: String, nor: bool) -> Texture2D: return _tex(tex.path_join(n + ".png"), nor),
		func(n: String) -> Texture2D: return ResourceLoader.load(str(it["models"]).path_join(n + ".res")))
	var at: Array = it["at"]
	d.position = Vector3(at[0], at[1], at[2])
	add_child(d)
	hung.append(d)


func _aim(s: Dictionary) -> void:
	for d: Node3D in hung:
		d.hold(float(s.get("beat", 0.0)))
		d.glow(float(s.get("glow", 1.0)))
	super._aim(s)
