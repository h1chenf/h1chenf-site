extends RefCounted
## 招里的动静，一招一小段录下来：真工程、真动作、真声音。录像录音都是引擎自己录的（--write-movie），画面和声音一格不差。雨调到没有，另外叠。
##   xvfb-run … godot --path taper --rendering-driver opengl3 --resolution 1280x720 --fixed-fps 30 --write-movie /…/片.avi -- --script=/…/录招.gd --log=/…/片.json --deaths=9 --do=chansi,fanyao --at=village:60
const Post: GDScript = preload("res://foes/post.gd")
const BEFORE: int = 24
const AFTER: int = 48
## 木桩站在他前头多远：砍得到、线穿得到、撞得到。没写的 1.5 米
const AWAY: Dictionary[String, float] = {"chansi": 2.3, "fanyao": 3.1, "chuanzhen": 2.3, "huifeng": 2.1, "liebei": 2.6, "yishan": 3.4, "feisuo": 3.4, "huizhen": 1.15, "duanyue": 2.0, "slashes": 1.9}          # 量多远.gd 量的：每一下都砍得到的最远处
var m: Node3D
var h: CharacterBody3D
var n: int = 0
var log_: Array = []
var foe: Node3D


func wait(k: int) -> void:
	for i: int in k:
		await m.get_tree().physics_frame
		n += 1
		for e: String in m.sound.heard:
			log_.append([n, e])
		m.sound.heard.clear()


func done() -> void:
	var i: int = 0
	while not h.mv.is_empty() and i < 400:
		await wait(1)
		i += 1


func run(main: Node3D) -> void:
	m = main
	h = m.hero
	var a: Dictionary = m.args
	m.slow_ok = false
	m.picks.keep = false
	m.hud.help = false
	m.hud.modulate.a = 0.0
	h.pad.ghost = true
	seed(int(a.get("seed", "3")))
	m.sound.set_loud(10, int(a.get("rain", "0")))
	m.set_deaths(int(a.get("deaths", "9")))
	var at: PackedStringArray = a.get("at", "village:60").split(":")
	m.enter_room(at[0])
	m.cam.force = int(a.get("cam", "1"))
	var x: float = float(at[1])
	for id: String in a["do"].split(","):
		await one(id, x)
	log_.append([n, "# 完"])
	var f: FileAccess = FileAccess.open(a["log"], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	m.get_tree().quit()


func one(id: String, x: float) -> void:
	for f: Node3D in m.foes():
		f.free()
	h.reset(Vector2(x, m.room.height(x)))
	if id != "wake":
		h.blade.hold(true)
		h.blade.swap = 1.0
		foe = Post.new()
		foe.player = h
		foe.position = Vector3(x + AWAY.get(id, 1.5), m.room.height(x + AWAY.get(id, 1.5)), 0.0)
		m.room.add_child(foe)
	m.cam.snap()
	log_.append([n, "# " + id])
	await wait(BEFORE)
	log_.append([n, "> " + id])
	match id:
		"wake":
			h.wake()
			await wait(100)
		"slashes":
			for i: int in 3:
				h.pad.press("attack")
				await wait(26)
			await done()
		"duanyue":
			h.pad.press("jump")
			await wait(15)
			h.pad.fake["down"] = true
			h.pad.press("attack")
			await wait(4)
			h.pad.fake["down"] = false
			await done()
		"huizhen":
			foe.poke(h.position.x)
			await wait(16)
			h.pad.press(id)
			await wait(4)
			await done()
		_:
			h.pad.press(id)
			await wait(4)
			await done()
	await wait(AFTER)
