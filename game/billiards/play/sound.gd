extends Node3D
## 声音：出杆、撞球、吃库、磕袋角、进袋、球在台呢上滚。文件是 tools/billiards/make_sounds.py 照物理算出来的，不是录音。
## 每种分几档力度，再按撞得多快定大小声。一帧里撞好多下（开球）也按先后排开，不会糊成一声。

const Spec: GDScript = preload("res://billiards/sim/table_spec.gd")
const Solver: GDScript = preload("res://billiards/sim/solver.gd")

const DIR: String = "res://billiards/sound/"
const LEAD: float = 0.020                      # 每个文件开头空着多少秒
const VOICES: int = 28                         # 最多同时响几声

## 每种声音：几档力度（米每秒）、每档几个花样、最重那档多大声（分贝）、速度差十倍时差几分贝、多轻以下就不出声
const KINDS: Dictionary = {
	"ball": [[0.35, 1.0, 2.6, 6.5], "abc", -2.0, 17.0, 0.03],
	"cue": [[0.6, 2.2, 6.0], "ab", -3.0, 13.0, 0.0],
	"rail": [[0.6, 2.0, 5.0], "ab", -4.0, 16.0, 0.04],
	"jaw": [[0.8, 3.0], "", -4.0, 15.0, 0.05],
	"pocket": [[0.5, 1.6, 4.0], "ab", -5.0, 8.0, 0.0],
	"slate": [[12.0], "ab", -5.0, 26.0, 3.6],
}

var volume: float = 0.8: set = _set_volume
var heard: Dictionary = {}                     # 每种响过几次，自检用

var _bus: int = -1
var _wav: Dictionary = {}
var _voices: Array[AudioStreamPlayer3D] = []
var _free_at: PackedFloat64Array = PackedFloat64Array()
var _roll: AudioStreamPlayer
var _roll_db: float = -60.0
var _clock: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _ready() -> void:
	# 自己开一条声道：调大小、防爆音都在这条上，不碰主游戏的
	_bus = AudioServer.bus_count
	AudioServer.add_bus(_bus)
	AudioServer.set_bus_name(_bus, "台球")
	var cap: AudioEffectHardLimiter = AudioEffectHardLimiter.new()
	cap.pre_gain_db = 6.0                          # 平时的轻碰也得听得见；开球那一下由限幅兜住，不会爆
	cap.ceiling_db = -0.5
	AudioServer.add_bus_effect(_bus, cap)
	for kind: String in KINDS:
		var takes: String = KINDS[kind][1]
		for k: int in KINDS[kind][0].size():
			for j: int in maxi(1, takes.length()):
				var name: String = kind + ("_%d" % k if kind != "slate" else "_") + (takes[j] if takes != "" else "")
				_wav[name] = AudioStreamWAV.load_from_file(DIR + name + ".wav")
	for _k: int in VOICES:
		var p: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
		p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED      # 只分左右，不按远近衰减：镜头拉远了也听得清
		p.panning_strength = 0.6
		p.bus = "台球"
		add_child(p)
		_voices.append(p)
	_free_at.resize(VOICES)
	var hiss: AudioStreamWAV = AudioStreamWAV.load_from_file(DIR + "roll.wav")
	hiss.loop_mode = AudioStreamWAV.LOOP_FORWARD
	hiss.loop_end = int(hiss.get_length() * hiss.mix_rate)
	_roll = AudioStreamPlayer.new()
	_roll.stream = hiss
	_roll.bus = "台球"
	_roll.volume_db = -60.0
	add_child(_roll)
	_set_volume(volume)


func _exit_tree() -> void:
	var k: int = AudioServer.get_bus_index("台球")
	if k > 0:
		AudioServer.remove_bus(k)


func _set_volume(x: float) -> void:
	volume = clampf(x, 0.0, 1.0)
	if _bus > 0:
		var k: int = AudioServer.get_bus_index("台球")
		AudioServer.set_bus_mute(k, volume < 0.01)
		AudioServer.set_bus_volume_db(k, linear_to_db(maxf(volume, 0.01) * maxf(volume, 0.01)))


## 一件事：撞球、吃库、磕袋角、进袋。late 是它比这一帧开头晚多少秒
func hear(e: Dictionary, late: float) -> void:
	var at: Vector3 = Spec.to_world(e.x, e.y, Spec.R)
	match int(e.kind):
		Solver.E_BALL:
			play("ball", e.speed, at, late)
			play("slate", e.speed, at, late)
		Solver.E_RAIL: play("rail", e.speed, at, late)
		Solver.E_JAW: play("jaw", e.speed, at, late)
		Solver.E_POCKET: play("pocket", e.speed, at, late)


func play(kind: String, speed: float, at: Vector3, late: float = 0.0) -> void:
	var how: Array = KINDS[kind]
	if speed < float(how[4]) or volume < 0.01:
		return
	heard[kind] = int(heard.get(kind, 0)) + 1
	var tiers: Array = how[0]
	var k: int = 0
	for j: int in tiers.size():                    # 挑力度最接近的一档
		if absf(log(maxf(speed, 0.01) / float(tiers[j]))) < absf(log(maxf(speed, 0.01) / float(tiers[k]))):
			k = j
	var takes: String = how[1]
	var name: String = kind + ("_%d" % k if kind != "slate" else "_") + (takes[_rng.randi() % takes.length()] if takes != "" else "")
	var loud: float = float(how[2]) + float(how[3]) * log(maxf(speed, 0.02) / float(tiers[tiers.size() - 1])) / log(10.0)
	var v: int = 0                                  # 找一个闲着的；都在响就抢最早那个
	for j: int in VOICES:
		if _free_at[j] < _free_at[v]:
			v = j
	var p: AudioStreamPlayer3D = _voices[v]
	p.stream = _wav[name]
	p.position = at
	p.volume_db = minf(loud, 0.0)
	p.pitch_scale = _rng.randf_range(0.97, 1.03)
	p.play(clampf(LEAD - late, 0.0, LEAD))
	_free_at[v] = _clock + p.stream.get_length()


## 每帧调一次：fast 是台上的球一共滚得多快（平方和开根）
func roll(fast: float, delta: float) -> void:
	_clock += delta
	var want: float = -60.0 if fast < 0.02 else clampf(-30.0 + 20.0 * log(fast) / log(10.0), -52.0, -19.0)
	_roll_db = lerpf(_roll_db, want, 1.0 - exp(-delta * (18.0 if want > _roll_db else 7.0)))
	if _roll_db > -55.0:
		if not _roll.playing:
			_roll.play(_rng.randf_range(0.0, 3.0))
		_roll.volume_db = _roll_db
		_roll.pitch_scale = lerpf(0.82, 1.35, clampf(fast / 6.0, 0.0, 1.0))
	elif _roll.playing:
		_roll.stop()
