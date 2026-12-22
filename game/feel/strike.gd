extends RefCounted
## 主角这边的新手感（12-22）：砍中、架住、挨打各停多久、甩多少墨、镜头和声音给多重。
## player.gd 在那几个地方先问 Feel.on：开着走这里，关着走它原来的代码。
## 规矩（12-22 制作人定）：不许“一刀过去、停下摆姿势、然后才出伤害”。刀碰到的那一格就掉血、溅墨、变形、开始飞；
## 刀刃什么时候碰到，看 feel/blade.gd。停顿最多 7 格（0.12 秒），而且不是定格：主角还按三成多的速度往前走，
## 正好是刀从身子里拖过去的那几格；被打飞的只顿 2 格就飞。
## 只慢砍人的和挨砍的：雨、墨点、别的敌人照走；停顿里按影穿或架刀，主角马上解开。

const Feel = preload("res://feel/feel.gd")
const Blade = preload("res://feel/blade.gd")
const Palette: GDScript = preload("res://palette.gd")
const PX_PER_M: float = 34.285714

## 每一招刀往哪边走（x 朝砍的方向为正，y 朝上为正），墨就顺着它甩。技能不写，从 act.json 里刀尖走的轨迹算。
const SPRAY: Dictionary = {
	"duanshui": Vector2(1.0, 0.15), "nilin": Vector2(0.65, 0.85), "zhezhu": Vector2(1.0, 0.30),
	"jinghong": Vector2(0.35, 1.0), "chuanlin": Vector2(1.0, 0.08), "lueying": Vector2(1.0, 0.20),
	"huima": Vector2(1.0, 0.12), "tayun": Vector2(0.85, -0.30), "duanyue": Vector2(0.8, 0.45),
}


## 砍中一个敌人。base 是这一刀的伤害（没算暴击），stop 是这一招自己写的停顿格数，dir 往哪边打。
static func land(p: CharacterBody2D, e: Node, base: float, stop: int, dir: int) -> void:
	var crit: bool = p.crit_ready
	var dmg: float = base * (float(p.crit_mult) if crit else 1.0)
	if crit:
		p.crit_ready = false
	var skill: bool = p.skills.running()
	var title: String = str(p.skills.packs[p._move].d.get("title", "")) if skill else ""
	var seg: int = int(p.skills._seg) if skill else int(p._mv_seg)
	var seg_d: Dictionary = p.skills.packs[p._move].d["hits"][seg] if skill else {}
	var kind: String = Feel.kind_of(p._move, title, seg, base / maxf(p.swing_damage, 0.01))
	if bool(seg_d.get("fin", false)) and not Feel.is_heavy(kind):
		kind = "重"                          # act.json 里标了 fin：收尾重击
	var heavy: bool = crit or Feel.is_heavy(kind) or float(p._move_mult) > 1.0      # 架住以后的反击也算重刀
	var er: Rect2 = e.hurt_rect()
	var touch: Rect2 = p.attack_rect().intersection(er)
	var at: Vector2 = Blade.where(p, e, touch.get_center() if touch.has_area() else er.get_center())
	var h: Dictionary = {"heavy": heavy, "kind": kind, "crit": crit, "move": p._move, "at": at, "spray": _spray(p, skill, seg)}
	if seg_d.has("push"):
		h["push"] = maxf(float(seg_d["push"]), 0.0)      # act.json 里写的力道（米）：小怪退多远、至少飞多远；精英和 BOSS 不理它
	if kind == "拽":
		h["far"] = clampf(absf(er.get_center().x - p.position.x) / PX_PER_M - 0.9, 0.3, 2.2)      # 拽到跟前为止
	var b: RefCounted = e.feel_body() if e.has_method("feel_body") else null
	var was_dead: bool = _is_dead(e)
	var was_broken: bool = b != null and float(b.broken) > 0.0
	Feel.hit = h
	var full: Variant = e.get("max_hp")
	var more: float = 1.0 if b == null else float(b.mult()) * (float(b.toughness(float(full))) if full != null else 1.0)      # 杂兵的血按“挨几点伤害死”折算过，瘫着的更疼
	e.take_hit(p.skills.temper(e, dmg * more) / more, dir, crit)      # 大招前面几下不致死（act.json 的 spare），要按真掉多少血来算
	Feel.hit = {}
	var kill: bool = not was_dead and _is_dead(e)
	var broke: bool = b != null and not was_broken and float(b.broken) > 0.0 and not kill

	p.stats["hits_dealt"] += 1
	p.hit_log.append([p._move, p._mv_tick, dir * p._mv_face])
	if p.hit_log.size() > 32:
		p.hit_log.pop_front()
	if p._move == "tayun" and not p.is_on_floor():
		p._hang_t = p.hang_time             # 踏云砍中：滞空一下
		p.velocity.y = 0.0

	var n: float = float(stop)
	if heavy:
		n += Feel.num("停顿/重刀多停", 1.0)
	if crit:
		n += Feel.num("停顿/暴击多停", 1.0)
	if kill or broke:
		n += Feel.num("停顿/砍死多停", 1.0)
	n = minf(n, Feel.num("停顿/最多", 7.0))
	p._stop = maxf(p._stop, n / Feel.TICK)
	if b != null:
		var flies: bool = b.airborne() or kill
		b.freeze(minf(n, Feel.num("停顿/飞出去的" if flies and not b.big() else "停顿/没飞的", 4.0)),
			(0.10 if kill or broke else 0.07 if heavy else 0.035) * (0.7 if b.big() else 1.0))
	if p.fx != null and p.fx.get("feel") != null:
		p.fx.feel.strike(e, h, dir, kill, broke)


static func _is_dead(e: Node) -> bool:
	return e.has_method("is_dead") and bool(e.is_dead())


static func _spray(p: CharacterBody2D, skill: bool, seg: int) -> Vector2:
	if not skill:
		if p._move == "tayun" and seg == 1:
			return Vector2(1.0, 0.05)
		return (SPRAY.get(p._move, Vector2(1.0, 0.2)) as Vector2).normalized()
	var a: RefCounted = p.skills.packs[p._move]
	if bool(a.d["hits"][seg].get("body", false)):
		return Vector2(1.0, 0.15).normalized()      # 拿肩膀撞的，不看刀往哪走
	var tick: int = int(a.d["hits"][seg]["t"])
	var v: Vector2 = a.pt("tip", a.frame_at(tick + 3)) - a.pt("tip", a.frame_at(tick - 2))
	v = Vector2(absf(v.x), -v.y)            # 往哪边由 dir 管；图里 y 朝下
	return Vector2(1.0, 0.25).normalized() if v.length() < 12.0 else (v.normalized() + Vector2(0.45, 0.10)).normalized()


## 架住了：两个人都定一下，刀在两人中间顿住。
static func parried(p: CharacterBody2D, e: Node, at: Vector2) -> void:
	var n: float = Feel.num("停顿/架住", 5.0)
	p._stop = maxf(p._stop, n / Feel.TICK)
	if e.has_method("feel_body"):
		e.feel_body().freeze(n, 0.05)
	if p.fx != null and p.fx.get("feel") != null:
		p.fx.feel.parry(at, float(p.facing))


## 主角挨打：和打他的那个一起定一下。
static func hurt(p: CharacterBody2D, by: Node, from_x: float) -> void:
	var n: float = Feel.num("停顿/挨打", 5.0)
	p._stop = maxf(p._stop, n / Feel.TICK)
	if by != null and is_instance_valid(by) and by.has_method("feel_body"):
		by.feel_body().freeze(n, 0.0)
	if p.fx != null and p.fx.get("feel") != null:
		p.fx.feel.hurt(1.0 if p.position.x >= from_x else -1.0)


## 停顿里的一帧：招式慢着接着走（刀从身上拖过去），水花和火星照样飞，别人的刀照样砍得到他。
static func hold(p: CharacterBody2D, delta: float) -> void:
	p._stop -= delta
	p.actor.set_process(p._stop <= 0.0)     # 受击、架刀那几段是按时间自己翻帧的，也慢下来
	if p.swinging:
		p._mv_t += delta * Feel.num("停顿/还走几成", 0.35)
		if int(floor(p._mv_t * Feel.TICK + 0.001)) != p._mv_tick:
			p._step_move(delta)
			p.move_and_collide(Vector2(p._mv_vx * delta, 0.0))
			p._mv_vx = 0.0
	p._update_sparks(delta)
	p._flash_t = maxf(p._flash_t - delta, 0.0)
	p.actor.set_flash(p._flash_t > 0.0 and int(p._flash_t * 30.0) % 2 == 0, Palette.c("vfx_parry_gold"))      # 架住的金光也在碰上的那一格就亮，不等停顿过去
	p._fx_node.queue_redraw()
	if not p._dead and not p.control_locked:
		p._check_enemy_attacks()
