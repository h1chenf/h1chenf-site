extends RefCounted
## 真在游戏里演一遍，不出图，只把每一格每根骨头在哪、朝哪记下来，给 量一遍.py 量。跑法见 过一遍.sh。
##   --out=文件夹    记到哪：记账.bin（一格 31 根骨头 × 7 个数，再加 10 个，是哪 10 个写在 记账.json 的 more 里）、记账.json（骨头名、每一段从第几格到第几格）
##   --set=屋        演哪一套：不写 = 站走跑和每一招、挨打（四十二段），屋 = 翻窗、上下石阶，灯 = 从各处点灯、醒来，回 = 一格就掉头的（转身就砍、招到一半往身后闪），乱 = 走跑跳闪随手乱按九十段
##   --only=走,跑    只演名字里带这几个字的段
##   --look=1        工程里新老两副身子都在的（按 B 换），换成新的再演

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
	["从背后挨打", "80:hurt_on", 160, -9.0, "0~400"],
	["跳着挨打", "70:jump,84:hurt", 180, -9.0, "0~400"],
	["跳着从背后挨打", "70:jump,84:hurt_on", 180, -9.0, "0~400"],
	["架被砸开", "80:parry,84:heavy", 160, -9.0, "0~400"],
	["缠丝", "80:chansi", 240, -9.0, "0~400"],
	["翻鹞", "80:fanyao", 260, -9.0, "0~400"],
	["穿针", "80:chuanzhen", 260, -9.0, "0~400"],
	["回风", "80:huifeng", 260, -9.0, "0~400"],
	["裂碑", "80:liebei", 260, -9.0, "0~400"],
	["一闪", "80:yishan", 260, -9.0, "0~400"],
	["飞梭", "80:feisuo", 260, -9.0, "0~400"],
	["回针", "80:huizhen", 260, -9.0, "0~400"]]
## 第六个是在哪间房，从房间里几米的地方起；第五个写 hold = 刀拿在手里
const HOUSE: Array[Array] = [
	["窗下站着翻", "12:jump", 110, 4.22, "", "shop"],
	["走着翻", "5+right,40:jump,120-right", 190, 1.6, "", "shop"],
	["跑着翻", "5+run,6+right,30:jump,100-right", 170, 0.2, "", "shop"],
	["翻回屋里", "20:up", 120, 10.1, "", "village"],
	["走上石阶", "5+right,150-right", 190, 49.6, "", "village"],
	["跑上石阶", "5+run,6+right,90-right", 140, 48.6, "", "village"],
	["走下石阶", "5+left,150-left", 190, 53.9, "", "village"],
	["跑下石阶", "5+run,6+left,90-left", 140, 55.2, "", "village"],
	["拿刀站在石阶上", "70+left,74-left", 140, 51.7, "hold", "village"],
	["拿刀走上石阶", "5+right,150-right", 190, 49.6, "hold", "village"],
	["拿刀跑上石阶", "5+run,6+right,90-right", 140, 48.6, "hold", "village"],
	["拿刀走下石阶", "5+left,150-left", 190, 53.9, "hold", "village"],
	["拿刀跑下石阶", "5+run,6+left,90-left", 140, 55.2, "hold", "village"],
	["石阶上转身就砍", "5+run,6+right,50-right,50+left,50:attack,54-left", 160, 48.6, "hold", "village"],
	["站着上去换房间", "20:up", 130, 36.9, "", "village"],
	["走着上去换房间", "5+right,40:up,44-right", 150, 35.9, "", "village"],
	["往回跑着上去换房间", "5+run,6+left,40:up,44-left", 150, 78.0, "", "village"],
	["拿刀上去换房间", "20:up", 130, 75.9, "hold", "village"],
	["站着下来换房间", "20:down", 130, 20.9, "", "upper"],
	["走着下来换房间", "5+left,40:down,44-left", 150, 21.9, "", "upper"],
	["跑着下来换房间", "5+run,6+right,40:down,44-right", 150, 57.8, "", "upper"],
	["拿刀下来换房间", "20:down", 130, 59.9, "hold", "upper"],
	["窗外站着翻进来", "20:up", 130, 10.1, "", "village"],
	["窗外走着翻进来", "5+left,40:up,44-left", 150, 11.1, "", "village"],
	["窗外拿刀翻进来", "20:up", 130, 10.1, "hold", "village"]]
## 第六个是哪盏灯，从离它几米的地方起；第五个写 left = 脸朝左，hold = 刀拿在手里
const LAMP: Array[Array] = [
	["灯前三十五", "20:use", 130, -0.35, "", "yakou"],
	["灯底下", "20:use", 130, 0.0, "", "yakou"],
	["灯前十五", "20:use", 130, -0.15, "", "yakou"],
	["灯前二十五", "20:use", 130, -0.25, "", "yakou"],
	["灯前五十", "20:use", 150, -0.50, "", "yakou"],
	["灯前八十", "20:use", 150, -0.80, "", "yakou"],
	["走着过来一", "5+right,54:use,56-right", 170, -2.2, "", "yakou"],
	["走着过来二", "5+right,60:use,62-right", 170, -2.2, "", "yakou"],
	["走着过来三", "5+right,66:use,68-right", 170, -2.2, "", "yakou"],
	["走着过来四", "5+right,72:use,74-right", 170, -2.2, "", "yakou"],
	["跑着过来", "5:right,8+right,40:use,42-right", 170, -2.6, "", "yakou"],
	["走过了头", "5+right,68:use,70-right", 170, -1.9, "", "yakou"],
	["左边灯底下", "20:use", 130, 0.05, "left", "yakou"],
	["左边十五", "20:use", 130, 0.15, "left", "yakou"],
	["背着灯三十", "20:use", 150, 0.30, "", "yakou"],
	["崖脚灯前三十五", "20:use", 130, -0.35, "", "yajiao"],
	["崖脚灯底下", "20:use", 130, 0.0, "", "yajiao"],
	["拿刀点", "20:use", 130, -0.35, "hold", "yakou"],
	["拿刀灯底下", "20:use", 130, 0.0, "hold", "yakou"],
	["点完就走", "20:use,30+right", 130, -0.35, "", "yakou"],
	["点完回头走", "20:use,30+left", 130, -0.35, "", "yakou"],
	["醒来", "2:wake", 130, 0.7, "", "yakou"],
	["醒来就走一", "2:wake,14+right", 110, 0.7, "", "yakou"],
	["醒来就走二", "2:wake,34+right", 110, 0.7, "", "yakou"],
	["醒来就走三", "2:wake,48+right", 110, 0.7, "", "yakou"],
	["醒来回头走", "2:wake,40+left", 110, 0.7, "", "yakou"],
	["四米外站着点", "20:use", 290, -3.8, "", "yakou"],
	["两米半外站着点", "20:use", 230, -2.5, "", "yakou"],
	["一米二外站着点", "20:use", 180, -1.2, "", "yakou"],
	["背着灯两米点", "20:use", 230, 2.0, "", "yakou"],
	["左边三米半点", "20:use", 280, 3.5, "left", "yakou"],
	["跑着远处点", "5+run,6+right,50:use,52-right,52-run", 260, -6.5, "", "yakou"],
	["跑过了头点", "5+run,6+right,60:use,62-right,62-run", 260, -3.0, "", "yakou"],
	["跳过来就点", "5+right,10:jump,56:use,58-right", 240, -4.0, "", "yakou"],
	["刚起步就点", "20+right,26:use,28-right", 230, -2.8, "", "yakou"],
	["拿刀两米外点", "20:use", 220, -2.0, "hold", "yakou"]]
## 正做着别的，一格就掉头：转身就砍、就架，招到一半往身后闪。前九段刀背着，后头的刀在手里
const BACK: Array[Array] = [
	["背着转身就劈", "20+left,20:attack,24-left", 130, -9.0, ""],
	["背着走着转身就劈", "10+right,60-right,60+left,60:attack,64-left", 170, -11.0, ""],
	["背着跑着转身就劈", "5+run,10+right,60-right,60+left,60:attack,64-left", 170, -13.0, ""],
	["背着转身就架", "20+left,20:parry,24-left", 110, -9.0, ""],
	["背着往后闪", "20+left,20:dodge,24-left", 80, -5.0, ""],
	["背着跑着往后闪", "5+run,10+right,70-right,70+left,70:dodge,74-left", 140, -13.0, ""],
	["背着闪着转身就劈", "20:dodge,32+left,32:attack,36-left", 140, -9.0, ""],
	["背着跳着往后闪", "20:jump,34+left,34:dodge,38-left", 110, -9.0, ""],
	["背着跳着转身就劈", "20:jump,34+left,34:attack,38-left", 150, -9.0, ""],
	["拿刀转身就砍", "80+left,80:attack,84-left", 180, -9.0, "0~400"],
	["拿刀转身就架", "80+left,80:parry,84-left", 150, -9.0, "0~400"],
	["拿刀往后闪", "80+left,80:dodge,84-left", 140, -5.0, "0~400"],
	["拿刀跑着转身就砍", "75+run,80+right,120-right,120+left,120:attack,124-left", 220, -13.0, "0~400"],
	["拿刀跑着往后闪", "75+run,80+right,120-right,120+left,120:dodge,124-left", 190, -13.0, "0~400"],
	["拿刀闪着转身就砍", "80:dodge,94+left,94:attack,98-left", 190, -9.0, "0~400"],
	["拿刀跳着转身就砍", "80:jump,94+left,94:attack,98-left", 200, -9.0, "0~400"],
	["拿刀跳着往后闪", "80:jump,94+left,94:dodge,98-left", 160, -9.0, "0~400"],
	["砍完转身再砍", "80:attack,112+left,112:attack,116-left", 210, -9.0, "0~400"],
	["往上砍完转身再砍", "80+up,80:attack,82-up,114+left,114:attack,118-left", 210, -9.0, "0~400"],
	["砍一半往后闪", "80:attack,96+left,96:dodge,100-left", 160, -9.0, "0~400"],
	["架着往后闪", "80:parry,90+left,90:dodge,94-left", 150, -9.0, "0~400"],
	["缠丝三十往后闪", "80:chansi,110+left,110:dodge,114-left", 170, -9.0, "0~400"],
	["缠丝五十往前闪", "80:chansi,129:dodge", 190, -9.0, "0~400"],
	["缠丝一百往后闪", "80:chansi,179+left,179:dodge,183-left", 240, -9.0, "0~400"],
	["翻鹞四十八往后闪", "80:fanyao,128+left,128:dodge,132-left", 190, -9.0, "0~400"],
	["翻鹞五十六往后闪", "80:fanyao,136+left,136:dodge,140-left", 200, -9.0, "0~400"],
	["翻鹞五十六往前闪", "80:fanyao,136:dodge", 200, -9.0, "0~400"],
	["穿针四十往后闪", "80:chuanzhen,120+left,120:dodge,124-left", 180, -9.0, "0~400"],
	["回风四十往后闪", "80:huifeng,120+left,120:dodge,124-left", 180, -9.0, "0~400"],
	["裂碑四十往后闪", "80:liebei,120+left,120:dodge,124-left", 180, -9.0, "0~400"],
	["一闪四十往后闪", "80:yishan,120+left,120:dodge,124-left", 180, -5.0, "0~400"],
	["飞梭六十往后闪", "80:feisuo,141+left,141:dodge,145-left", 210, -9.0, "0~400"],
	["回针五十往后闪", "80:huizhen,130+left,130:dodge,134-left", 200, -9.0, "0~400"]]
const SETS: Dictionary[String, Array] = {"": PLAY, "屋": HOUSE, "灯": LAMP, "回": BACK}          ## 还有一套“乱”，见 _mash()
const REST: int = 20                 ## 每一段演之前先站这么多格，不记

var m: Node3D
var h: CharacterBody3D
var foe: Rival                       ## 换了房间它就没了：别的房间里没有敌人冲他来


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
	if m.args.has("look"):               # 新老两副身子都在的工程：先换成新的再演
		print("换成", h.flip())
	m.set_physics_process(false)
	RenderingServer.render_loop_enabled = false
	for f: Node in m.foes():
		f.position.x = 60.0
	foe = Rival.new()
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
	var which: String = m.args.get("set", "")
	for row: Array in _mash() if which == "乱" else SETS[which]:
		if not only.is_empty() and not Array(only).any(func(w: String) -> bool: return w in row[0]):
			continue
		var seg: Dictionary = {"name": row[0], "from": n, "n": row[2], "by": []}
		await _one(row, bin, seg["by"])
		n += int(row[2])
		segs.append(seg)
	bin.close()
	var head: FileAccess = FileAccess.open(dir + "/记账.json", FileAccess.WRITE)
	head.store_string(JSON.stringify({"bones": names, "each": names.size() * 7 + 10, "segs": segs, "more": ["fist_R", "fist_L", "up", "face", "held", "on_ground", "x", "y", "hitch", "black"]}))
	head.close()
	print("演完 %d 段 %d 格" % [segs.size(), n])
	m.get_tree().quit()


## 随手乱按：走、跑、跳、闪、掉头，隔几格来一下，全凭骰子。九十段，一段十秒。每一段骰子从哪儿起是写死的，每回演的都一样。单数的刀拿在手里。
func _mash() -> Array[Array]:
	const GAPS: Array[int] = [3, 5, 8, 12, 18, 26, 40]
	var die: RandomNumberGenerator = RandomNumberGenerator.new()
	var rows: Array[Array] = []
	for k: int in 90:
		die.seed = k + 1
		var at: int = 30
		var way: String = ""
		var fast: bool = false
		var acts: PackedStringArray = []
		while at < 560:
			var r: float = die.randf()
			var side: String = ["left", "right"][die.randi_range(0, 1)]
			if r < 0.3:
				if way != "":
					acts.append("%d-%s" % [at, way])
				way = side if die.randf() < 0.75 else ""
				if way != "":
					acts.append("%d+%s" % [at, way])
			elif r < 0.42:
				acts.append("%d%srun" % [at, "-" if fast else "+"])
				fast = not fast
			elif r < 0.68:
				acts.append("%d:jump" % at)
			elif way == "" and die.randf() < 0.5:
				acts.append_array(["%d+%s" % [at, side], "%d:dodge" % at, "%d-%s" % [at + 4, side]])
			else:
				acts.append("%d:dodge" % at)
			at += GAPS[die.randi_range(0, GAPS.size() - 1)]
		rows.append(["乱%d" % k, ",".join(acts), 600, -6.0, "0~600" if k % 2 == 1 else ""])
	return rows


func _one(row: Array, bin: FileAccess, by: Array) -> void:
	var hit: Dictionary[int, Array] = {}
	for a: String in String(row[1]).split(",", false):
		for sep: String in [":", "+", "-"]:
			if sep in a:
				var q: PackedStringArray = a.split(sep)
				hit.get_or_add(int(q[0]), []).append([sep, q[1]])
				break
	var fight: PackedStringArray = String(row[4]).split("~", false)
	if is_instance_valid(foe):
		foe.on = false
	h.pad.fake.clear()
	var x: float = row[3]
	if row.size() > 5:
		m.save.lamp = ""
		var l: Dictionary = (load("res://world/lamps.gd") as GDScript).ALL.get(row[5], {"room": row[5], "x": 0.0})
		if row[5] == l["room"] or m.room_id != l["room"]:
			m.enter_room(l["room"])
		x += l["x"] - (m.room.origin.x if row[5] != l["room"] else 0.0)
	h.reset(Vector2(x, m.room.height(x) if row.size() > 5 else 0.0), -1 if row[4] == "left" else 1)
	if row[4] == "hold":
		h.blade.hold(true)
		h._keep = 999
	for i: int in REST:
		h.pad.poll()
		m.tick()
	var down: Dictionary[String, bool] = {}
	var was: String = ""
	for i: int in int(row[2]):
		h.pad.poll()
		h.pad.fake = down.duplicate()
		if is_instance_valid(foe):
			foe.on = fight.size() == 2 and i >= int(fight[0]) and i < int(fight[1])
		for e: Array in hit.get(i, []):
			if e[0] == ":" and e[1] in ["hurt", "hurt_on", "heavy"]:          # hurt_on = 从背后来的
				h.hp = 9
				h.safe_t = 0
				h._take_hit(h.position.x + h.facing * (-1.0 if e[1] == "hurt_on" else 1.0), 1, e[1] == "heavy", m.foes()[0])
			elif e[0] == ":" and e[1] == "light":               # 一刀轻的碰上来，正架着就架住
				h.hp = 9
				if h.guarding():
					h._parry_ok(m.foes()[0], Rect2(h.position.x + 0.3, h.position.y + 0.9, 1.0, 0.4))
			elif e[0] == ":" and e[1] == "wake":
				h.wake()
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
	out.append_array([f._fist.x, f._fist.y, f.up, f.face(), 1.0 if f.held else 0.0, 1.0 if f.on_ground else 0.0, h.position.x, h.position.y, f.hitch, m._black.color.a])
	bin.store_buffer(out.to_byte_array())
