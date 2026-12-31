extends RefCounted
## 主角碎开，刀掉在地上那两声，跟碎掉、剪线、雨分开录下来，看刀露出多少、盖没盖住剪线。真的快慢，一回两秒半。
##   godot --headless --path taper -- --script=/…/引擎里碎二十回.gd --out=/…/目录 [--deaths=碎过几回]
## 录完跑 rec_fall.py。
const SPOTS: Array = [["cliff", 20.0], ["crane", -9.0], ["crane", 0.0], ["tailor", 0.0], ["upper", 10.0]]          # 哪间、站哪儿：大雨石板、残亭外头、檐下、戏台、木板
const HOW: PackedStringArray = ["站着", "跑着", "跳着", "砍到一半"]
var m: Node3D
var recs: Dictionary[String, AudioEffectRecord] = {}
var log_: Array = []
var n: int = 0
var clock: AudioStreamPlayer = AudioStreamPlayer.new()        # 没声音的一条，只拿它看录到第几秒：云端混声音的钟比真的钟慢一点，格数换房间时又会停，两样都对不上
var t0: float = 0.0


func run(main: Node3D) -> void:
	m = main
	var tree: SceneTree = m.get_tree()
	var h: Node3D = m.hero
	seed(int(m.args.get("seed", "5")))
	recs["all"] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, recs["all"])
	for k: String in ["me", "rain", "under", "sword", "snip"]:
		AudioServer.add_bus(1)                    # 总线只能往左边的送，录音的几条要插在最左头；声音那边记着的是第几条，跟着挪
		m.sound._bus += 1
		AudioServer.set_bus_name(1, k)
		AudioServer.set_bus_send(1, &"Master")
		recs[k] = AudioEffectRecord.new()
		AudioServer.add_bus_effect(1, recs[k])
	m.sound._open = &"me"
	m.sound._thread.bus = &"snip"
	AudioServer.set_bus_send(AudioServer.get_bus_index("雨"), &"rain")
	AudioServer.set_bus_send(AudioServer.get_bus_index("黑下去"), &"under")
	AudioServer.add_bus()                         # 掉下来的刀跟别的走同一条，要分开录：给它另开一条一模一样的，连闷到多少都是同一个数
	AudioServer.set_bus_name(AudioServer.bus_count - 1, "黑下去的刀")
	AudioServer.set_bus_send(AudioServer.bus_count - 1, &"sword")
	AudioServer.add_bus_effect(AudioServer.bus_count - 1, m.sound._dull)
	m.sound._fallen.bus = &"黑下去的刀"
	m.shards.knocked.connect(func(x: float, hard: float, tip: bool) -> void: log_.append([(clock.get_playback_position() - t0) * 60.0, "磕", m.room_id, m.sound.air, snappedf(hard, 0.01), "尖" if tip else "柄", snappedf(m.shards.sword.global_basis.y.y, 0.01), snappedf(m.sound._under, 0.01), m._fall]))
	var still: AudioStreamWAV = AudioStreamWAV.new()
	still.mix_rate = 8000
	var none: PackedByteArray = PackedByteArray()
	none.resize(8000 * 300)
	still.data = none
	clock.stream = still
	m.add_child(clock)
	clock.play()
	m.set_deaths(int(m.args.get("deaths", "0")))
	var going: bool = false
	for spot: Array in SPOTS:
		m.enter_room(spot[0])
		for how: String in HOW:
			m.set_deaths(int(m.args.get("deaths", "0")))
			h.pad.ghost = true
			h.pad.fake.clear()
			h.reset(Vector2(spot[1], m.room.height(spot[1])), 1)
			h.safe_t = 9999
			h.blade.hold(how != "站着")
			h._keep = 400
			m.cam.snap()
			for i: int in 60:
				await _tick(tree)
			if not going:
				going = true
				for k: String in recs:
					recs[k].set_recording_active(true)
				n = 0
				t0 = clock.get_playback_position()
				log_.clear()
				m.sound.heard.clear()
			match how:
				"跑着":
					h.pad.fake["right"] = true
					h.pad.fake["run"] = true
				"跳着":
					h.pad.fake["right"] = true
					h.pad.press("jump")
				"砍到一半":
					h.pad.press("attack")
			for i: int in {"跑着": 30, "跳着": 16, "砍到一半": 14}.get(how, 6):
				await _tick(tree)
			h.pad.fake.clear()
			log_.append([(clock.get_playback_position() - t0) * 60.0, "# " + how, m.room_id, m.sound.air, h.shell_at()])
			h.hp = 0
			h._take("hurt", 3, 5)
			m.sound.hurt(h.shell_at(), false, true)
			h._die()
			for i: int in m.falls() + 30:
				await _tick(tree)
	DirAccess.make_dir_recursive_absolute(m.args["out"])
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/碎_%s.wav" % [m.args["out"], k])
	var f: FileAccess = FileAccess.open("%s/碎.json" % m.args["out"], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	tree.quit()


func _tick(tree: SceneTree) -> void:
	await tree.physics_frame
	n += 1
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("黑下去的刀"), AudioServer.get_bus_volume_db(AudioServer.get_bus_index("黑下去")))
	for e: String in m.sound.heard:
		log_.append([(clock.get_playback_position() - t0) * 60.0, e, m.room_id, m.sound.air])
	m.sound.heard.clear()
