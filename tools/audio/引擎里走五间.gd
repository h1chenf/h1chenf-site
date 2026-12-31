extends RefCounted
## 画好的五间首尾连着走一趟，照主美那段片子的走法（哪儿站住、哪儿走、哪儿跑），声音分三路录下来：四周（雨、风、水）、主角的脚步、灯火，外加总的。
##   godot --headless --path taper -- --script=/…/引擎里走五间.gd --out=/…/目录
## 照真的快慢录，走多久录多久，不到一分钟。
const Chain: GDScript = preload("res://rooms/film/chain.gd")
const PLAN: Dictionary[String, Array] = {
	"edge": [[-12.6, "", 0.8], [-5.4, "", 2.2], [3.4, "", 1.2], [9.6, "", 0.0], [99.0, "run", 0.0]],
	"shore": [[-0.4, "", 1.6], [99.0, "run", 0.0]],
	"foot": [[-13.0, "", 1.4], [-1.6, "run", 0.0], [5.6, "", 5.2], [99.0, "run", 0.0]],
	"film": [[-9.3, "", 1.2], [-0.95, "", 2.2], [99.0, "run", 0.0]],
	"fall": [[-1.95, "", 3.6]],
}
var m: Node3D
var recs: Dictionary[String, AudioEffectRecord] = {}
var log_: Array = []


func run(main: Node3D) -> void:
	m = main
	var tree: SceneTree = m.get_tree()
	var h: Node3D = m.hero
	seed(int(m.args.get("seed", "3")))
	recs["all"] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(0, recs["all"])
	recs["around"] = AudioEffectRecord.new()
	AudioServer.add_bus_effect(AudioServer.get_bus_index("雨"), recs["around"])
	for k: String in ["me", "flame"]:
		AudioServer.add_bus()
		var i: int = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, k)
		AudioServer.set_bus_send(i, &"Master")
		recs[k] = AudioEffectRecord.new()
		AudioServer.add_bus_effect(i, recs[k])
	for p: AudioStreamPlayer in m.sound._players:
		p.bus = &"me"
	if "_open" in m.sound:              # 新一点的 sound.gd 每放一声都把总线接回 _open，光改播放器的没用
		m.sound._open = &"me"
		m.sound._thread.bus = &"me"
	m.sound._bed["flame"].bus = &"flame"
	m.set_deaths(int(m.args.get("deaths", "0")))
	Chain.turn(true)
	m.enter_room("edge")
	h.reset(Vector2(-12.7, 0.0))
	h.pad.ghost = true
	for i: int in 120:
		await tree.physics_frame                  # 等雨和风起来
	for k: String in recs:
		recs[k].set_recording_active(true)
	m.sound.heard.clear()
	var leg: int = 0
	var rest: float = 0.0
	var room: String = m.room_id
	var n: int = 0
	while n < 60 * 70:
		await tree.physics_frame
		n += 1
		for e: String in m.sound.heard:
			log_.append([n, e, m.room_id, m.sound.air, snappedf(h.position.x, 0.01)])
		m.sound.heard.clear()
		if m.room_id != room:
			room = m.room_id
			leg = 0
			rest = 0.0
			log_.append([n, "# " + room, room, m.sound.air, snappedf(h.position.x, 0.01)])
		if n % 30 == 0:
			log_.append([n, "~", room, m.sound.air, snappedf(h.position.x, 0.01)])
		if m._door >= 0:
			continue
		if leg >= PLAN[room].size():
			break
		var q: Array = PLAN[room][leg]
		if rest > 0.0:
			rest -= 1.0 / 60.0
			h.pad.fake = {} as Dictionary[String, bool]
			if rest <= 0.0:
				leg += 1
			continue
		if h.position.x >= float(q[0]) - 0.12:
			if float(q[2]) > 0.0:
				rest = float(q[2])
			else:
				leg += 1
			h.pad.fake = {} as Dictionary[String, bool]
			continue
		h.pad.fake = {"right": true, "run": q[1] == "run"} as Dictionary[String, bool]
	for k: String in recs:
		recs[k].set_recording_active(false)
		recs[k].get_recording().save_to_wav("%s/五间_%s.wav" % [m.args["out"], k])
	var f: FileAccess = FileAccess.open("%s/五间.json" % m.args["out"], FileAccess.WRITE)
	f.store_string(JSON.stringify(log_))
	f.close()
	m.sound.on = false
	for p: Node in m.sound.get_children():
		p.stop()
	for i: int in 3:
		await tree.physics_frame
	tree.quit()
