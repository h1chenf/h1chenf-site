extends SceneTree
## 云端调刀痕用：不跑整个游戏，拿一张游戏截图当背景，放上主角那一帧和刀痕，逐帧存图。
##   godot --fixed-fps 60 --path <工程> -s /home/user/game_dev/lab/wake_lab.gd -- <招> <pixel|oil> <输出目录> [背景图] [x] [y] [帧数] [k=v ...]

const BladeWake: GDScript = preload("res://blade_wake.gd")

class Fake extends Node2D:
	var wakes: Array[Dictionary] = []

var vp: SubViewport
var fake: Fake
var wake: Node2D
var out: String
var frames: int = 26
var n: int = -3
var move: String
var busy: bool = false


func _initialize() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	move = a[0]
	var oil: bool = a[1] == "oil"
	out = a[2]
	var bg_path: String = a[3] if a.size() > 3 else ""
	var x: float = float(a[4]) if a.size() > 4 else (480.0 if oil else 250.0)
	var y: float = float(a[5]) if a.size() > 5 else (922.0 if oil else 300.0)
	if a.size() > 6:
		frames = int(a[6])
	DirAccess.make_dir_recursive_absolute(out)
	vp = SubViewport.new()
	vp.size = Vector2i(1920, 1080) if oil else Vector2i(640, 360)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR if oil else Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	vp.snap_2d_transforms_to_pixel = not oil
	root.add_child(vp)
	var bg: Sprite2D = Sprite2D.new()
	bg.centered = false
	bg.texture = ImageTexture.create_from_image(Image.load_from_file(bg_path))
	vp.add_child(bg)
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://hero/hero_sprites.json"))
	var an: Dictionary = meta["anims"][move]
	var table: Dictionary = an["wake"]
	var fkey: String = a[7] if a.size() > 7 and a[7].is_valid_int() else String(table.keys()[0])
	var f: int = int(fkey)
	var unit: float = 5.83 if oil else 1.0
	# 主角那一帧
	var hero: Sprite2D = Sprite2D.new()
	hero.centered = false
	hero.region_enabled = true
	if oil:
		var hm: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://oil/art/hero/hero.json"))
		var ha: Dictionary = hm["anims"][move]
		hero.texture = ImageTexture.create_from_image(Image.load_from_file("res://oil/art/hero/%s.png" % move))
		var fw: float = ha["frame_w"]
		var fh: float = ha["frame_h"]
		var cols: int = ha["cols"]
		hero.region_rect = Rect2((f % cols) * fw, (f / cols) * fh, fw, fh)
		hero.offset = -Vector2(ha["origin"][0], ha["origin"][1])
		var s: float = unit * 34.285714 / float(hm["px_per_m"])
		hero.scale = Vector2(s, s)
		hero.modulate = Color(0.06, 0.06, 0.07)
	else:
		hero.texture = ImageTexture.create_from_image(Image.load_from_file("res://hero/hero_color.png"))
		hero.region_rect = Rect2(f * float(an["frame_w"]), float(an["row_y"]), float(an["frame_w"]), float(an["frame_h"]))
		hero.offset = -Vector2(an["origin"][0], an["origin"][1])
	hero.position = Vector2(x, y)
	vp.add_child(hero)
	fake = Fake.new()
	vp.add_child(fake)
	wake = BladeWake.new()
	wake.player = fake
	wake.pixel = not oil
	wake.unit = unit
	if oil:
		wake.amp_px = 1.5
		wake.sheen = 0.05
	for kv: String in a.slice(7):
		if kv.contains("="):
			var p: PackedStringArray = kv.split("=")
			wake.set(p[0], float(p[1]))
	vp.add_child(wake)
	fake.wakes.append({"id": 1, "move": move, "frame": f, "pos": Vector2(x, y), "face": 1, "age": 0.0, "gain": 1.0,
		"ribbons": table[fkey], "follow": false})
	vp.move_child(hero, -1)                 # 同游戏里：主角盖在刀痕上面


func _process(_d: float) -> bool:
	if busy:
		return false
	busy = true
	_shot()
	return false


func _shot() -> void:
	# n < 0：先空转几帧；n = 0：没有刀痕的底图；之后每帧 age 加 1/60
	if n == 0:
		wake.on = false
	elif n > 0:
		wake.on = true
		fake.wakes[0]["age"] = float(n - 1) / 60.0
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	if n >= 0:
		vp.get_texture().get_image().save_png("%s/%s_%02d.png" % [out, move, n])
	n += 1
	if n > frames:
		quit(0)
	busy = false
