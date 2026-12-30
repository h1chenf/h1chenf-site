extends RefCounted
## 站着不动，把一直放着的那几样录下来，看听不听得出在转圈、换地方那一下有没有接头。
##   godot --headless --path taper -- --script=/…/引擎里站着听.gd --out=/…/一.wav --what=eaves [--secs=150]
## what：street、open、eaves、indoor 这几种雨，或者 wind、stream、flame、valley、hall。照真的快慢录，录多久等多久，几样一起跑。
var m: Node3D

func run(main: Node3D) -> void:
	m = main
	var k: String = str(m.args["what"])
	seed(int(m.args.get("seed", "7")))
	m.process_mode = Node.PROCESS_MODE_DISABLED                  # 游戏别走，免得别的声音也响
	var s: Node = m.sound
	for p: Node in s.find_children("*", "AudioStreamPlayer", true, false):
		p.stop()
	var p: AudioStreamPlayer = s._rain.get(k, s._bed.get(k))
	p.bus = &"Master"
	while AudioServer.get_bus_effect_count(0) > 0:
		AudioServer.remove_bus_effect(0, 0)
	var rec: AudioEffectRecord = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, rec)
	var tree: SceneTree = m.get_tree()
	for i: int in 30:
		p.keep(0.0, 1.0, true) if p.has_method("keep") else _plain(p)
		await tree.physics_frame
	rec.set_recording_active(true)
	for i: int in int(m.args.get("secs", "150")) * 60:
		p.keep(0.0, 1.0, true) if p.has_method("keep") else null
		await tree.physics_frame
	rec.set_recording_active(false)
	rec.get_recording().save_to_wav(str(m.args["out"]))
	p.stop()
	tree.quit()

func _plain(p: AudioStreamPlayer) -> void:
	if not p.playing:
		p.volume_db = 0.0
		p.play(0.0)
