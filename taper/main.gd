extends Node3D
## 入口：搭房间、放人、架镜头。每一格按固定顺序走一遍：主角、敌人、墨点、镜头、练功房。
## 谁都不自己偷偷走，全由这里一格一格叫，练功房才能慢放和停住。
##
## 命令行（写在 -- 后面）：
##   --room=<名字>       直接进 rooms/<名字>/ 那一间，不写就是打鹤那间
##   --selftest[=a,b]    自检，跑完自己退出；写了名字就只跑那几条
##   --bench=<秒数>      假人和鹤一直打，量每帧要多久，写进 user://量帧.txt，退出（要能渲染）
##   --shot=<路径.png>   走一秒，截一张图，退出（要能渲染，不能用 --headless）
##   --script=<路径.gd>  跑一段脚本（func run(main)），云端拍图用

const Keys: GDScript = preload("res://core/keys.gd")
const Sound: GDScript = preload("res://core/sound.gd")
const Picks: GDScript = preload("res://core/picks.gd")
const Hero: GDScript = preload("res://hero/hero.gd")
const FollowCam: GDScript = preload("res://camera/follow_cam.gd")
const Ink: GDScript = preload("res://fx/ink.gd")
const Thread_: GDScript = preload("res://fx/thread.gd")
const Sweep: GDScript = preload("res://ui/sweep.gd")
const Hud: GDScript = preload("res://ui/hud.gd")
const Pause: GDScript = preload("res://ui/pause.gd")
const Lab: GDScript = preload("res://lab/lab.gd")
const ROOMS: PackedStringArray = ["crane", "tailor", "grey", "village"]           ## Esc 那一页上能直接去的

const GRAZED: Array = [0.3, 21]      ## 慢镜：擦着刀躲开，放到几成快、慢几个物理帧
## 倒下以后：碎开给人看、暗下去、黑着（这时候重新摆好）、亮起来，各几格
const DIE: PackedInt32Array = [19, 11, 4, 22]
## 走到头换一间：暗下去、黑着、亮起来，各几格。快慢照旧试玩版，用户认过的
const DOOR: PackedInt32Array = [15, 3, 18]
const LOST: float = 12.0             ## 掉到最低那块地底下这么多米，就是漏出去了，摆回进门的地方
const LATE: float = 1.5              ## 直接切的口子，走过去这么多米还没踩下来一脚（影穿、挥着刀冲过去的），就不等了

var room: Node3D
var room_id: String = ""
var hero: CharacterBody3D
var cam: Camera3D
var ink: Ink
var thread: Thread_
var hud: Hud
var pause: Pause
var lab: Lab
var sound: Sound
var picks: Picks = Picks.new()
var slow_ok: bool = true             ## 自检里关掉慢镜，一个物理帧就是一格
var won: int = -1                    ## 这一场打赢以后过了几格，-1 = 还没赢
var tally: Dictionary[String, int] = {}          ## 这一场：ticks 打了几格、hurt 挨了几下
var deaths: int = 0                  ## 这回打开以后倒下过几次，血条跟着变长；按 Z 重来不算。存档还没搬，关了就从头数
var _black: ColorRect
var _fall: int = -1                  # 倒下以后走到第几格，-1 = 没倒
var _door: int = -1                  # 换房间走到第几格，-1 = 没在换
var _way: Dictionary = {}            # 正要走的那个口子
var _beaten: Dictionary[String, bool] = {}       # 哪几间的对手打赢过了，走回去它不再站起来；按 Z 能再打
var _slow: int = 0                   # 慢镜还有几个物理帧
var _slow_rate: float = 1.0
var _sweep: Sweep                    # 口子上写了 "sweep" 的，不黑一下，是一块黑石头扫过去
var _wait: int = 0                   # 换房间那一格机器要愣一下，等到第几帧再接着走
var _sole: float = NAN               # 上一格他踩着地的那只脚在身前多远
var _part: float = 0.0               # 慢镜里，这一格放到几成
var _script: RefCounted              # 留着，不然跑到一半就没了
var args: Dictionary[String, String] = {}


func _ready() -> void:
	Keys.install()
	get_tree().auto_accept_quit = true
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var alone: bool = args.has("selftest") or args.has("shot") or args.has("script") or args.has("bench")
	hero = Hero.new()
	cam = FollowCam.new()
	ink = Ink.new()
	thread = Thread_.new()
	thread.hero = hero
	sound = Sound.new()
	sound.add_to_group("sound")
	for n: Node in [hero, cam, ink, thread, sound]:
		add_child(n)
	cam.current = true
	cam.add_to_group("cam")
	cam.target = hero
	hero.swung.connect(func(id: String) -> void: picks.add("出招" + id))
	hero.struck.connect(_on_struck)
	hero.parried.connect(_on_parried)
	hero.was_hit.connect(_on_hurt)
	hero.grazed.connect(func() -> void: slow(GRAZED[0], GRAZED[1]))
	hero.died.connect(_on_died)
	_build_ui()
	picks.keep = not alone
	picks.load_kept(self)
	enter_room(args.get("room", "grey" if args.has("selftest") else ROOMS[0]))
	if args.has("selftest"):
		sound.on = false
		slow_ok = false
		var t: Node = (load("res://test/selftest.gd") as GDScript).new()
		t.main = self
		add_child(t)
	elif args.has("bench"):
		_script = (load("res://test/bench.gd") as GDScript).new()
		_script.run(self)
	elif args.has("shot"):
		_shot(args["shot"])
	elif args.has("script"):
		_script = (load(args["script"]) as GDScript).new()
		_script.run(self)
	else:
		_small_window()


## 用户要一打开就是小窗口，不占满屏幕：宽占屏幕六成，放在正中间。能拖大拖小，F11 才全屏。
func _small_window() -> void:
	var w: Window = get_window()
	if w.mode != Window.MODE_WINDOWED:
		return
	var free: Rect2i = DisplayServer.screen_get_usable_rect(w.current_screen)
	var wide: int = mini(int(free.size.x * 0.6), int(free.size.y * 0.8 * 16.0 / 9.0))
	w.size = Vector2i(wide, int(wide * 9.0 / 16.0))
	w.position = free.position + (free.size - w.size) / 2


func _full_screen() -> void:
	var w: Window = get_window()
	w.mode = Window.MODE_WINDOWED if w.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN


func _build_ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	_black = ColorRect.new()
	_black.color = Color(0.045, 0.048, 0.060, 0.0)
	_black.set_anchors_preset(Control.PRESET_FULL_RECT)
	_black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud = Hud.new()
	lab = Lab.new()
	pause = Pause.new()
	for c: Control in [_black, hud, lab, pause]:
		if c != _black:
			c.main = self
		layer.add_child(c)
	var under: CanvasLayer = CanvasLayer.new()
	under.layer = -2                        # 胶片那一层（rooms/film/look.gd 的 -1）底下：石头也是拍进去的，一样有颗粒、暗角
	add_child(under)
	_sweep = Sweep.new()
	under.add_child(_sweep)


func enter_room(id: String) -> void:
	_open(id)
	home()


func _open(id: String) -> void:
	if room != null:
		picks.save()
		_clear_foes()
		remove_child(room)
		room.queue_free()
	room_id = id
	room = (load("res://rooms/%s/%s_room.gd" % [id, id]) as GDScript).new()
	add_child(room)
	room.build()
	hero.grade = room.grade
	cam.room = room


## 他要重来：按 Z，或者菜单里点。正倒着就不用管，马上自己会重来。
func again() -> void:
	if _fall < 0:
		home()


## 人回到进门的地方，满血，敌人全换新的，它记住的事也跟着没了。
func home() -> void:
	if _door >= 0:                          # 正换着房间：不换了，不然等下还会把人挪走，掉到路底下去
		_door = -1
		_black.color.a = 0.0
		_swept()
		hero.pad.give_back()
	_beaten.erase(room_id)
	_people()
	hero.full = hero.Nums.blood(deaths)
	hero.reset(room.spawn)
	_begin()


func _people() -> void:
	_clear_foes()
	if not _beaten.has(room_id):
		room.populate()
	for f: Node3D in foes():
		f.player = hero
		f.fell.connect(_on_won)
		f.noted.connect(picks.add)


func _begin() -> void:
	hud.reset(_fall >= 0)
	ink.clear()
	cam.snap()
	_slow = 0
	won = -1
	tally = {"ticks": 0, "hurt": 0}


## 当他死过这么多次：血当场变多或者变少，加满，血条露出来看一眼。
func set_deaths(n: int) -> void:
	deaths = n
	hero.full = hero.Nums.blood(n)
	hero.hp = hero.full
	hud.blood.out()


func foes() -> Array[Node]:
	return get_tree().get_nodes_in_group("foe")


## 有敌人正跟他打着。
func fighting() -> bool:
	return foes().any(func(f: Node3D) -> bool: return f.fighting())


func _clear_foes() -> void:
	for f: Node in foes():
		f.get_parent().remove_child(f)
		f.queue_free()


# ---------------- 一格 ----------------

## 不管怎么退出的，走以前先把数记下来。
func _exit_tree() -> void:
	picks.save()


func _physics_process(_delta: float) -> void:
	hero.pad.poll()
	if pause.visible:
		hero.pad.clear()                    # 停住的时候按的不算数
	elif lab.on:
		if lab.go():
			tick()
	elif _door < 0 and Engine.get_process_frames() < _wait:
		pass                                # 直接切过来，机器愣着：新的画面画出来再走，不然一睁眼他已经往前跳了半步
	elif _slow > 0:
		_crawl()
	else:
		tick()
	hud.visible = not pause.visible and not lab.on             # 练功房要整个屏幕
	hud.queue_redraw()


## 原速走一格。
func tick() -> void:
	_act()
	_around(1.0)


## 慢镜：几个物理帧才走一格，中间画两格之间的样子，看着是慢，不是卡。
func _crawl() -> void:
	_slow -= 1
	_part += _slow_rate
	if _part >= 1.0:
		_part -= 1.0
		_act()
	hero.between(_part)
	get_tree().call_group("foe", "between", _part)
	_around(_slow_rate)


func _act() -> void:
	hero.step()
	get_tree().call_group("foe", "step")
	if _fall < 0 and _door < 0:
		_look_for_way()
		if hero.position.y < room.floor_min - LOST:
			home()
	hero.pad.clear()
	tally["ticks"] += int(won < 0 and fighting())
	won += int(won >= 0)


## 人以外的：墨点跟着慢，镜头、血条和黑场照原速走。
func _around(rate: float) -> void:
	ink.step(rate)
	thread.step()
	cam.step(1.0 / 60.0)
	hud.step()
	lab.watch()
	if _fall >= 0:
		_fade()
	elif _door >= 0:
		_pass()


## 慢下来：放到 rate 成快，慢这么多个物理帧。几处一起要慢，听更慢的那个。
func slow(rate: float, frames: int) -> void:
	if not slow_ok or lab.on:
		return
	if _slow <= 0:
		_part = 1.0                         # 下一帧先走一格，这才有两格可以画中间
		_slow_rate = rate
	_slow_rate = minf(_slow_rate, rate)
	_slow = maxi(_slow, frames)


func _on_struck(f: Node3D, hit: Dictionary) -> void:
	if hit.get("warded", false):
		ink.clash(hit["at"])
		cam.push(Vector2(-hit["dir"], 0.0), 1.5)
		return
	picks.add("砍中" + str(hit["move"]))
	ink.slash(hit["at"], hit["dir"], 2 if hit["kill"] else int(hit["heavy"]))
	cam.push(Vector2(hit["dir"], 0.15), 4.5 if hit["kill"] else (3.5 if hit["heavy"] else 1.0))
	if (hit["kill"] or hit["broke"]) and f.body != null and f.body.big():
		slow(f.slow[0], f.slow[1])


func _on_parried(at: Vector2) -> void:
	ink.clash(at)
	cam.push(Vector2(-hero.facing, 0.0), 2.0)


func _on_hurt() -> void:
	ink.splash(Vector2(hero.position.x, hero.position.y + 1.0), 8, 1.8)
	cam.push(Vector2(-hero.facing, 0.3), 3.5)
	tally["hurt"] += 1


func _on_won() -> void:
	won = 0
	_beaten[room_id] = true
	picks.add("打赢")
	picks.save()


# ---------------- 走到头，换一间 ----------------

func _look_for_way() -> void:
	var x: float = hero.position.x
	var trod: bool = _trod()
	for w: Dictionary in room.ways:
		var go: bool = false
		if w.has("key"):
			go = absf(x - w["x"]) < 1.1 and hero.is_on_floor() and hero.mv.is_empty() and hero.pad.hit(w["key"])
		else:
			go = (x - w["x"]) * w["dir"] > 0.0 and (hero.ends_at() - w["x"]) * w["dir"] > 0.0
			if go and w.has("cut"):
				go = trod or (x - w["x"]) * w["dir"] > LATE
				if go:
					_way = w
					_cut()
					return
		if go:
			_way = w
			_door = 0
			hero.pad.take(w.get("dir", 0), hero.running)
			return


## 黑下去，换房间，亮起来。走过去的口子，人在黑场里自己接着走；上下石阶的，站在那头的石阶跟前。
func _pass() -> void:
	if _way.has("sweep"):
		_sweep_by()
		return
	_door += 1
	var lit: int = DOOR[0] + DOOR[1]
	if _door == DOOR[0]:
		_through()
	if _door == lit:
		hero.pad.give_back()
	_black.color.a = smoothstep(0.0, DOOR[0], _door) if _door < lit else 1.0 - smoothstep(lit, lit + DOOR[2], _door)
	if _door >= lit + DOOR[2]:
		_door = -1


## 口子上写了 "sweep" 的，不黑一下，是一块黑石头扫过去（ui/sweep.gd），一样长。
func _sweep_by() -> void:
	if Engine.get_process_frames() < _wait:
		return                              # 换房间那一格机器要愣一下，愣完一口气补好几格。等画面又一帧一帧动起来再接着扫，不然一睁眼石头已经过去半截
	var t: PackedInt32Array = Sweep.TICKS
	var lit: int = t[0] + t[1]
	_door += 1
	if _door == t[0] + 1:                   # 石头全盖住的那一格先画出来，下一格才换
		_through()
		_wait = Engine.get_process_frames() + 2
	if _door == lit:
		hero.pad.give_back()
	_sweep.to(float(_door) / t[0] if _door <= t[0] else 1.0 + maxf(0.001, float(_door - lit) / t[2]), _way["dir"], _way["sweep"])
	cam.slide = _sweep.pull() * cam.view    # 换过去以后还全黑着的那几格，算石头后头那边，镜头从那边接着挪
	if _door >= lit + t[2]:
		_door = -1
		_swept()


## 他走着、跑着，这一格刚有一只脚踩下来：上一格两脚都不在地上，或者踩着的换了一只，一下到了身子前头。
func _trod() -> bool:
	var was: float = _sole
	_sole = hero.loco.foot() if hero.loco.active and not hero.loco.aloft() else NAN
	return not is_nan(_sole) and hero.loco.kind() != "idle" and (is_nan(was) or _sole - was > 0.2)


## 口子上写了 "cut" 的，不黑也不扫，直接切：他过了口子，一脚踩下去的那一格就换。机器愣的那一下压在这一脚上，愣完接着的还是这一脚。
## 他手上的键一直算数，过了口子没踩下来又回头，就不换。
func _cut() -> void:
	_door = 0
	_through()
	_door = -1
	_wait = Engine.get_process_frames() + 2


## 这会儿正换着房间。
func crossing() -> bool:
	return _door >= 0


## 石头收起来，镜头也不多挪了。
func _swept() -> void:
	_sweep.to(-1.0)
	cam.slide = 0.0
	_wait = 0


func _through() -> void:
	if won < 0 and not foes().is_empty() and foes().all(func(f: Node3D) -> bool: return f.dead()):
		_on_won()                           # 砍倒了，没等它化完墨就走，也算赢
	var was: Vector3 = room.origin
	_open(_way["to"])
	var by: Vector3 = was - room.origin
	if _way.has("key"):
		var x: float = hero.position.x + by.x
		var hp: int = hero.hp
		hero.reset(Vector2(x, room.height(x)), hero.facing)
		hero.hp = hp
	else:
		hero.carry(Vector3(float(_way["in"]) - hero.position.x if _way.has("in") else by.x, by.y, 0.0))
	_people()
	_begin()


# ---------------- 倒下，重来 ----------------

func _on_died() -> void:
	_fall = 0
	_door = -1
	_swept()
	hero.pad.give_back()
	deaths += 1
	picks.add("倒下")
	picks.save()
	ink.shatter(hero.position, hero.facing)


func _fade() -> void:
	_fall += 1
	var dark: int = DIE[0] + DIE[1]
	var lit: int = dark + DIE[2]
	var end: int = lit + DIE[3]
	if _fall == dark:
		home()
	hero.pad.deaf = _fall < lit + DIE[3] / 2        # 亮到一半就能动
	_black.color.a = smoothstep(DIE[0], dark, _fall) if _fall < lit else 1.0 - smoothstep(lit, end, _fall)
	if _fall >= end:
		_fall = -1
		hero.pad.deaf = false


# ---------------- 按键（打斗以外的） ----------------

func _unhandled_input(e: InputEvent) -> void:
	var j: InputEventJoypadButton = e as InputEventJoypadButton
	if j != null and j.pressed and j.button_index == JOY_BUTTON_START:
		_menu()
	var k: InputEventKey = e as InputEventKey
	if k == null or not k.pressed:
		return
	if k.physical_keycode == KEY_F11 and not k.echo:
		_full_screen()
		return
	if k.physical_keycode == KEY_ESCAPE and not k.echo:
		_menu()
		return
	if pause.visible or lab.key(k) or k.echo:
		return
	match k.physical_keycode:
		KEY_F1:
			cam.force = (cam.force + 1) % cam.SHOTS.size()
		KEY_F2:
			hud.help = not hud.help
		KEY_Z:
			again()
		KEY_E:
			get_tree().call_group("foe", "poke", hero.position.x)


func _menu() -> void:
	if pause.visible:
		pause.close()
	else:
		pause.open()


func _shot(path: String) -> void:
	for i: int in 60:
		await get_tree().physics_frame
	await snap(path)
	get_tree().quit()


func snap(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
