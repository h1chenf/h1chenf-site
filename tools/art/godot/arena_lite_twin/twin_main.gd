extends "res://main.gd"
## 白蜡双拱大殿的试看：左右方向键走，镜头跟着人滑，最多滑到两头各 9 米；空格换光。
##   godot --path . twin.tscn                                            直接开（按住 Shift 走慢点）
##   godot --path . twin.tscn -- --shot 图.png [--fine] [--man 12.5]      人站在 x 米处出一张图，镜头照规矩跟过去；[--x -9] 镜头另外定
##       [--dusk 1 --edge 1.6 --side 1] 天光收掉多少、分界在哪、暗的在右边(1)还是左边(-1)   [--whole] 整间一起暗
##       [--pair -0.4,3.6] 两个影子的替身站在哪（stage/双影_比大小.glb，里头两件：黑影、白影）
##       [--nobody] 不要人   [--nomirror] 不要倒影   [--bare] 不要雾片和晕光，拿来和原版比   [--below] 把地底下那个镜头看到的也存一张

var hall: TwinHall
var man: Node3D
var _mood := 0        ## 空格换到哪一种光了
var _dusk := 0.0
var _side := 1.0
var _whole := 0.0


func _build() -> void:
	hall = TwinHall.new()
	arena = hall
	if _has("--nomirror"):
		hall.mirror_scale = 0.0
	elif _arg("--mirror"):
		hall.mirror_scale = float(_arg("--mirror"))
	add_child(hall)
	hall.open("res://stage", _arg("--model", _model()))
	cam = Camera3D.new()
	add_child(cam)
	var world := WorldEnvironment.new()
	world.environment = _look()
	add_child(world)
	if not _has("--nobody") and ResourceLoader.exists("res://stage/主角_比大小.glb"):
		man = (load("res://stage/主角_比大小.glb") as PackedScene).instantiate()
		add_child(man)
		man.position.x = float(_arg("--man", "-2.6"))
		var ink := StandardMaterial3D.new()        # 纯黑；人和怪的灯以后另外打
		ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		ink.albedo_color = Color(0.0039, 0.0039, 0.0039).linear_to_srgb()
		for n: MeshInstance3D in man.find_children("*", "MeshInstance3D", true, false):
			n.material_override = ink
	if _arg("--pair"):
		_pair(_arg("--pair").split_floats(","))
	if _has("--bare"):
		for n: MeshInstance3D in hall.find_children("*", "MeshInstance3D", true, false):
			n.visible = not hall.view["air"].has(n.mesh.surface_get_material(0).resource_name)
	if _arg("--dusk"):
		hall.lights(float(_arg("--dusk")), float(_arg("--edge", "0")), float(_arg("--side", "1")), 1.0 if _has("--whole") else 0.0)
	_stand()
	if _free():
		get_window().mode = Window.MODE_FULLSCREEN
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		_hint("← →  走        空格  换光：全亮、右边暗、左边暗、全暗        Shift  慢走        Esc  关" if hall.night else "← →  走        Shift  慢走        Esc  关")


func _model() -> String:
	return "白蜡双拱大殿_轻量.glb"


## 两个影子的替身，只拿来看站在殿里清不清楚
func _pair(at: PackedFloat64Array) -> void:
	var two := (load("res://stage/双影_比大小.glb") as PackedScene).instantiate()
	add_child(two)
	for i in 2:
		var n: MeshInstance3D = two.find_child(["黑影", "白影"][i])
		var skin := StandardMaterial3D.new()
		skin.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		skin.albedo_color = [Color(0.13, 0.13, 0.137), Color(0.85, 0.85, 0.843)][i]
		n.material_override = skin
		n.position = Vector3(at[i], 0, 0)
		n.rotation.y = PI
		hall.shade(i + 1, n.position, 2.2)


func _stand() -> void:
	var x := man.position.x if man and _has("--man") else 0.0
	if man:
		hall.shade(0, man.position)
	TwinHall.frame(cam, float(_arg("--x", str(x))))


func _shoot(path: String) -> void:
	super(path)
	if _has("--below"):        # 顺手把地底下那个镜头看到的也存一张，查倒影用
		(hall.get_node("倒影") as SubViewport).get_texture().get_image().save_png(path.get_basename() + "_倒影.png")


func _process(dt: float) -> void:
	if man == null or not _free():
		return
	if Input.is_action_just_pressed("ui_select"):
		_mood = (_mood + 1) % 4
	_dusk = move_toward(_dusk, 0.0 if _mood == 0 else 1.0, dt / TwinHall.SWAP)
	_side = move_toward(_side, -1.0 if _mood == 2 else 1.0, dt * 2.0 / TwinHall.SWAP)
	_whole = move_toward(_whole, 1.0 if _mood == 3 else 0.0, dt / TwinHall.SWAP)
	hall.lights(_dusk, cam.position.x, _side, _whole)
	var dir := Input.get_axis("ui_left", "ui_right")
	if dir != 0.0:
		man.position.x = clampf(man.position.x + dir * dt * (PACE * 0.4 if Input.is_key_pressed(KEY_SHIFT) else PACE), -TwinHall.WALK, TwinHall.WALK)
		man.rotation.y = 0.0 if dir > 0.0 else PI
		hall.shade(0, man.position)
	TwinHall.frame(cam, lerpf(cam.position.x, clampf(man.position.x, -TwinHall.PAN, TwinHall.PAN), 1.0 - exp(-dt * 6.0)))


## 晕光只给烛火和天窗，白墙白蜡不晕
func _look() -> Environment:
	var e := super()
	e.glow_intensity = 0.25
	e.glow_hdr_threshold = 0.96
	if _has("--bare"):
		e.glow_enabled = false
	return e
