extends CharacterBody3D
## 主角：走跑跳闪、架刀、平砍和另外六招、技能。规矩照旧试玩版的 player.gd，重写成按格走、按米算。
## main 每一格叫一次 step()，中间什么都不自己跑，练功房才能一格一格放。
##
## 身子归谁管：loco（走、跑、停、转身、影穿、跳）、出招（mv）、架刀、挨打、翻窗、点灯和醒来。看得见的人是 figure。
## 没事刀背在背上，两手空着；有敌人冲他来、或者按了出招架刀，才拔出来（blade.gd）。
## 招的数在 moves.gd，手感的数在 nums.gd。敌人那边认哪几样，看 foes/foe.gd。

signal swung(id: String)                          ## 出了一招
signal struck(foe: Node3D, hit: Dictionary)       ## 砍中了，hit 里有什么见 foes/foe.gd 的 take_hit
signal parried(at: Vector2)
signal trod(run: bool, land: bool)               ## 一只脚沾地：跑着的、跳下来落地的
signal grazed                                     ## 擦着刀躲开了
signal touched                                    ## 伸出去的手碰到灯了
signal was_hit
signal died                                       ## 血没了，碎开

const Nums: GDScript = preload("res://hero/nums.gd")
const Loco: GDScript = preload("res://hero/loco.gd")
const Moves: GDScript = preload("res://hero/moves.gd")
const Blade: GDScript = preload("res://hero/blade.gd")
const Figure: GDScript = preload("res://hero/figure.gd")
const Look: GDScript = preload("res://hero/look.gd")
const Pad: GDScript = preload("res://core/pad.gd")
const Foe: GDScript = preload("res://foes/foe.gd")
const TICK: float = 60.0
const TROD_GAP: int = 8              ## 两声脚步至少隔几格
const TROD_UP: float = 0.03          ## 脚掌抬过这么高再踩下去才算一步，原地拧一拧的不出声
const SETTLE: float = -5.0           ## 站住之前收拢的那一步，分量没压上去，比走路轻几分贝
const BRAKE: PackedStringArray = ["刹R", "刹L"]                   ## 跑着一松手，头一只撑住的脚：身子往前冲的劲全压在它上头，照跑的分量响
const SNAP: float = 0.17             ## 脚离地这么近就算踩着
const WALL: float = 0.3              ## 面朝上不到这么多的，是墙，不是地

var pad: Pad = Pad.new()
var sound: Node                      ## 挥刀声要问它提前几格。main 给
var loco: Loco = Loco.new()
var moves: Moves = Moves.new()
var blade: Blade = Blade.new(moves)
var figure: Figure
var look: Look                       ## 新老两个样子，按 B 换着看
var facing: int = 1
var running: bool = false
var grade: float = 0.0               ## 这间最陡的坡（room 的 grade），main 换房间的时候给
var sill: Vector2 = Vector2.INF      ## 这间翻得过去的窗台（room 的 sill），也是 main 给

var mv: Dictionary = {}              ## 正在出的招，空的 = 没在出招
var mt: int = 0                      ## 放到第几格，从 0 数
var mface: int = 1                   ## 出招时朝哪边；招里转了身，位移和判定还按这个算
var stop: int = 0                    ## 砍中顿住，还剩几格
var dodge_t: int = -1                ## 影穿走了几格，-1 = 没在闪
var parry_t: int = -1                ## 架刀按下几格了，-1 = 挡不住
var parry_pose: int = 0              ## 架刀以后还有几格不能走开、不能砍
var parry_n: int = 0                 ## 架刀按下几格了，练功房要看
var shell: Dictionary = Nums.SHELL[0]    ## 身上的壳是哪一段。main 重来的时候叫 wear() 换
var full: int = Nums.HP              ## 满血几滴，壳越厚越多
var hp: int = full
var dead: bool = false
var crit: bool = false               ## 刚擦着刀躲开：下一刀暴击
var hurt_t: int = 0
var vault_t: int = -1                ## 翻窗翻到第几格，-1 = 没在翻
var safe_t: int = 0
var hits_log: Array[Array] = []      ## 最近砍中的：[招, 第几格]
var move_log: PackedStringArray = []

var _mult: float = 1.0
var _slash: String = ""              # 平砍上一下出的是哪个，这一下换下一个
var _sway: int = -1                  # 上一格正站着轻轻晃，晃到第几格了；-1 = 没站着
var _queued: bool = false            # 这一招里又按过 J
var _want: String = ""               # 提前按的技能
var _want_t: int = 0
var _blown: int = 0                  # 这一招前几段的挥刀声已经放过了
var _cued: int = -1                  # 这一段的动静响到第几格了
var _seg: int = -1
var _hit_now: Array[Node3D] = []     # 这一段已经砍中的
var marked: Dictionary[Node3D, String] = {}      ## 这一招里砍中过谁、最后砍中哪一块（拽线那一下打的是它们）
var _caught: bool = false            # 回针：架住了
var _creep: float = 0.0
var _hang: int = 0
var _vy: float = 0.0
var _push: float = 0.0
var _glide_v: float = 0.0            # 半空里闪完，剩下的惯性
var _coyote: int = 0
var _jump_buf: int = 0
var _cut_after: bool = false          # 跳记着、还没跳起来，又按了攻击：跳起来就砍
var _atk_buf: int = 0
var _dodge_buf: int = 0
var _parry_buf: int = 0
var _dodge_cd: int = 0
var _parry_cd: int = 0
var _strike_t: int = 0               # 影穿完还能接回马的格数
var _riposte: int = 0
var _air_used: bool = false
var _air_n: int = 0
var _jumping: bool = false
var _due: Array[float] = [NAN, NAN]  # 上一格，右脚、左脚还有几格踩下去；NAN = 身子不归走跑跳那一套管
var _high: Array[float] = [0.0, 0.0]          # 抬着的脚，脚掌最高到过多高
var _trod: int = 99                  # 上一次脚沾地过了几格
var _dodge_dir: int = 1
var _dodge_from: int = 1             # 按影穿的时候画着朝哪边：往身后闪的，要先转过身去
var _seen: Dictionary[String, int] = {}          # 影穿起步时，敌人的哪一块在前面（1）还是后面（-1）
var _graze_done: bool = false        # 这一次影穿已经擦过一刀了
var _broken: bool = false            # 硬架重招，架崩了
var _blow: String = "hurt"           # 挨的这一下放哪一段
var _blow_at: int = 0                # 从第几格放起
var _still: String = ""              # 站在原地放的是哪一段。架刀：刀在手里的 guard、背着的 guard_back、架住了的 guard_took（往后滑）、guard_stay（脚下不动）；点灯 lamp、醒来 wake、上下石阶 up_out 这几段
var _still_t: int = 0                # 放到第几格
var _lamp: Vector2 = Vector2.INF     # 正去点的灯在哪儿；INF = 没有
var _lit: bool = false               # 手碰到它了
var _shift: Vector2 = Vector2.ZERO   # 边抬手边挪到站得正好的地方：往前一共挪几米（负的是退），起步的时候一格走几米
var _shift_n: int = 0                # 用几格挪完
var _keep: int = 0                   # 没敌人在打、也没动过刀，再过几格把刀收起来
var _run_up: int = 0                 # 按了跳，正往窗台跑：往哪边；0 = 没有
var _sill: Vector2                   # 正翻着的那个窗台
var _out: bool = false               # 已经换到窗外那间了
var _off: Vector2                    # 起翻的时候，人离动作里该在的地方差多少
var _off_t: Vector2i                 # 从第几格起补、到第几格补完
var _tap_dir: int = 0
var _tap_t: int = 999
var _run_lock: bool = false
var _run_off: int = 0
var _attacks_seen: Dictionary[String, bool] = {}
var _by: String = ""                 # 上一格身子归谁管
var _lift: float = 0.0
var _drew: int = -1                  # 上一格放的是走跑跳里第几格、那时候人抬高多少；-1 = 刚从别处接过来
var _drew_up: float = 0.0
var _was_at: Vector3                 # 上一格、这一格，人画在哪
var _now_at: Vector3


func _init() -> void:
	axis_lock_linear_z = true
	floor_snap_length = SNAP
	floor_constant_speed = true                 # 上下坡顺着坡面走一样长，脚不打滑
	var s: CollisionShape3D = CollisionShape3D.new()
	var box: BoxShape3D = BoxShape3D.new()
	box.size = Vector3(Nums.BODY.x, Nums.BODY.y, 0.4)
	s.shape = box
	s.position.y = Nums.BODY.y * 0.5
	add_child(s)
	figure = Figure.new()
	add_child(figure)
	look = Look.new(figure, moves)
	for goal: int in [Loco.IDLE, Loco.WALK, Loco.RUN]:          # 站住、走起来、跑起来，要从几百格里挑一格最像的接。先都量好，别在玩着的时候头一回现量，那一格会卡一下
		for f: int in loco.doors(goal):
			figure.marks(moves.loco_start + f)
			figure.marks(moves.loco_back + f)


## 回到某处站好，手上的事全放下。
func reset(at: Vector2, face: int = 1) -> void:
	_drop_move()                            # 先停招：停招会改朝向、改高低
	_drop_vault()
	_lamp = Vector2.INF
	position = Vector3(at.x, at.y, 0.0)
	velocity = Vector3.ZERO
	facing = face
	loco.enter(face, 0, false, face, false, false, func(_l: PackedInt32Array) -> int: return 0)
	loco.id = loco.at("idle", 0)
	for v: String in ["_coyote", "_jump_buf", "_atk_buf", "_dodge_buf", "_parry_buf", "_dodge_cd", "_parry_cd", "_strike_t",
			"_riposte", "hurt_t", "safe_t", "stop", "parry_pose", "_hang", "_air_n", "_keep"]:
		set(v, 0)
	blade.reset()
	marked = {}
	_hit_now = []
	_due = [NAN, NAN]
	_slash = ""
	hp = full
	dead = false
	crit = false
	figure.visible = true
	dodge_t = -1
	parry_t = -1
	_vy = 0.0
	_push = 0.0
	_glide_v = 0.0
	_jumping = false
	_want = ""
	_by = "loco"
	_drew = -1
	figure.blend(0, 0)
	figure.soles.forget()
	_draw()
	_was_at = _now_at


## 换房间：手上的事都不停，只把人挪到新房间的坐标里。
func carry(by: Vector3) -> void:
	position += by
	_was_at += by
	_now_at += by
	_run_up = 0
	_lamp = Vector2.INF
	figure.carry(by)


## 换到窗外那间，窗台在 at：正翻着的，从脚踩在窗台上那儿接着翻完，落到外头；跳着、冲着出去的，人到了窗口往下落。
func climb(at: Vector2) -> void:
	if vault_t >= 0:
		_sill = at
		_out = true
		_off = Vector2.ZERO
		vault_t = int(_vault_clip()["sill"]["cross"])
		var to: Vector2 = _vault_at(vault_t)
		carry(Vector3(to.x - position.x, to.y - position.y, 0.0))
		figure.blend(0, 0)
		return
	carry(Vector3(at.x - position.x, at.y - position.y, 0.0))
	_vy = Nums.CLIMB
	_jumping = true


## 从外头翻进来，窗台正中在 at，往 dir 那边：亮起来的时候脚已经踩在窗台上，接着跨下来，落到屋里。
func climb_in(at: Vector2, dir: int) -> void:
	facing = dir
	_sill = at
	_out = true
	_off = Vector2.ZERO
	vault_t = int(_vault_clip()["sill"]["cross"])
	collision_mask = 0
	var to: Vector2 = _vault_at(vault_t)
	position = Vector3(to.x, to.y, 0.0)
	_take("vault", 0, 0)
	_draw()
	_was_at = _now_at


# ---------------- 一格 ----------------

func step() -> void:
	look.step(_reaching())
	if dead:
		return
	if stop > 0:
		_listen()
		_stopped()
		return
	_count_down()
	_listen()
	_retry()
	if not mv.is_empty() and _in_recovery() and pad.side() != 0 and not _queued:
		_drop_move()                        # 收招那几格按方向：直接走开。这一格也按了 J 的，先接着砍
	var dir: int = pad.side()
	if _run_up != 0:
		_rush(dir)
	if _lamp != Vector2.INF:
		dir = _to_lamp(dir)
	var push_x: float = _step_move() if not mv.is_empty() else 0.0
	if vault_t >= 0:
		_over_sill(dir)
	else:
		_move_body(dir, push_x)
	_tread()
	if not mv.is_empty():
		_cut()
		_chain()
	_foes_strike()
	var hop: bool = _jump_buf > 1 and is_on_floor()          # 也按了跳，下一格就跳得起来：让它先跳
	if mv.is_empty() and _atk_buf > 0 and not hop and stop <= 0 and not busy() and (is_on_floor() or not _air_used) and (parry_pose <= 0 or _riposte > 0):
		attack()
	if _want != "":
		_try_skill()
	_mind_blade()
	_draw()


func _count_down() -> void:
	for v: String in ["_dodge_cd", "_parry_cd", "_strike_t", "_riposte", "_atk_buf", "_jump_buf", "_dodge_buf", "_parry_buf",
			"hurt_t", "safe_t", "_hang", "_keep"]:
		set(v, maxi(int(get(v)) - 1, 0))
	_cut_after = _cut_after and _jump_buf > 0
	var had: bool = blade.held
	var at: int = blade.k
	blade.step(figure.away())
	_ring_blade(had, blade.k != at)
	if _in_place():
		_still_t += 1
	_push = move_toward(_push, 0.0, Nums.PUSH_DECAY / TICK)
	_glide_v = move_toward(_glide_v, 0.0, 26.25 / TICK)
	_tap_t += 1
	if parry_pose > 0:
		parry_pose -= 1
		parry_n += 1
	if parry_t >= 0:
		parry_t += 1
		if parry_t > int(shell["open"]):
			parry_t = -1


## 刀单独拔、单独收的声音。慢慢拔的，手一抓上背带就响起来；一把抽出来的、送回背上的，响在刀离开背、落回背的那一格。on = 这一格胳膊往前放了（掉头的时候会等几格）。
func _ring_blade(had: bool, on: bool) -> void:
	if blade.part.begins_with("draw"):
		if on and blade.k == int(moves.get_move("draw")["grab"]) - sound.draw_lead():
			sound.blade("draw")
	elif blade.held != had:
		sound.blade("quick" if blade.held else "sheathe")


## 这一格按下了什么。
func _listen() -> void:
	for side: int in [-1, 1]:
		if pad.hit("left" if side < 0 else "right"):
			if side == _tap_dir and _tap_t <= Nums.DOUBLE_TAP:
				_run_lock = true
				_run_off = 0
			_tap_dir = side
			_tap_t = 0
	for id: String in moves.SKILLS:
		if pad.hit(id):
			_want = id
			_want_t = Nums.BUFFER_SKILL
			_jump_buf = 0
	if pad.hit("dodge"):
		dodge()
	if pad.hit("parry"):
		parry()
	if pad.hit("jump"):
		jump()
	if pad.hit("attack"):
		_cut_after = _jump_buf > 0
		attack()


## 早按了一点的，到能动的那一格放出来。
func _retry() -> void:
	if _parry_buf > 0 and _can_parry():
		parry()
	if _dodge_buf > 0 and _can_dodge():
		dodge()
	if _jump_buf > 0 and is_on_floor() and _can_jump():
		jump()


## 脚沾地出一声：哪只脚哪一格踩下去，照落脚表（soles.gd），跟画出来的是同一格。灯底下退半步、走过来伸手站住，照揉着迈的那一步。
## 人在半空里不算：起跳蹬地、落地，各有各的一声，不然紧挨着多响一步。
func _tread() -> void:
	_trod += 1
	for s: int in 2:
		var due: float = figure.soles.due(moves.loco_start + loco.id, s) if loco.active and _by == "loco" and not _aloft() else NAN
		if due <= 0.0 and _due[s] > 0.0 and _high[s] > TROD_UP and _trod >= TROD_GAP:
			_trod = 0
			if figure.soles.due(moves.loco_start + loco.id, 1 - s) <= -figure.soles.NEVER:
				sound.cue("walk", shell_at(), SETTLE)               # 另一只就这么站住了，这一步是收拢
			else:
				trod.emit(running or loco.kind() in ["run", "dash"] or loco.clip()[0] in BRAKE, false)
		_high[s] = maxf(_high[s], figure.toe(s)) if due > 0.0 else 0.0
		_due[s] = due
	if _by == "rest" and figure.steps() and _trod >= TROD_GAP:
		_trod = 0
		sound.cue("walk", shell_at(), SETTLE)


func _wants_run(dir: int) -> bool:
	if _lamp != Vector2.INF and not _lit:
		return false                            # 走过去点灯，不跑
	if _run_off > Nums.RUN_KEEP:
		_run_lock = false
	if dir == 0:
		_run_off += 1
		return false
	_run_off = 0
	return pad.held("run") or _run_lock or _run_up != 0


## 砍中顿住的那几格：人几乎不动，招式还慢慢往前蹭，刀像是从身子里拖过去的。影穿、架刀马上能解开。
func _stopped() -> void:
	stop -= 1
	if not mv.is_empty():
		_creep += Nums.STOP_CREEP
		if _creep >= 1.0:
			_creep -= 1.0
			var dx: float = _step_move()
			if not mv.is_empty():
				move_and_collide(Vector3(dx, 0.0, 0.0))
				_cut()
	_foes_strike()
	_draw()


# ---------------- 按键想做的事 ----------------

func busy() -> bool:
	return hurt_t > 0 or dodge_t >= 0 or vault_t >= 0


## 腾得出脚来跳。
func _can_jump() -> bool:
	return not busy() and parry_pose <= 0 and (mv.is_empty() or _in_recovery()) and (is_on_floor() or _coyote > 0)


## 这会儿腾不出脚的，记着，一腾出来就跳：半空里、影穿里只记最后几格，别的时候记久一点；刀眼看就砍完了的，记到收完。
## 先按的那一刀让给它。跳按得太早、等不到收招的，那一刀照出。
func jump() -> void:
	if vault_t >= 0:
		return
	if not _can_jump():
		_jump_buf = Nums.JUMP_BUFFER
		_cut_after = false
		if is_on_floor() and dodge_t < 0:
			_jump_buf = maxi(Nums.BUFFER_JUMP, parry_pose + 1)
			if not mv.is_empty() and _last_cut(mv) - mt < Nums.BUFFER_JUMP:
				_jump_buf = maxi(_jump_buf, _free() - mt + 2)
		return
	var cut: bool = _cut_after
	_drop_move()
	if _at_sill():
		return
	_vy = Nums.JUMP
	_coyote = 0
	_jump_buf = 0
	_atk_buf = 0
	_jumping = true
	sound.act("jump", shell_at())
	var dir: int = pad.side()
	var drawn: int = _drawn_face()
	if dir != 0:
		facing = dir
	loco.jump(dir != 0 and _wants_run(dir), facing, drawn)
	_take("loco", 4)
	if cut:
		attack()


# ---------------- 翻窗 ----------------

## 跟前就是窗台：不跳，翻过去。还差几步、又按着那边的，先跑过去。
func _at_sill() -> bool:
	var dir: int = pad.side() if pad.side() != 0 else facing
	var far: float = (sill.x - position.x) * dir
	if not is_on_floor() or far <= Nums.SILL_PAST or far > (Nums.SILL_FAR if pad.side() != 0 else Nums.SILL_NEAR):
		return false
	_jump_buf = 0
	if far <= Nums.SILL_NEAR and _drawn_face() == dir:
		_over(dir)
	else:
		_run_up = dir
	return true


## 跳在半空、按着窗那边，够得着窗台了：扒住翻过去。
func _grab_sill(dir: int) -> void:
	var far: float = (sill.x - position.x) * dir
	var s: Dictionary = _vault_clip()["sill"]
	var high: float = position.y - (sill.y - float(s["high"]))
	if far > Nums.SILL_PAST and far <= Nums.SILL_GRAB.x and high < Nums.SILL_GRAB.y:
		_vault(dir, int(s["catch"]), clampi(ceili(high / Nums.SILL_DROP), int(s["touch"]), int(s["fall"]) - int(s["catch"]) - 3))


## 正往窗台跑：到了跟前、脸也转过来了，就翻。半路松了方向，就在这儿跳；干了别的，就算了。
func _rush(dir: int) -> void:
	if busy() or not mv.is_empty() or parry_pose > 0 or not is_on_floor():
		_run_up = 0
	elif dir != _run_up:
		_run_up = 0
		jump()
	elif (sill.x - position.x) * dir <= Nums.SILL_NEAR and _drawn_face() == dir:
		_over(dir)


## 在窗跟前起翻：从地上撑着翻过去；人已经站在窗台上了（往上挑、跳着落上去的），从踩着窗台那儿接着翻，不用先下地。
func _over(dir: int) -> void:
	var s: Dictionary = _vault_clip()["sill"]
	if position.y > sill.y - 0.1:
		_vault(dir, int(s["cross"]), 8)
	else:
		_vault(dir, 0, int(s["touch"]))


## 起翻，往 dir 那边，动作从第 from 格放起。人离动作里该在的地方差的那点，n 格里补上。
func _vault(dir: int, from: int, n: int) -> void:
	_run_up = 0
	_jumping = false
	facing = dir
	blade.clear()
	vault_t = from
	_sill = sill
	_out = false
	_off = Vector2(position.x, position.y) - _vault_at(from)
	_off_t = Vector2i(from, from + n)
	collision_mask = 0                      # 人要从窗台上头过去，碰撞框不管
	if from > int(_vault_clip()["sill"]["touch"]):
		sound.act("window")
		trod.emit(false, false)             # 半空里扒住的，手和脚一起到
	_take("vault", 8)


func _vault_clip() -> Dictionary:
	return moves.get_move("vault" if blade.held else "vault_back")


## 翻到第 t 格，动作里人该在哪。
func _vault_at(t: int) -> Vector2:
	var c: Dictionary = _vault_clip()
	return _sill + Vector2((float(c["sill"]["x"]) + c["adv"][t]) * facing, c["lift"][t] - float(c["sill"]["high"]))


## 翻窗走一格：人照动作里写的走，什么都不碰，手、脚才钉得住窗台。换到窗外那间、放到出窗那一格，人自己往下掉，脚一沾地就接着走。
func _over_sill(dir: int) -> void:
	var c: Dictionary = _vault_clip()
	if dir != 0:
		running = _wants_run(dir)
	vault_t = mini(vault_t + 1, int(c["n"]) - 1)
	if vault_t == int(c["sill"]["touch"]) and not _out:
		sound.act("window")                 # 手撑上窗台那一格响
	elif vault_t == int(c["sill"]["catch"]) and not _out:
		trod.emit(false, false)             # 右脚踩上去，窗台也是木头
	if collision_mask == 0:
		var to: Vector2 = _vault_at(vault_t) + _off * (1.0 - smoothstep(_off_t.x, _off_t.y, vault_t))
		velocity = Vector3(to.x - position.x, to.y - position.y, 0.0) * TICK
		move_and_slide()
		if vault_t == int(c["n"]) - 1 or (_out and vault_t >= int(c["sill"]["fall"])):
			collision_mask = 1
		return
	velocity.y = maxf(velocity.y - Nums.GRAVITY / TICK, -Nums.FALL_MAX)
	move_and_slide()
	position.z = 0.0
	_air_n += 1
	if is_on_floor():
		_drop_vault()
		_vy = 0.0
		_land(dir)
		var on: int = dir if dir == facing else 0          # 按着往回走的，先脸朝前落稳，下一格起再转身：一落地就翻面，还拖在后头的那条腿成了平抬在身前
		loco.enter(facing, on, running and on != 0, facing, true, false, _best_door.bind(facing))
		_take("loco", 6)


## 翻窗停在这儿：落了地，挨了打，或者重来。人还嵌在窗台里的，站到台面上去。
func _drop_vault() -> void:
	_run_up = 0
	if vault_t < 0:
		return
	vault_t = -1
	if collision_mask == 0 and not _out and absf(position.x - _sill.x) < 0.65:
		position.y = maxf(position.y, _sill.y)
	collision_mask = 1


# ---------------- 点灯、醒来 ----------------

## 去点灯，at = 灯看着在哪儿。够不着的自己走到跟前，再伸手；手碰上去那一格喊 touched，main 那边灯才亮、才回血存盘。
## 碰到以前不听方向键，按别的（跳、闪、架刀、出招）就不点了。碰到以后按什么都能走开。
func light(at: Vector2) -> void:
	_lamp = at
	_lit = false


## 正去点灯，或者手还没放下来。
func lighting() -> bool:
	return _lamp != Vector2.INF


## 从单膝着地站起来，按什么都能马上走开。
func wake() -> void:
	_appear("wake")


## 从石阶上来（up）、下来（down）：走出来，侧过身站住。也是按什么都能马上走开。
func arrive(way: String) -> void:
	_appear(way + "_in")


## 画面亮起来的时候，他正在做这个。
func _appear(id: String) -> void:
	_stay(id, 0)
	_draw()
	_was_at = _now_at


## 从石阶、从亮着的窗换房间：转过身，朝那儿走进去，正走着、跑着的边转边停。way = up 往里，down 往外。正闪着、架着刀的来不及转，由他去。
## 刀正拔着、正收着的，胳膊接着拔、接着收，边转边走；一下放掉的话，刀两格里从头顶甩到脚边。
func leave(way: String) -> void:
	if busy() or not mv.is_empty() or parry_pose > 0:
		return
	facing = _drawn_face()
	var by: float = velocity.x / TICK * facing
	_lamp = Vector2.INF
	_stay(way + "_out", Nums.LEAVE_IN[int(by != 0.0)], true)
	_shift = Vector2(by * Nums.LEAVE_STOP * 0.5, by)
	_shift_n = Nums.LEAVE_STOP


## 去点灯的这一格往哪边走。正走着的，走到这几格里停得下来的地方就伸手，边停边抬；跑过了的先停住再回头。
func _to_lamp(dir: int) -> int:
	var clip: Dictionary = moves.get_move("lamp")
	if busy() or not mv.is_empty() or parry_pose > 0 or _aloft():
		_lamp = Vector2.INF
		return dir
	if _by == "rest" and _still == "lamp":
		if not _lit:
			_lit = _still_t >= int(clip["lamp"]["touch"])
			if _lit:
				touched.emit()
			return 0
		if dir != 0 or _still_t >= int(clip["n"]):
			_lamp = Vector2.INF
		return dir
	var far: float = _lamp.x - position.x
	var side: int = _drawn_face() if absf(far) < Nums.LAMP_UNDER else int(signf(far))
	far *= side
	if pad.hit("left" if side > 0 else "right"):
		_lamp = Vector2.INF                     # 改主意了，往另一边走
		return dir
	var by: float = velocity.x / TICK * side
	var stop_in: float = by * Nums.LAMP_STOP * 0.5          # 照现在的快慢，匀着慢下来还要滑多远
	if by < -0.005 or stop_in > maxf(far, 0.0):
		return 0
	if _drawn_face() != side:
		facing = side
		return side if far > Nums.LAMP_NEAR.y else 0
	if far - stop_in > Nums.LAMP_NEAR.y:
		return side
	facing = side
	var on: float = far - clampf(far - stop_in, Nums.LAMP_NEAR.x, Nums.LAMP_NEAR.y)
	var n: int = Nums.LAMP_STOP + roundi(maxf(-on, 0.0) * Nums.LAMP_BACK)
	_stay("lamp", n)
	_shift = Vector2(on, by)
	_shift_n = n
	return 0


## 边抬手边挪，从第 a 格到第 b 格往前挪几米：接着原来的快慢，匀着挪到，停稳。
func _shifting(a: int, b: int) -> float:
	var at: Callable = func(t: int) -> float:
		var u: float = minf(float(t) / maxi(_shift_n, 1), 1.0)
		return _shift.x * u * u * (3.0 - 2.0 * u) + _shift.y * _shift_n * u * (1.0 - u) * (1.0 - u)
	return at.call(b) - at.call(a)


## 站在原地放一段，用 n 格揉过去。on = 单独放着的胳膊（拔刀、收刀）接着放，不停。
func _stay(id: String, n: int, on: bool = false) -> void:
	if not on:
		blade.clear()
	_still = id
	_still_t = 0
	_shift = Vector2.ZERO
	_take("rest", n, n)


## 站在原地放着一段：架刀、点灯、醒来、上下石阶。
func _in_place() -> bool:
	return _by == "guard" or _by == "rest"


## 灯挂得高低远近不一样，左手比动作里多伸多少，手才正好碰上。
func _lean_in() -> Vector2:
	var c: Dictionary = moves.get_move("lamp")["lamp"]
	var w: float = minf(smoothstep(c["up"], c["touch"], _still_t), 1.0 - smoothstep(c["hold"], c["down"], _still_t))
	return Vector2((_lamp.x - position.x) * facing - c["hand"][0], _lamp.y - position.y - c["hand"][1]).clamp(-Nums.LAMP_LEAN, Nums.LAMP_LEAN) * w


func _can_dodge() -> bool:
	return not busy() and _dodge_cd <= 0 and not (mv.get("id", "") == "duanyue" and mt < int(mv["free"]))


func dodge() -> void:
	if not _can_dodge():
		_dodge_buf = Nums.BUFFER_ACT
		return
	_dodge_buf = 0
	_parry_buf = 0
	_jump_buf = 0
	stop = 0
	var drawn: int = _drawn_face()
	_drop_move()
	if pad.side() != 0:
		facing = pad.side()
	if loco.planted() or (not is_on_floor() and _near_floor()):          # 这就要落地了才按的，也当场踩到地上再闪：不然整段离着地几厘米飘过去，闪完人又在半空里
		var was: float = position.y
		_jumping = false
		_vy = 0.0
		apply_floor_snap()
		if loco.planted():                      # 画着的人脚没离过地，身子落回来，他不跟着往下沉
			figure.up += was - position.y
			_drew_up += was - position.y
	_dodge_from = drawn
	loco.dodge(facing)
	_dodge_dir = facing
	_seen.clear()
	_graze_done = false
	for f: Foe in _foes():
		var parts: Dictionary[String, Rect2] = f.hurts()
		for part: String in parts:
			var dx: float = parts[part].get_center().x - position.x
			if absf(dx) < 4.7:
				_seen["%d/%s" % [f.get_instance_id(), part]] = 1 if dx * facing > 0.0 else -1
	parry_pose = 0
	parry_t = -1
	_riposte = 0
	_glide_v = 0.0
	dodge_t = 0
	sound.act("dash", shell_at())


## 碎过 deaths 次，换上那一段壳。血不在这儿补。
func wear(deaths: int) -> void:
	shell = Nums.shell(deaths)
	full = shell["hp"]


## 身上的壳是第几段，0 是裸影。
func shell_at() -> int:
	return Nums.SHELL.find(shell)


func _can_parry() -> bool:
	return not busy() and _parry_cd <= 0 and is_on_floor() and not _mid_cut()


func parry() -> void:
	if not _can_parry():
		_parry_buf = Nums.BUFFER_ACT
		return
	_drop_move()
	_dodge_buf = 0
	_parry_buf = 0
	_jump_buf = 0
	stop = 0
	parry_t = 0
	_parry_cd = shell["cd"]
	parry_pose = Nums.PARRY_POSE
	parry_n = 0
	if blade.held and _by != "guard":
		sound.act("raise")
	if _by == "guard" and blade.held:       # 上一下还没放下就又架：刀接着举着，别落下去再抬
		_on_guard("guard", figure.nearest(PackedInt32Array(range(Nums.GUARD_UP + 1)), int(moves.get_move("guard")["start"]), facing != figure.face()), 2)
	elif blade.held and figure.raised():    # 正拔到一半、收到一半，刀还在肩上：直接递到身前，别先落到腰那儿再抬
		_on_guard("guard", Nums.GUARD_UP, Nums.GUARD_UP)
	else:
		_on_guard("guard" if blade.held else "guard_back", 0, 2)
	_strike_t = 0


## 架刀的三段动作，从第 from 格放起，用 n 格揉过去。
func _on_guard(id: String, from: int, n: int) -> void:
	_keep = Nums.SHEATHE
	blade.clear()
	_still = id
	_still_t = from
	_take("guard", n, 4)


## 刀正在砍、还没砍到东西的那几格，不能收刀。
func _mid_cut() -> bool:
	if mv.is_empty() or not _hit_now.is_empty():
		return false
	if mv["id"] == "duanyue" and mt < int(mv["free"]) or _lift > 0.12:
		return true
	return _window() >= 0


func attack() -> void:
	if busy():
		_atk_buf = Nums.BUFFER_HIT
		return
	if not mv.is_empty():
		_queued = true
		return
	_atk_buf = 0
	if _jumping and is_on_floor():
		_atk_buf = 2                        # 跳和 J 同一格按的，脚还没离地：等这一格走完，出的是空中那一刀
		return
	if not is_on_floor():
		if pad.held("down"):
			start("duanyue")
		elif not _air_used:
			_air_used = true
			start("tayun")
		else:
			_atk_buf = Nums.BUFFER_HIT      # 半空那一下用过了：记着，快落地才按的，落了地接着砍
		return
	if _riposte > 0:
		start("chuanlin", int(moves.get_move("chuanlin")["riposte"]), Nums.RIPOSTE_MULT)
		return
	if parry_pose > 0:
		_atk_buf = maxi(Nums.BUFFER_HIT, parry_pose + 1)          # 架着刀就按了：架住了马上还手，没架着就等刀放下来再砍
		return
	if _strike_t > 0 and _passed_foe():
		start("huima")
		return
	start(_ground_move(moves.slash_after(_slash)))


## 地上这一下 J 出哪一招：按住上 = 惊鸿，按住下 = 穿林，跑着 = 掠影，不然是 normal，也就是平砍。
func _ground_move(normal: String) -> String:
	if pad.held("up"):
		return "jinghong"
	if pad.held("down"):
		return "chuanlin"
	if normal in moves.SLASH and running and pad.side() != 0:
		return "lueying"
	return normal


## 影穿起步时在前面的敌人（身子长的看哪一块），现在到了身后、离得够近：回马。
func _passed_foe() -> bool:
	for f: Foe in _foes():
		var parts: Dictionary[String, Rect2] = f.hurts()
		for part: String in parts:
			if _seen.get("%d/%s" % [f.get_instance_id(), part], 0) <= 0:
				continue
			var behind: float = (position.x - parts[part].get_center().x) * _dodge_dir
			if behind > 0.0 and behind <= Nums.HUIMA_REACH:
				return true
	return false


func _try_skill() -> void:
	_want_t -= 1
	if _want_t < 0:
		_want = ""
		return
	if busy() or parry_pose > 0 or not is_on_floor():
		return
	var m: Dictionary = moves.get_move(_want)
	var from: int = 0
	if not mv.is_empty():
		var over: bool = mt > _last_cut(mv)
		var door: Array = moves.door(mv["id"], _want)
		if not door.is_empty() and mt >= int(door[0]) and mt < int(door[0]) + 8:
			from = int(door[1])
		elif _in_recovery() or (over and mv.has("chain")):
			from = int(m["lead"])
		else:
			return
	var id: String = _want
	_want = ""
	start(id, from)


# ---------------- 招式 ----------------

func start(id: String, from: int = 0, mult: float = 1.0) -> void:
	var to: int = pad.side() if pad.side() != 0 and id != "huima" else _faces()
	if id in moves.SLASH and (not blade.held or (blade.part != "" and from == 0 and figure.cocked(to))):
		id = "pi" if blade.held else "pi_back"          # 刀还背着，或者正拔到一半、收到一半：不管轮到哪个，先劈下来
	var m: Dictionary = moves.get_move(id)
	var joined: bool = not mv.is_empty() and moves.seamless(mv["id"], id, mt, from)
	var turned: bool = to != _faces()       # 岔口两边姿势一样，那是朝同一边说的：掉头接的，身子得转过去
	var same: bool = joined and _seg >= 0 and _open(m, from) >= 0
	var seg: int = _seg if same else -1    # 岔口正好在刀还砍着的时候：这一刀算同一刀，不重打
	var cut: Array[Node3D] = _hit_now.duplicate() if same else ([] as Array[Node3D])
	var was: Dictionary[Node3D, String] = marked
	_drop_move()
	facing = to
	mv = m
	if m["id"] in moves.SLASH:
		_slash = m["id"]
	mt = from - 1                           # 按下去的这一格就放第一格：_step_move 会先加一
	mface = facing
	_mult = mult
	_seg = seg
	_blown = seg + 1
	_queued = false
	_caught = false
	marked = {}
	for f: Node3D in cut:
		marked[f] = was.get(f, "")
	_hit_now = cut
	_creep = 0.0
	_strike_t = 0
	_riposte = 0
	parry_pose = 0
	parry_t = -1
	move_log.append(m["id"])
	if move_log.size() > 32:
		move_log.remove_at(0)
	swung.emit(m["id"])
	_keep = Nums.SHEATHE
	blade.clear()
	if not blade.held and int(m["grab"]) == 0:
		blade.go(moves.way_out(id))         # 这一招是拿着刀编的：头几格右胳膊先把刀拔出来，再接进去
	elif m.has("guard"):
		sound.act("raise")                  # 回针先举着刀等，跟按架刀一样，举起来响一声
	var most: int = 10
	for hit: Dictionary in m["hits"]:
		if int(hit["t"]) > from:                # 刀得在打到之前摆好
			most = clampi(int(hit["t"]) - from - 2, 0, 10)
			break
	_take("move", 0 if joined and not turned else (int(m["blend"]) if from == 0 else 4), most)
	mt = from
	_first = true


var _first: bool = false


## 手上这一招要是停在这里，人朝哪边：招里转过身的，已经翻过来了。
func _faces() -> int:
	return -mface if not mv.is_empty() and int(mv["turn"]) >= 0 and mt >= int(mv["turn"]) else facing


## 招停在这里：收完了，或者被打断。人还在画里的半空，就从那个高度往下落。
func _drop_move() -> void:
	if mv.is_empty():
		return
	facing = _faces()
	var was: Dictionary = mv
	mv = {}
	_keep = Nums.SHEATHE
	if _lift > 0.12 and not was["air"]:
		var y: float = position.y
		move_and_collide(Vector3(0.0, _lift, 0.0))
		figure.lifted(position.y - y)
		_vy = 0.0
	_lift = 0.0
	_queued = false
	_hang = 0


func _in_recovery() -> bool:
	return not mv.is_empty() and is_on_floor() and mt >= _free()


func _free() -> int:
	if mv.has("guard") and not _caught:
		return int(mv["guard"]["free"])
	return int(mv["free"])


func _end() -> int:
	return int(mv["guard"]["end"]) if mv.has("guard") and not _caught else int(mv["n"])


## 招往前走一格，返回这一格身子往右挪几米。
func _step_move() -> float:
	if _first:
		_first = false
	else:
		mt += 1
	var id: String = mv["id"]
	if mv.has("gate"):                      # 踏云：第一刀收的时候没再按，就不出第二刀
		var g: Array = mv["gate"]
		if mt >= int(g[0]) and mt <= int(g[1]) and _queued:
			_queued = false
			_cut_after = false
			mv = mv.duplicate()
			mv.erase("gate")
		elif mt > int(g[1]):
			_drop_move()
			return 0.0
	if id == "duanyue" and mt >= int(mv["slam"]) and not is_on_floor() and _vy < 0.0:
		mt = int(mv["plunge"])              # 还没落地：贯落那几格来回放
	if mv.has("land") and mt == int(mv["land"]) and not is_on_floor():
		mt -= 1                             # 脚还没沾地：停在伸腿等落地的那一格
	if mt >= _end():
		var again: bool = _queued
		_drop_move()
		if again:
			attack()
		return 0.0
	if mv.has("rise") and mt == int(mv["rise"]):
		_vy = Nums.RISE
	if id == "duanyue":
		return 0.0
	var adv: PackedFloat32Array = mv["adv"]
	var dx: float = adv[mt] - (adv[mt - 1] if mt > 0 and not (_caught and mt == int(mv["guard"]["go"])) else 0.0)
	if dx > 0.0 and not _in(mv["through"]):
		dx = minf(dx, _room_ahead(mface))
	return dx * mface


func _in(windows: Array) -> bool:
	for w: Array in windows:
		if mt >= int(w[0]) and mt < int(w[1]):
			return true
	return false


## 往 dir 冲的时候，离最近的敌人身子还有多少空当。
func _room_ahead(dir: int) -> float:
	var room: float = INF
	var me: Rect2 = hurt_rect()
	var keep: float = float(mv.get("gap", Nums.BODY_GAP))
	for f: Foe in _foes():
		for r: Rect2 in f.hurts().values():
			if r.end.y < me.position.y or r.position.y > me.end.y:
				continue
			var gap: float = (r.position.x - position.x) if dir > 0 else (position.x - r.end.x)
			if gap > 0.0:
				room = minf(room, maxf(gap - keep, 0.0))
	return room


## 判定正开着第几段，-1 = 没开。
func _window() -> int:
	return _open(mv, mt)


## 某一招放到第 k 格，开着的是第几段。
func _open(m: Dictionary, k: int) -> int:
	var hs: Array = m["hits"]
	for i: int in hs.size():
		if k >= int(hs[i]["t"]) and k < int(hs[i]["t"]) + int(hs[i]["n"]):
			return i
	return -1


func _last_cut(m: Dictionary) -> int:
	var h: Dictionary = m["hits"][-1]
	return int(h["t"]) + int(h["n"]) - 1


## 这一格的攻击框（世界里），没有就是空的。
func cut_rect() -> Rect2:
	if mv.is_empty():
		return Rect2()
	var i: int = _window()
	if i < 0 or mv["hits"][i].get("who", "") == "threaded":
		return Rect2()
	var h: Dictionary = mv["hits"][i]
	var b: Variant = h["rect"]
	if h.has("rects"):
		b = h["rects"][mini(mt - int(h["t"]), h["rects"].size() - 1)]
	return Rect2() if b == null else place_rect(b)


## 相对脚底、朝前为正的框 → 世界里的框。
func place_rect(b: Array) -> Rect2:
	var x0: float = float(b[0]) if mface > 0 else -float(b[2])
	return Rect2(position.x + x0, position.y + float(b[1]), float(b[2]) - float(b[0]), float(b[3]) - float(b[1]))


func hurt_rect() -> Rect2:
	return Rect2(position.x - Nums.HURT.x * 0.5, position.y + _lift, Nums.HURT.x, Nums.HURT.y)


## 这一格是不是值得推近的时刻：有特写的招砍中了或者架住了，到它该放开的那一格。镜头自己来问。
func moment() -> String:
	if mv.is_empty() or not moves.CLOSE.has(mv["id"]) or not (_caught or not marked.is_empty()):
		return ""
	return moves.CLOSE[mv["id"]][0] if mt < int(moves.CLOSE[mv["id"]][1]) else ""


## 手上这一招放完，人在哪儿。穿针冲出去还会自己回来，换房间要先看这个。
func ends_at() -> float:
	if vault_t >= 0:
		return position.x + facing
	if mv.is_empty() or mv["adv"].is_empty():
		return position.x
	var adv: PackedFloat32Array = mv["adv"]
	return position.x + (adv[mini(_end(), adv.size()) - 1] - adv[mini(mt, adv.size() - 1)]) * mface


func safe() -> bool:
	return dodge_t >= 0 or safe_t > 0 or (not mv.is_empty() and _in(mv["safe"]))


func guarding() -> bool:
	if parry_t >= 0:
		return true
	if mv.is_empty() or not mv.has("guard") or _caught:
		return false
	return mt >= int(mv["guard"]["from"]) and mt < int(mv["guard"]["to"])


func _cut() -> void:
	if mv.is_empty() or (mv.has("guard") and not _caught):
		return
	_whoosh()
	var i: int = _window()
	if i < 0:
		return
	var h: Dictionary = mv["hits"][i]
	if i != _seg:
		_seg = i
		_hit_now.clear()
	var threaded: bool = h.get("who", "") == "threaded"
	var r: Rect2 = cut_rect()
	for f: Foe in (marked.keys() if threaded else _foes()):
		if f in _hit_now or not is_instance_valid(f):
			continue
		var part: String = _touched(f, r, threaded)
		if part != "":
			_hit_now.append(f)
			marked[f] = part
			_wound(f, part, h, r, threaded)


## 这一刀碰到它哪一块。拽线那一下不看刀在哪：打的是先前穿住的那一块，那块要是藏起来了就换别的。
func _touched(f: Foe, r: Rect2, threaded: bool) -> String:
	var parts: Dictionary[String, Rect2] = f.hurts()
	if threaded:
		return marked[f] if parts.has(marked[f]) else (parts.keys()[0] if not parts.is_empty() else "")
	for part: String in parts:
		if r.intersects(parts[part]):
			return part
	return ""


## 挥刀的风声要赶在砍中人那一格之前起来，一段一声。从半截接进来、提前不了那么多的，从声音中间放起。
func _whoosh() -> void:
	if not mv["swing"]:
		return
	var hs: Array = mv["hits"]
	while _blown < hs.size() and mt >= int(hs[_blown]["t"]) + int(hs[_blown]["n"]):
		_blown += 1
	if _blown >= hs.size() or (mv.has("slam") and mt < int(mv["slam"])):          # 断岳贯落多久说不准，落地了再放
		return
	var heavy: bool = _heavy(hs[_blown])
	var skip: int = mt - int(hs[_blown]["t"]) + sound.swing_lead(heavy)
	if skip >= 0:
		_blown += 1
		sound.swing(heavy, skip)


## 砍中了：碰到的这一格就掉血、溅墨，两边一起顿。
func _wound(f: Foe, part: String, h: Dictionary, r: Rect2, threaded: bool) -> void:
	var box: Rect2 = f.hurts()[part]
	var side: float = box.get_center().x - position.x
	var dir: int = mface if absf(side) < 0.03 else int(signf(side))
	var heavy: bool = crit or _heavy(h)
	var n: int = int(h["stop"]) + (Nums.STOP_HEAVY if heavy else 0) + (Nums.STOP_HEAVY if crit else 0)
	var touch: Rect2 = r.intersection(box)
	var hit: Dictionary = {"move": mv["id"], "dmg": float(h["dmg"]) * float(shell["dmg"]) * _mult * (Nums.CRIT if crit else 1.0), "heavy": heavy, "kind": h["feel"], "crit": crit,
		"dir": -dir if threaded else dir, "at": touch.get_center() if touch.has_area() else box.get_center(), "part": part,
		"stop": mini(n, Nums.STOP_MAX), "push": float(h.get("push", -1.0))}
	if h["feel"] == "拽":
		hit["far"] = clampf(absf(side) - 0.9, 0.3, 2.2)          # 拽到跟前为止
	crit = false
	if mv["id"] == "tayun" and not is_on_floor():
		_hang = Nums.HANG
		_vy = 0.0
	hits_log.append([mv["id"], mt])
	if hits_log.size() > 32:
		hits_log.pop_front()
	f.take_hit(hit)
	stop = maxi(stop, mini(n + (Nums.STOP_HEAVY if hit["kill"] or hit["broke"] else 0), Nums.STOP_MAX))
	if h.get("body", false) and not hit.get("warded", false):
		sound.cue("ram", shell_at())            # 回针是拿肩膀撞上去的，不是刀
	else:
		get_tree().call_group("sound", "play", "parry" if hit.get("warded", false) else ("heavy" if heavy else "cut"))
	struck.emit(f, hit)


## 轻刀重刀照表里写的算；标了收尾的、架住以后反击的也算重刀。
func _heavy(h: Dictionary) -> bool:
	return bool(h.get("fin", false)) or h["feel"] == "重" or h["feel"] == "拽" or _mult > 1.0


## 收招时又按过 J：平砍接下一个平砍；按着上、下改接惊鸿、穿林；惊鸿离地后接踏云（按着下 = 断岳）。
func _chain() -> void:
	if mv.is_empty() or not _queued or mv.has("gate") or (_jump_buf > 0 and is_on_floor()):
		return
	var id: String = mv["id"]
	if id == "jinghong" and not is_on_floor():
		if mt >= int(mv["chain"]):
			if pad.held("down"):
				start("duanyue")
			else:
				_air_used = true
				start("jingyun", int(moves.door(id, "jingyun")[1]))
		return
	if not is_on_floor():
		return
	if not mv.has("next"):
		if _in_recovery():
			_drop_move()
			attack()
		return
	if mt < int(mv["chain"]):
		return
	var nxt: String = _ground_move(mv["next"] if mt <= int(mv["until"]) else mv["late"])
	start(nxt, int(moves.get_move(nxt)["lead"]))
	_first = false                          # 上一刀这一格已经走完了，下一格接着往下走，不多停一格：从哪儿接都是八格打到


# ---------------- 身子往哪走 ----------------

func _move_body(dir: int, push_x: float) -> void:
	var on: bool = is_on_floor()
	var vx: float = 0.0
	if hurt_t <= 0 and (dir != 0 or dodge_t < 0):
		running = _wants_run(dir)
	var free: bool = mv.is_empty() and parry_pose <= 0 and hurt_t <= 0
	if dodge_t >= 0 or (free and not _aloft() and _glide_v == 0.0):
		vx = _walk(dir) * TICK
	elif free:
		vx = float(dir) * (Nums.RUN if running else Nums.WALK) if _glide_v == 0.0 else _glide_v
	elif not mv.is_empty() and mv["id"] == "tayun" and not on:
		vx = float(dir) * (Nums.RUN if running else Nums.WALK)
	if dodge_t >= 0:
		dodge_t += 1
		_vy = 0.0
		if dodge_t >= Nums.DODGE_TICKS:
			dodge_t = -1
			_dodge_cd = Nums.DODGE_CD
			_strike_t = Nums.DODGE_STRIKE
			if not on:
				_glide_v = vx
	elif mv.get("id", "") == "duanyue" and mt < int(mv["slam"]):
		_vy = 0.0 if mt < int(mv["plunge"]) else -Nums.PLUNGE.y
		vx = 0.0 if mt < int(mv["plunge"]) else Nums.PLUNGE.x * mface
	else:
		vx += push_x * TICK + _push
		if _hang > 0:
			_vy = 0.0
		elif on and _vy <= 0.0:
			_vy = -0.5
			_coyote = Nums.COYOTE
		else:
			_coyote = 0 if _jumping else _coyote - 1
			if not on:                          # 离地那一格脚还算踩着，不往下拉，跳得才和旧版一样高
				_vy = maxf(_vy - Nums.GRAVITY / TICK, -Nums.FALL_MAX)
	velocity = Vector3(vx, _vy, 0.0)
	floor_snap_length = SNAP + absf(vx) / TICK * grade          # 一格冲出去越远，坡就低得越多
	move_and_slide()
	position.z = 0.0
	if is_on_ceiling():
		_vy = minf(_vy, 0.0)
	if dir != 0 and dodge_t < 0 and mv.is_empty() and hurt_t <= 0 and parry_pose <= 0:
		facing = dir
	if is_on_floor() and _vy <= 0.0:
		_land(dir)
	else:
		_air_n += 1
	if mv.is_empty() and hurt_t <= 0 and parry_pose <= 0 and dodge_t < 0 and _aloft():
		if not loco.active or _by != "loco":
			loco.fall(figure.face())            # 招收完了、僵完了正按着反方向：还朝着原来那边往下落，照半空掉头那一段转过去，不一格翻面
			_take("loco", 6)
		elif not loco.flying and not loco.hovering():
			figure.blend(6)                     # 走着跑着从边上出去了，或者贴着地闪完、脚底下却没有地：往下落的那一段不是从这个姿势起的
		loco.fly(_vy, _ground_in(), facing)
		_grab_sill(dir)


func _aloft() -> bool:
	return _jumping or (not is_on_floor() and _air_n >= 4)


func _land(dir: int) -> void:
	var fell: bool = _air_n > 2
	if fell:
		_trod = 0
		trod.emit(true, true)
	_jumping = false
	_air_n = 0
	_air_used = false
	if not mv.is_empty():
		if mv["id"] == "duanyue" and mt < int(mv["slam"]) and fell:
			mt = int(mv["slam"])
			_vy = 0.0
		elif mv.has("land") and mt >= (int(mv["rise"]) + 3 if mv.has("rise") else 0):          # 从地上跳起来的，头几格还没离地，不算落地
			if mt > _last_cut(mv):              # 刀都出完了：接着放落地、收刀
				if int(mv["land"]) - mt > 2:      # 落在窗台这样的高处，比编的早几格落地：没放的那几格揉过去，刀不从头顶一下到地上
					figure.blend(mini(int(mv["land"]) - mt, 6))
				mt = maxi(mt, int(mv["land"]))
			elif mt < int(mv["land"]):
				if _queued or mt <= int(mv["hits"][-2 if mv.has("gate") else -1]["t"]):
					_atk_buf = 1                    # 按了，还没砍出来就落了地：这一下不白按，在地上接着砍
				_drop_move()
				loco.enter(facing, dir, running, facing, true, false, _best_door.bind(facing))          # 沾地的这一格就换成落地那一段：等到下一格，人掉下来了，姿势还停在半空那一格，脚就戳进地里
				_take("loco", 6)
	elif loco.active and loco.flying:
		_glide_v = 0.0
		var back: bool = loco.twisting() and facing == loco.face
		loco.touch(dir, _wants_run(dir), facing)
		if back or (figure.mixing() > 1 and loco.face != figure.face()):
			figure.blend(Nums.SEAM_TICKS)       # 转到一半就落了地：又按回原来那边的，刀还指着身后；画面正好翻过来、前头那一段又没揉完的，从这一格重新揉
	if fell and _jump_buf > 0 and not mv.is_empty():
		_jump_buf = maxi(_jump_buf, _free() - mt + 2)          # 快落地按了跳，落地还得收刀：记到收完
	if fell and ((_want != "" and _want_t > 0) or (_parry_buf > 1 and _can_parry()) or (_dodge_buf > 1 and _can_dodge())):
		_atk_buf = 0                            # 落地前还按了架刀、影穿、技能：让它，那一刀不补了。只剩一格的不算，等不到下一格出来


## 有敌人冲他来，刀就自己拔出来；都不打了、他也没动刀，过一会儿自己收回背上。出招、架刀的拔刀不在这儿，在 start() 和 parry() 里。
func _mind_blade() -> void:
	var fight: bool = _foes().any(func(f: Foe) -> bool: return f.fighting())
	if fight:
		_keep = Nums.SHEATHE
	if not mv.is_empty() or hurt_t > 0 or vault_t >= 0 or _in_place():
		return
	var how: String = "_run" if running and not _aloft() else ""
	if blade.sheathing() and blade.held and _keep > 0:
		blade.clear()                           # 收到一半又打起来：刀还没进扣，直接放回身前
		figure.blend(8)
	elif blade.part == "" and fight and not blade.held and dodge_t < 0:
		blade.go("draw" + how)
	elif blade.part == "" and blade.held and _keep <= 0 and is_on_floor() and dodge_t < 0:
		blade.go("sheathe" + how)


## 手正伸到背后够刀，刀正在拔、正在收，或者收好了还没落回原处。
func _reaching() -> bool:
	var clip: Dictionary = mv if not mv.is_empty() else (moves.get_move(_still) if _in_place() else {})
	return blade.part != "" or int(clip.get("grab", 0)) > 0 or (not blade.held and blade.hitch > 0.0)


## 按了 B：换着看新老主角。返回换成了哪个；手上的事没完，等一等才换。
func flip() -> String:
	look.flip()
	look.step(_reaching())
	return look.NAMES[look.want]


## 踩着地走一格，返回往右挪几米。
func _walk(dir: int) -> float:
	if _in_place() and dir == 0 and dodge_t < 0 and loco.ask == 0 and _still_t < int(moves.get_move(_still)["n"]):
		return _shifting(_still_t, _still_t + 1) * facing if _by == "rest" else 0.0          # 那段还没放完，又没按方向：接着放，放完人就站直了
	if dodge_t < 0 and dir != 0 and test_move(global_transform.translated(Vector3(0.0, 0.05, 0.0)), Vector3(0.04 * dir, 0.0, 0.0)):
		dir = 0                                 # 顶着墙：站住，不在原地蹬腿。抬起一点再探，坡不算墙
	var air: bool = dodge_t >= 0 and not _near_floor()
	if not loco.active or _by != "loco":
		var drawn: int = _dodge_from if dodge_t >= 0 else _drawn_face()
		loco.look = drawn
		loco.enter(drawn, dir, running, facing, false, air, _best_door.bind(drawn))
		_take("loco", 10 if _by == "rest" else 6)          # 跪着、举着手就走开的，差得远，多给几格
	if dir == 0 and loco.ask == 0:
		loco.look = facing
	loco.pace = move_toward(loco.pace, Nums.STEPS if figure.soles.climbing(position.x, dir) else 1.0, 0.05)
	return loco.step(dir, running, not air)


## 脚离地不到十二厘米。
func _near_floor() -> bool:
	return test_move(global_transform, Vector3(0.0, -0.12, 0.0))


func _best_door(list: PackedInt32Array, drawn: int) -> int:
	return figure.nearest(list, moves.loco_start if blade.held else moves.loco_back, drawn != figure._face)


## 照现在这样掉下去，再过几格脚沾地。最多往前看 14 格，看不到 = -1。碰上的是墙、台子的侧面，不算地，贴着它往下掉。
## toe = 往哪边多看几米：身子有粗细，落在台子边上的，中间还悬在外头，前头先踩着了。
func _ground_in(toe: float = 0.0) -> float:
	if _vy > 4.0:
		return -1.0
	var q: Vector3 = position
	var v: Vector3 = Vector3(velocity.x, _vy, 0.0)
	for i: int in 14:
		v.y = maxf(v.y - Nums.GRAVITY / TICK, -Nums.FALL_MAX)
		var to: Vector3 = q + v / TICK
		var hit: Dictionary = _below(q, to)
		if toe != 0.0 and (hit.is_empty() or hit["normal"].y < WALL):
			var ahead: Dictionary = _below(q + Vector3(toe, 0.0, 0.0), to + Vector3(toe, 0.0, 0.0))
			if not ahead.is_empty() and ahead["normal"].y >= WALL:
				hit = ahead
		if not hit.is_empty() and hit["normal"].y < WALL:
			v.x = 0.0
			to.x = q.x
			hit = _below(q, to)
		if not hit.is_empty():
			return float(i) + clampf((q.y - hit["position"].y) / maxf(q.y - to.y, 0.003), 0.0, 1.0)
		q = to
	return -1.0


## 从 from 掉到 to，碰上了什么。
func _below(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from + Vector3(0.0, 0.23, 0.0), to, 1, [get_rid()]))


# ---------------- 挨打、架刀 ----------------

func _foes() -> Array[Foe]:
	var out: Array[Foe] = []
	for n: Node in get_tree().get_nodes_in_group("foe"):
		out.append(n as Foe)
	return out


func _foes_strike() -> void:
	if _attacks_seen.size() > 200:              # 只忘掉早的那一半：全忘了的话，正砍着、刚架住的那一刀会再打中一回
		for id: String in _attacks_seen.keys().slice(0, 100):
			_attacks_seen.erase(id)
	var me: Rect2 = hurt_rect()
	for f: Foe in _foes():
		for a: Dictionary in f.attacks():
			var id: String = "%d/%s" % [f.get_instance_id(), a["id"]]
			if dead or _attacks_seen.has(id):
				continue
			var r: Rect2 = a["rect"]
			if dodge_t >= 0:                    # 影穿里砍不到；开头那几格擦着刀算完美，这一刀就过去了
				if not _graze_done and dodge_t <= Nums.PERFECT and me.grow(Nums.GRAZE).intersects(r):
					_attacks_seen[id] = true
					_graze_done = true
					crit = true
					f.on_dodged()
					grazed.emit()
				continue
			if not me.intersects(r):
				continue
			_attacks_seen[id] = true
			var front: bool = (float(a["from_x"]) - position.x) * facing > 0.0
			if front and guarding() and not a["heavy"]:
				_parry_ok(f, r)
			elif safe_t <= 0 and (mv.is_empty() or not _in(mv["safe"])):
				_take_hit(float(a["from_x"]), int(a["dmg"]), guarding() and a["heavy"], f)


func _parry_ok(f: Foe, r: Rect2) -> void:
	stop = maxi(stop, Nums.STOP_PARRY)
	if f.body != null:
		f.body.freeze(Nums.STOP_PARRY, 0.05)
	f.on_parried()
	get_tree().call_group("sound", "play", "parry")
	if not mv.is_empty():                   # 回针：跳到还手那一段
		parried.emit(Vector2(position.x + facing * 0.35, clampf(r.get_center().y, position.y + 0.6, position.y + 1.35)))
		_caught = true
		mt = int(mv["guard"]["go"]) - 1
		_take("move", 4)
		return
	parry_t = -1
	_parry_cd = maxi(Nums.PARRY_AGAIN - stop, 0)       # 架中了马上能再架，按空了才等满。顿住的几格不走数，先扣掉
	_push = -float(facing) * float(shell["push"])
	parry_pose = 10
	_riposte = Nums.RIPOSTE
	_on_guard("guard_took" if shell["push"] > 0.0 else "guard_stay", 0, 0 if blade.held else 2)
	blade.hold(true)
	parried.emit(Vector2(position.x + facing * Nums.SPARK.x, position.y + clampf(r.get_center().y - position.y + 0.12, Nums.SPARK.y, Nums.SPARK.z)))


## broke = 硬架一下重的：照样挨满，换成架崩的动作。
func _take_hit(from_x: float, dmg: int, broke: bool, f: Foe) -> void:
	var y: float = position.y
	_drop_move()
	_drop_vault()
	loco.ask = 0
	hp = maxi(hp - dmg, 0)
	_broken = broke
	if f.body != null:
		f.body.freeze(Nums.STOP_HURT, 0.0)
	hurt_t = Nums.HURT_TICKS
	safe_t = Nums.SAFE_AFTER_HURT
	stop = maxi(stop, Nums.STOP_HURT)
	parry_pose = 0
	parry_t = -1
	_push = Nums.HURT_PUSH if position.x >= from_x else -Nums.HURT_PUSH
	_blow = "parry_break" if broke else ("hurt" if _push * facing < 0.0 else "hurt_on")
	_blow_at = 2 if broke and figure.cocked(facing) else 0      # 刀还没递到身前就被砸开：不先往前递，直接从身后甩出去
	if _aloft() or not is_on_floor() or position.y > y:         # 踩着地的，脚不离地，往后滑；半空里的往上颠一下再落
		_vy = Nums.HURT_HOP
		if not broke:
			_blow += "_air"
	_queued = false
	_keep = Nums.SHEATHE
	if blade.part.begins_with("draw") and not blade.held:
		sound.blade("")                         # 刀还没拔出来就挨了一下
	blade.clear()
	if broke:
		blade.hold(true)
	_take("hurt", clampi(ceili(figure.far(int(moves.get_move(_blow)["start"]) + _blow_at, facing) / Nums.HURT_STEP), 3, Nums.STOP_HURT + 1), Nums.STOP_HURT + 1)
	if broke:
		get_tree().call_group("sound", "burst")
	get_tree().call_group("sound", "hurt", shell_at(), broke, hp <= 0)
	was_hit.emit()
	if hp <= 0:
		_die()


## 正僵着，快落地了，或者被打出了台子边：腿换一份。踩着地的往后滑，半空里的荡着。
## 离落地还有几格就换成踩着地的，腿一路往下伸，人到地上脚也到地上。沾了地再换，缩着的脚还悬着好几格。
func _off_feet() -> void:
	var air: bool = _blow.ends_with("_air")
	var soon: float = 0.0 if is_on_floor() and _vy <= 0.0 else _ground_in(signf(_push) * 0.1)
	var down: bool = soon >= 0.0 and soon <= Nums.HURT_REACH
	if air and down:
		_blow = _blow.trim_suffix("_air")
		figure.blend(maxi(ceili(soon), 4))
	elif not air and not down and _aloft() and not _broken:
		_blow += "_air"
		figure.blend(5)


## 血没了：人碎开（main 交给 fx/shards.gd），这里只管不动了。碎之前的样子还要拍一张，所以不在这儿藏他。
func _die() -> void:
	dead = true
	velocity = Vector3.ZERO
	stop = 0
	figure.position = Vector3(0.0, figure.up, 0.0)          # 半空断了招，身子抬上去了，画着的人还在原处
	died.emit()


## 画着的他正往哪边走多快（米每秒）：看上两格。
func going() -> Vector2:
	return Vector2(_now_at.x - _was_at.x, _now_at.y - _was_at.y) * TICK


## 刚挨的那一下把他往哪边推：1 右、-1 左、0 没有。
func blown() -> float:
	return signf(_push)


# ---------------- 画 ----------------

## 身子换给另一套动作管：从现在的样子用 n 格揉过去。most = 刀要转的弯大，最多准它用几格。
func _take(who: String, n: int, most: int = 8) -> void:
	_by = who
	_drew = -1
	_sway = -1
	_cued = -1
	sound.drop()
	if who != "loco":
		loco.active = false
	figure.blend(n, most)


func _drawn_face() -> int:
	if _by == "loco" and loco.active:
		return loco.face
	if _by == "move" and not mv.is_empty() and int(mv["turn"]) >= 0 and mt >= int(mv["turn"]):
		return -mface
	return facing


func _draw() -> void:
	_lift = 0.0
	figure.on_ground = is_on_floor() and _vy <= 0.0 and not _aloft()
	if vault_t >= 0:
		figure.on_ground = not _out and vault_t < int(_vault_clip()["sill"]["leave"])
	var clip: Dictionary = mv if not mv.is_empty() else (moves.get_move(_still) if _in_place() and hurt_t <= 0 else {})
	if not clip.is_empty() and int(clip["grab"]) > 0 and (mt if not mv.is_empty() else _still_t) >= int(clip["grab"]):
		if not blade.held:
			sound.blade("quick")
		blade.hold(true)                        # 手搭上刀柄了
	blade.shift(clip, mt if not mv.is_empty() else _still_t, figure.away())
	if not clip.is_empty():
		_ring_cues(clip["cues"], mt if not mv.is_empty() else _still_t)
	figure.held = blade.held
	figure.hitch = blade.hitch
	var over: Array[Array] = blade.over()
	if not mv.is_empty():
		var l: float = mv["lift"][mt]
		if not mv["air"]:
			_lift = l
		_pose(mv, mt, mface, figure.clear_of_floor(int(mv["start"]) + mt, -l) if mv["air"] else 0.0, over)          # 半空的招人自己在往上走，画里抬起来的那一截要减掉
	elif hurt_t > 0:
		_off_feet()
		var hit: Dictionary = moves.get_move(_blow)
		var k: int = Nums.HURT_TICKS - hurt_t
		_ring_cues(hit["cues"], k)
		_pose(hit, maxi(k, _blow_at), facing, 0.0, [], maxi(k + maxi(Nums.STOP_HURT - stop, 0), _blow_at))          # 顿着的那几格不往下放
	elif vault_t >= 0:
		var v: Dictionary = _vault_clip()
		_pose(v, vault_t, facing, -v["lift"][vault_t])
	elif _in_place():                           # 正顿着的时候按了往身后闪：这一格还没轮到闪，先别翻过去
		if lighting() and _still == "lamp":
			figure.nudge = _lean_in()
			figure.to_go = _shifting(_still_t + 1, _shift_n) * facing
		figure.slant = clip.has("like")
		if _by == "rest" and blade.held:        # 刀还在手里：右胳膊照拿着刀站着、走着的样子，正拔着、正收着的再盖在上头
			var under: Array[Array] = [[moves.loco_start + loco.at("idle", 0), 1.0, figure.UNDER]]
			if clip.has("like"):
				var ease: float = clip["like"]["ease"]
				under.append([moves.loco_start + int(clip["like"]["at"][mini(_still_t, int(clip["n"]) - 1)]), 1.0 if ease == 0.0 else smoothstep(0.0, ease, _still_t), figure.UNDER])
			under.append_array(over)
			over = under
		_pose(clip, mini(_still_t, int(clip["n"]) - 1), facing if dodge_t < 0 else _dodge_from, 0.0, over)
	elif loco.active:                           # 拿着刀、空着手是两套，身子一样，只差两条胳膊：刀刚拿起来（刚收好）的几格里揉过去
		var base: int = moves.loco_start if blade.held else moves.loco_back
		var now: int = base + loco.id
		if _sway > 0 and loco.sway() < 0:
			figure.drift(base + loco.at("idle", _sway), base + loco.at("idle", 0), Nums.SWAY_OUT)
		_sway = loco.sway()
		if blade.swap < 1.0:
			var before: int = (moves.loco_back if blade.held else moves.loco_start) + loco.id
			over.push_front([before, 1.0 - smoothstep(0.0, 1.0, blade.swap), figure.BOTH])
		figure.slant = figure.slant and loco.turning() > 90          # 石阶上来还没侧过身就走开的，刀接着斜挎着；掉头的照掉头的来
		var part: Array = loco.clip()
		var last: int = -1 if bool(part[3]) else base + int(part[1]) + int(part[2]) - 1
		figure.toward = base + loco.after(1)
		figure.part = loco.part
		figure.soles.plain = loco.kind() != "dash"
		figure.soles.rest = loco.rest()
		figure.soles.then = 1.0 / loco.pace
		figure.soles.gone = loco.part * loco.stride()
		var rise: float = figure.clear_of_floor(now, loco.lift - moves.loco_lift(loco.id)) if loco.aloft() or loco.kind() == "air" else 0.0          # 半空的格自己带着高低，要减掉
		_mend(rise)
		figure.show_frame(now, loco.face, rise, over, last)
	figure.position = Vector3(0.0, figure.up, 0.0)
	_was_at = _now_at
	_now_at = position + figure.position


## 走跑跳闪互相接，表里挑的是最像的那一格。刚起跳就闪、闪出台子边这些，最像的也差着一截，身子会一格跳过去：揉几格。rise = 这一格人抬高多少。
func _mend(rise: float) -> void:
	if _drew >= 0 and loco.jumped(_drew):
		var up_at: Vector4 = Vector4(NAN, _drew_up, rise, NAN)
		if loco.together(_drew - 1):
			up_at.x = _drew_up + moves.loco_lift(_drew) - moves.loco_lift(_drew - 1)
		if loco.together(loco.id):
			up_at.w = rise + moves.loco_lift(loco.id) - moves.loco_lift(loco.id + 1)
		var most: int = loco.turning() + 1          # 正转着身的，赶在画面左右翻过来以前揉完：揉到一半翻过来，又是一跳
		if figure.mixing() > most or figure.jolt(moves.loco_start + _drew, moves.loco_start + loco.id, loco.face != figure.face(), up_at) > Nums.SEAM:
			figure.blend(mini(Nums.SEAM_TICKS, most))
	_drew = loco.id
	_drew_up = rise


## 这一段放到第 t 格了，响表里写在这一格的：脚踩下去、滑出去、刀砍进地里、线绷紧、从地上站起来。
## 响过的不再响：顿住的时候、断岳贯落来回放的时候。一下跳过去好几格的（从半截接进来、架住了跳到还手那一段），中间的不补。
func _ring_cues(cues: Array, t: int) -> void:
	var from: int = _cued if t <= _cued + 2 else t - 1
	_cued = maxi(_cued, t)
	for e: Array in cues:
		if int(e[0]) <= from or int(e[0]) > t:
			continue
		var k: String = e[1]
		var step: bool = k in ["walk", "run", "land"]
		if (step or k in ["skid", "slip", "slam"]) and not is_on_floor():
			continue                                # 脚底下没有地
		if k in ["taut", "tug"] and marked.is_empty():
			continue                                # 线没穿着谁
		if step:
			_trod = 0                               # 招收完了接着走，头一步别跟这一声挤在一起
		sound.cue(k, shell_at(), float(e[2]))


## 摆成这一段第 t 格的样子。until = 揉的时候，刀最多往前看到第几格（不写 = 看到这一段放完）。
func _pose(clip: Dictionary, t: int, to: int, to_up: float = 0.0, over: Array[Array] = [], until: int = 9999) -> void:
	var start: int = clip["start"]
	figure.soles.plain = false
	figure.soles.rest = Vector2.INF
	figure.soles.gone = 0.0
	figure.show_frame(start + t, to, to_up, over, start + mini(until, int(clip["n"]) - 1))


## 慢镜：两格之间的样子。k = 从上一格走到这一格的几成。
func between(k: float) -> void:
	if not dead:
		figure.between(k)
		figure.position = _was_at.lerp(_now_at, k) - position
