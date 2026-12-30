extends "res://foes/foe.gd"
## 落壁影，第一章头一只怪：残墙上一道挥手的薄影，他走过的时候淌下来拦路。用来教挥刀、架刀、影穿。
## 打法照旧试玩版的 game/luobiying.gd 重写，秒换成了格、像素换成了米；跟旧版不一样的数，行尾括号里写着旧的。
##   出场      停手 → 顺墙淌下来 → 贴着地滑到他前面 → 立起来 → 先抡一下。他站着不动，这一下打不着，是给他看的
##   辞行横挥  袖口亮金芒，半秒打到。宽弧，跟墙上挥手是同一道弧线，够得着两米
##   回身推袖  他贴得太近、绕到它身后、或者连砍它两刀：亮金芒，半秒打到，袖子往前一送
##   两招都是轻的，架得住。金芒亮着的时候平砍只掉血，打不断它；技能、重刀、架住以后的还手，照样把它打飞
##   架开它，墨震散一瞬，露出里面生前挥手的那个人；砍散它，那个人挥一下手，淡掉
##   他走到它够不着的地方：站一会儿，朝他挥手送别，塌下去滑回墙上，满血。挥着手他又走回来，就接着打
## 小怪：出了房间再回来、他倒下重来，它都回到墙上。不算打赢，所以不发 fell。
## 样子全在 look.gd，这里只管打。

const Look: GDScript = preload("res://foes/waver/look.gd")

## wind 从亮金芒到打到几格、open 打得到人几格、rest 收回去几格；box 相对脚底、朝前为正的框 [左, 下, 右, 上]
const SWEEP: Dictionary = {"name": "辞行横挥", "wind": 30.0, "open": 7.0, "rest": 33.0, "box": [0.1167, 0.2333, 1.8083, 1.5167]}      # 旧 wind 33
const PUSH: Dictionary = {"name": "回身推袖", "wind": 30.0, "open": 6.0, "rest": 27.0, "box": [0.0583, 0.35, 1.05, 1.225]}             # 旧 wind 27
const SWEEP_GO: float = 0.14         ## 横挥打到的那几格往前滑多远
const SEND: float = 0.75             ## 推袖最多往前送多远（旧 0.18）。他在哪儿就送到哪儿，送完正好打到，远近都是半秒
const SEND_IN: float = 10.0          ## 打到之前这么多格里送完
const SEND_KEEP: float = 1.05        ## 送到离他这么近为止

const HP: float = 5.0                ## 平砍五刀（旧 3.5，四刀）
const CUTS: int = 2                  ## 平砍连着僵它几刀，它就回一下推袖，隔得远推不着就横挥（旧版没有）
const ANSWER: float = 8.0            ## 最后那一刀只僵几格就回手
const SPAN: float = 2.1              ## 连砍它两刀，他在这里头它才回手：平砍两刀推完，他最远也就在这儿
const EDGE: float = 2.0              ## 它走到头了，横挥还打得着这么远（量的是 2.02）。只能少算：多算了，中间会空出一截，它打不着人又不肯走，灯一直歇不了
const HUG: float = 1.1               ## 近过这个用推袖（旧 0.64；他现在的平砍停在一米二外头，照旧数永远用不上）
const BEHIND: float = 1.34           ## 在它身后，近过这个就回身推袖
const REACH: float = 1.575           ## 近过这个就横挥
const STAND: float = 1.46            ## 滑到离他这么近停下
const GLIDE: float = 1.34            ## 滑多快，米每秒

const AFTER: float = 18.0            ## 出完一招歇几格
const AFTER_CUT: float = 21.0        ## 挨刀僵完再愣几格（旧 9）
const AFTER_FALL: float = 15.0       ## 爬起来以后
const AFTER_PARRY: float = 12.0      ## 被架开以后

const WAKE: float = 5.833            ## 从墙的右边走过来，近到这儿才醒
const EARLY: float = 60.0            ## 照他现在的快慢，再过这么多格就走过墙了：停手（旧版走过了才停，跑着的人拦不住）
const STOP: float = 18.0
const DRIP: float = 60.0
const SLIDE: float = 6.42            ## 贴地滑多快，再加上他自己的快慢（旧版不加）
const SLIDE_MOST: float = 72.0
const RISE: float = 30.0
const AHEAD: float = 2.33            ## 立起来的时候离他多远
const SHOW: float = 15.0             ## 架开以后，里面那个人露出来几格
const DIE: float = 84.0              ## 散掉用几格
const FALL: float = 8.0              ## 半空里砍散的，一路飞一路碎，到第几格等着；落了地再接着化

const HOLD: float = 84.0             ## 他走到它够不着的地方，它再等几格。旧版没有这一段，他不出房间它就一直站着，灯也就一直歇不了
const BYE: float = 66.0              ## 挥手送别几格。挥完塌下去才算不打了：一共两秒半
const SINK: float = 26.0
const CLIMB: float = 56.0
const ON_WALL: float = 45.0          ## 回了墙上，至少挥这么久的手才会再下来

## 房间放它的时候给
var wall: Vector3 = Vector3.ZERO     ## 墙上的影子站在哪儿：左右、脚底高低、墙面的前后
var left: float = 0.0                ## 只在这两头之间走
var right: float = 0.0
var passive: bool = false            ## 只在墙上挥手，不下来（拍图、自检用）

var state: String = "wall"
var t: float = 0.0                   ## 这个状态走了几格
var look: Look = Look.new()
var stats: Dictionary[String, int] = {"sweep": 0, "push": 0, "answer": 0, "parried": 0, "dodged": 0, "hit": 0}        ## 数一数，自检用

var _side: int = 1                   # 从墙上下来，立在他哪一边
var _pause: float = 0.0
var _serial: int = 0
var _cuts: int = 0                   # 平砍连着僵了它几刀
var _send: float = -1.0              # 这一下推袖往前送多远，-1 = 还没量
var _his_hp: int = 0
var _lost: float = 0.0               # 够不着他有几格了


func _init() -> void:
	super()
	full = HP
	hp = HP
	body = Body.new("小怪")
	body.rule = body.rule.duplicate()
	body.rule["tough"] = HP
	body.spin = deg_to_rad(82.0)
	body.up_ticks = 22.0
	body.lean_most = deg_to_rad(8.0)
	add_child(look)


func _ready() -> void:
	look.stick(wall)
	_show()


# ---------------- 别处认的那几样（见 foes/foe.gd） ----------------

func dead() -> bool:
	return state == "dead" or state == "gone"


func fighting() -> bool:
	return not state in ["wall", "stop", "drip", "slide", "rise", "sink", "back", "climb", "dead", "gone"]


func hurts() -> Dictionary[String, Rect2]:
	if not fighting():
		return {}
	var k: float = clampf(absf(body.tilt) / body.spin, 0.0, 1.0)           # 飞着、躺着，框跟着放倒
	var size: Vector2 = Vector2(0.583, 1.75).lerp(Vector2(1.75, 0.64), k)
	return {"身子": Rect2(Vector2(position.x - size.x * 0.5, position.y + body.lift), size)}


func attacks() -> Array[Dictionary]:
	var m: Dictionary = _move()
	if m.is_empty() or t < m["wind"] or t >= m["wind"] + m["open"]:
		return []
	var b: Array = m["box"]
	var x: float = position.x + (float(b[0]) if facing > 0 else -float(b[2]))
	return [{"id": str(_serial), "rect": Rect2(x, position.y + b[1], b[2] - b[0], b[3] - b[1]), "dmg": 1, "heavy": false, "from_x": position.x}]


func bar() -> Dictionary:
	var m: Dictionary = _move()
	if m.is_empty():
		return {}
	return {"name": m["name"], "total": int(m["wind"] + m["open"] + m["rest"]), "at": int(t), "hits": [[int(m["wind"]), int(m["open"]), false]]}


func cue() -> Dictionary:
	var m: Dictionary = _move()
	return {"who": "waver", "clip": state, "t": t, "n": 0.0 if m.is_empty() else m["wind"] + m["open"] + m["rest"]}


func wounded(hit: Dictionary) -> void:
	hp = maxf(hp - float(hit["dmg"]), 0.0)
	if hp < 0.01:
		hp = 0.0
		body.phase = ""
		_say("打散了")
		_go("dead")
		return
	var plain: bool = hit["kind"] == "轻" and not hit["heavy"] and not hit["move"] in player.moves.SKILLS
	if plain and lit():
		return                              # 身子会颤（foe.gd 的 take_hit 里），手不停
	match body.struck(hit):
		Body.STAGGER:
			_cuts += int(plain)
			_go("stun")
			if _cuts >= CUTS:
				body.t = minf(body.t, ANSWER)
		Body.LAUNCH:
			_cuts = 0
			_go("fly")


func on_parried() -> void:
	stats["parried"] += 1
	_say("架住", true)
	_cuts = 0
	get_tree().call_group("ink", "splash", Vector2(position.x + facing * 0.3, position.y + 1.05), 14, 2.6, -facing, 0.7)
	body.parried(-facing, player.shell["daze"])
	_go("parried")


func on_dodged() -> void:
	stats["dodged"] += 1
	_say("擦着躲开", true)


## 金芒亮着的时候，挨平砍身子颤、出手的钟不停：从亮到打到永远是半秒。
func step() -> void:
	live(Nums.STOP_CREEP if body.tick() and not lit() else 1.0)


func between(k: float) -> void:
	look.between(k)


## 金芒亮了，还没打到。
func lit() -> bool:
	var m: Dictionary = _move()
	return not m.is_empty() and t < m["wind"]


# ---------------- 走一格 ----------------

func live(rate: float) -> void:
	t += rate
	var flew: bool = body.airborne()
	var x: float = position.x + body.move(rate)
	if flew and not body.airborne():
		get_tree().call_group("ink", "splash", Vector2(position.x, position.y + 0.05), 10, 1.6)
		get_tree().call_group("sound", "mark", self, "landed_dead" if state == "dead" else "landed")
	if body.go(rate) == "end":
		_come_to()
	if state == "dead" and body.airborne():
		t = minf(t, FALL)
	if body.phase == "":
		x += _act(rate)
	position.x = x if state in ["wall", "stop", "drip", "climb"] else clampf(x, left, right)
	_count_hits()
	_show()


## 自己走的那一格，返回往右挪几米。
func _act(rate: float) -> float:
	var gone: bool = player.dead
	var dx: float = player.position.x - position.x
	_lost = _lost + rate if _out_of_reach() and not gone else 0.0
	if state in ["idle", "near"] and _lost >= HOLD:
		_face()
		_go("bye")
	match state:
		"wall":
			if not passive and not gone and t >= _pause and _he_comes():
				_go("stop")
		"stop":
			if t >= STOP:
				_go("drip")
		"drip":
			if t >= DRIP:
				_side = player.facing if absf(player.velocity.x) < 0.3 else int(signf(player.velocity.x))
				_go("slide")
		"slide":
			var v: float = absf(player.velocity.x)
			var to: float = clampf(player.position.x + _side * (AHEAD + minf(v, Nums.RUN) * RISE / 60.0), left, right)
			var by: float = move_toward(position.x, to, (SLIDE + v) / 60.0 * rate) - position.x
			if absf(position.x + by - to) < 0.03 or t >= SLIDE_MOST:
				_go("rise")
			return by
		"rise":
			_face()
			if t >= RISE:
				_start("sweep")
		"idle":
			if not gone and t >= _pause:
				_decide()
		"near":
			_face()
			if absf(dx) <= STAND or t > 150.0:
				_decide()
			elif gone or _room() < 0.01:
				_wait(24.0)                 # 他退到石阶上了：在底下等着
			else:
				return facing * GLIDE / 60.0 * rate
		"sweep", "push":
			var m: Dictionary = _move()
			if t >= m["wind"] + m["open"] + m["rest"]:
				_wait(AFTER)
			elif state == "sweep" and t >= m["wind"] and t < m["wind"] + m["open"]:
				return facing * SWEEP_GO / float(m["open"]) * rate
			elif state == "push" and t >= m["wind"] - SEND_IN and t < m["wind"]:
				if _send < 0.0:
					_send = clampf(dx * facing - SEND_KEEP, 0.0, SEND)
				return facing * _send / SEND_IN * rate
		"bye":
			if _lost <= 0.0:
				_wait(0.0)                  # 他又走回来了
			elif t >= BYE:
				hp = full
				_cuts = 0
				_say("他走开了，它回墙上")
				_go("sink")
		"sink":
			if t >= SINK:
				_go("back")
		"back":
			var home: float = move_toward(position.x, wall.x, SLIDE / 60.0 * rate) - position.x
			if absf(position.x + home - wall.x) < 0.001 and t >= 20.0:
				_go("climb")
			return home
		"climb":
			if t >= CLIMB:
				_pause = ON_WALL
				_go("wall")
		"dead":
			if t >= DIE:
				_go("gone")
	return 0.0


## 他在它够不着的地方：它走到头，伸长了也打不着。
func _out_of_reach() -> bool:
	return player.position.x > right + EDGE or player.position.x < left - EDGE


func _he_comes() -> bool:
	var x: float = player.position.x
	return x + clampf(player.velocity.x, 0.0, Nums.RUN) * EARLY / 60.0 >= wall.x and x < wall.x + WAKE           # 闪的那一下太快，只当他在跑


func _go(s: String) -> void:
	state = s
	t = 0.0


func _wait(n: float) -> void:
	_pause = n
	_go("idle")


## 僵完了、被架开缓过来了、爬起来了。
func _come_to() -> void:
	var far: float = absf(player.position.x - position.x)
	if state == "stun" and _cuts >= CUTS and far <= SPAN and not player.dead:
		stats["answer"] += 1
		_face()
		_start("push" if far - 1.2 <= minf(_room(), SEND) else "sweep")
		return
	_wait({"stun": AFTER_CUT, "parried": AFTER_PARRY, "fly": AFTER_FALL}.get(state, AFTER))


func _decide() -> void:
	_cuts = 0
	var dx: float = player.position.x - position.x
	if absf(dx) < HUG or dx * facing < 0.0 and absf(dx) < BEHIND:
		_start("push")
	elif absf(dx) <= (REACH if _room() > 0.01 else EDGE):         # 到头了，再往前够不着他就不等了
		_start("sweep")
	else:
		_go("near")


func _start(s: String) -> void:
	_face()
	_serial += 1
	_cuts = 0
	_send = -1.0
	stats[s] += 1
	_go(s)
	_say("出了", true)
	get_tree().call_group("ink", "glint", look.cuff, lit)


## 脸朝的那边还能走多远。
func _room() -> float:
	return right - position.x if facing > 0 else position.x - left


func _move() -> Dictionary:
	return SWEEP if state == "sweep" else (PUSH if state == "push" else {})


func _face() -> void:
	var dx: float = player.position.x - position.x
	if absf(dx) > 0.02:
		facing = 1 if dx > 0.0 else -1


func _count_hits() -> void:
	var m: Dictionary = _move()
	if player.hp < _his_hp and not m.is_empty() and t >= m["wind"]:
		stats["hit"] += 1
		_say("挨了", true)
	_his_hp = player.hp


## 记一笔，写进给用户看的那个文本。his = 写明是哪一招。
func _say(what: String, his: bool = false) -> void:
	noted.emit("落壁影 " + ("%s，%s" % [_move()["name"], what] if his else what))


# ---------------- 样子 ----------------

func _show() -> void:
	look.show_state(state, t, position, facing, body)
