extends Node
## 游戏里的声音。雨、脚步、剪线、架住、砍中是音频总监给的（脚本算出来的）；挥刀、挨打还是旧试玩版搬来的临时货。
## 每样放多大、剪断在第几秒、什么样的地方用哪种雨和脚步，都在 sfx/sfx_table.json，那是一整套对好的，别单独改哪一个。
## 地方只认样子，不认房间名：房间在 airs 里填 street、open、eaves、indoor，见 rooms/room.gd。没填就没有雨。
## 架住、砍中飞宇还没挑，先放推荐的；挑了别的，同名盖进 sfx/hit/ 就行，个数要一样。这几个导入时设成不压缩（compress/mode=0）。
## 总音量放小几分贝，末了挂一个硬限幅，只有两下重的叠在一起才碰得到。别挂压缩、别把限幅的门槛往下拉：打铁声的头几毫秒会被压小。

const DIR: String = "res://core/sfx/"
const KINDS: Dictionary[String, int] = {"swing": 3, "hurt": 2}         ## 临时的
const HITS: Dictionary[String, int] = {"parry": 4, "cut": 5, "heavy": 3}
const RAINS: PackedStringArray = ["indoor", "street", "open", "eaves"]
const GROUNDS: PackedStringArray = ["wet", "dry", "shell"]
const PACE: Dictionary[String, int] = {"walk": 4, "run": 3}          ## 一只脚各有几个
const SNIPS: Dictionary[String, int] = {"first": 4, "wake": 4, "burst": 4}
const RAIN_BUS: StringName = &"雨"
const CLEAR: float = 20500.0         ## 低通开到这儿就等于没有
const HUSH: Vector2 = Vector2(400.0, -11.0)      ## 碎了、黑下去：雨闷到多少赫兹以下、再小几分贝。别收到没有，雨声骤停留给假开场和真结局
const CROSS: int = 30                ## 换一种雨，两段叠几格
const BURST_LATE: int = 3            ## 架崩：打铁声以后几格线才绷断
const LAND_LOUD: float = 2.0         ## 落地先拿跑步的顶着，加几分贝

var on: bool = true
var heard: Array[String] = []        ## 刚放过哪些，自检看这个。关着声音也记
var air: String = ""                 ## 现在是哪种地方
var hush: bool = false
var table: Dictionary = {}
var _snd: Dictionary[String, Array] = {}
var _turn: Dictionary[String, int] = {}
var _last: Dictionary[String, int] = {}
var _players: Array[AudioStreamPlayer] = []
var _i: int = 0
var _side: int = 0                   # 下一步是哪只脚
var _later: Array[Dictionary] = []   # 过几格再放的
var _rain: Dictionary[String, AudioStreamPlayer] = {}
var _amount: Dictionary[String, float] = {}      # 每种雨放着几成
var _cross: float = 1.0 / CROSS
var _bus: int = -1
var _pass: AudioEffectLowPassFilter = AudioEffectLowPassFilter.new()
var _veil: Vector2 = Vector2(log(CLEAR), 0.0)    # 闷到哪儿了：低通开到多少（取对数，听着才匀）、小了几分贝
var _veil_to: Vector2 = _veil
var _veil_by: Vector2 = Vector2.ZERO


func _ready() -> void:
	table = JSON.parse_string(FileAccess.get_file_as_string(DIR + "sfx_table.json"))
	for k: String in KINDS:
		var list: Array = []
		for i: int in KINDS[k]:
			list.append(load("%s%s_%d.wav" % [DIR, k, i + 1]))
		_snd[k] = list
	for k: String in HITS:
		var list: Array = []
		for i: int in HITS[k]:
			list.append(load("%shit/%s_%d.wav" % [DIR, k, i + 1]))
		_snd[k] = list
	for k: String in SNIPS:
		var list: Array = []
		for ear: String in ["l", "r"]:
			for i: int in SNIPS[k]:
				list.append(load("%ssnip/%s_%s_%d.wav" % [DIR, k, ear, i + 1]))
		_snd[k] = list
	for g: String in GROUNDS:
		for s: int in (table["step"][g] as Array).size():
			for how: String in PACE:
				for foot: String in ["l", "r"]:
					var list: Array = []
					for i: int in PACE[how]:
						list.append(load("%sstep/%s/%d/%s_%s_%d.ogg" % [DIR, g, s, how, foot, i + 1]))
					_snd["%s/%d/%s_%s" % [g, s, how, foot]] = list
	for i: int in 12:
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)
	var top: AudioEffectHardLimiter = AudioEffectHardLimiter.new()
	top.ceiling_db = table["master"]["limiter_ceiling_db"]
	top.pre_gain_db = table["master"]["db"]                  # 总线自己的音量排在限幅后头，在那儿减的话，单独一下重的也会先碰顶
	AudioServer.add_bus_effect(0, top)
	_bus = AudioServer.bus_count
	AudioServer.add_bus(_bus)
	AudioServer.set_bus_name(_bus, RAIN_BUS)
	_pass.cutoff_hz = CLEAR
	AudioServer.add_bus_effect(_bus, _pass)
	for k: String in RAINS:
		var s: AudioStreamOggVorbis = load("%srain/%s.ogg" % [DIR, k])
		s.loop = true
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		p.stream = s
		p.bus = RAIN_BUS
		add_child(p)
		_rain[k] = p
		_amount[k] = 0.0


## 每个物理帧走一格。慢镜、停住的时候雨照样下。
func step() -> void:
	for d: Dictionary in _later:
		d["wait"] -= 1
		if d["wait"] <= 0:
			(d["go"] as Callable).call()
	_later = _later.filter(func(d: Dictionary) -> bool: return d["wait"] > 0)
	_veil.x = move_toward(_veil.x, _veil_to.x, _veil_by.x)
	_veil.y = move_toward(_veil.y, _veil_to.y, _veil_by.y)
	_pass.cutoff_hz = exp(_veil.x)
	AudioServer.set_bus_effect_enabled(_bus, 0, _veil.x < log(CLEAR) - 0.001)
	AudioServer.set_bus_volume_db(_bus, _veil.y)
	var want: String = _place().get("rain", "")
	for k: String in RAINS:
		_amount[k] = move_toward(_amount[k], float(k == want), _cross)
		var p: AudioStreamPlayer = _rain[k]
		if _amount[k] <= 0.0:
			p.stop()
			continue
		p.volume_db = float(table["rain"]["db"]) + linear_to_db(sqrt(_amount[k]))       # 两段雨互不相干，这么叠着换，听着一直一样大
		if on and not p.playing:
			p.play(randf() * p.stream.get_length())


func _place() -> Dictionary:
	return table["places"].get(air, {})


## 走到哪种地方了，用几格换过去。
func enter(place: String, frames: int = CROSS) -> void:
	if place == air:
		return
	air = place
	_cross = 1.0 / frames
	_aim(frames)


## 碎了：雨闷下去；放开：慢慢回来。
func veil(down: bool, frames: int) -> void:
	hush = down
	_aim(frames)


func _aim(frames: int) -> void:
	var at: Dictionary = _place()
	var hz: float = at.get("lowpass_hz", CLEAR)
	var db: float = at.get("rain_db", 0.0)
	if hush:
		hz = minf(hz, HUSH.x)
		db = minf(db, HUSH.y)
	_veil_to = Vector2(log(hz), db)
	_veil_by = (_veil_to - _veil).abs() / maxf(frames, 1.0)


## 打击那几样。正式的照表里的数，不跟上回一样；临时的几个轮着放。
func play(k: String, db: float = 0.0) -> void:
	if HITS.has(k):
		var j: float = table["hit"]["pitch"]
		_put(k, _fresh(k), float(table["hit"][k]) + db, 1.0 + randf_range(-j, j))
		return
	_turn[k] = (_turn.get(k, 0) + 1) % _snd[k].size()
	_put(k, _snd[k][_turn[k]], db - 5.0, randf_range(0.94, 1.06))


## 一只脚沾地。shell = 壳的第几段；land = 跳下来落地。左右脚轮着来，同一个声音不连着放两次。
func tread(shell: int, run: bool, land: bool) -> void:
	var g: String = _place().get("step", "dry")
	var row: Array = table["step"][g]
	shell = mini(shell, row.size() - 1)
	_side = 1 - _side
	var k: String = "%s/%d/%s_%s" % [g, shell, "run" if run or land else "walk", "lr"[_side]]
	var j: Dictionary = table["step"]["jitter"]
	_put(k, _fresh(k), float(row[shell]) + randf_range(-j["db"], j["db"]) + (LAND_LOUD if land else 0.0), 1.0 + randf_range(-j["pitch"], j["pitch"]))


## 剪线：first 头一次碎、wake 以后每次碎、burst 架刀被打崩。wait = 过几格再放。
func snip(k: String, wait: int = 0) -> void:
	var go: Callable = func() -> void: _put(k, _fresh(k), table["snip"][k]["db"], 1.0)
	if wait <= 0:
		go.call()
	else:
		_later.append({"wait": wait, "go": go})


## 架刀被打崩：铁还是撞上了，紧跟着线绷断。
func burst() -> void:
	play("parry")
	snip("burst", BURST_LATE)


## 剪断的那一刻在文件的第几格，要提前这么多开始放。
func lead(k: String) -> int:
	return roundi(float(table["snip"][k]["cut_at"]) * Engine.physics_ticks_per_second)


## 随便挑一个，不跟上回一样。
func _fresh(k: String) -> AudioStream:
	var n: int = _snd[k].size()
	_last[k] = (_last[k] + randi_range(1, n - 1)) % n if _last.has(k) else randi() % n
	return _snd[k][_last[k]]


func _put(k: String, s: AudioStream, db: float, pitch: float) -> void:
	heard.append(k)
	if heard.size() > 64:
		heard.pop_front()
	if not on:
		return
	_i = (_i + 1) % _players.size()
	var p: AudioStreamPlayer = _players[_i]
	p.stream = s
	p.volume_db = db
	p.pitch_scale = pitch
	p.play()
