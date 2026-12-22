extends Node
## 云端自检：让几种“假人”去打裁缝，全程 0 死的状态（3 滴血、裸影架刀），看每一招躲不躲得开、打不打得赢。
##   godot --headless --path . --fixed-fps 60 -- --tailor <假人> [几局] [随机种子]
##   dodge   只靠影穿躲（看见预警、刃快到了就按），不还手；看每一招挨不挨打
##   parry   能架的架，不能架的影穿；不还手
##   fight   又架又躲又还手，打到有人死
##   far     和 dodge 一样，但老想离她四五米远（逼她出远的招）
##   seal    故意让她抓一次，看封着的时候她公不公平、砍三下抢不抢得回来
##   idle    站着不动：每一招都该打得到人（不然那一招是空的）
##   greedy  只管贴脸乱砍，不躲：应该打不过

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
var _limit: int = 60 * 60 * 3
var _seed: int = 1
var _was: String = ""
var _before: String = ""
var _ser: int = 0
var _line: Array = []                        # 她换动作的流水账（第几秒 哪段 朝向 主角在她面前几米 她在哪 还歇几拍）
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()


func _ready() -> void:
	kind = args[0]
	rounds = int(args[1]) if args.size() > 1 else 1
	_seed = int(args[2]) if args.size() > 2 else 1
	if kind != "fight" and kind != "greedy":
		_limit = 60 * 60 * 2
	_start()


func boss() -> Node2D:
	return main.enemy


func _start() -> void:
	_t = 0
	_rng.seed = _seed + _round
	var p: CharacterBody2D = main.player
	var b: Node2D = boss()
	b._rng.seed = _seed * 100 + _round
	p.position = Vector2(main.room.oil.X0_PX + 8.0 * 34.285714, 329.0)
	p.stage = 0
	p.hp = 3
	_hp0 = 3
	p.set_process(true)


func _again() -> void:
	main._enter_room("tailor_test")
	main.player.respawn(Vector2(main.room.oil.X0_PX + 8.0 * 34.285714, 329.0), 0)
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
		var who: String = "%s-%s@%d" % [str(b.clip["name"]), _strike(b), int(b.tf)]
		_hurt[who] = int(_hurt.get(who, 0)) + 1
		if kind != "fight" and kind != "greedy":
			p.hp = 3                         # 只数挨了几下，不让他死
	_hp0 = p.hp
	if b.clip["name"] != _was or b._serial != _ser:
		_before = _was
		_was = b.clip["name"]
		_ser = b._serial
		_line.append("%.1f %s%s d%.1f x%.1f r%d" % [_t / 60.0, _was, "<" if b.facing < 0 else ">", b._ahead(), b.oil_x(), b._rest])
	if kind == "seal" and b.sealed == "" and b.state == "idle" and b.phase == 1:
		b._phrase = [["yaowu", 2]]               # 逼她邀舞
		b._cd.erase("yaowu")
	_play(b, p)
	if b.is_dead() or p.is_dead() or _t > _limit:
		_log.append("%s 第%d局：%s，用时 %.0f 秒，她剩 %.0f / %.0f 血、第 %d 阶段，主角剩 %d 滴" % [kind, _round + 1,
			"赢了" if b.is_dead() else ("死了" if p.is_dead() else "时间到"), _t / 60.0, b.hp, b.max_hp, b.phase, p.hp])
		for k: String in b.stats["strikes"]:
			_seen[k] = int(_seen.get(k, 0)) + int(b.stats["strikes"][k])
		_log.append("    架住 %d 失衡 %d 抓到 %d 封 %d 砍中她 %d" % [b.stats["parried"], b.stats["breaks"], b.stats["grabs"], b.stats["seals"], b.stats["hits"]])
		_round += 1
		if _round >= rounds:
			_report()
		else:
			_again()


## 画面上身子有没有一跳：头、胸、胯、手、脚、刃尖，这一格走的比前后两格都多出一大截就记下来。
const WATCH: Array[String] = ["head", "chest", "hips", "hand_R", "hand_L", "foot_R", "foot_L"]
var _p1: Array = []
var _v1: Array = []
var _v2: Array = []
var _tag1: String = ""
var _face1: int = 0
var _pops: Dictionary = {}


func _process(_d: float) -> void:
	var v: Node2D = main.room.oil.crane_view if main.room != null and main.room.oil != null else null
	if v == null or v.pose == null or Engine.time_scale < 1.0:
		_p1 = []
		return
	var b: Node2D = boss()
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
	var vv: Array = []
	if _p1.size() == pt.size():
		for i: int in range(pt.size()):
			vv.append((pt[i] as Vector3).distance_to(_p1[i]) if pt[i] != Vector3.ZERO and _p1[i] != Vector3.ZERO else 0.0)
		if _v1.size() == vv.size() and _v2.size() == vv.size():
			for i: int in range(vv.size()):
				var near: float = maxf(vv[i], _v2[i])
				if _v1[i] > 0.10 and _v1[i] > near * 2.2 + 0.05:
					var k: String = "%s %s" % [_tag1, (WATCH + ["tip_R", "tip_L"] as Array)[i]]
					_pops[k] = maxf(float(_pops.get(k, 0.0)), snappedf(_v1[i], 0.01))
	_v2 = _v1
	_v1 = vv
	_p1 = pt
	_tag1 = tag


func _strike(b: Node2D) -> String:
	for h: Dictionary in b.clip["hits"]:
		if b.tf >= float(h["win"][0]) and b.tf < float(h["win"][1]) + 2.0:
			return str(h["id"])
	return "?"


func _report() -> void:
	for s: String in _log:
		print("[bot] ", s)
	if args.has("pop"):
		for k: String in _pops:
			print("[bot] 一跳 ", k, " ", _pops[k])
	if args.has("log"):
		print("[bot] 流水 ", " | ".join(_line))
	print("[bot] 出过的刀 ", _seen)
	print("[bot] 打中人的 ", _hurt)
	get_tree().quit()


# ---------------- 假人怎么按键 ----------------

func _play(b: Node2D, p: CharacterBody2D) -> void:
	p.ai_axis = 0.0
	p.ai_run = false
	if p.is_dead() or p.control_locked:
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
			var at: float = b._x0 + float(b.facing) * b.aim * 34.285714 if bool(h.get("abs", false)) else b._x0 + float(b.facing) * b._root(float(t)) * b._k * 34.285714
			if not bool(h.get("abs", false)):
				at = clampf(at, b._m2px(b.arena_min_m), b._m2px(b.arena_max_m))
			for q: Array in h["box"][i]:
				if me.intersects(b._rect(q, at)):
					return [t - int(b.tf), h, t]
	return []


func _defend(b: Node2D, p: CharacterBody2D) -> void:
	var e: Array = _eta(b, p)
	if e.is_empty():
		_face(b, p)
		if (kind == "fight" or (kind == "seal" and b.sealed != "")) and b.is_hittable():
			_close(b, p, 1.0)
			if absf(b.px - p.position.x) < 52.0 and b.hurt_rect().end.y > 280.0 and _t % 6 == 0:
				p.do_attack()
		elif kind == "far":
			var d: float = b.px - p.position.x
			var wall: bool = p.position.x < 4760.0 or p.position.x > 5330.0
			if absf(d) < 4.6 * 34.285714 and not wall:
				p.ai_axis = -signf(d)
				p.ai_run = true
			elif absf(d) > 5.4 * 34.285714:
				p.ai_axis = signf(d)
		elif kind == "seal":
			_close(b, p, 2.0)
		elif kind != "fight":
			_close(b, p, 1.6)
		return
	var h: Dictionary = e[1]
	var eta: int = int(e[0])
	if kind == "seal" and h["kind"] == "grab" and b.sealed == "":
		return                                   # 送上去给她抓
	var can_parry: bool = (kind == "parry" or kind == "fight" or kind == "seal") and h["kind"] == "gold" and b.sealed != "parry"
	if can_parry:
		if eta <= 4 and not p.swinging:
			p._set_facing(1 if b._side_of(h) >= p.position.x else -1)
			p.do_parry()
		elif eta <= 9 and p.swinging and not p._mid_cut():
			p._end_move()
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
