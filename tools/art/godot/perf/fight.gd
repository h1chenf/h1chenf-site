extends Node
## 云端量打架时的每帧时间：残亭里从左打到右（鹤 + 六只洇影全醒着），普攻、技能、闪、架、跳乱按，每帧记下来。
var main: Node = null
var last: int = 0
var ms: Array = []
var out: String = ""
var n: int = 0
var room: String = "canting"
var ids: Array = []
var wait: int = 0
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	room = a[a.find("--fight") + 1]
	process_priority = -1000
	rng.seed = 7
func _process(_d: float) -> void:
	var now: int = Time.get_ticks_usec(); var dt: float = float(now - last) / 1000.0; last = now
	if main == null:
		var s: Node = get_tree().current_scene
		if s != null and s.get("canvas") != null and s.canvas.get_child_count() > 0: main = s.canvas.get_child(0)
		return
	var p: Node = main.player
	if main.state != "play": return
	if n == 0:
		# 照正常玩那样走进去（图在路上、在雾里备好），进了那间才开始量
		p.use_ai_axis = true; p.ai_run = true; p.ai_axis = 1.0; p.hp = 99999
		if main.room_id != room:
			if main.room_id == "kaichang" and p.position.x < 3200.0: p.position = Vector2(3250, 219)
			elif main.room_id == "luobiying":
				wait += 1
				if main.enemy != null: main.enemy.passive = true
				p.ai_axis = 0.0
				if wait > 900: p.position = Vector2(maxf(p.position.x, 4600.0), 329); p.ai_axis = 1.0
			return
		ids = ["chansi", "fanyao", "chuanzhen", "huifeng", "liebei", "yishan", "feisuo", "jianzhu", "huizhen"]
	n += 1
	if n > 30: ms.append([dt, p.position.x, n, str(p.skills.running())])
	p.hp = 99999
	var foe: Node2D = null
	for e: Node2D in ([main.enemy] if main.enemy != null else []) + main.room.foes:
		if is_instance_valid(e) and float(e.get("hp")) > 0.0 and (foe == null or absf(_x(e) - p.position.x) < absf(_x(foe) - p.position.x)): foe = e
	if foe == null: _end("打完了"); return
	var dx: float = _x(foe) - p.position.x
	p.ai_run = true
	p.ai_axis = signf(dx) if absf(dx) > 55.0 else 0.0
	if n % 9 == 0 and absf(dx) < 90.0:
		var r: float = rng.randf()
		if r < 0.55: p.do_attack()
		elif r < 0.8 and not ids.is_empty(): p.skills.press(ids[rng.randi() % ids.size()])
		elif r < 0.88: p.do_dodge()
		elif r < 0.95: p.do_parry()
		else: p.do_jump()
	if n > 5400: _end("到点")
func _x(e: Node2D) -> float:
	return float(e.get("px")) if e.get("px") != null else e.global_position.x
func _end(why: String) -> void:
	var v: Array = ms.map(func(r: Array) -> float: return r[0]); v.sort(); var k: int = v.size()
	var worst: Array = ms.duplicate(); worst.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	print("%s %s %d帧 中位 %.2f p95 %.2f p99 %.2f 最大 %.2f  >8ms %d  >16ms %d" % [room, why, k, v[k/2], v[int(k*.95)], v[int(k*.99)], v[k-1], v.filter(func(x: float) -> bool: return x > 8.0).size(), v.filter(func(x: float) -> bool: return x > 16.0).size()])
	print("最慢的几帧 ", worst.slice(0, 8))
	get_tree().quit(0); set_process(false)
