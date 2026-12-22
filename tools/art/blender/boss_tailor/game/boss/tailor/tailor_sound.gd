extends Node
## 她自己的声音：每段动作第几格响什么，写在动作表里（fight_table.py 的 SOUNDS），走到那一格就放。
## 用户说先不用出声音，所以默认没有 wav，她不出声；等他开口再做，做好放进 DIR 就会响。F4 和全游戏的打击声一起关。

const Feel = preload("res://feel/feel.gd")       # 别给它写类型：写了，F4 那个开关会被当成常数
const DIR: String = "res://boss/tailor/data/sfx"

var foe: Node2D
var players: Array[AudioStreamPlayer] = []
var pi: int = 0
var snd: Dictionary = {}                     # 声音名 → 几个变体
var _serial: int = -1
var _t: int = -1
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _ready() -> void:
	if not DirAccess.dir_exists_absolute(DIR):
		set_process(false)
		return
	for f: String in DirAccess.get_files_at(DIR):
		if f.ends_with(".wav"):
			var n: String = f.get_slice("_", 0)
			if not snd.has(n):
				snd[n] = []
			(snd[n] as Array).append(AudioStreamWAV.load_from_file(DIR.path_join(f)))
	for i: int in range(8):
		var a: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(a)
		players.append(a)


func _process(_delta: float) -> void:
	if foe == null or foe.clip.is_empty():
		return
	if foe._serial != _serial:
		_serial = foe._serial
		_t = -1
	var now: int = foe._tick()
	for e: Array in foe.clip.get("snd", []):
		if int(e[0]) > _t and int(e[0]) <= now:
			play(str(e[1]), float(e[2]))
	_t = now


func play(n: String, db: float) -> void:
	if not Feel.sound or not snd.has(n):
		return
	var a: AudioStreamPlayer = players[pi]
	pi = (pi + 1) % players.size()
	a.stream = snd[n][_rng.randi() % (snd[n] as Array).size()]
	a.volume_db = Feel.num("音量", -5.0) + db
	a.pitch_scale = _rng.randf_range(0.94, 1.06)
	a.play()
