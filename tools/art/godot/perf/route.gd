extends Node
## 云端量帧：照正常玩的路线走一遍（开场 → 崖脚 → 残亭右头 → 走回崖脚 → 走回开场），每帧记下来。新旧两版都能跑。
var main: Node = null
var last: int = 0
var rows: PackedStringArray = PackedStringArray()
var phase: String = "wait"
var args: PackedStringArray
var out: String = ""
var fight: bool = false
var t0: int = 0
var turned: bool = false
var skip: bool = true
func _ready() -> void:
	args = OS.get_cmdline_user_args()
	process_priority = -1000
	out = args[args.find("--route") + 1]
	fight = args.has("--awake")
	Engine.max_fps = 0
	rows.append("t,room,state,x,ms,proc,phys,static_mb,tex_mb")
func _find_main() -> Node:
	var s: Node = get_tree().current_scene
	if s != null and s.get("canvas") != null and s.canvas.get_child_count() > 0: return s.canvas.get_child(0)
	return null
func _done(why: String) -> void:
	var f: FileAccess = FileAccess.open(out, FileAccess.WRITE); f.store_string("\n".join(rows)); f.close()
	print("route ", why, " frames ", rows.size())
	get_tree().quit(0); phase = "done"
func _process(_d: float) -> void:
	var now: int = Time.get_ticks_usec()
	var dt: float = float(now - last) / 1000.0
	last = now
	if main == null:
		main = _find_main()
		if main != null: print("main in tree at ms ", Time.get_ticks_msec())
		t0 = now
		return
	if phase == "done": return
	var p: Node = main.player
	rows.append("%.3f,%s,%s,%.1f,%.3f,%.3f,%.3f,%.0f,%.0f" % [float(now) / 1e6, main.room_id, main.state, p.position.x, dt,
		Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
		Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0])
	if main.state != "play": return
	p.use_ai_axis = true; p.ai_run = true; p.hp = 99999
	if main.enemy != null and not fight: main.enemy.passive = true
	if main.room != null and main.room.get("foes") != null and not fight:
		for f: Node2D in main.room.foes: f.passive = true
	if not turned:
		p.ai_axis = 1.0
		if main.room_id == "canting" and p.position.x > 5880.0: turned = true
	else:
		p.ai_axis = -1.0
		if main.room_id == "kaichang" and p.position.x < 3000.0: _done("ok")
	if now - t0 > 100000000: _done("timeout at %s %.0f" % [main.room_id, p.position.x])
