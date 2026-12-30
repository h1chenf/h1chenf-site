extends SceneTree
# 照“怎么装”里写的规矩，在引擎里从头放一遍新的五样：挥刀提前几格、架崩晚四格垫挨打、要命的一下挨打小三分贝
const D: String = "res://sfx/"
var rec: AudioEffectRecord = AudioEffectRecord.new()
var tick: int = -30
var q: Array = []
var log_: Array = []
var t: Dictionary = {}
var last: Dictionary = {}
var pool: Array[AudioStreamPlayer] = []
var k: int = 0
var rain: AudioStreamPlayer
func at(sec: float, f: Callable) -> void: q.append([roundi(sec * 60.0), f])
func snd(path: String, n: int, ext: String, db: float, pitch: float) -> void:
	var i: int = randi() % n
	if last.get(path, -1) == i: i = (i + 1) % n
	last[path] = i
	var p: AudioStreamPlayer = pool[k % pool.size()]; k += 1
	p.stream = load("%s%s%d.%s" % [D, path, i + 1, ext]); p.volume_db = db; p.pitch_scale = 1.0 + randf_range(-pitch, pitch); p.play(); log_.append([tick, path + str(i + 1)])
func swing(sec: float, how: String) -> void: at(sec - float(t["swing"]["peak_at"][how]), func() -> void: snd("swing/%s_" % how, int(t["swing"]["n"][how]), "wav", t["swing"]["db"], t["swing"]["pitch"]))
func hurt(sec: float, s: int, db: float = 0.0) -> void: at(sec, func() -> void: snd("hurt/%d/hurt_" % s, 4, "wav", float(t["hurt"]["db"]) + db, t["hurt"]["pitch"]))
func hit(sec: float, w: String, n: int) -> void: at(sec, func() -> void: snd("hit/%s_" % w, n, "wav", t["hit"][w], t["hit"]["pitch"]))
func land(sec: float, s: int) -> void: at(sec, func() -> void: snd("step/wet/%d/land_" % s, 4, "ogg", t["step"]["land"]["wet"][s], .03))
func _initialize() -> void:
	seed(4); t = JSON.parse_string(FileAccess.get_file_as_string(D + "sfx_table.json"))
	var top: AudioEffectHardLimiter = AudioEffectHardLimiter.new(); top.ceiling_db = t["master"]["limiter_ceiling_db"]; top.pre_gain_db = t["master"]["db"]; AudioServer.add_bus_effect(0, top); AudioServer.add_bus_effect(0, rec)
	for i: int in 16: var p: AudioStreamPlayer = AudioStreamPlayer.new(); root.add_child(p); pool.append(p)
	var r: AudioStreamPlayer = AudioStreamPlayer.new(); var s: AudioStreamOggVorbis = load(D + "rain/street.ogg"); s.loop = true; r.stream = s; r.volume_db = t["rain"]["db"]; root.add_child(r); rain = r
	var n: int = 0; var bad: int = 0
	for g: String in ["swing/light_", "swing/heavy_", "burn/burn_"]:
		for i: int in (5 if "light" in g else 3 if "heavy" in g else 4): n += 1; bad += int(load("%s%s%d.wav" % [D, g, i + 1]) == null)
	for i: int in 4:
		for j: int in 4: n += 1; bad += int(load("%shurt/%d/hurt_%d.wav" % [D, i, j + 1]) == null)
		for j: int in 3: n += 1; bad += int(load("%sshatter/%d/shatter_%d.wav" % [D, i, j + 1]) == null)
		for g: String in ["wet", "dry", "shell"]:
			for j: int in 4: n += 1; bad += int(load("%sstep/%s/%d/land_%d.ogg" % [D, g, i, j + 1]) == null)
	print("新声音 ", n, " 个，读不出来的 ", bad)
	# 0-3 秒：空挥、砍中；3-7：四段各挨一下；7-11：四段各落地；11-：架崩；13-：要命
	swing(.5, "light"); swing(1.0, "light"); hit(1.0, "cut", 5); swing(1.8, "heavy"); swing(2.5, "heavy"); hit(2.5, "heavy", 3)
	for i: int in 4: hurt(3.5 + i * .9, i); land(7.2 + i * 1.3, i)
	hit(12.8, "parry", 4); at(12.85 - .02, func() -> void: snd("snip/burst_l_", 4, "wav", t["snip"]["burst"]["db"], 0.)); at(12.8 + float(t["hurt"]["guard_break"]["late"]), func() -> void: snd("hurt/2/hurt_", 4, "wav", float(t["hurt"]["db"]) + float(t["hurt"]["guard_break"]["db"]), .04))
	for i: int in 4: hurt(14.0 + i * 1.2, i, t["hurt"]["fatal_db"]); at(14.0 + i * 1.2, func() -> void: snd("shatter/%d/shatter_" % i, 3, "wav", t["shatter"]["db"], .03))
	at(19.2, func() -> void: snd("burn/burn_", 4, "wav", t["burn"]["db"], .04))
func _physics_process(_d: float) -> bool:
	tick += 1
	if tick == -20: rain.play()
	if tick == 0: rec.set_recording_active(true)
	for e: Array in q:
		if e[0] == tick: (e[1] as Callable).call()
	if tick == 60 * 21:
		rec.get_recording().save_to_wav("res://out.wav"); var f: FileAccess = FileAccess.open("res://log.json", FileAccess.WRITE); f.store_string(JSON.stringify(log_)); f.close(); return true
	return false
