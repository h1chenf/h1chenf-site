extends Node
## 无头自检。test/ 里每个 t_<名字>.gd 是一条，写一个 func run(t) -> void，用 t.ok() 记对错。
## 有一条不过就用退出码 1 退出，GitHub 上会变红。

var main: Node3D
var bad: int = 0
var count: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var only: PackedStringArray = main.args["selftest"].split(",", false)
	await get_tree().physics_frame
	for f: String in ResourceLoader.list_directory("res://test/"):
		var id: String = f.get_basename().trim_prefix("t_")
		if not (f.begins_with("t_") and f.ends_with(".gd")) or not (only.is_empty() or id in only):
			continue
		print("— ", id)
		await (load("res://test/" + f) as GDScript).new().run(self)
		release()
	if count == 0:
		bad += 1
		print("一条都没跑")
	print("全部通过（%d 条）" % count if bad == 0 else "有 %d 条没过" % bad)
	for p: AudioStreamPlayer in main.find_children("*", "AudioStreamPlayer", true, false):
		p.stop()
	OS.delay_msec(100)                      # 声音在另一条线上放：停了还要等它转一圈才放手，不然退出时会报“还有东西没放掉”
	get_tree().quit(0 if bad == 0 else 1)


func ok(right: bool, what: String, got: Variant = null) -> void:
	count += 1
	if not right:
		bad += 1
	if not right or OS.is_stdout_verbose():
		print("  %s %s%s" % ["过" if right else "没过：", what, "" if got == null else "（量到 %s）" % str(got)])


func near(got: float, want: float, slack: float, what: String) -> void:
	ok(absf(got - want) <= slack, what + "，应该是 %.3f" % want, snappedf(got, 0.001))


## 走 n 格。
func ticks(n: int) -> void:
	for i: int in n:
		await get_tree().physics_frame


func hold(action: String) -> void:
	Input.action_press(action)


func release(action: String = "") -> void:
	if action != "":
		Input.action_release(action)
		return
	for a: StringName in InputMap.get_actions():
		if Input.is_action_pressed(a):
			Input.action_release(a)


## 按一下：按住两格再松开。
func tap(action: String) -> void:
	hold(action)
	await ticks(2)
	release(action)


## 在灯跟前按一下，等他的手碰到灯。返回等了几格，没点、点到一半不点了 = -1。
func light() -> int:
	var h: Node3D = main.hero
	await tap("use")
	for i: int in 150:
		if not h.lighting():
			return -1
		if h._lit:
			return i + 2
		await ticks(1)
	return -1


## 真放过声音的，看完就全停住，等混音那条线也放手：不等的话，退出时引擎有时候会说还有东西占着，算一条错。
func mute() -> void:
	main.sound.on = false
	for p: AudioStreamPlayer in main.sound.get_children():
		p.stop()
	OS.delay_msec(100)


## 把人放到某处，站稳。
func put(x: float, y: float = 0.0) -> void:
	release()
	main.hero.reset(Vector2(x, y))
	await ticks(20)
