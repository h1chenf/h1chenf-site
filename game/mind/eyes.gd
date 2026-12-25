extends RefCounted
## 眼睛：脑子（mind.gd）和裁判（referee.gd）要知道主角的事，都从这里问。
## player.gd 里带下划线的那些变量只在这一个文件里读。主角那边改了名字，只用改这里。
##
## 两种问法，别混：
##   看得见的（位置、在不在空中、正在影穿、刀举起来了、掉没掉血）—— 脑子挑招只许用这些，不许看按键；
##   看不见的（架刀、影穿还要歇多久）—— 只给裁判用：保证每一刀到的时候他至少还有一条路。

const TICK: float = 60.0
const DODGE_M: float = 2.0                   # 一次影穿大约穿出去这么远（米；player.gd 里是约 69px）

var f: Node                                  # 身子（哪个 BOSS 的都行），主角从它身上拿：f.player


func _init(body: Node) -> void:
	f = body


func hero() -> Node2D:
	return f.player


func ok() -> bool:
	var p: Node2D = f.player
	return p != null and not p.is_dead()


# ---------------- 看得见的 ----------------

func hp() -> int:
	return int(f.player.hp)


## 正在影穿（身子是虚的那一小段）。
func dodging() -> bool:
	return f.player._dodge_t >= 0.0


## 这一次影穿往哪边：1 往右，-1 往左。
func dodge_dir() -> int:
	return int(f.player._dodge_dir)


## 正朝着 x 那边影穿过去（x：像素。她站在 x，他在她面前，这就是要从她身上穿过去）。
func coming(x: float) -> bool:
	var p: Node2D = f.player
	return p._dodge_t >= 0.0 and int(signf(x - p.position.x)) == int(p._dodge_dir)


## 这一次影穿还要再穿出去多远（米）。没在影穿 = 0。
func dodge_left() -> float:
	var p: Node2D = f.player
	if p._dodge_t < 0.0:
		return 0.0
	return DODGE_M * clampf(1.0 - float(p._dodge_t) / maxf(float(p.dodge_time), 0.01), 0.0, 1.0)


## 脚离地了（地面在像素世界的 y = ground_y）。
func in_air(ground_y: float) -> bool:
	return (ground_y - f.player.position.y) > 20.0


func swinging() -> bool:
	return bool(f.player.swinging)


## 刀正架着（按下架刀后那一小段）。
func parrying() -> bool:
	return f.player._parry_t >= 0.0


## 他手里这一刀还有几格砍到 who 身上；-1 = 没在砍、已经砍过了、或者刀不是朝着这边。只看得见刀举起来了。
## who_x：who 站在哪（像素）。
func blade_in(who: Node, who_x: float) -> float:
	var p: Node2D = f.player
	if not p.swinging or who in p._swing_hit or not p._mv.has(p._move):
		return -1.0
	if (who_x - p.position.x) * float(p.facing) < 0.0:
		return -1.0
	for w: Array in p._mv[p._move]["hit"]:
		if int(w[0]) > int(p._mv_tick):
			return maxf(float(int(w[0]) - int(p._mv_tick)) - 1.0, 0.0)
	return -1.0


# ---------------- 看不见的（只给裁判） ----------------

## 再过几格他才又能架刀（0 = 现在就能）。
func parry_in() -> float:
	return float(f.player._parry_cd) * TICK


## 再过几格他才又能影穿。正在影穿的：这一次穿完，再加上歇的那一段。
func dodge_in() -> float:
	var p: Node2D = f.player
	var t: float = float(p._dodge_cd)
	if p._dodge_t >= 0.0:
		t = maxf(t, float(p.dodge_time) - float(p._dodge_t) + float(p.dodge_cd))
	return t * TICK


## 这一项现在被封着用不了（parry / dodge；只有会封能力的 BOSS 才会有）。
func shut(what: String) -> bool:
	return str(f.player.get("sealed")) == what


## 刚挨过打，还有几格是打不着的。
func safe_for() -> float:
	return float(f.player._invuln) * TICK
