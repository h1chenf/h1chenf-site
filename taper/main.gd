extends Node3D
## 入口：搭房间、放人、架镜头，每一格按固定顺序走一遍。
##
## 命令行（写在 -- 后面）：
##   --room=<名字>       直接进 rooms/<名字>/ 那一间，不写就是灰模房
##   --selftest[=a,b]    自检，跑完自己退出；写了名字就只跑那几条
##   --shot=<路径.png>   走一秒，截一张图，退出（要能渲染，不能用 --headless）

const Keys: GDScript = preload("res://core/keys.gd")
const Hero: GDScript = preload("res://hero/hero.gd")
const FollowCam: GDScript = preload("res://camera/follow_cam.gd")

var room: Node3D
var hero: CharacterBody3D
var cam: Camera3D
var args: Dictionary[String, String] = {}


func _ready() -> void:
	Keys.install()
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	hero = Hero.new()
	cam = FollowCam.new()
	add_child(hero)
	add_child(cam)
	cam.current = true
	enter_room(args.get("room", "grey"))
	if args.has("selftest"):
		var t: Node = (load("res://test/selftest.gd") as GDScript).new()
		t.main = self
		add_child(t)
	elif args.has("shot"):
		_shot(args["shot"])


func enter_room(id: String) -> void:
	if room != null:
		remove_child(room)
		room.queue_free()
	room = (load("res://rooms/%s/%s_room.gd" % [id, id]) as GDScript).new()
	add_child(room)
	room.build()
	hero.position = Vector3(room.spawn.x, room.spawn.y, 0.0)
	hero.velocity = Vector3.ZERO
	cam.target = hero
	cam.room = room
	cam.snap()


func _physics_process(delta: float) -> void:
	hero.step(delta)
	cam.step(delta)


func _unhandled_key_input(e: InputEvent) -> void:
	var k: InputEventKey = e as InputEventKey
	if k.pressed and not k.echo and k.keycode == KEY_F1:
		cam.pick_size(cam.size_index + 1)


func _shot(path: String) -> void:
	for i: int in 60:
		await get_tree().physics_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
	get_tree().quit()
