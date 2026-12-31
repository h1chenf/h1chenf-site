extends Node3D
## 入口：搭房间、放人、架镜头。每一格按固定顺序走一遍：主角、敌人、墨点、镜头、练功房。
## 谁都不自己偷偷走，全由这里一格一格叫，练功房才能慢放和停住。
##
## 命令行（写在 -- 后面）：
##   --room=<名字>       直接进 rooms/<名字>/ 那一间，不写就是打鹤那间
##   --title             从标题那页开始：接着走第一章、选档、设置
##   --guest             给没玩过的人试：从标题进来，存档另放，试玩用的键和开关都不管用，记一份流水，见 core/guest.gd
##   --walk              不过标题，直接接着走第一章：从最后用过的灯边醒，没点过灯就在修锁铺屋里
##   --selftest[=a,b]    自检，跑完自己退出；写了名字就只跑那几条
##   --bench=<秒数>      假人和鹤一直打，量每帧要多久，写进 user://量帧.txt，退出（要能渲染）
##   --shot=<路径.png>   走一秒，截一张图，退出（要能渲染，不能用 --headless）
##   --script=<路径.gd>  跑一段脚本（func run(main)），云端拍图用

const Keys: GDScript = preload("res://core/keys.gd")
const Sound: GDScript = preload("res://core/sound.gd")
const Picks: GDScript = preload("res://core/picks.gd")
const Save: GDScript = preload("res://core/save.gd")
const Settings: GDScript = preload("res://core/settings.gd")
const Guest: GDScript = preload("res://core/guest.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const Hero: GDScript = preload("res://hero/hero.gd")
const FollowCam: GDScript = preload("res://camera/follow_cam.gd")
const Ink: GDScript = preload("res://fx/ink.gd")
const Shards: GDScript = preload("res://fx/shards.gd")
const Thread_: GDScript = preload("res://fx/thread.gd")
const Sweep: GDScript = preload("res://ui/sweep.gd")
const Hud: GDScript = preload("res://ui/hud.gd")
const Pause: GDScript = preload("res://ui/pause.gd")
const Title: GDScript = preload("res://ui/title.gd")
const Options: GDScript = preload("res://ui/options.gd")
const Map: GDScript = preload("res://ui/map.gd")
const Pointer: GDScript = preload("res://ui/pointer.gd")
const Lab: GDScript = preload("res://lab/lab.gd")
const ROOMS: PackedStringArray = ["crane", "tailor", "grey"]           ## Esc 那一页上能直接去的，单独试打的房间。第一章从 carry_on() 进

const GRAZED: Array = [0.3, 21]      ## 慢镜：擦着刀躲开，放到几成快、慢几个物理帧
## 倒下以后：碎开给人看、暗下去、黑着（这时候重新摆好）、亮起来，各几格。换一段壳的那几回，摆好以前多黑一会儿，看血条缝长（ui/blood.gd）
const DIE: PackedInt32Array = [19, 11, 4, 22]
## 走到头换一间：暗下去、黑着、亮起来，各几格。快慢照旧试玩版，用户认过的
const DOOR: PackedInt32Array = [15, 3, 18]
const TURN: int = 4                  ## 石阶、窗底下，头几格先不黑：看得见他转过身去。一共多久不变
const GAP: float = 0.6               ## 从石阶上来、下来，离石阶正中最多这么远。再偏就是从栏杆柱子里走出来的；正黑着，挪半米看不出来
const BACK: int = 55                 ## 碎了醒来，雨用几格回到原来那么大，不到一秒
const OUT: int = 6                   ## 翻窗落地，雨用几格全打开
const LOST: float = 12.0             ## 掉到最低那块地底下这么多米，就是漏出去了，摆回进门的地方
const LATE: float = 1.5              ## 直接切的口子，走过去这么多米还没踩下来一脚（影穿、挥着刀冲过去的），就不等了

var room: Node3D
var room_id: String = ""
var hero: CharacterBody3D
var cam: Camera3D
var ink: Ink
var shards: Shards
var thread: Thread_
var hud: Hud
var pause: Pause
var title: Title
var options: Options
var map: Map
var pointer: Pointer
var lab: Lab
var sound: Sound
var picks: Picks = Picks.new()
var save: Save = Save.new()
var settings: Settings = Settings.new()
var guest: Guest                     ## 给没玩过的人试的时候才有，平时是空的
var _slot: int = 0                   # save 是第几个档，0 = 还没读
var slow_ok: bool = true             ## 自检里关掉慢镜，一个物理帧就是一格
var wary: bool = false               ## 有人坐在跟前：他切到别的窗口、手柄断了，就停住等他。自检、拍图、量帧的时候不开
var gone: bool = false               ## 他切到别的窗口去了，或者切回来了、手还没放上来：停着，画面留着
var won: int = -1                    ## 这一场打赢以后过了几格，-1 = 还没赢
var tally: Dictionary[String, int] = {}          ## 这一场：ticks 打了几格、hurt 挨了几下
var deaths: int = 0                  ## 这回打开以后倒下过几次，血条跟着变长；按 Z 重来不算。接着走第一章的时候从存档里接着数
var _black: ColorRect
var _shut: bool = false              # 上一格菜单还开着：关菜单的那一下不算在他头上
var _fall: int = -1                  # 倒下以后走到第几格，-1 = 没倒
var _sew: int = 0                    # 这一回多黑几格，0 = 壳没换，不等
var _door: int = -1                  # 换房间走到第几格，-1 = 没在换
var _way: Dictionary = {}            # 正要走的那个口子
var _dropping: bool = false          # 刚翻出窗，脚还没沾地：雨先闷着
var _lamp: Node3D                    # 他正伸手去点的那盏灯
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
	Engine.max_fps = Engine.physics_ticks_per_second         # 人和镜头一秒只动这么多格，屏幕刷得再快，多画的也是一样的，白让机器发热。要改只能是它的整倍数，不然会抖
	get_tree().auto_accept_quit = true
	for a: String in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else ""
	var alone: bool = args.has("selftest") or args.has("shot") or args.has("script") or args.has("bench")
	settings.on = not alone
	if args.has("guest") or OS.has_feature(Guest.PACKED):
		guest = Guest.new()
		guest.begin(self, not alone)        # 换个地方存，要赶在读设置前头
	settings.fetch()
	hero = Hero.new()
	cam = FollowCam.new()
	ink = Ink.new()
	shards = Shards.new()
	thread = Thread_.new()
	thread.hero = hero
	sound = Sound.new()
	sound.add_to_group("sound")
	hero.sound = sound
	for n: Node in [hero, cam, ink, shards, thread, sound]:
		add_child(n)
	cam.current = true
	cam.add_to_group("cam")
	cam.target = hero
	hero.swung.connect(func(id: String) -> void: picks.add("出招" + id))
	hero.struck.connect(_on_struck)
	hero.parried.connect(_on_parried)
	hero.was_hit.connect(_on_hurt)
	hero.trod.connect(_on_trod)
	hero.grazed.connect(_on_grazed)
	hero.died.connect(_on_died)
	hero.touched.connect(_on_touched)
	set_loud()
	_build_ui()
	picks.keep = not alone
	picks.load_kept(self)
	if guest != null:
		guest.start()
	save.on = not alone
	Input.joy_connection_changed.connect(_on_pad)
	for device: int in Input.get_connected_joypads().slice(0, 1):
		_met_pad(Keys.hold(device))
	take_slot(settings.slot, false)
	hud.help = not args.has("title")        # 从标题进来，看见的就是给玩家的样子
	if args.has("title"):
		to_title()
	elif args.has("walk"):
		carry_on()
	else:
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
		wary = true


## 用户要一打开就是小窗口，不占满屏幕：宽占屏幕六成，放在正中间。能拖大拖小，F11 才全屏。
func _small_window() -> void:
	var w: Window = get_window()
	if w.mode != Window.MODE_WINDOWED:
		return
	var free: Rect2i = DisplayServer.screen_get_usable_rect(w.current_screen)
	var wide: int = mini(int(free.size.x * 0.6), int(free.size.y * 0.8 * 16.0 / 9.0))
	w.size = Vector2i(wide, int(wide * 9.0 / 16.0))
	w.position = free.position + (free.size - w.size) / 2


func full_screen() -> void:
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
	title = Title.new()
	options = Options.new()
	map = Map.new()
	for c: Control in [_black, hud, lab, map, pause, title, options]:
		if c != _black:
			c.main = self
		layer.add_child(c)
	pointer = Pointer.new()
	pointer.main = self
	add_child(pointer)                      # 放在最后：按的键先到它这儿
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
	hero.sill = room.sill
	hero.figure.soles.ground = room
	cam.room = room
	ink.ground = room.height
	shards.ground = room.height
	for l: Node3D in lamps():
		l.be(l.id in save.lit)


## 他要重来：按 Z，或者菜单里点。正倒着就不用管，马上自己会重来。
func again() -> void:
	if _fall < 0:
		home()


## 人回到进门的地方，满血，敌人全换新的，它记住的事也跟着没了。
func home() -> void:
	_beaten.erase(room_id)
	if room.kept:
		save.unbeat(room_id)
	_stand(room.spawn)


## 接着走第一章：碎过几次、打赢过谁，都照存档。
func carry_on() -> void:
	if _fall >= 0:                          # 正倒着就换了档、回了标题：不等它黑完，不然醒了又黑一回
		_fall = -1
		_black.color.a = 0.0
		hero.pad.deaf = false
		sound.veil(false, BACK)
	deaths = save.deaths
	for id: String in save.beaten:
		_beaten[id] = true
	wake()


## 第一章从头走，存档清掉。
func start_over() -> void:
	save.wipe()
	_beaten.clear()
	carry_on()


# ---------------- 标题、选档、设置 ----------------

## 有一页菜单开着。
func paged() -> bool:
	return pause.visible or title.visible or options.visible or map.visible


## 游戏停着：哪一页菜单开着，或者他切到别的窗口去了。
func halted() -> bool:
	return gone or paged()


## 第几个档。正在走的那个就是 save，别的现从盘上读。
func slot(n: int) -> Save:
	if n == _slot:
		return save
	var s: Save = Save.new()
	s.on = save.on
	s.path = Save.file(n)
	s.fetch()
	return s


## 换到这个档，接着它走。go = false 只换档，人先不动。
func take_slot(n: int, go: bool = true) -> void:
	save = slot(n)
	_slot = n
	if settings.slot != n:
		settings.slot = n
		settings.write()
	if go:
		_beaten.clear()
		carry_on()


## 清掉这个档。清的是正在走的那个，人也跟着回到开头。
func wipe_slot(n: int) -> void:
	if n == _slot:
		start_over()
	else:
		slot(n).wipe()


## 回标题。走到哪儿都已经当场存过了，底下摆的就是他接着走时醒来的地方。
func to_title() -> void:
	pause.close()
	map.close()
	_beaten.clear()
	carry_on()
	title.open()


func set_loud() -> void:
	sound.set_loud(settings.loud, settings.rain)


## 在最后用过的那盏灯边醒来，灯火晃一下；头一次碎，或者一盏都没点过，就在修锁铺屋里。打赢过的不再站起来。
func wake() -> void:
	var at: Dictionary = {} if save.home else Lamps.ALL.get(save.lamp, {})
	var to: String = at.get("room", Lamps.HOME)
	if to != room_id:
		_open(to)
	var x: float = room.spawn.x if at.is_empty() else at["x"] + Lamps.STAND - room.origin.x
	_stand(room.spawn if at.is_empty() else Vector2(x, room.height(x)))
	hero.wake()
	for l: Node3D in lamps():
		if l.id == save.lamp:
			l.touch()


## 满血站在这儿，敌人全换新的，碎过几次就穿哪一段壳。
func _stand(at: Vector2) -> void:
	if _door >= 0:                          # 正换着房间：不换了，不然等下还会把人挪走，掉到路底下去
		_door = -1
		_black.color.a = 0.0
		_swept()
		hero.pad.give_back()
	_dropping = false
	_people()
	hero.wear(deaths)
	hero.reset(at)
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
	shards.clear()
	cam.snap()
	_slow = 0
	won = -1
	tally = {"ticks": 0, "hurt": 0}


## 当他死过这么多次：当场换上那一段壳，血加满，血条露出来看一眼。
func set_deaths(n: int) -> void:
	deaths = n
	hero.wear(n)
	hero.hp = hero.full
	hud.blood.out()


func lamps() -> Array[Node]:
	return get_tree().get_nodes_in_group("lamp")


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
	if map.visible:
		map.step()                          # 看图的时候，按键归它
	if _shut:
		hero.pad.clear()                    # 停住的时候按的不算数，关掉菜单的那一下也不算
	_shut = paged()
	gone = gone and not _shut
	if halted():
		hero.pad.clear()
	elif lab.on:
		if lab.go():
			tick()
	elif _door < 0 and Engine.get_process_frames() < _wait:
		pass                                # 直接切过来，机器愣着：新的画面画出来再走，不然一睁眼他已经往前跳了半步
	elif _slow > 0:
		_crawl()
	else:
		tick()
	_listen_around()
	hud.visible = not paged() and not lab.on              # 练功房要整个屏幕
	hud.queue_redraw()


## 人在哪种地方，雨就换成哪种。从屋里翻窗出来，脚一沾地雨一下全打开：闷雨变成清晰的大雨。走到灯火跟前，听得见它烧着。
## 选档那一页，人是站在雨里隔着窗看：听的是街上的雨，屋里的灯火听不见。
func _listen_around() -> void:
	var outside: bool = title.visible and title.picking
	if outside:
		sound.enter("street")
	elif not _dropping:
		sound.enter(room.air(hero.position.x))
	elif hero.is_on_floor() and _door != DOOR[0]:            # 刚换过来那一格，他还记着自己踩在窗台上，不算
		_step_out()
	sound.warm(INF if outside else _to_flame())
	sound.behind(pause.visible or map.to > 0 or gone)
	sound.away = 0.0 if outside else cam.opened()
	sound.step()


func _step_out() -> void:
	_dropping = false
	sound.enter(room.air(hero.position.x), OUT)


## 最近的一团灯火离他几米：点着的灯，还有房间里一直烧着的。没有就是 INF。
func _to_flame() -> float:
	var away: float = INF
	for x: float in room.flames:
		away = minf(away, absf(hero.position.x - x))
	for l: Node3D in lamps():
		if l.lit:
			away = minf(away, absf(hero.position.x + room.origin.x - Lamps.ALL[l.id]["x"]))
	return away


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
	sound.follow(foes())
	if room.kept and not _beaten.has(room_id) and _all_down():          # 倒下的那一刻就记，不等它化完墨
		_beaten[room_id] = true
		save.beat(room_id)
	if _fall < 0 and _door < 0:
		if hero.pad.hit("use") and not _rest():
			get_tree().call_group("foe", "poke", hero.position.x)
		_look_for_way()
		if hero.position.y < room.floor_min - LOST:
			home()
		if _door < 0:
			map.watch()
	hero.pad.clear()
	tally["ticks"] += int(won < 0 and fighting())
	won += int(won >= 0)


## 人以外的：墨点跟着慢，镜头、血条和黑场照原速走。
func _around(rate: float) -> void:
	ink.step(rate)
	shards.step(rate)
	thread.step()
	cam.step(1.0 / 60.0)
	hud.step()
	get_tree().call_group("lamp", "step")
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


## 一只脚沾地。翻窗出来的头一脚已经踩在外头了，先换成外头的地再响。
func _on_trod(run: bool, land: bool) -> void:
	if _dropping:
		_step_out()
	sound.tread(hero.shell_at(), run, land)


func _on_grazed() -> void:
	sound.act("graze")
	slow(GRAZED[0], GRAZED[1])


func _on_hurt() -> void:
	ink.splash(Vector2(hero.position.x, hero.position.y + 1.0), 8, 1.8)
	cam.push(Vector2(-hero.facing, 0.3), 3.5)
	tally["hurt"] += 1


func _on_won() -> void:
	won = 0
	_beaten[room_id] = true
	picks.add("打赢")
	picks.save()


## 这间的精英、BOSS 全倒下了。小怪不算，回来它还在。
func _all_down() -> bool:
	var big: Array[Node] = foes().filter(func(f: Node3D) -> bool: return f.body != null and f.body.big())
	return not big.is_empty() and big.all(func(f: Node3D) -> bool: return f.dead())


# ---------------- 灯 ----------------

## 跟前有灯，他就伸手去点；点着的，是歇脚。站稳了才行；正打着不行，灯火窜一下给他看。
func _rest() -> bool:
	if hero.lighting():
		return true
	if not room.kept or not hero.is_on_floor() or hero.busy() or not hero.mv.is_empty():
		return false
	for l: Node3D in lamps():
		var at: Dictionary = Lamps.ALL[l.id]
		if at["room"] == room_id and absf(hero.position.x + room.origin.x - at["x"]) < Lamps.REACH:
			_lamp = l
			if fighting():
				_refuse()
			else:
				hero.light(cam.seen(l.at + Vector3(0.0, Lamps.TASSEL, 0.0) - room.origin))
			return true
	return false


func _refuse() -> void:
	sound.act("sway" if _lamp.lit else "gasp")
	_lamp.refuse()


## 手碰到灯了：亮起来（点着的晃一下），回满血，存盘，以后碎了在这儿醒。
func _on_touched() -> void:
	if fighting():                          # 走过去的这几步里打起来了
		_refuse()
		return
	sound.act("sway" if _lamp.lit else "light")
	save.rest(_lamp.id)
	_lamp.touch()
	hero.hp = hero.full


# ---------------- 走到头，换一间 ----------------

func _look_for_way() -> void:
	var x: float = hero.position.x
	var trod: bool = _trod()
	for w: Dictionary in room.ways:
		var go: bool = false
		if w.has("key"):
			go = absf(x - w["x"]) < 1.1 and hero.is_on_floor() and hero.mv.is_empty() and hero.pad.hit(w["key"])
		else:
			go = (x - w["x"]) * w["dir"] > 0.0 and (hero.ends_at() - w["x"]) * w["dir"] > 0.0 and not hero.lighting()          # 跑着按了点灯，冲过口子才停得住：回头去点，不换房间
			if go and w.has("cut"):
				go = trod or (x - w["x"]) * w["dir"] > LATE
				if go:
					_way = w
					_cut()
					return
		if go:
			_way = w
			_door = 0
			hud.teach.know(w.get("key", ""))
			if w.has("at") and hero.vault_t < 0 and not w.has("key"):
				sound.act("window")         # 冲着、跳着出去的；手撑着翻的，撑上窗台那一格 hero 自己响
			hero.pad.take(w.get("dir", 0), hero.running)
			if w.has("key"):
				hero.leave(w["key"])
			return


## 黑下去，换房间，亮起来。走过去的口子，人在黑场里自己接着走；上下石阶的，转过身走进去，再从那头的石阶上来、侧过身站住；窗底下按上的，转过身走过去，到了屋里正从窗台上跨下来。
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
	_black.color.a = smoothstep(TURN if _way.has("key") else 0, DOOR[0], _door) if _door < lit else 1.0 - smoothstep(lit, lit + DOOR[2], _door)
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
	if won < 0 and _all_down():
		_on_won()                           # 砍倒了，没等它化完墨就走，也算赢
	var was: Vector3 = room.origin
	_open(_way["to"])
	var by: Vector3 = was - room.origin
	if _way.has("key"):
		var x: float = clampf(hero.position.x, _way["x"] - GAP, _way["x"] + GAP) + by.x
		var hp: int = hero.hp
		var held: bool = hero.blade.held
		hero.reset(Vector2(x, room.height(x)), hero.facing)
		hero.hp = hp
		hero.blade.hold(held)               # 拿着刀进去的，拿着刀出来
		if _way.has("face"):
			sound.act("window")
			hero.climb_in(room.sill, _way["face"])
		else:
			hero.arrive(_way["key"])
	elif _way.has("at"):
		hero.climb(_way["at"])
		_dropping = sound.air == "indoor"
	else:
		hero.carry(Vector3(float(_way["in"]) - hero.position.x if _way.has("in") else by.x, by.y, 0.0))
	_people()
	_begin()


# ---------------- 倒下，重来 ----------------

func _on_died() -> void:
	sound.shatter(hero.shell_at())
	_fall = 0
	_door = -1
	_swept()
	hero.pad.give_back()
	deaths += 1
	_sew = hud.blood.takes(_next_full())
	if room.kept:
		save.die()
	picks.add("倒下")
	picks.save()
	shards.shatter(hero.figure, cam, hero.blown(), hero.going())


## 醒来以后血一共几格。
func _next_full() -> int:
	return hero.Nums.shell(deaths)["hp"]


## 倒下到又看得见东西，一共几格。
func falls() -> int:
	return DIE[0] + DIE[1] + _sew + DIE[2] + DIE[3]


func _fade() -> void:
	_fall += 1
	var dark: int = DIE[0] + DIE[1]
	var up: int = dark + _sew
	var lit: int = up + DIE[2]
	var end: int = lit + DIE[3]
	var cut: String = "first" if room.kept and save.home else "wake"
	if _fall == DIE[0]:
		sound.veil(true, DIE[1])
	if _fall == dark and _sew > 0:
		hud.sew(_next_full())
	if _fall == (dark if cut == "first" else up) + DIE[2] / 2 - sound.lead(cut):      # 剪断的那一下落在全黑里。头一次是把他拽回来的那根线，断了才缝；往后是缝完了剪线
		sound.snip(cut)
	if _fall == lit:
		sound.veil(false, BACK)
	if _fall == up:
		if room.kept:
			wake()
		else:
			home()
	hero.pad.deaf = _fall < lit + DIE[3] / 2        # 亮到一半就能动
	_black.color.a = smoothstep(DIE[0], dark, _fall) if _fall < lit else 1.0 - smoothstep(lit, end, _fall)
	if _fall >= end:
		_fall = -1
		hero.pad.deaf = false


# ---------------- 他走开了 ----------------

## 切到别的窗口，当场停住：碎了是立刻存盘的，不能让他在别处打字的时候白白碎一次。画面留着，不盖东西，他能一边看着一边干别的。
## 切回来接着走。正打着的，等他按下头一个键再动，手先放稳；那一下照算，按的是躲就躲。手柄不管窗口在不在前头都收得到，按了就接着走。
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		gone = gone or (wary and not paged())
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		gone = gone and _fall < 0 and fighting()
		if hero != null:
			hero.pad.forget()


## 手柄插上了、断了。正拿它玩着，没电了、线掉了：停住，写一句为什么。
func _on_pad(device: int, on: bool) -> void:
	if not on and wary and hud.teach.with_pad and Keys.holding(device) and not paged():
		pause.why = "手柄断了"
		pause.open()
	_met_pad(Keys.plugged(device, on))


# ---------------- 按键（打斗以外的） ----------------

## 他动了哪个手柄，键名就照那家印的写（core/keys.gd 的 PRINTED）。
func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.5):
		_met_pad(Keys.hold(e.device))
	if gone and Array(Keys.actions()).any(func(a: String) -> bool: return e.is_action_pressed(a)):
		gone = false
	var k: InputEventKey = e as InputEventKey
	if k != null and hero.pad.heard(k) and guest != null and not halted():
		guest.robbed(k)


func _met_pad(other: bool) -> void:
	if other:
		options.renamed()


func _unhandled_input(e: InputEvent) -> void:
	var j: InputEventJoypadButton = e as InputEventJoypadButton
	if j != null and j.pressed and (j.button_index == JOY_BUTTON_START or j.button_index == JOY_BUTTON_B and halted()):
		_menu()
	var k: InputEventKey = e as InputEventKey
	if k == null or not k.pressed:
		return
	if k.physical_keycode == KEY_F11 and not k.echo:
		full_screen()
		return
	if k.physical_keycode == KEY_ESCAPE and not k.echo:
		_menu()
		return
	if halted() or guest != null or lab.key(k) or k.echo:         # 往下都是试玩用的键
		return
	match k.physical_keycode:
		KEY_F1:
			cam.force = (cam.force + 1) % cam.SHOTS.size()
		KEY_F2:
			hud.help = not hud.help
		KEY_B:
			hud.flash(hero.flip())
		KEY_Z:
			again()


## Esc、手柄 Start：开着菜单就退一层，没开就停住。
func _menu() -> void:
	for page: Control in [map, options, title, pause]:
		if page.visible:
			page.back()
			return
	pause.open()


func _shot(path: String) -> void:
	for i: int in 60:
		await get_tree().physics_frame
	await snap(path)
	get_tree().quit()


func snap(path: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(path)
