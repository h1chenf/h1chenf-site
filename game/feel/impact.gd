extends Node
## 打击反馈（12-22 新手感）：镜头顺着刀顶一下、墨顺着刀甩出去、临时的打击声、手柄震动。挂在 main 下面，叫 main.feel。
## F3 新旧手感来回切，F4 单独关打击声；分级表.json 改完切回游戏，在这里重读。

const Feel = preload("res://feel/feel.gd")
const PX_PER_M: float = 34.285714
const SFX: String = "res://feel/sfx/"
## 声音名 → 几个变体（feel/sfx/<名字>_1.wav …），轮着放，同一招连着砍也不是一模一样的一声
const SOUNDS: Dictionary = {"swing": 3, "cut": 3, "heavy": 2, "kill": 2, "box": 2, "parry": 2, "thud": 2, "break": 1, "hurt": 2}

var main: Node = null
var kick: Vector2 = Vector2.ZERO            # 镜头现在被顶开多少（640×360 画面里的像素），main._place_camera 加上去
var log: Array = []                         # 最近的反馈（自检看）
var swings: int = 0                         # 放过几次挥刀声（自检看）

var _k_a: Vector2 = Vector2.ZERO
var _k_t: float = 9.0
var _snd: Dictionary = {}
var _turn: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _pi: int = 0
var _pad: int = -1                          # 上一次按键来自哪只手柄；-1 = 键盘
var _toast: Label = null
var _toast_t: float = 0.0


func _ready() -> void:
	for n: String in SOUNDS:
		var list: Array = []
		for i: int in range(int(SOUNDS[n])):
			var path: String = "%s%s_%d.wav" % [SFX, n, i + 1]
			if FileAccess.file_exists(path):
				var w: AudioStreamWAV = AudioStreamWAV.load_from_file(path)
				if w != null:
					list.append(w)
		_snd[n] = list
	if OS.get_cmdline_user_args().has("--feeltest"):       # 云端自检：feel/feel_test.gd
		var ft: Node = load("res://feel/feel_test.gd").new()
		ft.main = main
		add_child(ft)
	for i: int in range(10):
		var a: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(a)
		_players.append(a)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_IN and is_node_ready():
		var why: String = Feel.load_table()
		if why != "":
			toast(why, 4.0)
		main.reload_shell()                 # 12-24 壳阶段表.json 也在这时重读


func _process(delta: float) -> void:
	var real: float = delta / maxf(Engine.time_scale, 0.01)
	_k_t += real
	kick = _k_a * exp(-_k_t * 13.0) * cos(_k_t * 41.0) if _k_t < 0.35 else Vector2.ZERO
	if _toast_t > 0.0:
		_toast_t -= real
		if _toast_t <= 0.0 and _toast != null:
			_toast.visible = false


# ---------------- 开关 ----------------

## main._input 先问这里。返回 true = 这个键收下了。
func key(e: InputEvent) -> bool:
	if e is InputEventJoypadButton:
		_pad = e.device
		return false
	var k: InputEventKey = e as InputEventKey
	if k == null:
		return false
	_pad = -1
	if not k.pressed or k.echo:
		return false
	if k.physical_keycode == KEY_F3:
		switch(not Feel.on)
		return true
	if k.physical_keycode == KEY_F4:
		Feel.sound = not Feel.sound
		toast("打击声：开" if Feel.sound else "打击声：关")
		return true
	return false


func switch(on: bool) -> void:
	Feel.on = on
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e.has_method("feel_body"):
			e.feel_body().reset()               # 正飞着、僵着的先放回地上，两套不会串
	if main != null and main.player != null:
		main.player._stop = 0.0
		main.player.actor.set_process(true)
	toast("新手感（F3 换回旧的，F4 关打击声）" if on else "旧手感（F3 换成新的）", 2.2)


func toast(s: String, sec: float = 1.4) -> void:
	if main == null or main.ui == null:
		return
	if _toast == null:
		_toast = main._label("", 12, Color(0.62, 0.62, 0.60), Rect2(0, 316, 640, 20), HORIZONTAL_ALIGNMENT_CENTER)
	_toast.text = s
	_toast.visible = true
	_toast_t = sec


# ---------------- 几种反馈 ----------------

## 砍中了。h 见 feel/feel.gd 的 hit。
func strike(e: Node, h: Dictionary, dir: int, kill: bool, broke: bool) -> void:
	var heavy: bool = bool(h["heavy"])
	var sp: Vector2 = h["spray"]
	var v: Vector2 = Vector2(sp.x * float(dir), sp.y)
	_ink(e, h["at"], v, 3 if kill or broke else 2 if heavy else 1)
	_note("kill" if kill else "break" if broke else "heavy" if heavy else "cut")
	push(Vector2(v.x, -v.y), Feel.num("镜头/砍死" if kill or broke else "镜头/重刀" if heavy else "镜头/轻刀", 1.0))
	var hard: bool = e.has_method("_hit_from_front") and bool(e.get("_last_front"))      # 砍在箱面上：闷响
	if kill:
		play("kill")
	elif broke:
		play("break")
	elif hard:
		play("box", 0.0 if heavy else -5.0)
	else:
		play("heavy" if heavy else "cut")
	if kill or broke:
		rumble(0.5, 1.0, 0.20)
	elif heavy:
		rumble(0.4, 0.7, 0.14)
	else:
		rumble(0.3, 0.0, 0.06)
	if (kill or broke) and e.has_method("feel_body") and bool(e.feel_body().big()):
		main.slowmo(Feel.num("精英瘫倒和砍死时慢镜/几倍速", 0.5), Feel.num("精英瘫倒和砍死时慢镜/多久", 0.22))


func parry(_at: Vector2, face: float) -> void:
	_note("parry")
	push(Vector2(-face, 0.0), Feel.num("镜头/架住", 2.0))
	play("parry")
	rumble(0.8, 0.3, 0.09)


func hurt(dir: float) -> void:
	_note("hurt")
	push(Vector2(dir, -0.3), Feel.num("镜头/挨打", 3.5))
	play("hurt")
	rumble(0.3, 0.8, 0.18)


## 敌人飞出去落地。
func thud(e: Node) -> void:
	_note("thud")
	var heavy: bool = str(e.feel_body().tier) == "重甲小怪"
	push(Vector2(0.0, 1.0), Feel.num("镜头/落地", 1.5) * (2.0 if heavy else 1.0))
	play("thud", 2.0 if heavy else -2.0)


## 刀挥出去（砍没砍中都有），很轻。
func swing(heavy: bool) -> void:
	swings += 1
	play("swing", -6.0 if heavy else -10.0)


## 镜头往 dir 顶一下再弹回来（不是乱抖）。
func push(dir: Vector2, px: float) -> void:
	if px <= kick.length():
		return
	_k_a = dir.normalized() * px
	_k_t = 0.0
	kick = _k_a


## 墨顺着刀甩出去。油画里的敌人交给各自的画法（foe_view / crane_view），像素里的落壁影自己画。
func _ink(e: Node, at: Vector2, v: Vector2, power: int) -> void:
	var src: Node = e.get("crane") if e.get("crane") != null else e
	if src.get("fxq") != null and src.get("X0_PX") != null:
		src.fxq.append({"n": "slice", "x": (at.x - float(src.X0_PX)) / PX_PER_M - 9.4, "z": (float(src.ground_y) - at.y) / PX_PER_M,
			"d": signf(v.x), "vx": v.x, "vz": v.y, "p": power, "k": 0})
	elif src.has_method("slice"):
		src.slice(at, v, power)


func play(n: String, db: float = 0.0) -> void:
	if not Feel.sound or not _snd.has(n) or (_snd[n] as Array).is_empty():
		return
	var list: Array = _snd[n]
	_turn[n] = (int(_turn.get(n, 0)) + 1) % list.size()
	var a: AudioStreamPlayer = _players[_pi]
	_pi = (_pi + 1) % _players.size()
	a.stream = list[int(_turn[n])]
	a.volume_db = Feel.num("音量", -5.0) + db
	a.pitch_scale = randf_range(0.94, 1.06)
	a.play()


func rumble(weak: float, strong: float, sec: float) -> void:
	if _pad >= 0:
		Input.start_joy_vibration(_pad, weak, strong, sec)


func _note(s: String) -> void:
	log.append(s)
	if log.size() > 64:
		log.pop_front()
