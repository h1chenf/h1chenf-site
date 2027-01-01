extends RefCounted
## 五间连着走的试验房装到飞宇电脑上以后量的（技术美术）。从 --room=edge --chain 进：
##   godot --path taper --rendering-method forward_plus --audio-driver Dummy --resolution 1920x1080 -- --room=edge --chain --film-tier=1 --script=<这个文件> --out=<文件夹> --job=…
## --job=go       照玩的时候那样限帧，从头走到塌石再走回来，记每一次换房间那一下愣多久。加 --run 是跑。--once 只去不回，--to=shore 走到那间就停
## --job=cut      照 main 换房间的那几步一步一步来，每步几毫秒，还现编了几份着色器；五间来回走三趟，看头一趟和后来差多少
## --job=stand    五间各站住量一遍，两个档都量；贴着石头脚的薄雾，五处取平均跟只量一处来回换着各量几遍；再把每一类东西单独藏起来，看各花多少。
##                --look=zc_far,zc_shore 名字这么开头的一件一件藏，看新摆的贵不贵；薄雾量过了，带着它就不再比
##                --plain 只站住量，不拆开看哪样贵：五间两个档一分钟。--rooms=edge,shore 只量这几间
## --job=break    在残石古亭里碎开几回：平时一张画多少，碎的那一格多拍的那张身影多少，片子飞着的时候多少；头一回那一格整帧停多久
## --job=leave    刚换完房间马上关：关得掉没有（进程走没走，外头看）。--frames=N 换完再画几张才关
## 都写进 --out 底下的 .txt（给人看）和 .json（原始的数）。--quick 云端试跑用，数不作准。
## 什么都不往 user:// 里写，带 --script 本来就不存档。

const CHAIN: GDScript = preload("res://rooms/film/chain.gd")
const ORDER: PackedStringArray = ["edge", "shore", "foot", "film", "fall"]
const NAMES: Dictionary[String, String] = {"edge": "崖边路", "shore": "崖脚前一间", "foot": "崖脚", "film": "残石古亭", "fall": "塌石"}
const LATE: float = 25.0             # 一帧超过一格半，看得出来跳一下

var m: Node3D
var tree: SceneTree
var dir: String
var say: PackedStringArray = []
var raw: Dictionary = {}
# 一帧一行：[第几帧, 物理开始, 逻辑开始, 画完, 哪间, 他在哪, 显卡, 走了几格, 还有几样没读完, 排画面, 到这会儿一共现编过几份着色器]
var log: Array[Array] = []
var _tick: int = 0
var _phys: int = 0
var _proc: int = 0


func run(main: Node3D) -> void:
	m = main
	tree = m.get_tree()
	dir = m.args.get("out", "user://")
	DirAccess.make_dir_recursive_absolute(dir)
	m.sound.on = false
	await tree.physics_frame
	await tree.process_frame
	say.append_array(m.room.look.heading())
	say.append("从双击到布景站好、画出第一帧：%.1f 秒" % (Time.get_ticks_msec() / 1000.0))
	match m.args.get("job", "go"):
		"go":
			await _go()
		"cut":
			await _cuts()
		"stand":
			await _stand()
		"break":
			await _break()
		"leave":
			while not CHAIN._asked.is_empty():
				await tree.process_frame
			m.enter_room("shore")
			for i: int in int(m.args.get("frames", "2")):
				await tree.process_frame
			print("要退了 %d" % Time.get_ticks_msec())
			tree.quit()
			return
	var name_: String = m.args.get("name", m.args.get("job", "go"))
	_store(name_ + ".txt", "\n".join(say) + "\n")
	_store(name_ + ".json", JSON.stringify(raw))
	print("\n".join(say))
	tree.quit()


func _store(name_: String, what: String) -> void:
	var f: FileAccess = FileAccess.open(dir.path_join(name_), FileAccess.WRITE)
	f.store_string(what)
	f.close()


# ---------------- 走 ----------------

## 引擎一帧的顺序：先补几格物理（换房间就在这里头搭），再走逻辑（雾重开的那一帧在这里头先画一遍不给看），最后画给人看。所以一帧里最后一次“画完”才是人看见的那张。
func _physics() -> void:
	if _phys == 0:
		_phys = Time.get_ticks_usec()


func _process() -> void:
	_proc = Time.get_ticks_usec()


func _drawn() -> void:
	var now: int = Time.get_ticks_usec()
	var n: int = Engine.get_process_frames()
	var made: int = RenderingServer.get_rendering_info(COUNT["当场"])
	if not log.is_empty() and log[-1][0] == n:
		log[-1][3] = now                     # 同一帧又画了一次，前一次是没给人看的
		log[-1][10] = made
		return
	var ticks: int = Engine.get_physics_frames()
	log.append([n, _phys if _phys > 0 else _proc, _proc, now, m.room_id, m.hero.position.x, m.room.look.gpu_frame(), ticks - _tick, CHAIN._asked.size(), m.room.look.cpu_frame().x, made])
	_tick = ticks
	_phys = 0


func _go() -> void:
	var quick: bool = m.args.has("quick")
	var pad: RefCounted = m.hero.pad
	var fast: bool = m.args.has("run")
	pad.ghost = true
	_tick = Engine.get_physics_frames()
	tree.physics_frame.connect(_physics)
	tree.process_frame.connect(_process)
	RenderingServer.frame_post_draw.connect(_drawn)
	await _wait(1.0)
	await _walk("right", fast, m.args.get("to", "fall"), 600.0 if quick else 90.0)
	if not m.args.has("once") and not m.args.has("to"):
		await _wait(1.0)
		await _walk("left", fast, "edge", 600.0 if quick else 90.0)
	tree.physics_frame.disconnect(_physics)
	tree.process_frame.disconnect(_process)
	RenderingServer.frame_post_draw.disconnect(_drawn)
	pad.ghost = false
	pad.fake.clear()
	_tell(fast)


func _wait(secs: float) -> void:
	for i: int in int(secs * 60.0):
		await tree.physics_frame


## 按住一边不放，走到那间房里头再走两秒停下。
func _walk(side: String, fast: bool, to: String, most: float) -> void:
	var from: int = Time.get_ticks_msec()
	m.hero.pad.fake = {side: true, "run": fast} as Dictionary[String, bool]
	while m.room_id != to and Time.get_ticks_msec() - from < most * 1000.0:
		await tree.physics_frame
	await _wait(2.0)
	m.hero.pad.fake = {} as Dictionary[String, bool]
	if m.room_id != to:
		say.append("没走到 %s，停在 %s 的 x %.1f" % [to, m.room_id, m.hero.position.x])


func _tell(fast: bool) -> void:
	raw["log"] = log
	var whole: Array[float] = []
	var over: PackedStringArray = []
	say.append("")
	say.append("%s，照玩的时候那样限帧，一共 %d 帧" % ["跑着" if fast else "走着", log.size()])
	var read: float = -1.0
	for i: int in range(1, log.size()):
		var q: Array = log[i]
		var gap: float = (q[3] - log[i - 1][3]) / 1000.0
		whole.append(gap)
		if read < 0.0 and q[8] == 0:
			read = (q[3] - log[0][3]) / 1000000.0
			say.append("后台读完五间的素材：走起来以前那一刻算起 %.1f 秒，那会儿他在%s的 x %.1f" % [read, NAMES[q[4]], q[5]])
		if q[4] != log[i - 1][4]:
			var w: Dictionary = m._way
			var cut: bool = false
			for x: Dictionary in CHAIN.ROOMS[log[i - 1][4]]["ways"]:
				if x["to"] == q[4]:
					cut = x.has("cut")
			var late: float = 0.0
			var after: PackedStringArray = []
			for k: int in range(i, mini(i + 6, log.size())):
				late = maxf(late, log[k][6])
				if k > i:
					after.append("%.0f" % ((log[k][3] - log[k - 1][3]) / 1000.0))
			say.append("%s 到 %s（%s）：旧画面最后一张到新画面头一张 %.0f 毫秒。里头搭房间 %.0f，头一张画出来 %.0f，当场现编 %d 份着色器。后头几帧 %s 毫秒，显卡最慢 %.1f，接着一口气补了 %d 格%s" % [NAMES[log[i - 1][4]], NAMES[q[4]],
				"直接切，看得见" if cut else "石头盖着", gap, (q[2] - q[1]) / 1000.0, (q[3] - q[2]) / 1000.0, q[10] - log[i - 1][10], "、".join(after), late, log[mini(i + 1, log.size() - 1)][7], "" if q[8] == 0 else "，后台还剩 %d 样没读完" % q[8]])
		elif gap > LATE:
			over.append("  %s x %.1f：%.0f 毫秒（搭和走格 %.0f，画 %.0f，显卡 %.1f，后台还剩 %d 样）" % [NAMES[q[4]], q[5], gap, (q[2] - q[1]) / 1000.0, (q[3] - q[2]) / 1000.0, q[6], q[8]])
	if read < 0.0:
		say.append("走完了后台也没读完，还剩 %d 样" % log[-1][8])
	var look: Node = m.room.look
	say.append("整帧居中 %.1f 毫秒，一百帧里最慢的 %.1f。换房间那几下以外，超过 %.0f 毫秒的有 %d 帧%s" % [look.mid(whole), look.mid(whole, 0.99), LATE, over.size(), "：" if not over.is_empty() else ""])
	say.append_array(over.slice(0, 40))


# ---------------- 换房间拆开量 ----------------

const COUNT: Dictionary[String, RenderingServer.RenderingInfo] = {"网格": RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH, "表面": RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE,
	"当场": RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW, "专门": RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION, "界面": RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS}

func _made() -> Dictionary[String, int]:
	var out: Dictionary[String, int] = {}
	for k: String in COUNT:
		out[k] = _info(COUNT[k])
	return out


## 跟 main._open()、home() 做的一样，只是一步一步记时间。最后两项是引擎自己画的：雾重开先画的那一遍不给看，后一遍才是人看见的头一张。
func _cuts() -> void:
	var path: PackedStringArray = ["shore", "foot", "film", "fall", "film", "foot", "shore", "edge"]
	var at: Array[int] = []
	var note: Callable = func() -> void: at.append(Time.get_ticks_usec())
	raw["cut"] = []
	say.append("")
	say.append("换房间一步一步（毫秒）：拆掉旧的、新的读脚本、挂上、搭（里头有布景、料子、开关）、人就位、等到开画、雾先画一遍、画给人看；然后是现编了几份着色器、头一张显卡几毫秒")
	for lap: int in 1 if m.args.has("quick") else 3:
		for id: String in path:
			for i: int in 4 if m.args.has("quick") else 45:
				await tree.process_frame
			while not CHAIN._asked.is_empty():
				await tree.process_frame
			var from: String = m.room_id
			var had: Dictionary[String, int] = _made()
			await tree.physics_frame
			var t: Array[int] = [Time.get_ticks_usec()]
			var old: Node3D = m.room
			m._clear_foes()
			m.remove_child(old)
			old.queue_free()
			t.append(Time.get_ticks_usec())
			m.room_id = id
			m.room = (load("res://rooms/%s/%s_room.gd" % [id, id]) as GDScript).new()
			t.append(Time.get_ticks_usec())
			m.add_child(m.room)
			t.append(Time.get_ticks_usec())
			m.room.build()
			t.append(Time.get_ticks_usec())
			m.hero.grade = m.room.grade
			m.cam.room = m.room
			if "sill" in m.hero and "sill" in m.room:                 # 带声音那一版多的几样
				m.hero.sill = m.room.sill
			if "soles" in m.hero.figure:
				m.hero.figure.soles.ground = m.room
			if "ground" in m.ink:
				m.ink.ground = m.room.height
			if m.get("shards") != null:
				m.shards.ground = m.room.height
			m.home()
			t.append(Time.get_ticks_usec())
			at.clear()
			RenderingServer.frame_pre_draw.connect(note)
			RenderingServer.frame_post_draw.connect(note)
			await tree.process_frame
			await tree.process_frame                 # 到这儿新房间的头一帧画完了
			RenderingServer.frame_pre_draw.disconnect(note)
			RenderingServer.frame_post_draw.disconnect(note)
			var gpu: float = 0.0
			for i: int in 4:
				gpu = maxf(gpu, m.room.look.gpu_frame())
				await tree.process_frame
			var now: Dictionary[String, int] = _made()
			var made: PackedStringArray = []
			for k: String in COUNT:
				if now[k] > had[k]:
					made.append("%s %d" % [k, now[k] - had[k]])
			var ms: Array[float] = []
			for i: int in range(1, t.size()):
				ms.append((t[i] - t[i - 1]) / 1000.0)
			ms.append(((at[0] if not at.is_empty() else t[-1]) - t[-1]) / 1000.0)
			var draws: Array[float] = []
			for i: int in range(1, at.size(), 2):
				draws.append((at[i] - at[i - 1]) / 1000.0)
			var all: float = ((at[-1] if not at.is_empty() else t[-1]) - t[0]) / 1000.0
			raw["cut"].append({"lap": lap, "from": from, "to": id, "steps": ms, "draws": draws, "all": all, "made": now.keys().map(func(k: String) -> Array: return [k, now[k] - had[k]]), "gpu": gpu})
			say.append("第 %d 趟 %s 到 %s：一共 %.0f ＝ %s ｜ 画 %s ｜ 现编 %s ｜ 显卡 %.1f" % [lap + 1, NAMES[from], NAMES[id], all, "、".join(ms.map(func(v: float) -> String: return "%.1f" % v)),
				"、".join(draws.map(func(v: float) -> String: return "%.1f" % v)), "没有" if made.is_empty() else "，".join(made), gpu])


# ---------------- 碎开那一格 ----------------

## 他碎开的那一格，要从镜头那儿多拍一张他的身影（768 见方）。量那张单独多少、整张画多少，新老身子、两个档都量。
## 平时那张只拍一回，引擎报不出它的耗时；所以量的时候让它张张都拍，人先不收起来。
func _break() -> void:
	m.enter_room("film")
	await _still()
	raw["break"] = []
	var look: Node = m.room.look
	var eye: SubViewport = m.shards._eye
	RenderingServer.viewport_set_measure_render_time(eye.get_viewport_rid(), true)
	await _at([0, 1.5])
	var quick: bool = m.args.has("quick")
	for t: int in look.TIERS.size():
		look.to_tier(t)
		look.rush(true)
		for body: int in 2:
			var stop: Array[float] = []              # 真碎开那几格，整帧最长的一格
			for i: int in 1 if quick else 8:
				await tree.process_frame
				var was: int = Time.get_ticks_usec()
				m.shards.shatter(m.hero.figure, m.cam, 1.0, Vector2.ZERO)
				var worst: float = 0.0
				for k: int in 4:
					await tree.process_frame
					worst = maxf(worst, (Time.get_ticks_usec() - was) / 1000.0)
					was = Time.get_ticks_usec()
					m.shards.step(1.0)
				stop.append(worst)
				m.shards.clear()
				m.hero.figure.visible = true
			var calm: Vector3 = await look.sample()
			m.shards.shatter(m.hero.figure, m.cam, 1.0, Vector2.ZERO)
			eye.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			await look.sample()
			var one: Array[float] = []
			for i: int in 3 if quick else 60:
				await tree.process_frame
				one.append(RenderingServer.viewport_get_measured_render_time_gpu(eye.get_viewport_rid()))
			eye.render_target_update_mode = SubViewport.UPDATE_DISABLED
			for k: int in 12:
				m.shards.step(1.0)
				await tree.process_frame
			var fly: Vector3 = await look.sample()
			m.shards.clear()
			m.hero.figure.visible = true
			raw["break"].append({"tier": t, "body": m.hero.look.NAMES[m.hero.look.want], "calm": calm.x, "shot": one, "fly": fly.x, "stop": stop})
			say.append("%s，%s：平时显卡 %.2f 毫秒；碎的那一格多拍的身影 %.2f；片子飞着 %.2f；碎开那几格里整帧最长的一格，头一回 %.1f，后来居中 %.1f，最长 %.1f" % [look.TIERS[t]["name"], m.hero.look.NAMES[m.hero.look.want], calm.x, look.mid(one),
				fly.x, stop[0], look.mid(stop.slice(1)), look.mid(stop.slice(1), 1.0)])
			m.hero.flip()                            # 换另一副身子
		look.rush(false)


# ---------------- 站住量 ----------------

func _stand() -> void:
	var list: PackedStringArray = m.args.get("rooms", ",".join(ORDER)).split(",")
	var again: int = 1 if m.args.has("quick") else 4
	raw["stand"] = []
	for id: String in list:
		m.enter_room(id)
		await _still()
		var look: Node = m.room.look
		for t: int in look.TIERS.size():
			look.to_tier(t)
			look.rush(true)
			say.append("")
			say.append("%s，%s" % [NAMES[id], look.TIERS[t]["name"]])
			for q: Array in m.room.stops:
				await _at(q)
				var v: Vector3 = await look.sample()
				raw["stand"].append({"room": id, "tier": t, "x": q[1], "gpu": v.x, "worst": v.y, "whole": v.z, "tris": _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), "calls": _info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)})
				say.append("  站在 x %.1f：显卡 %.2f 毫秒，最慢 %.2f，整帧 %.2f，%d 万面，画了 %d 次" % [q[1], v.x, v.y, v.z, _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 10000,
					_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
				if m.args.has("look"):
					await _pieces(id, t, q[1], v.x, m.args["look"].split(","))
			if not m.args.has("plain"):
				if not m.args.has("look"):
					await _fog(id, t, again)
				await _groups(id, t)
			look.rush(false)
		say.append("  显存 %d MB" % (_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576))


func _info(what: RenderingServer.RenderingInfo) -> int:
	return RenderingServer.get_rendering_info(what)


func _still() -> void:
	for i: int in 3 if m.args.has("quick") else 30:
		await tree.physics_frame


## 站到那儿，镜头就位，停住。
func _at(q: Array) -> void:
	m.set_physics_process(true)
	m.cam.force = q[0]
	m.hero.reset(Vector2(q[1], m.room.height(q[1])))
	m.cam.snap()
	for i: int in 4:
		await tree.physics_frame
	m.set_physics_process(false)


## 贴着石头脚的薄雾：一格里量五处取平均（现在的样子），跟只量一处（原来的样子）来回换着量，差多少。没有自己亮的雾的房间跳过。
func _fog(id: String, t: int, again: int) -> void:
	var look: Node = m.room.look
	var stage: Node3D = m.room.stage
	var own: Array = stage._puffs.filter(func(x: ShaderMaterial) -> bool: return float(x.get_shader_parameter("own") if x.get_shader_parameter("own") != null else 0.0) > 0.0)
	if own.is_empty():
		return
	var puffs: Array = stage._puffs.duplicate()
	var got: Array[Array] = [[], []]
	for i: int in again:
		for five: int in [1, 0]:
			stage._puffs.clear()                     # look.gd 每帧往这里头的雾报“镜头在哪、分几格”，不报、写成 0 就只量一处
			if five == 1:
				stage._puffs.append_array(puffs)
			else:
				for x: ShaderMaterial in puffs:
					x.set_shader_parameter("cells", 0.0)
			got[five].append((await look.sample()).x)
	stage._puffs.clear()
	stage._puffs.append_array(puffs)
	var mean: Array = got.map(func(l: Array) -> float: return l.reduce(func(a: float, b: float) -> float: return a + b, 0.0) / l.size())
	raw["stand"].append({"room": id, "tier": t, "fog5": got[1], "fog1": got[0]})
	say.append("  薄雾（%d 块自己亮的）：量五处 %.2f 毫秒，只量一处 %.2f，多 %.2f" % [own.size(), mean[1], mean[0], mean[1] - mean[0]])


## 一件一件藏起来，省下几毫秒、少画几面（倒影、影子里的也算）。站在这儿看不见的跳过。
func _pieces(id: String, t: int, x: float, base: float, names: PackedStringArray) -> void:
	var look: Node = m.room.look
	var out: Array[Array] = []
	for n: Node in m.room.stage.get_children():
		if not n is Node3D or not n.visible or not Array(names).any(func(k: String) -> bool: return str(n.name).begins_with(k)):
			continue
		var tris: int = _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		n.visible = false
		for i: int in 3:
			await tree.process_frame
		var less: int = tris - _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		if less < 1000:
			n.visible = true
			for i: int in 3:
				await tree.process_frame
			continue
		var v: float = (await look.sample()).x
		n.visible = true
		var back: float = (await look.sample()).x
		out.append([str(n.name), (base + back) * 0.5 - v, less])
		base = back
	raw["stand"].append({"room": id, "tier": t, "x": x, "pieces": out})
	say.append("    一件一件藏：" + "，".join(out.map(func(q: Array) -> String: return "%s %.2f 毫秒 %.1f 万面" % [q[0], q[1], q[2] / 10000.0])))


## 布景里每一类料子整个藏起来，省下几毫秒。一类 = 用同一个着色器的那些件。
func _groups(id: String, t: int) -> void:
	var look: Node = m.room.look
	var kinds: Dictionary[String, Array] = {}
	for g: Node in m.room.stage.find_children("*", "GeometryInstance3D", true, false):
		var x: GeometryInstance3D = g
		if not x.is_visible_in_tree():
			continue
		var mat: Material = x.material_override
		if mat == null and x is MeshInstance3D and x.mesh != null and x.mesh.get_surface_count() > 0:
			mat = x.get_active_material(0)
		elif mat == null and x is MultiMeshInstance3D and x.multimesh != null and x.multimesh.mesh != null:
			mat = x.multimesh.mesh.surface_get_material(0)
		var key: String = "没料子"
		if mat is ShaderMaterial and mat.shader != null:
			key = mat.shader.resource_path.get_file().get_basename()
			if key == "":
				key = "现写的"
		elif mat != null:
			key = mat.get_class()
		kinds.get_or_add(key, []).append(x)
	var base: float = (await look.sample()).x
	var out: Array[Array] = []
	for key: String in kinds:
		var tris: int = _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		for x: GeometryInstance3D in kinds[key]:
			x.visible = false
		var v: float = (await look.sample()).x
		var less: int = tris - _info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		for x: GeometryInstance3D in kinds[key]:
			x.visible = true
		var back: float = (await look.sample()).x
		out.append([key, kinds[key].size(), (base + back) * 0.5 - v, less])
		base = back
	out.sort_custom(func(a: Array, b: Array) -> bool: return a[2] > b[2])
	raw["stand"].append({"room": id, "tier": t, "groups": out})
	say.append("  哪一类料子花多少：" + "，".join(out.map(func(q: Array) -> String: return "%s（%d 件）%.2f 毫秒 %.1f 万面" % [q[0], q[1], q[2], q[3] / 10000.0])))
