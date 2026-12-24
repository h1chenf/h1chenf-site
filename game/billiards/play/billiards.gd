extends Node3D
## 台球：能单独打开玩的场景（billiards.tscn）。这里只管鼠标键盘、镜头和“现在在干嘛”；
## 物理在 sim/，规则在 rules/，桌子和球在 look/。以后接进球桌间，从这个场景外面盖一层就行，不碰战斗代码。
##
## 五种状态：摆母球（自由球）→ 瞄准 → 运杆 → 球在滚 → 按规则收尾，回到瞄准或摆母球。自己练多一个随手摆球。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")
const Match: GDScript = preload("res://billiards/rules/match.gd")
const Stage: GDScript = preload("res://billiards/look/stage.gd")
const Model: GDScript = preload("res://billiards/look/table_model.gd")
const Stroke: GDScript = preload("res://billiards/play/stroke.gd")
const Replay: GDScript = preload("res://billiards/play/replay.gd")
const Guide: GDScript = preload("res://billiards/play/guide.gd")
const Feel: GDScript = preload("res://billiards/play/feel.gd")
const Ease: GDScript = preload("res://billiards/play/ease.gd")
const Hud: GDScript = preload("res://billiards/play/hud.gd")
const TunePanel: GDScript = preload("res://billiards/play/panel.gd")

signal happened(event: Dictionary)             # 撞球、吃库、进袋：以后音效接在这儿
signal leave                                   # 玩家要走了：单独打开时直接关，接进房间后由房间收

enum { PLACE, AIM, STROKE, ROLLING, ARRANGE }

const R: float = Spec.R
const FINE: float = 0.12                       # 按住 Shift 慢多少
const TILT_MAX: float = 20.0                   # 抬尾最多几度
const SPIN_MAX: float = 0.5                    # 打点离球心最多半个半径：再往外真杆会打滑，这里直接不让选
const SEEN: String = "user://台球_看过按键"      # 有这个文件就不再一打开就摊开按键
const GUIDE_SPEED: float = 2.5                 # 参考线按这个力度算

var state: int = AIM
var game: RefCounted = Match.new()
var feel: RefCounted = Feel.new()
var stroke: RefCounted = Stroke.new()
var easy: RefCounted = Ease.new()
var replay: RefCounted
var stage: Node3D
var guide: Node3D
var camera: Camera3D
var hud: Control
var panel: PanelContainer

var aim: float = PI / 2.0                      # 瞄哪（弧度，球桌坐标）
var side: float = 0.0                          # 打点：正是左
var up: float = 0.0                            # 打点：正是高杆
var tilt: float = 0.0                          # 抬尾几度
var wins: Array = [0, 0]

var pitch: float = 0.24                        # 镜头俯仰（弧度）
var dist: float = 1.05                         # 镜头离母球多远
var overhead: bool = false                     # 俯视
var guide_mode: int = Guide.SHORT
var bar_mode: bool = false                     # 蓄力条
var alone_auto: bool = false                   # 自检、录像用：不抓鼠标

var _cam_at: Vector3 = Vector3(0, 1.5, 2.5)
var _cam_look: Vector3 = Vector3.ZERO
var _focus: Vector3 = Vector3.ZERO             # 镜头绕着哪（母球停着就是母球）
var _view: float = 0.0                         # 0 趴着看，1 正上方
var _top_zoom: float = 1.0
var _drag: Vector2 = Vector2.ZERO              # 这一帧鼠标走了多少
var _spinning: bool = false                    # 正按着 E
var _dial: float = 0.0
var _stick_seen: float = 1.0
var _stick_push: float = 0.0                   # 撞完球杆头往前送了多少
var _stick_speed: float = 0.0
var _lift: float = 0.0                         # 画出来的杆抬了多少度（让开库边和后面的球）
var _since: float = 0.0                        # 出杆以后过了多久
var _watch: float = 0.0                        # 看球滚的时候镜头站起来一点，0 到 1
var _shot_at: Vector3 = Vector3.ZERO           # 出杆那一刻母球在哪
var _bar_t: float = 0.0
var _task: int = -1
var _shot: RefCounted
var _due: float = 0.0                          # 球已经该滚了多久（求解器在后台算的那一小会儿也算进去）
var _hand: Vector2 = Vector2.ZERO              # 自由球、摆球时手在哪（球桌坐标）
var _held: int = -1                            # 摆球时手里拿着几号
var _hold_ok: bool = true
var _dirty: bool = true                        # 参考线要重算
var _asking: bool = false
var _say: Array = ["", 0.0, false]
var _toast: Array = ["", 0.0]
var _show_keys: bool = false
var _show_frames: bool = false                 # F3：帧数和显卡一帧花几毫秒
var _last_speed: float = -1.0
var _window_was: Array = []
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _enter_tree() -> void:
	# 主游戏是 640×360 的像素画面按整数倍放大；台球要按窗口的真实像素画，走的时候原样还回去
	var w: Window = get_window()
	_window_was = [w.content_scale_mode, w.msaa_3d, Input.use_accumulated_input, w.scaling_3d_scale]
	w.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	easy.put_on(w)
	Input.use_accumulated_input = false


func _exit_tree() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	var w: Window = get_window()
	w.content_scale_mode = _window_was[0]
	w.msaa_3d = _window_was[1]
	Input.use_accumulated_input = _window_was[2]
	w.scaling_3d_scale = _window_was[3]
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _ready() -> void:
	_rng.randomize()
	game.rng.randomize()
	if not alone_auto:
		feel.load_saved()
		_show_keys = not FileAccess.file_exists(SEEN)      # 头一回打开，先把按键摊开；打出第一杆就收起来
	stage = Stage.new()
	add_child(stage)
	guide = Guide.new()
	add_child(guide)
	camera = Camera3D.new()
	camera.near = 0.02
	camera.far = 40.0
	camera.fov = 40.0
	add_child(camera)
	camera.make_current()
	replay = Replay.new(game.rules.count())
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	var font: SystemFont = SystemFont.new()
	font.font_names = PackedStringArray(["Source Han Serif SC", "Noto Serif CJK SC", "SimSun", "NSimSun", "Songti SC", "WenQuanYi Zen Hei", "Microsoft YaHei", "PingFang SC"])
	font.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	hud = Hud.new()
	hud.font = font
	hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	layer.add_child(hud)
	panel = TunePanel.new()
	panel.build(feel, font)
	panel.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	panel.position = Vector2(40, 200)
	panel.visible = false
	panel.changed.connect(_feel_changed)
	layer.add_child(panel)
	_feel_changed()
	new_rack(1)
	_grab_mouse()
	_snap_camera()


## 切到别的窗口去了：正拉着的杆收回来，免得回来时自己打出去
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and state == STROKE:
		state = AIM


func _grab_mouse() -> void:
	if not alone_auto and DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if panel.visible or _asking else Input.MOUSE_MODE_CAPTURED


func _feel_changed() -> void:
	game.par = feel.physics()
	stroke.gain = feel.v.gain
	stroke.top_speed = feel.v.top_speed
	_dirty = true


# ───────────── 一局、一杆 ─────────────

func new_rack(players: int) -> void:
	_drop_shot()
	var first: int = 0                                 # 两人轮打：上一局谁赢谁开球
	if players == 2 and int(game.game.get("players", 0)) == 2:
		first = maxi(0, int(game.game.winner))
	game.new_rack(players)
	game.game.turn = first
	replay.scatter_turns(_rng)
	side = 0.0
	up = 0.0
	tilt = 0.0
	_last_speed = -1.0
	if players < 2 and guide_mode == Guide.OFF:
		guide_mode = Guide.SHORT
	if players == 2 and guide_mode == Guide.LONG:
		guide_mode = Guide.SHORT
	var p: PackedFloat64Array = game.at[0]
	_hand = Vector2(p[0], p[1])
	replay.lay(game.at)
	_take_cue_ball()
	say("玩家%s开球：母球放在开球线后面" % ["一", "二"][first] if players == 2 else "自己练：摆好母球就开球", false)


## 不管正放到哪，这一杆作废（重摆、退回时用）
func _drop_shot() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	_shot = null
	_held = -1


func _take_cue_ball() -> void:
	state = PLACE
	game.at[0] = PackedFloat64Array()
	_hand = Vector2(clampf(_hand.x, R, Spec.W - R), clampf(_hand.y, R, Spec.L * 0.25 if game.in_hand == "kitchen" else Spec.L - R))
	guide.clear()


func _to_aim(look: bool) -> void:
	state = AIM
	_stick_seen = 0.0
	_stick_push = 0.0
	var p: PackedFloat64Array = game.at[0]
	_focus = Spec.to_world(p[0], p[1], R)
	if look:
		var want: PackedInt32Array = game.legal()
		if want.size() > 0:
			var o: PackedFloat64Array = game.at[want[0]]
			var to: float = atan2(o[1] - p[1], o[0] - p[0])
			aim += wrapf(to - aim, -PI, PI)
	_dirty = true


func shoot(speed: float) -> void:
	if not alone_auto and not FileAccess.file_exists(SEEN):
		FileAccess.open(SEEN, FileAccess.WRITE)
		_show_keys = false
	_last_speed = speed
	_stick_speed = speed
	_stick_push = 0.0
	_shot_at = replay.where[0]
	guide.clear()
	state = ROLLING
	_since = 0.0
	_due = 0.0
	_shot = null
	# 算完整一杆要十几毫秒，放后台，画面不顿
	game.keep()
	var s: RefCounted = game.solver()
	s.strike(0, speed, aim, side, up, deg_to_rad(tilt))
	_task = WorkerThreadPool.add_task(func() -> void: s.run(), true)
	_shot = s


func _roll_on(delta: float) -> void:
	_due += delta * (4.0 if Input.is_key_pressed(KEY_SPACE) and not alone_auto else 1.0)
	if _task >= 0:
		if not alone_auto and not WorkerThreadPool.is_task_completed(_task):
			return
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		replay.begin(_shot)
	for e: Dictionary in replay.step(_due):
		happened.emit(e)
	_due = 0.0
	if replay.done() and _stick_seen <= 0.0:
		_settle()


func _settle() -> void:
	var s: RefCounted = _shot
	_shot = null
	var r: Dictionary = game.settle(s)
	replay.lay(game.at)
	for b: int in r.respot:
		replay.turn[b] = Quaternion.from_euler(Vector3(-0.9, 0.2, 0.0))
	if r.note != "":
		say(r.note, r.foul != "")
	if game.game.winner >= 0:
		wins[game.game.winner] += 1
	elif game.cleared():
		say("清台了。按 R 再摆一局", false)
	elif game.game.players == 2 and r.foul == "" and not r.again:
		say("换玩家%s" % ["一", "二"][game.game.turn], false)
	side = 0.0
	up = 0.0
	tilt = 0.0
	if game.in_hand != "":
		_hand = Vector2(Spec.W * 0.5, Spec.L * 0.25)
		_take_cue_ball()
	else:
		_to_aim(true)


func say(text: String, bad: bool) -> void:
	_say = [text, 3.6, bad]


func toast(text: String) -> void:
	_toast = [text, 1.8]


# ───────────── 按键 ─────────────

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if _key(event.physical_keycode if event.physical_keycode != 0 else event.keycode):
			get_viewport().set_input_as_handled()
		return
	if panel.visible or _asking:
		return
	if event is InputEventMouseMotion:
		_drag += event.screen_relative
	elif event is InputEventMouseButton:
		_mouse(event.button_index, event.pressed)
	elif event is InputEventKey and not event.pressed and event.physical_keycode == KEY_S:
		_let_go()


func _mouse(button: int, pressed: bool) -> void:
	match button:
		MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
			if pressed:
				var k: float = 0.90 if button == MOUSE_BUTTON_WHEEL_UP else 1.0 / 0.90
				if _is_top():
					_top_zoom = clampf(_top_zoom * k, 0.35, 1.15)
				else:
					dist = clampf(dist * k, 0.42, 2.6)
		MOUSE_BUTTON_LEFT:
			if pressed:
				_press()
			else:
				_let_go()
		MOUSE_BUTTON_RIGHT:
			if pressed:
				_back_out()


## 左键（或 S）按下
func _press() -> void:
	match state:
		AIM:
			if _spinning:
				return
			state = STROKE
			_bar_t = 0.0
			stroke.begin(_now())
		PLACE:
			if game.place(_hand.x, _hand.y):
				replay.lay(game.at)
				overhead = false
				_to_aim(true)
			else:
				toast("这儿放不下")
		ARRANGE:
			if _held >= 0:
				if game.can_put(_held, _hand.x, _hand.y):
					game.at[_held] = PackedFloat64Array([_hand.x, _hand.y])
					_held = -1
					replay.lay(game.at)
				else:
					toast("这儿放不下")
			else:
				_held = _under_hand()
				if _held >= 0:
					game.at[_held] = PackedFloat64Array()


func _let_go() -> void:
	if state != STROKE:
		return
	if bar_mode and _bar_t > 0.06:
		shoot(maxf(0.25, float(feel.v.top_speed) * pow(_bar(), 1.5)))
	else:
		state = AIM


## 右键：运杆时收手，选打点时回正中，摆球时把球拿下台
func _back_out() -> void:
	if state == STROKE:
		state = AIM
	elif state == AIM and _spinning:
		side = 0.0
		up = 0.0
		_dirty = true
	elif state == ARRANGE:
		var b: int = _held if _held >= 0 else _under_hand()
		if b > 0:
			game.at[b] = PackedFloat64Array()
			_held = -1
			replay.lay(game.at)


func _key(k: int) -> bool:
	if _asking:
		if k == KEY_ESCAPE:
			_go()
		else:
			_asking = false
			_grab_mouse()
		return true
	match k:
		KEY_ESCAPE:
			if panel.visible:
				panel.visible = false
			elif state == ARRANGE:
				_end_arrange()
			elif state == STROKE:
				state = AIM
			else:
				_asking = true
			_grab_mouse()
		KEY_F2:
			panel.visible = not panel.visible
			if state == STROKE:
				state = AIM
			_grab_mouse()
		KEY_F3:
			_show_frames = not _show_frames
			RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), _show_frames)
		KEY_F4:
			easy.pick_next()
			easy.put_on(get_window())
			_dirty = true
			toast("画质：" + easy.name())
		KEY_F11:
			var w: Window = get_window()
			if w.mode == Window.MODE_FULLSCREEN:
				w.mode = Window.MODE_WINDOWED
				w.size = DisplayServer.screen_get_size(w.current_screen) * 2 / 3
				w.move_to_center()
			else:
				w.mode = Window.MODE_FULLSCREEN
		KEY_S:
			if not panel.visible:
				_press()
		KEY_TAB:
			overhead = not overhead
			_top_zoom = 1.0
		KEY_F:
			guide_mode = (guide_mode + 1) % 3
			if guide_mode == Guide.LONG and not game.alone():
				guide_mode = Guide.OFF
			toast("参考线：" + Guide.NAMES[guide_mode])
			_dirty = true
		KEY_M:
			if state != STROKE:
				bar_mode = not bar_mode
				toast("蓄力条：按住左键来回涨，松开就打" if bar_mode else "鼠标运杆：后拉前推")
		KEY_MINUS, KEY_EQUAL, KEY_KP_ADD, KEY_KP_SUBTRACT:
			var by: float = 1.12 if k == KEY_EQUAL or k == KEY_KP_ADD else 1.0 / 1.12
			feel.v.gain = clampf(float(feel.v.gain) * by, 0.00004, 0.0006)
			feel.save()
			_feel_changed()
			panel.refresh()
			toast("推杆灵敏度 %.2f" % (float(feel.v.gain) / 0.0001))
		KEY_H:
			_show_keys = not _show_keys
		KEY_R:
			new_rack(game.game.players)
		KEY_N:
			wins = [0, 0]
			new_rack(1 if game.game.players == 2 else 2)
			toast("两人轮打" if game.game.players == 2 else "自己练")
		KEY_Z:
			if game.alone() and state != STROKE:
				_drop_shot()
				if game.undo():
					replay.lay(game.at)
					for i: int in range(game.at.size()):
						if game.at[i].size() == 2:
							replay.down[i] = 0
					if game.in_hand != "" or game.at[0].size() < 2:
						_take_cue_ball()
					else:
						_to_aim(false)
					toast("退回上一杆")
				else:
					toast("没有能退的了")
			elif not game.alone():
				toast("两人轮打不能退")
		KEY_G:
			if state == ARRANGE:
				_end_arrange()
			elif not game.alone():
				toast("自己练的时候才能随手摆球")
			elif state == AIM:
				game.keep()
				state = ARRANGE
				_held = -1
				var p: PackedFloat64Array = game.at[0]
				_hand = Vector2(p[0], p[1])
				guide.clear()
				toast("摆球：左键拿起、放下，右键拿下台，再按 G 摆好")
		_:
			return false
	return true


func _end_arrange() -> void:
	if _held >= 0:
		toast("手里还有一颗球，先放下")
		return
	game.game.opening = false
	overhead = false
	if game.at[0].size() < 2:
		game.in_hand = "any"
		_take_cue_ball()
	else:
		_to_aim(true)


func _go() -> void:
	leave.emit()
	if get_tree().current_scene == self:
		get_tree().quit()


func _under_hand() -> int:
	var best: int = -1
	var near: float = R * 1.6
	for i: int in game.at.size():
		var p: Vector2 = _tray(i) if game.at[i].size() < 2 else Vector2(game.at[i][0], game.at[i][1])
		if i == 0 and game.at[i].size() < 2:
			continue
		if p.distance_to(_hand) < near:
			near = p.distance_to(_hand)
			best = i
	return best


## 摆球时，不在台上的球排在桌边等着拿
func _tray(i: int) -> Vector2:
	return Vector2(-0.24, Spec.L * 0.5 + (i - 5) * 0.075)


# ───────────── 每一帧 ─────────────

static func _now() -> float:
	return Time.get_ticks_usec() / 1e6


func _process(delta: float) -> void:
	if get_window().has_focus() and easy.feed(delta):
		easy.put_on(get_window())
		_dirty = true
	tick(delta, _now())


## 自检和录像直接调这个，时间自己给
func tick(delta: float, now: float) -> void:
	var move: Vector2 = _drag
	_drag = Vector2.ZERO
	var busy: bool = panel.visible or _asking
	_spinning = not busy and state == AIM and _down(KEY_E)
	_dial = move_toward(_dial, 1.0 if _spinning else 0.0, delta * 7.0)
	if not busy:
		_steer(move, delta, now)
	if state == ROLLING and not _asking:
		_roll_on(delta)
	_place_things(delta)
	_place_camera(delta)
	_fill_hud(delta)


var keys_held: Dictionary = {}                 # 自检、录像用：假装按着

func _down(k: int) -> bool:
	return keys_held.has(k) or (not alone_auto and Input.is_physical_key_pressed(k))


func _steer(move: Vector2, delta: float, now: float) -> void:
	var turn: float = feel.v.look
	var fine: float = FINE if _down(KEY_SHIFT) else 1.0
	match state:
		AIM, ROLLING:
			if state == ROLLING:
				_since += delta
				if _since < 0.6:                       # 推完杆手还在往前冲，别把镜头也带跑了
					return
			if _spinning:
				var p: Vector2 = Vector2(side - move.x * 0.0022 * fine, up - move.y * 0.0022 * fine)
				p = p.limit_length(SPIN_MAX)
				if p != Vector2(side, up):
					side = p.x
					up = p.y
					_dirty = true
				return
			if move.x != 0.0:
				aim -= move.x * turn * fine
				_dirty = true
			if not _is_top():
				pitch = clampf(pitch + move.y * turn * 0.7 * fine, 0.07, 1.15)
			if state == AIM:
				var nudge: float = float(_down(KEY_LEFT)) - float(_down(KEY_RIGHT))
				if nudge != 0.0:
					aim += nudge * delta * deg_to_rad(0.8) * fine
					_dirty = true
				var lift: float = float(_down(KEY_W)) - float(_down(KEY_X))
				if lift != 0.0:
					tilt = clampf(tilt + lift * delta * 14.0, 0.0, TILT_MAX)
					_dirty = true
		STROKE:
			if bar_mode:
				_bar_t += delta
				stroke.pull = Stroke.REST + _bar() * 0.22
				return
			var v: float = stroke.feed(move.y, now)
			if v > 0.0:
				shoot(v)
		PLACE, ARRANGE:
			_hand += Vector2(move.y, move.x) * 0.0011 * fine
			if state == PLACE:
				var far: float = Spec.L * 0.25 if game.in_hand == "kitchen" else Spec.L - R
				_hand = Vector2(clampf(_hand.x, R, Spec.W - R), clampf(_hand.y, R, far))
				_hold_ok = game.can_place(_hand.x, _hand.y)
			else:
				_hand = Vector2(clampf(_hand.x, -0.30, Spec.W - R), clampf(_hand.y, R, Spec.L - R))
				_hold_ok = _held < 0 or game.can_put(_held, _hand.x, _hand.y)


## 蓄力条：0 到 1 来回涨落
func _bar() -> float:
	return 1.0 - absf(1.0 - fmod(_bar_t / 0.95, 2.0))


func _is_top() -> bool:
	return overhead or state == PLACE or state == ARRANGE


func _place_things(delta: float) -> void:
	for i: int in replay.where.size():
		var in_net: bool = replay.down[i] == 2
		var at: Vector3 = replay.where[i]
		var shown: bool = at.y > -1.0 and not (in_net and i == 0)
		var ghost: float = 0.0
		if state == PLACE and i == 0:
			at = Spec.to_world(_hand.x, _hand.y, R)
			shown = true
			in_net = false
			ghost = 0.0 if _hold_ok else 1.0
		elif state == ARRANGE:
			if i == _held:
				at = Spec.to_world(_hand.x, _hand.y, R * 1.35)
				shown = true
				in_net = false
				ghost = 0.0 if _hold_ok else 1.0
			elif game.at[i].size() < 2:
				var t: Vector2 = _tray(i)
				at = Spec.to_world(t.x, t.y, Model.TOP + R)
				shown = i > 0
				in_net = false
		stage.set_ball(i, at, replay.turn[i], shown, not in_net, 0.30 if in_net else clampf(1.0 + at.y * 5.0, 0.30, 1.0))
		stage.set_ghost(i, ghost)
	stage.flush()
	_place_cue(delta)
	if _dirty and state == AIM:
		_dirty = false
		if guide_mode == Guide.OFF:
			guide.clear()
		else:
			var s: RefCounted = game.solver()
			s.strike(0, GUIDE_SPEED, aim, side, up, deg_to_rad(tilt))
			guide.show_for(s, guide_mode, (1.7 if _is_top() else 1.0) * easy.line())
	guide.visible = state == AIM or state == STROKE


func forward() -> Vector3:
	return Vector3(cos(aim), 0.0, -sin(aim))


func _place_cue(delta: float) -> void:
	if state == PLACE or state == ARRANGE:
		stage.set_cue(false)
		return
	var at: Vector3 = replay.where[0]
	var pull: float = Stroke.REST
	if state == ROLLING:
		# 送杆：跟着往前走一点就停，然后收走
		at = _shot_at
		_stick_push = minf(_stick_push + _stick_speed * delta, 0.05 + 0.022 * _last_speed)
		_stick_speed *= exp(-delta * 9.0)
		pull = -_stick_push
		_stick_seen = move_toward(_stick_seen, 0.0, delta * (0.0 if _due + (replay.clock if _task < 0 else 0.0) < 0.22 else 3.2))
	else:
		_stick_seen = move_toward(_stick_seen, 1.0, delta * 5.0)
		if state == STROKE:
			pull = maxf(stroke.pull, 0.0)
	var f: Vector3 = forward()
	if state != ROLLING:
		_lift = lerpf(_lift, maxf(deg_to_rad(tilt), _clearance(at, f)), 1.0 - exp(-delta * 16.0))
	var lift: float = _lift
	var back: Vector3 = -f * cos(lift) + Vector3.UP * sin(lift)
	var left: Vector3 = Vector3.UP.cross(f)
	var over: Vector3 = f * sin(lift) + Vector3.UP * cos(lift)
	var touch: Vector3 = at + (left * side + over * up + back * sqrt(1.0 - side * side - up * up)) * R
	stage.set_cue(true, touch + back * (pull + 0.0008), back, _stick_seen)


## 杆身要从库边和后面的球上头过去，最少得抬多少度。只管样子，不算进物理
func _clearance(at: Vector3, f: Vector3) -> float:
	var need: float = deg_to_rad(1.5)
	var tip: float = at.y + up * R
	var bx: float = Model.HX
	var bz: float = Model.HZ
	# 往后走多远碰到库边
	var tx: float = (bx * signf(-f.x) - at.x) / -f.x if absf(f.x) > 1e-6 else INF
	var tz: float = (bz * signf(-f.z) - at.z) / -f.z if absf(f.z) > 1e-6 else INF
	var edge: float = minf(tx, tz)
	for q: Vector2 in [Vector2(edge, Spec.NOSE_H + 0.012), Vector2(edge + Spec.CUSHION, Model.TOP + 0.011), Vector2(edge + 0.16, Model.TOP + 0.013)]:
		if q.x < 1.35:
			need = maxf(need, atan2(q.y - tip, maxf(q.x, 0.02)))
	for i: int in range(1, replay.where.size()):
		if replay.down[i] != 0:
			continue
		var d: Vector3 = replay.where[i] - at
		var along: float = -(d.x * f.x + d.z * f.z)
		var off: float = Vector2(d.x + f.x * along, d.z + f.z * along).length()
		if along > 0.0 and along < 1.35 and off < R + 0.012:
			need = maxf(need, atan2(2.0 * R + 0.014 - tip, maxf(along - R * 0.5, 0.03)))
	return minf(need, deg_to_rad(38.0))


# ───────────── 镜头 ─────────────

func _goal() -> Array:
	var f: Vector3 = forward()
	var center: Vector3 = _focus
	var p: float = maxf(pitch, _lift + 0.085 / dist)              # 镜头永远在杆上头，不钻进杆里
	p = lerpf(p, maxf(p, 0.42), _watch)
	var d: float = lerpf(dist, maxf(dist, 1.30), _watch)
	var at: Vector3 = center - f * d * cos(p) + Vector3.UP * (d * sin(p) + 0.035)
	var look: Vector3 = center + f * lerpf(0.55 * smoothstep(1.2, 0.2, p), 0.75, _watch) + Vector3.UP * lerpf(0.05, 0.0, smoothstep(0.1, 0.5, p))
	return [at, look]


func _place_camera(delta: float) -> void:
	var k: float = 1.0 - exp(-delta * 9.0)
	_view = lerpf(_view, 1.0 if _is_top() else 0.0, 1.0 - exp(-delta * 7.0))
	if absf(_view - (1.0 if _is_top() else 0.0)) < 0.001:
		_view = 1.0 if _is_top() else 0.0
	_watch = move_toward(_watch, 1.0 if state == ROLLING and _since > 0.12 else 0.0, delta * 1.5)
	if state == AIM or state == STROKE:
		_focus = _focus.lerp(replay.where[0], k)
	var g: Array = _goal()
	# 瞄准时镜头要跟手，不能拖泥带水；换位置时才慢慢过去
	var quick: float = 1.0 - exp(-delta * 34.0)
	_cam_at = _cam_at.lerp(g[0], quick)
	_cam_look = _cam_look.lerp(g[1], quick)
	var low: Transform3D = Transform3D(Basis(), _cam_at).looking_at(_cam_look, Vector3.UP)
	var shape: float = float(get_viewport().get_visible_rect().size.x) / maxf(1.0, get_viewport().get_visible_rect().size.y)
	var high: float = maxf(1.98, 3.25 / shape) * 0.5 / tan(deg_to_rad(camera.fov * 0.5)) * _top_zoom
	var over: Vector3 = Vector3(_focus.x, 0, _focus.z) * clampf(1.0 - _top_zoom, 0.0, 1.0) * 1.2
	var top: Transform3D = Transform3D(Basis(Vector3(0, 0, -1), Vector3(-1, 0, 0), Vector3(0, 1, 0)), over + Vector3(0, high, 0))
	var e: float = _view * _view * (3.0 - 2.0 * _view)
	camera.transform = low.interpolate_with(top, e)
	var y: float = camera.position.y
	stage.set_lamp_seen(smoothstep(Stage.LAMP_Y - 0.08, Stage.LAMP_Y - 0.36, y) * (1.0 - smoothstep(0.0, 0.25, _view)))


func _snap_camera() -> void:
	_view = 1.0 if _is_top() else 0.0
	_focus = replay.where[0] if state != PLACE else Spec.to_world(_hand.x, _hand.y, R)
	var g: Array = _goal()
	_cam_at = g[0]
	_cam_look = g[1]
	_place_camera(0.0)


# ───────────── 字 ─────────────

func _fill_hud(delta: float) -> void:
	_say[1] = maxf(0.0, float(_say[1]) - delta)
	_toast[1] = maxf(0.0, float(_toast[1]) - delta)
	var on: PackedInt32Array = game.on_table()
	var want: PackedInt32Array = game.legal()
	var v: Dictionary = {
		"title": game.rules.title() + ("，两人轮打" if game.game.players == 2 else "，自己练"),
		"players": game.game.players, "turn": game.game.turn, "winner": game.game.winner, "wins": wins,
		"next": want[0] if want.size() > 0 and state != ROLLING else -1, "on": on,
		"side": side, "up": up, "tilt": tilt, "dial": _dial * _dial * (3.0 - 2.0 * _dial),
		"say": _say[0], "say_a": minf(1.0, float(_say[1]) / 0.6), "say_bad": _say[2],
		"toast": _toast[0], "toast_a": minf(1.0, float(_toast[1]) / 0.4), "keys": _show_keys and not panel.visible,
	}
	if _last_speed >= 0.0:
		v.last_speed = _last_speed
	match state:
		PLACE: v.hint = "移鼠标摆母球，左键放下"
		AIM: v.hint = "按住左键：先往后拉，再往前推        E 打点    Tab 俯视    F2 调手感    H 全部按键"
		STROKE: v.hint = "松开就打" if bar_mode else ("往前推出去" if stroke.armed else "往后拉")
		ROLLING: v.hint = "按住空格快放"
		ARRANGE: v.hint = "左键拿起、放下    右键拿下台    G 摆好了"
	if state == STROKE and bar_mode:
		v.power = _bar()
	if _show_frames:
		v.frames = "画质%s，每秒 %d 帧，显卡一帧 %.1f 毫秒" % [easy.name(), Engine.get_frames_per_second(), RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())]
	if _asking:
		v.ask = "再按一次 Esc 退出，按别的键接着打"
	hud.view = v
	hud.queue_redraw()
