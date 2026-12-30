extends RefCounted
## 眼睛：脑子（mind.gd）和裁判（referee.gd）要知道主角的事，都从这里问。
## 主角身上带下划线的那些变量只在这一个文件里读。主角那边改了名字，只用改这里。
##
## 两种问法，别混：
##   看得见的（位置、在不在空中、正在影穿、刀举起来了、掉没掉血）：脑子挑招只许用这些，不许看按键；
##   看不见的（架刀、影穿还要歇多久）：只给裁判用，保证每一刀到的时候他至少还有一条路。

const Nums: GDScript = preload("res://hero/nums.gd")
const DODGE_M: float = 2.0           ## 一次影穿大约穿出去这么远（米）
const OFF: float = 0.58              ## 脚离地这么高才算在空中（旧 20 像素）

var f: Node3D                        # 身子（哪个 BOSS 的都行），主角从它身上拿：f.player


func _init(body: Node3D) -> void:
	f = body


func hero() -> Node3D:
	return f.player


func ok() -> bool:
	return f.player != null and not f.player.dead


# ---------------- 看得见的 ----------------

func hp() -> int:
	return f.player.hp


## 正在影穿（身子是虚的那一小段）。
func dodging() -> bool:
	return f.player.dodge_t >= 0


## 这一次影穿往哪边：1 往右，-1 往左。
func dodge_dir() -> int:
	return f.player._dodge_dir


## 正朝着 x 那边影穿过去。她站在 x，他在她面前，这就是要从她身上穿过去。
func coming(x: float) -> bool:
	return dodging() and int(signf(x - f.player.position.x)) == dodge_dir()


## 这一次影穿还要再穿出去多远（米）。没在影穿 = 0。
func dodge_left() -> float:
	return DODGE_M * clampf(1.0 - float(f.player.dodge_t) / Nums.DODGE_TICKS, 0.0, 1.0) if dodging() else 0.0


## 脚离地了（ground_y = 地面多高）。
func in_air(ground_y: float) -> bool:
	return f.player.position.y + f.player._lift - ground_y > OFF


func swinging() -> bool:
	return not f.player.mv.is_empty()


## 刀正架着（按下架刀后那一小段，回针等着人砍过来的那几格也算）。
func parrying() -> bool:
	return f.player.guarding()


## 他手里这一刀还有几格砍到 who 身上；-1 = 没在砍、已经砍过了、或者刀不是朝着这边。只看得见刀举起来了。
func blade_in(who: Node3D, who_x: float) -> float:
	var p: Node3D = f.player
	if p.mv.is_empty() or who in p._hit_now or (who_x - p.position.x) * p.mface < 0.0:
		return -1.0
	for h: Dictionary in p.mv["hits"]:
		if int(h["t"]) > p.mt:
			return maxf(float(int(h["t"]) - p.mt) - 1.0, 0.0)
	return -1.0


# ---------------- 看不见的（只给裁判） ----------------

## 再过几格他才又能架刀（0 = 现在就能）。
func parry_in() -> float:
	return float(f.player._parry_cd)


## 再过几格他才又能影穿。正在影穿的：这一次穿完，再加上歇的那一段。
func dodge_in() -> float:
	if dodging():
		return float(Nums.DODGE_TICKS - f.player.dodge_t + Nums.DODGE_CD)
	return float(f.player._dodge_cd)


## 这一项现在被封着用不了。会封能力的 BOSS 还没有。
func shut(_what: String) -> bool:
	return false


## 刚挨过打，还有几格是打不着的。
func safe_for() -> float:
	return float(f.player.safe_t)
