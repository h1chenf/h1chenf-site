extends RefCounted
## 真在游戏里演一遍，不出图，只把每一格每根骨头在哪、朝哪记下来，给 量一遍.py 量。跑法见 过一遍.sh。
##   --out=文件夹    记到哪：记账.bin（一格 31 根骨头 × 7 个数，再加 9 个）、记账.json（骨头名、每一段从第几格到第几格）
##   --only=走,跑    只演名字里带这几个字的段

## 名字、按什么（第几格 : 按一下 / + 按住 / - 松开）、几格、从哪儿起（米）、有敌人冲他来的是哪几格（空 = 没有）
const PLAY: Array[Array] = [
	["站", "", 390, -9.0, ""],
	["站着掉头", "20+left,24-left,90+right,94-right", 160, -9.0, ""],
	["走", "10+right,200-right", 260, -12.0, ""],
	["走着掉头", "10+right,100-right,100+left,190-left", 250, -12.0, ""],
	["跑", "5+run,10+right,160-right", 230, -13.0, ""],
	["跑着掉头", "5+run,10+right,100-right,100+left,190-left", 260, -13.0, ""],
	["原地跳", "20:jump", 110, -9.0, ""],
	["跑着跳", "5+run,10+right,60:jump,150-right", 210, -13.0, ""],
	["闪", "20:dodge", 90, -9.0, ""],
	["往后闪", "20+left,20:dodge,24-left", 90, -5.0, ""],
	["跑着闪", "5+run,10+right,70:dodge,150-right", 210, -13.0, ""],
	["半空闪", "20:jump,36:dodge", 120, -9.0, ""],
	["站着拔刀收刀", "", 420, -9.0, "20~120"],
	["走着拔刀收刀", "10+right,400-right", 440, -14.0, "40~110"],
	["跑着拔刀收刀", "5+run,10+right,190-right,190+left,400-left", 440, -13.0, "40~110"],
	["背着就劈", "20:attack", 140, -9.0, ""],
	["背着就架", "20:parry", 120, -9.0, ""],
	["跑着背着就劈", "5+run,10+right,60:attack,62-right", 180, -13.0, ""],
	["背着就放招_缠丝", "20:chansi", 180, -9.0, ""],
	["背着就放招_翻鹞", "20:fanyao", 200, -9.0, ""],
	["拿刀站", "", 180, -9.0, "0~400"],
	["拿刀站着掉头", "80+left,84-left,150+right,154-right", 220, -9.0, "0~400"],
	["拿刀走", "80+right,230-right", 280, -12.0, "0~400"],
	["拿刀跑", "75+run,80+right,200-right", 270, -13.0, "0~400"],
	["拿刀跑着掉头", "75+run,80+right,160-right,160+left,240-left", 300, -13.0, "0~400"],
	["拿刀跳", "80:jump", 170, -9.0, "0~400"],
	["拿刀闪", "80:dodge", 150, -9.0, "0~400"],
	["三下平砍", "80:attack,100:attack,125:attack", 240, -9.0, "0~400"],
	["架刀", "80:parry,83:light", 160, -9.0, "0~400"],
	["挨打", "80:hurt", 160, -9.0, "0~400"],
	["缠丝", "80:chansi", 240, -9.0, "0~400"],
	["翻鹞", "80:fanyao", 260, -9.0, "0~400"],
	["穿针", "80:chuanzhen", 260, -9.0, "0~400"],
	["回风", "80:huifeng", 260, -9.0, "0~400"],
	["裂碑", "80:liebei", 260, -9.0, "0~400"],
	["一闪", "80:yishan", 260, -9.0, "0~400"],
	["飞梭", "80:feisuo", 260, -9.0, "0~400"],
	["回针", "80:huizhen", 260, -9.0, "0~400"]]
const REST: int = 20                 ## 每一段演之前先站这么多格，不记

var m: Node3D
var h: CharacterBody3D


class Rival extends "res://foes/post.gd":
	var on: bool = false

	func fighting() -> bool:
		return on

	func step() -> void:
		pass


func run(main: Node3D) -> void:
	m = main
	h = m.hero
	m.slow_ok = false
	m.sound.on = false
	h.pad.ghost = true
	await m.get_tree().physics_frame
	m.enter_room("grey")
	m.home()
	m.set_physics_process(false)
	RenderingServer.render_loop_enabled = false
	for f: Node in m.foes():
		f.position.x = 60.0
	var foe: Rival = Rival.new()
	foe.position.x = 50.0
	m.room.add_child(foe)
	var dir: String = m.args.get("out", "/tmp/演一遍")
	DirAccess.make_dir_recursive_absolute(dir)
	var bin: FileAccess = FileAccess.open(dir + "/记账.bin", FileAccess.WRITE)
	var sk: Skeleton3D = h.figure._sk
	var names: PackedStringArray = []
	for b: int in sk.get_bone_count():
		names.append(sk.get_bone_name(b))
	var only: PackedStringArray = String(m.args.get("only", "")).split(",", false)
	var segs: Array = []
	var n: int = 0
	for row: Array in PLAY:
		if not only.is_empty() and not Array(only).any(func(w: String) -> bool: return w in row[0]):
			continue
		var seg: Dictionary = {"name": row[0], "from": n, "n": row[2], "by": []}
		await _one(row, foe, bin, seg["by"])
		n += int(row[2])
		segs.append(seg)
	bin.close()
	var head: FileAccess = FileAccess.open(dir + "/记账.json", FileAccess.WRITE)
	head.store_string(JSON.stringify({"bones": names, "each": names.size() * 7 + 9, "segs": segs, "more": ["fist_R", "fist_L", "up", "face", "held", "on_ground", "x", "y", "hitch"]}))
	head.close()
	print("演完 %d 段 %d 格" % [segs.size(), n])
	m.get_tree().quit()


func _one(row: Array, foe: Rival, bin: FileAccess, by: Array) -> void:
	var hit: Dictionary[int, Array] = {}
	for a: String in String(row[1]).split(",", false):
		for sep: String in [":", "+", "-"]:
			if sep in a:
				var q: PackedStringArray = a.split(sep)
				hit.get_or_add(int(q[0]), []).append([sep, q[1]])
				break
	var fight: PackedStringArray = String(row[4]).split("~", false)
	foe.on = false
	h.pad.fake.clear()
	h.reset(Vector2(row[3], 0.0), 1)
	for i: int in REST:
		h.pad.poll()
		m.tick()
	var down: Dictionary[String, bool] = {}
	var was: String = ""
	for i: int in int(row[2]):
		h.pad.poll()
		h.pad.fake = down.duplicate()
		foe.on = fight.size() == 2 and i >= int(fight[0]) and i < int(fight[1])
		for e: Array in hit.get(i, []):
			if e[0] == ":" and e[1] in ["hurt", "heavy"]:
				h.hp = 9
				h.safe_t = 0
				h._take_hit(h.position.x + h.facing, 1, e[1] == "heavy", m.foes()[0])
			elif e[0] == ":" and e[1] == "light":               # 一刀轻的碰上来，正架着就架住
				h.hp = 9
				if h.guarding():
					h._parry_ok(m.foes()[0], Rect2(h.position.x + 0.3, h.position.y + 0.9, 1.0, 0.4))
			elif e[0] == ":":
				h.pad.press(e[1])
			elif e[0] == "+":
				down[e[1]] = true
				h.pad.fake[e[1]] = true
				h.pad.press(e[1])
			else:
				down.erase(e[1])
				h.pad.fake.erase(e[1])
		m.tick()
		_note(bin)
		var now: String = "%s %s" % [h.mv.get("id", h.loco.clip()[0] if h._by == "loco" else h._by), h.blade.part]         # 这会儿放着哪一段，出了毛病好找
		if now != was:
			by.append([i, now.strip_edges()])
			was = now
		if i % 60 == 0:
			await m.get_tree().process_frame


func _note(bin: FileAccess) -> void:
	var f: Node3D = h.figure
	var out: PackedFloat32Array = []
	for b: int in f._n:
		var t: Transform3D = f._sk.get_bone_global_pose(b)
		var q: Quaternion = t.basis.get_rotation_quaternion()
		out.append_array([t.origin.x, t.origin.y, t.origin.z, q.x, q.y, q.z, q.w])
	out.append_array([f._fist.x, f._fist.y, f.up, f.face(), 1.0 if f.held else 0.0, 1.0 if f.on_ground else 0.0, h.position.x, h.position.y, f.hitch])
	bin.store_buffer(out.to_byte_array())
