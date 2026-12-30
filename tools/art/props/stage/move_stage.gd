extends "res://dry_stage.gd"
## 看会动的家什用的看样台：别的跟 dry_stage.gd 一样，多认几种件。
##   items：{"rest": true, "at": 架子当中的地上, "models": 文件夹, "tex": 文件夹}（只有毯子；架子照平常的件另写）
##   shots："beat" 停在一圈里的哪一格（跟布共用）

const Rest: GDScript = preload("res://rest.gd")


func _put(it: Dictionary) -> void:
	if not it.has("rest"):
		super._put(it)
		return
	var d: Node3D = Rest.new()
	var tex: String = it["tex"]
	d.build(func(n: String) -> Node: return _glb(str(it["models"]).path_join(n + ".glb")),
		func(n: String, nor: bool) -> Texture2D: return _tex((str(it.get("lib_tex", tex)) if n == "zc_dry_weave" else tex).path_join(n + ".png"), nor),
		func(n: String) -> Texture2D: return ResourceLoader.load(str(it["models"]).path_join(n + ".res")))
	var at: Array = it["at"]
	d.position = Vector3(at[0], at[1], at[2])
	add_child(d)
	hung.append(d)
