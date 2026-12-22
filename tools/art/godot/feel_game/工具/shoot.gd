extends SceneTree
## 云端看打击画面用（不进游戏）：
##   xvfb-run -a godot --path <工程> --fixed-fps 60 --script /home/user/feel/tools/shoot.gd -- 输出目录 场景 敌人 招 [起 止 隔] [--old-feel]
## 招：JJJ、J、JJ、技能名、parry（架一次）、kill（先压血再 JJJ）……  每 隔 格存一张 640×360 的缩小图（油画按 1/3 缩，或 crop 原尺寸）。

var main: Node
var p: CharacterBody2D
var foe: Node2D
var a: PackedStringArray
var out: String
var n: int = 0
var t0: int = -1
var step: int = 0
var log_: Array = []
var snd_i: int = 0
var snd_: Array = []                     # 每一声：第几格、哪个文件、音量、音高（给 clip.py 合声音用）


func _initialize() -> void:
	a = OS.get_cmdline_user_args()
	out = a[0]
	DirAccess.make_dir_recursive_absolute(out)
	root.size = Vector2i(320, 180) if OS.has_environment("SMALL") else Vector2i(1920, 1080)      # 外框窗口开小一点，省一遍贴屏；画布不变
	change_scene_to_file("res://screen.tscn")


func _find() -> bool:
	if current_scene == null or current_scene.get("canvas") == null:
		return false
	var c: SubViewport = current_scene.canvas
	if c.get_child_count() == 0:
		return false
	main = c.get_child(0)
	return main.get("player") != null and main.get("ui") != null


func _process(_d: float) -> bool:
	n += 1
	if Time.get_ticks_msec() > int(OS.get_environment("SHOT_SEC") if OS.has_environment("SHOT_SEC") else "100") * 1000 or (step > 0 and not is_instance_valid(foe)):
		print("停：", "超时" if is_instance_valid(foe) else "敌人没了", " step ", step, " n ", n)
		_save_log()
		quit(1)
		return true
	if main == null:
		if _find():
			p = main.player
			RenderingServer.render_loop_enabled = false
		return false
	match step:
		0:
			if n > 5:
				main.state = "play"
				main.black.modulate.a = 0.0
				p.visible = true
				p.control_locked = false
				p.use_ai_axis = true
				p.ai_axis = 0.0
				p.stage = 1
				if a[1] == "落壁影":
					p.position = Vector2(3700, 329)
					main._enter_room("luobiying")
					foe = main.enemy
				else:
					p.position = Vector2(5000, 329)
					main._enter_room("canting")
					for f: Node2D in main.room.foes:
						if f.foe_name == a[2]:
							foe = f
						else:
							f.remove_from_group("enemy")
							f.visible = false
							f.set_physics_process(false)
							for fv: Node2D in main.room.oil.foe_views:
								if fv.foe == f:
									fv.visible = false
									fv.process_mode = Node.PROCESS_MODE_DISABLED
					if a[2] == "crane":
						foe = main.enemy
						foe.passive = true
					elif main.enemy != null:
						main.enemy.passive = true
				step = 1
				n = 0
		1:
			if n == 2:
				_place()
			if n == 90:
				step = 2
				t0 = n
				n = 0
				_begin()
		2:
			_act()
	return false


func _place() -> void:
	foe.passive = true
	if a[1] == "落壁影":
		foe.reset()
		foe._go(foe.S.IDLE)
		foe._idle_time = 99.0
		p.position = Vector2(foe.px - 44.0, 329)
		p._set_facing(1)
	else:
		if foe.has_method("_idle"):
			foe._idle(99.0)
		foe.facing = -1
		var gap: float = float(_opt("--gap", "42"))
		if _opt("--side", "") == "back":
			foe.facing = 1
		p.position = Vector2(foe.px - gap, 329)
		p._set_facing(1)
		main.room.oil.snap_to_player()
	p.velocity = Vector2.ZERO
	main._place_camera(true)


func _opt(k: String, d: String) -> String:
	var i: int = a.find(k)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else d


func _begin() -> void:
	if main.feel != null:
		snd_i = main.feel._pi
	p.move_log.clear()
	p.hit_log.clear()
	if _opt("--posture", "") != "":
		foe.feel_body().posture = float(_opt("--posture", "0"))
	if a.has("--toast"):
		main.feel.switch(true)
	if a[3].begins_with("kill"):
		foe.hp = 0.6 if a[1] != "落壁影" else foe.hp


func _act() -> void:
	var what: String = a[3]
	var t: int = n - 1
	match what:
		"JJJ", "J", "JJ", "kill", "killJ":
			var want: int = {"JJJ": 3, "J": 1, "JJ": 2, "kill": 3, "killJ": 1}[what]
			if p.move_log.size() < want and t % 3 == 0:
				p.do_attack()
		"parry":
			if t == 0:
				p.stage = int(_opt("--stage", "1"))
				foe.passive = false
				if a[1] == "落壁影":
					foe._go(foe.S.SWEEP_WIND)
				else:
					foe._attack(_opt("--clip", ""))
				foe.passive = true
			if p._parry_t < 0.0 and p.stats["parry_ok"] == 0 and p.stats["hits_taken"] == 0:
				if a[1] == "落壁影":
					if foe.state == foe.S.SWEEP or foe._t > foe.sweep_wind - 0.05:
						p._parry_cd = 0.0
						p.do_parry()
				elif foe.t >= float(foe.D["clips"][foe.clip]["hits"][0]["t0"] if not foe.D["clips"][foe.clip]["hits"].is_empty() else 99.0) - 0.05:
					p._parry_cd = 0.0
					p.do_parry()
		_:
			if t == 0:
				p.skills.press(what)
	var lo: int = int(_opt("--from", "0"))
	var hi: int = int(_opt("--to", "150"))
	var ev: int = int(_opt("--every", "4"))
	if t >= lo and t <= hi and (t - lo) % ev == 0:
		var tm: int = Time.get_ticks_msec()
		RenderingServer.force_draw(false, 1.0 / 60.0)
		var img: Image = main.view_canvas().get_texture().get_image()
		img.save_jpg("%s/%04d.jpg" % [out, t], 0.92)
		if t == lo:
			print("一张 ", Time.get_ticks_msec() - tm, " 毫秒，开始到现在 ", Time.get_ticks_msec(), " 毫秒")
	var b: RefCounted = foe.feel_body() if foe.has_method("feel_body") else null
	log_.append("%d 主角 %s:%d stop=%.0f x=%.1f | 敌 %s x=%.2f hp=%.2f %s" % [t, p._move, p._mv_tick, p._stop * 60.0 if p.get("_stop") != null else 0.0, p.position.x,
		("%s:%d" % [foe.clip, foe.frame]) if foe.get("clip") != null else str(foe.state), foe.px, foe.hp,
		("相=%s lift=%.2f tilt=%.0f jolt=%.3f lean=%.3f 失衡=%.0f 瘫=%.2f" % [b.phase, b.lift, rad_to_deg(b.tilt), b.jolt, b.lean, b.posture, b.broken]) if b != null else ""])
	while main.feel != null and snd_i != main.feel._pi:
		var pl: AudioStreamPlayer = main.feel._players[snd_i]
		for k: String in main.feel._snd:
			var i: int = (main.feel._snd[k] as Array).find(pl.stream)
			if i >= 0:
				snd_.append("%d %s_%d %.2f %.4f" % [t, k, i + 1, pl.volume_db, pl.pitch_scale])
		snd_i = (snd_i + 1) % main.feel._players.size()
	if t >= hi:
		_save_log()
		quit()


func _save_log() -> void:
	var fa: FileAccess = FileAccess.open(out + "/log.txt", FileAccess.WRITE)
	fa.store_string("\n".join(log_))
	fa.close()
	fa = FileAccess.open(out + "/sound.txt", FileAccess.WRITE)
	fa.store_string("\n".join(snd_))
	fa.close()
