extends Node
## 云端自检：让几种“假人”去打裁缝，全程 0 死的状态（3 滴血、裸影架刀），看每一招躲不躲得开、打不打得赢。
##   godot --headless --path . --fixed-fps 60 -- --tailor <假人> [几局] [随机种子]
##   dodge   只靠影穿躲（看见预警、刃快到了就按），不还手；看每一招挨不挨打
##   parry   能架的架，不能架的影穿；不还手
##   fight   又架又躲又还手，打到有人死
##   show    会打的人：架、躲，她收不住势才上去砍，平时隔两米跟着转；每十四秒里有六秒退到远处（逼她出远的招）。招出得最全，录短片用
##   jump    和 dodge 一样，但没事就在她跟前跳（逼她挑空）
##   far     和 dodge 一样，但老想离她四五米远（逼她出远的招）
##   seal    故意让她抓一次，看封着的时候她公不公平、砍三下抢不抢得回来
##   后面再写：
##   film 目录 从第几次 到第几次 [0,3,6,10]   换动作以后隔这么多格各存一张图（要 xvfb 真渲染；第几次照 log 印的号）
##   lu 目录 从第几格 到第几格 [隔几格]   把整个画面一格一张录下来（720p，后面写 hd 是游戏里的原大 1080p；要 xvfb 真渲染），响过的声音和她的拍子记在 lu_<从>.txt 里，剪短片用
##   p2 p3 p4 直接从第几幕打起；mu20 每一幕过二十秒（不还手的假人靠它把四幕走完，不写是三十秒），mu14-24-20-20 四幕各多少秒；
##   xin 她多出这一幕还没露过的招（录整场的片子用，一场里招出得最全）；jia 能架的都架；log 印出招流水；pop 印哪一格身子一跳；kong 印哪几刀砍空了、差多少；jiao 量脚踝折没折、鞋底扎没扎地
##   idle    站着不动：每一招都该打得到人（不然那一招是空的）
##   greedy  只管贴脸乱砍，不躲：应该打不过
##   验脑子用的（12-25，脑子是 game/mind/）。只会一招的，应该越往后的幕越吃亏；会换办法的不该变差：
##   backstab  只会影穿，穿到背后就砍           parryonly 只会架，架不住的也去架
##   evade     影穿完不贪，接着跑开             adapt     爱穿背，但影穿没缓过来时来的是金芒就架
##             （adapt 后面写 still：穿过去不砍、站着等；mash：影穿里也乱按架刀）
##   reader    像人：和 fight 一样打，但只认预警；预警亮了以后要过 r 格才反应得过来（不写是 12 格，r16 = 16 格）
##   开关：lao 把表里的旋钮全摘掉，照 12-22 的老打法打（对照用）；d:旋钮=数 临时改所有幕的一个旋钮（d:feint=0）；
##         tiao 每挑一次招印一行；why 挨刀时印前两格他在干什么

var main: Node = null
var args: PackedStringArray
var kind: String = "dodge"
var rounds: int = 1
var _t: int = 0
var _round: int = 0
var _hurt: Dictionary = {}                   # 哪一招打中了人
var _seen: Dictionary = {}
var _hp0: int = 3
var _log: Array = []
var _act: float = 0.0
var _limit: int = 60 * 60 * 9
var _seed: int = 1
var _was: String = ""
var _ser: int = 0
var _side: int = 0
var _no: int = 0                             # 第几次换动作（转圈半路转过来、换大小步也算一次）
var _before: String = ""
var _sealed_at: int = -300
var _still: int = 0                          # 她站着没动静多少格了
var _dull: Array = [0, ""]                   # 最久一次，和当时的情形
var _live: Dictionary = {}                   # 正在过的这一刀：离他最近差多少米、当时他在哪、是不是还在无敌
var _miss: Array = []
var _line: Array = []                        # 她换动作的流水账（第几秒 哪段 朝向 主角在她面前几米 她在哪 还歇几拍）
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _act_len: int = 30 * 60                  # 不还手的假人：一幕过多久就当她血掉到坎上了（还手的写了 mu 也照这个）
var _paced: bool = false
var _act_t: int = 0
var _act_no: int = 1
var _lens: Array[int] = []
var _flee: int = 0                           # evade 假人影穿完还要跑开多少格
var _took: Array[int] = [0, 0, 0, 0]         # 这一局各幕挨了几刀
var _took_all: Array[int] = [0, 0, 0, 0]     # 所有局加起来
var _acts_t: Array[int] = [0, 0, 0, 0]       # 所有局加起来，各幕打了多少格
var _sent_all: Array[int] = [0, 0, 0, 0]     # 所有局加起来，各幕她出了几刀
var _sent0: int = 0
var _reads_all: Dictionary = {}              # 她冲着哪个习惯出了几回招
var _tally_all: Dictionary = {}              # 裁判的账，所有局加起来
var _feints_all: int = 0
var _how: Dictionary = {}                    # 挨刀前一格他在干什么 → 几回
var _dbg: String = ""
var _dbg2: String = ""
var _was_doing: String = ""
var _glint_key: String = ""                  # reader：正亮着预警的是哪一刀、从第几格亮起的
var _glint_at: int = 0
var _slow: int = 12                          # reader：预警亮了以后过几格才反应得过来


func _ready() -> void:
	kind = args[0]
	rounds = int(args[1]) if args.size() > 1 else 1
	_seed = int(args[2]) if args.size() > 2 else 1
	if kind not in ["fight", "show", "greedy"]:
		_limit = 60 * 60 * 5
	_paced = kind not in ["fight", "show", "greedy", "seal"]
	for a: String in args:
		if a.begins_with("mu") and a.substr(2, 1).is_valid_int():
			for q: String in a.substr(2).split("-"):
				_lens.append(int(q) * 60)
			_act_len = _lens[0]
			_paced = true
		if a.begins_with("r") and a.substr(1).is_valid_int():
			_slow = int(a.substr(1))
	if kind == "reader":
		_limit = 60 * 60 * 9
		_paced = false
	_start()


func boss() -> Node2D:
	return main.enemy


func _start() -> void:
	_t = 0
	seed(_seed + _round)
	_rng.seed = _seed + _round
	var p: CharacterBody2D = main.player
	var b: Node2D = boss()
	b._rng.seed = _seed * 100 + _round
	var redo: bool = false
	for t: Dictionary in b.fight["mind"]:
		if args.has("lao") and t.has("dial"):        # 老打法：旋钮全摘掉
			t.erase("dial")
			redo = true
		for a: String in args:
			if a.begins_with("d:") and t.has("dial"):
				var kv: PackedStringArray = a.substr(2).split("=")
				t["dial"][kv[0]] = kv[1].to_float() if kv[1].is_valid_float() else kv[1]
				redo = true
	if redo:
		b.mind.phase(b.fight["mind"][0])
	b.mind.trace = args.has("tiao")
	_took = [0, 0, 0, 0]
	_sent0 = 0
	_flee = 0
	_act_t = 0
	for n: int in range(2, 5):               # 直接从第几幕打起
		if args.has("p%d" % n) and b.book != null:
			b.book.jump(n)
	if args.has("xin"):
		b.mind.keen = 14.0
	_sealed_at = -300
	p.position = Vector2(main.room.oil.X0_PX + 6.6 * 34.285714 + 20.0, 329.0)
	p.stage = 0
	p.hp = 3
	_hp0 = 3
	p.set_process(true)


func _again() -> void:
	main._enter_room("tailor_test")
	main.player.respawn(Vector2(main.room.oil.X0_PX + 6.6 * 34.285714 + 20.0, 329.0), 0)
	main.player.use_ai_axis = true
	_start()


func _physics_process(_d: float) -> void:
	var b: Node2D = boss()
	var p: CharacterBody2D = main.player
	if b == null:
		return
	_t += 1
	main.state = "play"                      # 死了也不走“黑场重来”，这里自己重来
	main.state_t = 20.0
	if p.hp < _hp0:
		var on: Dictionary = b.book._touching(8.0) if b.book != null else {}
		var who: String = "%s-%s@%d" % [str(b.clip["name"]), _strike(b), int(b.tf)] if on.is_empty() else "台上 %s（第 %.1f 秒，她 %s@%d，影穿还要歇 %.2f 秒）" % [str(on["id"]).trim_prefix("caifeng-"), _t / 60.0, b.clip["name"], int(b.tf), p._dodge_cd]
		_hurt[who] = int(_hurt.get(who, 0)) + 1
		_took[clampi(b.phase, 1, 4) - 1] += _hp0 - p.hp
		_how[_was_doing] = int(_how.get(_was_doing, 0)) + 1
		if args.has("why"):
			print("[why] 第%d格挨刀 %s 前两格 %s | 前一格 %s" % [_t, who, _dbg2, _dbg])
		if kind not in ["fight", "show", "greedy", "reader"]:
			p.hp = 3                         # 只数挨了几下，不让他死
			if on.is_empty():
				b.mind.ref.hit()             # 血当场补回去了，她看不见这一刀中了：裁判那本账这里替她记
	_hp0 = p.hp
	_was_doing = "正在出刀" if p.swinging else ("正在影穿" if p._dodge_t >= 0.0 else ("架刀的姿势里" if p._parry_pose > 0.0 else "空着手"))
	if b.book == null or b.book.cue == "fight":
		_acts_t[clampi(b.phase, 1, 4) - 1] += 1
	var sent: int = int(b.mind.ref.tally["sent"])
	_sent_all[clampi(b.phase, 1, 4) - 1] += maxi(sent - _sent0, 0)
	_sent0 = sent
	if b._serial != _ser or b.clip["name"] != _was or b.facing != _side:
		_before = _was
		_was = b.clip["name"]
		_ser = b._serial
		_side = b.facing
		_no += 1
		_line.append("%d) %.1f %s%s d%.1f x%.1f %s" % [_no, _t / 60.0, _was, "<" if b.facing < 0 else ">", b.ahead(), b.oil_x(), b.mind.got])
	if args.has("kong"):
		_near(b, p)
	_still = _still + 1 if b.state == "step" else 0
	if _still > int(_dull[0]):
		_dull = [_still, "第 %.0f 秒 主角在她面前 %.1f 米，她在 %.1f" % [_t / 60.0, b.ahead(), b.oil_x()]]
	if b.sealed != "":
		_sealed_at = _t
	if b.phase != _act_no:                       # 换幕了（到点了，或者真被砍到坎上），重新数
		_act_no = b.phase
		_act_t = 0
		if not _lens.is_empty():
			_act_len = _lens[mini(_act_no, _lens.size()) - 1]
	if b.book != null and b.book.cue == "fight" and _paced:
		_act_t += 1
		if _act_t <= _act_len:                   # 时候没到，血先别掉到坎上
			b.hp = maxf(b.hp, (b.max_hp * float(b.fight["acts"][b.phase - 1]) if b.phase < 4 else 0.0) + 2.5)
		if _act_t > _act_len and b.state in ["step", "act"]:
			_act_t = 0
			b.hp = b.max_hp * float(b.fight["acts"][b.phase - 1]) if b.phase < 4 else 0.0
			if b.phase < 4:
				b._cut()
			else:
				b._fall()
	if kind == "seal" and b.sealed == "" and b.state == "step" and b.phase == 1 and _t - _sealed_at > 300 and b.ahead() > 1.4 and b.ahead() < 4.0 and b.room(1) > 3.2:
		b.strike("yao1")                        # 逼她邀舞
	_play(b, p)
	var over: bool = b.is_dead() and (b.book == null or b.book.cue == "end")      # 落幕那段也走完
	if (over or p.is_dead() or _t > _limit) and not args.has("lu"):
		_log.append("%s 第%d局：%s，用时 %.0f 秒，她剩 %.0f / %.0f 血、第 %d 阶段，主角剩 %d 滴" % [kind, _round + 1,
			"演完了" if over else ("死了" if p.is_dead() else "时间到"), _t / 60.0, b.hp, b.max_hp, b.phase, p.hp])
		for k: String in b.stats["strikes"]:
			_seen[k] = int(_seen.get(k, 0)) + int(b.stats["strikes"][k])
		if not over and b.book != null:
			_log.append("    停在 %s 这一段（过了 %d 格）：%s 第 %d 格，%s，她在 %.1f" % [b.book.cue, int(b.book.t), b.clip["name"], int(b.tf), b.state, b.shown_x()])
		_log.append("    架住 %d 失衡 %d 抓到 %d 封 %d 砍中她 %d" % [b.stats["parried"], b.stats["breaks"], b.stats["grabs"], b.stats["seals"], b.stats["hits"]])
		_log.append("    各幕挨刀 %s；她冲着他的习惯出招 %s，用假的 %d 回；最后记着 %s；裁判：%s" % [str(_took), str(b.mind.reads), b.mind.feints, str(b.mind.mem.seen), b.mind.ref.line()])
		for i: int in range(4):
			_took_all[i] += _took[i]
		for k: String in b.mind.reads:
			_reads_all[k] = int(_reads_all.get(k, 0)) + int(b.mind.reads[k])
		for k: String in b.mind.ref.tally:
			_tally_all[k] = int(_tally_all.get(k, 0)) + int(b.mind.ref.tally[k])
		_feints_all += b.mind.feints
		_round += 1
		if _round >= rounds:
			_report()
		else:
			_again()


## 每一刀过去的时候离他最近差多少（0 = 碰着了；挨过打还在无敌、或者正影穿的，另外标出来）。
func _near(b: Node2D, p: CharacterBody2D) -> void:
	var now: Array = b.active_attacks()
	var id: String = "%s-%s" % [b.clip["name"], str(now[0]["id"]).get_slice("-", 2)] if not now.is_empty() else ""
	if not _live.is_empty() and id != _live["id"]:
		_miss.append("%s d%.1f 差%.2f%s" % [_live["id"], _live["d"], _live["gap"], _live["why"]])
		_live = {}
	if id == "":
		return
	if _live.is_empty():
		_live = {"id": id, "gap": 99.0, "d": b.ahead(), "why": ""}
	var me: Rect2 = p.hurt_rect()
	for a: Dictionary in now:
		var r: Rect2 = a["rect"]
		var dx: float = maxf(maxf(r.position.x - me.end.x, me.position.x - r.end.x), 0.0)
		var dy: float = maxf(maxf(r.position.y - me.end.y, me.position.y - r.end.y), 0.0)
		_live["gap"] = minf(float(_live["gap"]), Vector2(dx, dy).length() / 34.285714)
	if p._dodge_t >= 0.0:
		_live["why"] = " 影穿"
	elif p._invuln > 0.0:
		_live["why"] = " 无敌"


## 画面上身子有没有一跳：头、胸、胯、手、脚、刃尖，这一格走的比前后两格都多出一大截就记下来。
const WATCH: Array[String] = ["head", "chest", "hips", "hand_R", "hand_L", "foot_R", "foot_L"]
var _p1: Array = []
var _v1: Array = []
var _v2: Array = []
var _tag1: String = ""
var _face1: int = 0
var _pops: Dictionary = {}
var _pace: Array = [0.0, 0.0, 0.0]
var _since1: float = 0.0


func _process(_d: float) -> void:
	if boss() != null:
		_filming(boss())
		_recording(boss())
	var v: Node2D = main.room.oil.crane_view if main.room != null and main.room.oil != null else null
	if v == null or v.pose == null or Engine.time_scale < 1.0:
		_p1 = []
		_toe_x = [INF, INF]
		return
	var b: Node2D = boss()
	if args.has("jiao"):
		_watch_boots(b, v.pose)
	var pt: Array = []
	for n: String in WATCH:
		var q: Vector3 = v.pose.gp[v.pose.bone(n)]
		pt.append(Vector3(q.x * b.facing + b.shown_x(), q.y, 0.0))
	for i: int in range(2):
		var t: Transform3D = v.pose.blade[i]
		var tip: Vector3 = t.origin + t.basis.y.normalized() * 1.1 * v.pose.blade_size[i]
		pt.append(Vector3(tip.x * b.facing + b.shown_x(), tip.y, 0.0) if v.pose.blade_on[i] else Vector3.ZERO)
	if _face1 != 0 and _face1 != b.facing:           # 翻过来画的那一格左右手名字对调，拿换过名字的去比
		for a: Array in [_p1, _v1, _v2]:
			if a.size() == pt.size():
				for i: int in [3, 5, 7]:
					var x: Variant = a[i]
					a[i] = a[i + 1]
					a[i + 1] = x
	_face1 = b.facing
	var tag: String = "%s<%s@%d" % [b.clip["name"], _before, int(b.tf)]
	_pace = [b.since - _since1 if b.since >= _since1 else b.since, _pace[0], _pace[1]]       # 砍中顿的那几格走得慢，夹在中间的一格常速不算跳
	_since1 = b.since
	var even: bool = _pace.min() > _pace.max() * 0.7
	var vv: Array = []
	if _p1.size() == pt.size():
		for i: int in range(pt.size()):
			vv.append((pt[i] as Vector3).distance_to(_p1[i]) if pt[i] != Vector3.ZERO and _p1[i] != Vector3.ZERO else 0.0)
		if even and _v1.size() == vv.size() and _v2.size() == vv.size():
			for i: int in range(vv.size()):
				var near: float = maxf(vv[i], _v2[i])
				if _v1[i] > 0.10 and _v1[i] > near * 2.2 + 0.05:
					var k: String = "%s %s" % [_tag1, (WATCH + ["tip_R", "tip_L"] as Array)[i]]
					_pops[k] = maxf(float(_pops.get(k, 0.0)), snappedf(_v1[i], 0.01))
	_v2 = _v1
	_v1 = vv
	_p1 = pt
	_tag1 = tag


## 脚踝和靴子：每一格量小腿和靴子错开多少度（超过离线定的度数就算折了）、鞋底扎进地里多深、踩实的脚悬着或漂了多远。
const BENDS: Array[String] = ["往前压 度", "往后绷 度", "往边上歪 度", "拧 度"]
var _boots: RefCounted = null
var _feet_seen: int = 0
var _feet_bent: int = 0
var _worst: Dictionary = {}                  # 哪一项: [最多多少, 当时在哪]
var _bent_at: Dictionary = {}
var _off_ground: Dictionary = {}
var _toe_x: Array = [INF, INF]
var _toe_face: int = 0


func _watch_boots(b: Node2D, pose: RefCounted) -> void:
	if _boots == null:
		var up: Array[Vector3] = []
		for f: int in pose.foot:
			up.append((pose.rest[pose.par[f]] - pose.rest[f]).normalized())
		_boots = load("res://boss/tailor/tailor_boots.gd").new(pose.Data.J["boots"], up)
	var most: Array = pose.Data.J["boots"]["most"]
	var tag: String = "%s<%s@%d" % [b.clip["name"], _before, int(b.tf)]
	for i: int in range(2):
		var f: int = pose.foot[i]
		var a: Vector3 = _boots.split(i, pose.gq[pose.par[f]], pose.gq[f]) * (180.0 / PI)
		var bent: Array = [a.x, -a.x, absf(a.y), absf(a.z)]
		var over: float = 0.0
		for n: int in range(4):
			_top(BENDS[n], bent[n], tag)
			over = maxf(over, bent[n] - float(most[n]) - 0.5)
		_feet_seen += 1
		if over > 0.0:
			_feet_bent += 1
			_bent_at[b.clip["name"]] = maxf(float(_bent_at.get(b.clip["name"], 0.0)), snappedf(over, 0.1))
		var low: float = _boots.lowest(i, pose.gp[f], pose.gq[f], pose.gp[f + 1], pose.gq[f + 1])
		_top("鞋底扎进地里 厘米", -low * 100.0, tag)
		var pinned: bool = pose._feet[i].pinned
		var x: float = b.shown_x() + b.facing * pose.gp[f + 1].x
		if pinned:
			_top("踩实了却悬着 厘米", (low - float(b.clip["foot"][b._tick()][i * 2 + 1])) * 100.0, tag)
			if _toe_x[i] != INF and _toe_face == b.facing:
				_top("踩实的脚一格漂了 厘米", absf(x - float(_toe_x[i])) * 100.0, tag)
		_toe_x[i] = x if pinned else INF
	_toe_face = b.facing


func _top(what: String, v: float, tag: String) -> void:
	if v > float((_worst.get(what, [0.0]) as Array)[0]):
		_worst[what] = [snappedf(v, 0.1), tag]
	if what.ends_with("厘米") and v > 6.0:       # 这几样一处一处都记下来，好挨个去看
		var k: String = what.get_slice(" ", 0) + " " + tag.get_slice("@", 0)
		var was: Array = _off_ground.get(k, [0.0, ""])
		if v > float(was[0]):
			_off_ground[k] = [snappedf(v, 0.1), tag.get_slice("@", 1)]


func _report_boots() -> void:
	print("[bot] 脚踝 折过头的 %d / %d = %.1f%%" % [_feet_bent, _feet_seen, 100.0 * _feet_bent / maxi(_feet_seen, 1)])
	for k: String in _worst:
		print("[bot] 脚踝 最多 ", k, " ", _worst[k])
	if not _bent_at.is_empty():
		print("[bot] 脚踝 各段多弯了几度 ", _bent_at)
	for k: String in _off_ground:
		print("[bot] 脚踝 6 厘米以上 ", k, " ", _off_ground[k])
	var b: Node2D = boss()
	var pose: RefCounted = main.room.oil.crane_view.pose
	var t0: int = Time.get_ticks_usec()
	for n: int in range(400):
		pose.pin(b.clip, b._tick(), b.shown_x(), float(b.facing), 0.0, false)
	print("[bot] 脚踝 放两只脚一次 %.0f 微秒" % ((Time.get_ticks_usec() - t0) / 400.0))


var _film: Array = []                        # [第几格存, 文件名]
var _cuts: int = 0


var _rec: FileAccess = null
var _pi0: int = 0
var _pi1: int = 0


## 录一段：画面一格一张；这一格响了哪些声音、她在第几拍、放的哪段动作，记成一行一行。
func _recording(b: Node2D) -> void:
	var i: int = args.find("lu")
	if i < 0:
		return
	var a: int = int(args[i + 2])
	var z: int = int(args[i + 3])
	var step: int = maxi(int(args[i + 4]), 1) if args.size() > i + 4 and str(args[i + 4]).is_valid_int() else 1
	RenderingServer.render_loop_enabled = _t >= a - 2 and _t <= z and (_t - a) % step == 0
	main.hint_label.visible = false
	main.fight_label.visible = false
	if _rec == null:
		if not args.has("hd"):
			var cv: SubViewport = main.view_canvas()
			cv.size_2d_override = cv.size             # 坐标照旧，少渲一半多的像素
			cv.size_2d_override_stretch = true
			cv.size = Vector2i(1280, 720)
		_rec = FileAccess.open(str(args[i + 1]).path_join("lu_%05d.txt" % a), FileAccess.WRITE)
	var feel: Node = main.feel
	while _pi0 != feel._pi:
		var q: AudioStreamPlayer = feel._players[_pi0]
		_pi0 = (_pi0 + 1) % feel._players.size()
		for n: String in feel._snd:
			var k: int = (feel._snd[n] as Array).find(q.stream)
			if k >= 0:
				_rec.store_line("声 %d %s_%d %.2f %.3f" % [_t, n, k + 1, q.volume_db, q.pitch_scale])
	var hers: Node = main.room.oil.crane_view.sound
	while _pi1 != hers.pi:
		var q: AudioStreamPlayer = hers.players[_pi1]
		_pi1 = (_pi1 + 1) % hers.players.size()
		for n: String in hers.snd:
			var k: int = (hers.snd[n] as Array).find(q.stream)
			if k >= 0:
				_rec.store_line("她 %d %s_%d %.2f %.3f" % [_t, n, k + 1, q.volume_db, q.pitch_scale])
	_rec.store_line("格 %d %.2f %s %.2f %s %d %d" % [_t, b._beat, b.clip["name"], b.tf, b.state, b.phase, main.player.hp])
	if _t >= a and _t <= z and (_t - a) % step == 0:
		var path: String = str(args[i + 1]).path_join("%05d.jpg" % _t)
		RenderingServer.frame_post_draw.connect(func() -> void: get_viewport().get_texture().get_image().save_jpg(path, 0.92), CONNECT_ONE_SHOT)
	if _t > z + 1:
		_rec.close()
		get_tree().quit()


## 换动作的那几格存图，看接得顺不顺。
func _filming(b: Node2D) -> void:
	var i: int = args.find("film")
	if i < 0:
		return
	RenderingServer.render_loop_enabled = false
	if _t > 1 and _film.is_empty() and _cuts != _no:
		_cuts = _no
		if _no >= int(args[i + 2]) and _no <= int(args[i + 3]):
			var steps: String = str(args[i + 4]) if args.size() > i + 4 and str(args[i + 4]).contains(",") else "0,3,6,10"
			for k: String in steps.split(","):
				_film.append([_t + int(k), "%03d_%s_%s_%03d" % [_no, _before, _was, int(k)]])
	if _film.is_empty() and _no > int(args[i + 3]):          # 要的都拍完了
		get_tree().quit()
	if not _film.is_empty() and _t >= int(_film[0][0]):
		_snap.call_deferred(str(args[i + 1]).path_join(str(_film.pop_front()[1]) + ".jpg"))


func _snap(path: String) -> void:
	for n: Node in main.room.oil.crane_view.figure.find_children("*", "Node3D", true, false):
		(n as Node3D).force_update_transform()        # 抢在引擎自己更新之前截图，不推一把 3D 那边还是上一格的
	RenderingServer.force_draw(false)
	RenderingServer.force_draw(false)
	var img: Image = get_viewport().get_texture().get_image()
	var v: Node2D = main.room.oil.crane_view
	var c: Vector2 = v._s(boss().shown_x(), 1.5)
	var w: Vector2i = Vector2i(860, 660)
	var at: Vector2i = Vector2i(clampi(int(c.x) - w.x / 2, 0, img.get_width() - w.x), clampi(int(c.y) - w.y / 2, 0, img.get_height() - w.y))
	img.get_region(Rect2i(at, w)).save_jpg(path, 0.9)


func _strike(b: Node2D) -> String:
	for h: Dictionary in b.clip["hits"]:
		if b.tf >= float(h["win"][0]) and b.tf < float(h["win"][1]) + 2.0:
			return str(h["id"])
	return "?"


func _report() -> void:
	for s: String in _log:
		print("[bot] ", s)
	if args.has("jiao"):
		_report_boots()
	if args.has("pop"):
		for k: String in _pops:
			print("[bot] 一跳 ", k, " ", _pops[k])
	if args.has("log"):
		print("[bot] 流水 ", " | ".join(_line))
	if args.has("kong"):
		print("[bot] 每一刀 ", " | ".join(_miss))
	print("[bot] 她站着最久 %.1f 秒（%s）%s" % [int(_dull[0]) / 60.0, _dull[1], "  ← 太久，有漏洞" if int(_dull[0]) > 260 else ""])
	print("[bot] 出过的刀 ", _seen)
	var per: Array = []
	for i: int in range(4):
		per.append("%.1f" % (_took_all[i] * 3600.0 / maxf(float(_acts_t[i]), 1.0)))
	var secs: Array = []
	for i: int in range(4):
		secs.append(int(_acts_t[i] / 60.0))
	print("[bot] 合计 各幕挨刀 %s，折成每分钟 %s；各幕打了 %s 秒，她出了 %s 刀；她冲着他的习惯出招 %s，用假的 %d 回" % [str(_took_all), str(per), str(secs), str(_sent_all), str(_reads_all), _feints_all])
	print("[bot] 裁判的账 ", _tally_all)
	print("[bot] 挨刀前一格他在 ", _how)
	print("[bot] 打中人的 ", _hurt)
	get_tree().quit()


# ---------------- 假人怎么按键 ----------------

func _play(b: Node2D, p: CharacterBody2D) -> void:
	p.ai_axis = 0.0
	p.ai_run = false
	if p.is_dead() or p.control_locked:
		return
	if b.is_dead():                              # 她跪下了：退开两步，看着她
		var gap: float = p.position.x - b.px
		if absf(gap) < 1.9 * 34.285714:
			p.ai_axis = signf(gap) if absf(gap) > 1.0 else -float(p.facing)
		else:
			_face(b, p)
		return
	match kind:
		"idle":
			_face(b, p)
		"greedy":
			_face(b, p)
			_close(b, p, 1.0)
			if absf(b.px - p.position.x) < 60.0 and _t % 8 == 0:
				p.do_attack()
		_:
			_defend(b, p)


func _face(b: Node2D, p: CharacterBody2D) -> void:
	if not p.swinging and p._dodge_t < 0.0:
		p._set_facing(1 if b.px >= p.position.x else -1)


func _close(b: Node2D, p: CharacterBody2D, want_m: float) -> void:
	var d: float = b.px - p.position.x
	if absf(d) > want_m * 34.285714:
		p.ai_axis = signf(d)
		p.ai_run = absf(d) > 100.0


## 下一刀还有几格碰到人：照她的动作表往前看，用的是和游戏里一样的框（假人知道得比人多，只用来证明“躲得开”）。
func _eta(b: Node2D, p: CharacterBody2D) -> Array:
	if b.state != "act":
		return []
	var me: Rect2 = p.hurt_rect().grow(3.0)
	for h: Dictionary in b.clip["hits"]:
		if b._done.has(h["id"]):
			continue
		var a: int = int(h["win"][0])
		for i: int in range(h["box"].size()):
			var t: int = a + i
			if t < int(b.tf):
				continue
			var at: float = _hip_at(b, p, float(t))
			if bool(h.get("abs", false)):
				at = b._x0 + float(b.facing) * b.aim * 34.285714
			for q: Array in h["box"][i]:
				if me.intersects(b._rect(q, at)):
					return [_ticks_to(b, float(t)), h, t]
	return []


## 她放到第 t 格的时候胯在哪（像素）。
func _hip_at(b: Node2D, p: CharacterBody2D, t: float) -> float:
	var x: float = b._x0 + float(b.facing) * b._root(t) * b._k * 34.285714
	if b.clip.has("flow") and not bool(b.clip["flow"].get("fixed", false)):
		x = b.px
		var s: float = b._s
		for c: float in b.clip["flow"]["c"]:
			if c > b.tf:
				var can: float = b._root(c) - b._root(b.tf)
				if absf(can) > 0.05 and c - b.tf > 6.0:      # 她会照着我站的地方放大缩小步子
					s = clampf((b.ahead() - float(b.clip["flow"]["arm"])) / can, float(b.clip["flow"]["lo"]), float(b.clip["flow"]["hi"]))
				break
		var go: float = (b._root(t) - b._root(b.tf)) * maxf(s, 0.0)
		var d: float = b.ahead()
		if go > 0.0 and d > 0.0 and not bool(b.clip["flow"].get("pass", false)):
			go = clampf(d - b.CLOSE, 0.0, go)
		x += float(b.facing) * go * 34.285714
	return clampf(x, b._m2px(b.arena_min_m), b._m2px(b.arena_max_m))


## 从现在到第 t 格，真要过几格（起手那一段会放慢）。
func _ticks_to(b: Node2D, t: float) -> int:
	var slow: float = clampf(minf(t, b._draw_to) - b.tf, 0.0, 9999.0)
	return int(slow / maxf(b._draw_k, 0.1) + (t - b.tf - slow))


## 砍得着她的时候：露空子、瘫着、一招最后一刀已经过去了。
func _soft(b: Node2D) -> bool:
	if b.state == "open" or b.state == "tan":
		return true
	return b.state == "act" and not (b.clip["hits"] as Array).is_empty() and b.tf > float(b.clip["hits"][-1]["win"][1]) + 2.0


func _defend(b: Node2D, p: CharacterBody2D) -> void:
	var e: Array = _eta(b, p)
	_dbg2 = _dbg
	_dbg = "eta=%s 影穿歇%.2f 影穿中%s 架刀歇%.2f 架着%s 出刀%s 她%s@%d 离她%.2f" % [(str(e[0]) + str(e[1]["kind"])) if not e.is_empty() else "无", p._dodge_cd, str(p._dodge_t >= 0.0), p._parry_cd, str(p._parry_t >= 0.0), str(p.swinging), b.clip["name"], int(b.tf), b.ahead()]
	if kind == "evade":
		if p._dodge_t >= 0.0:
			_flee = 40
		elif _flee > 0:
			_flee -= 1
	if kind == "reader":                         # 像人：预警没亮，或者亮了还没反应过来，就当没看见
		var w: Dictionary = b.warned()
		var key: String = "%d-%s" % [b._serial, w["id"]] if not w.is_empty() else ""
		if key != _glint_key:
			_glint_key = key
			_glint_at = _t
		if key == "" or _t - _glint_at < _slow:
			e = []
	if b.book != null:                           # 台上的裙子、影子也要防：哪个先到先管哪个
		var s: Array = b.book.eta(p.hurt_rect().grow(3.0))
		if not s.is_empty() and (e.is_empty() or int(s[0]) < int(e[0])):
			e = [s[0], {"kind": "red" if bool(s[1]) else "gold", "from": s[2]}, 0]
	var away: bool = kind == "show" and (_t / 60) % 14 >= 8 and b.state != "tan" and b.state != "open"
	if e.is_empty():
		_face(b, p)
		if kind == "show" and not away and not _soft(b):      # 像会打的人：她收不住势才上去砍，平时隔着两米跟着她转
			if b.state != "turn":
				_close(b, p, 2.3)
				if absf(b.px - p.position.x) < 1.6 * 34.285714:
					p.ai_axis = -signf(b.px - p.position.x)
		elif (kind in ["fight", "reader"] or (kind == "show" and not away) or (kind == "seal" and b.sealed != "")) and b.is_hittable():
			_close(b, p, 1.0)
			if absf(b.px - p.position.x) < 52.0 and b.hurt_rect().end.y > 280.0 and _t % 6 == 0:
				p.do_attack()
		elif kind == "evade" and _flee > 0:      # 影穿完不贪，接着跑开
			p.ai_axis = -signf(b.px - p.position.x)
			p.ai_run = true
		elif kind in ["backstab", "adapt"] and not args.has("still") and b.is_hittable() and b.ahead() < 0.0:      # 穿到背后就砍（带 still：穿过去不砍，站着等）
			_close(b, p, 1.0)
			if absf(b.px - p.position.x) < 52.0 and _t % 6 == 0:
				p.do_attack()
		elif kind == "far" or away:
			var d: float = b.px - p.position.x
			var wall: bool = p.position.x < b._m2px(b.arena_min_m) or p.position.x > b._m2px(b.arena_max_m)
			if absf(d) < 4.6 * 34.285714 and not wall:
				p.ai_axis = -signf(d)
				p.ai_run = true
			elif absf(d) > 5.4 * 34.285714:
				p.ai_axis = signf(d)
		elif kind == "seal":
			_close(b, p, 2.0)
			if absf(b.px - p.position.x) < 1.5 * 34.285714:
				p.ai_axis = -signf(b.px - p.position.x)
		elif kind == "jump":
			_close(b, p, 1.6)
			if p.is_on_floor() and _t % 50 == 0:
				p.do_jump()
		elif kind not in ["fight", "show", "reader"]:
			_close(b, p, 1.6)
		return
	var h: Dictionary = e[1]
	var eta: int = int(e[0])
	if kind == "seal" and h["kind"] == "grab" and b.sealed == "":
		return                                   # 送上去给她抓
	var can_parry: bool = (kind in ["parry", "fight", "show", "seal", "parryonly", "reader"] or args.has("jia")) and h["kind"] == "gold" and b.sealed != "parry"
	if can_parry:
		if eta <= 4 and not p.swinging:
			p._set_facing(1 if (float(h["from"]) if h.has("from") else b._side_of(h)) >= p.position.x else -1)
			p.do_parry()
		elif eta <= 9 and p.swinging and not p._mid_cut():
			p._end_move()
		return
	if kind == "adapt" and p._dodge_t >= 0.0 and not args.has("mash"):
		return                                   # 还在影穿里：别乱按，按了会存着、一出来就把架刀用掉（带 mash：照样乱按）
	if kind == "adapt" and h["kind"] == "gold" and (p._dodge_cd > 0.0 or p._dodge_t >= 0.0):
		# 爱穿背，但影穿没缓过来时来的是金芒就架（学会了接她回身那一脚）
		if eta <= 4 and not p.swinging:
			p._set_facing(1 if (float(h["from"]) if h.has("from") else b._side_of(h)) >= p.position.x else -1)
			p.do_parry()
		elif eta <= 9 and p.swinging and not p._mid_cut():
			p._end_move()
		return
	if kind == "parryonly":                      # 只会架：架不住的也去架
		if eta <= 4 and not p.swinging:
			p._set_facing(1 if b.px >= p.position.x else -1)
			p.do_parry()
		return
	if kind == "evade" and (p._dodge_cd > 0.0 or p._dodge_t >= 0.0):      # 影穿还没缓过来：跑
		p.ai_axis = signf(p.position.x - b.px)
		p.ai_run = true
		return
	if b.sealed == "dodge":
		# 影穿被封：能架的上面架了，这里只剩走开
		p.ai_axis = signf(p.position.x - b.px)
		p.ai_run = true
		return
	if eta <= 5:
		var d: float = b.px - p.position.x
		p.ai_axis = signf(d) if absf(d) > 1.0 else float(p.facing)      # 往她身后穿
		p._set_facing(int(p.ai_axis))
		p.do_dodge()

