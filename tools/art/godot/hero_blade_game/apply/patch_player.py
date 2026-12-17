"""把 player.gd 的攻击部分换成刀谱九招（按 tick 驱动）。用法：python patch_player.py <player.gd>"""
import sys

path = sys.argv[1]
s = open(path, encoding="utf-8", newline="").read()
assert "\r\n" not in s


def rep(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


# ---- 文件头
rep("""## 操作：按住 Ctrl / C 或连点两下方向 跑，J 挥刀，K / Shift 影穿，L 架刀，空格 跳（K 不再是跳）。
## 连招（12-16，按动作游戏的通行做法：预备短、出刀一拍、收招可以被下一招和影穿打断、输入提前按会记住）：
##   J J J            劈 → 撩 → 力劈（一段还没收完就按下一下）
##   J（停半拍）J      劈 → 扎；J J（停半拍）J  劈 → 撩 → 扎（等这一段收完再按，换成突刺收尾，够得远）
##   K 后马上 J        蹬地突进 → 扎
##   空中 J            空中斩；空中 下 + J  坠刺（直坠，落地扎进地面）
##   L 架住后马上 J    反击扎（伤害高）
## 攻击会带着人往前走：每一刀前脚踏出去，收招时后脚跟上来，不退回原地。
""", """## 操作：按住 Ctrl / C 或连点两下方向 跑，J 挥刀，K / Shift 影穿，L 架刀，空格 跳（12-17：W / ↑ 不再是跳，留给惊鸿）。
## 刀谱九招（12-17，0 死裸影就有的那九招；姿势是验收过的第七版关键姿势，见仓库 tools/art/blender/anim/moves_blade.py）：
##   J J J            断水 → 逆鳞 → 折竹（快—快—重；前两刀收招那十几帧里再按就接下一刀）
##   W / ↑ + J        惊鸿：升挑，人跟着挑起来离地；腾空后再按 J 接踏云
##   S / ↓ + J        穿林：低身贯刺，往前冲一大步（断水、逆鳞收招时也能这样接）
##   跑动中 J          掠影：低身大弧掠斩，带一段滑步
##   K 收尾 0.15 秒内 J  回马：刹住回身横抽，打的是身后（影穿穿过敌人之后用），收招时人转过来面对敌人
##   空中 J J          踏云二连：斜下斩 + 横抹，砍中会在空中顿一下
##   空中 S / ↓ + J    断岳：悬停一下再贯落，落地那一下才有判定
##   L 架住后马上 J    反击 = 穿林（伤害高）
## 每一招的帧都按 1/60 秒的 tick 走（不是 12 fps 匀速放）：蓄势停几帧、出刀几帧、收招几帧照设计稿的帧数表，
## 位移在出刀那一两帧里走掉大半。任何一招都能被影穿打断（断岳要等落地第 6 帧以后）。
""")

# ---- 导出参数
rep("""@export var swing_fps_scale: float = 1.4    # 攻击按 16.8 fps 放：劈、撩各 8 拍约 0.48 秒，力劈 10 拍约 0.6 秒
@export var swing_hit_from: float = 0.12    # 刀落下来那几拍有判定（秒，从这一招按下算；各招再加自己的 late）
@export var swing_hit_to: float = 0.28
@export var combo_chain_at: float = 0.30    # 一招打出这么久以后，按过 J 就接下一招（取消掉剩下的收招）
@export var combo_keep: float = 0.35        # 一招收完后这么久内再按 = 停半拍派生（扎）；过了就从第一招重来
@export var dash_attack_window: float = 0.28    # 蹬地突进结束后这么久内按 J = 突进扎
@export var riposte_window: float = 0.45    # 架住后这么久内按 J = 反击扎
@export var plunge_speed: float = 460.0     # 坠刺下坠速度 px/s
@export var swing_damage: float = 1.0
@export var swing_reach: float = 44.0
@export var crit_mult: float = 2.5          # 完美影穿后的下一刀
""", """@export var dash_attack_window: float = 0.15    # 影穿收尾这么久内按 J = 回马（设计稿：0.15 秒）
@export var riposte_window: float = 0.45    # 架住后这么久内按 J = 反击（穿林）
@export var plunge_speed: float = 460.0     # 断岳贯落的下坠速度 px/s
@export var plunge_forward: float = 60.0    # 断岳贯落时往前带的速度 px/s
@export var rise_speed: float = 245.0       # 惊鸿把人挑起来的初速度 px/s（约挑起 0.9 米）
@export var hang_time: float = 0.12         # 踏云砍中后在空中顿多久（秒）
@export var swing_damage: float = 1.0
@export var crit_mult: float = 2.5          # 完美影穿后的下一刀
@export var body_gap: float = 10.0          # 出刀往前冲时，离敌人身子至少留这么多像素，不冲进它身子里
""")

# ---- 招式表
rep("""## 招式表：late = 判定比 swing_hit_from 晚多少秒；dmg = 伤害倍数；reach = 够得多远（px）；
## chain = 能不能被下一招接（收尾招不能）。伤害倍数是我暂定的，待 05 讨论。
const MOVES: Dictionary = {
	"attack1": {"late": 0.0, "dmg": 1.0, "reach": 44.0, "chain": true},
	"attack2": {"late": 0.0, "dmg": 1.0, "reach": 44.0, "chain": true},
	"attack3": {"late": 0.06, "dmg": 1.5, "reach": 50.0, "chain": false},
	"thrust": {"late": -0.06, "dmg": 1.0, "reach": 62.0, "chain": false},
	"air_slash": {"late": 0.0, "dmg": 1.0, "reach": 46.0, "chain": false},
}
const STRING: Array[String] = ["attack1", "attack2", "attack3"]   # J J J
const RIPOSTE_MULT: float = 1.5             # 架住后的反击扎
const PLUNGE_MULT: float = 1.5              # 坠刺
""", """## 刀谱九招的手感表。每招的帧序、每帧停几个 tick、每帧身子往前多少像素在 hero/hero_sprites.json
## （tools/art/blender/anim/moves_blade_anim.py + bake_blade.py 烘的），这里只放：
##   rect   判定框 [x0, y0, x1, y1]，相对脚底，x 朝前为正、y 朝上为负（照判定那一帧刀扫过的范围定的；回马主要打身后）
##   rect2  踏云第二刀的判定框
##   dmg    伤害倍数（暂定，待 05 讨论：折竹、断岳 ×1.5，其余 ×1）
##   stop   砍中时顿帧几个 tick（设计稿：轻击 3、重击 5）
##   chain  判定结束后过几个 tick 才能接下一招；-1 = 收尾招，等收完才出下一刀
##   next   这一招收招时再按 J 接哪一招
const BLADE: Dictionary = {
	"duanshui": {"rect": [0, -50, 64, -8], "dmg": 1.0, "stop": 3, "chain": 3, "next": "nilin"},
	"nilin": {"rect": [0, -68, 60, -8], "dmg": 1.0, "stop": 3, "chain": 3, "next": "zhezhu"},
	"zhezhu": {"rect": [0, -72, 60, 0], "dmg": 1.5, "stop": 5, "chain": -1},
	"jinghong": {"rect": [0, -76, 58, -8], "dmg": 1.0, "stop": 4, "chain": -1},
	"chuanlin": {"rect": [4, -38, 72, -12], "dmg": 1.0, "stop": 5, "chain": -1},
	"lueying": {"rect": [-6, -56, 66, -6], "dmg": 1.0, "stop": 4, "chain": -1},
	"huima": {"rect": [-66, -50, 28, -12], "dmg": 1.0, "stop": 3, "chain": -1},
	"tayun": {"rect": [0, -58, 54, 4], "rect2": [-2, -48, 68, -14], "dmg": 1.0, "stop": 3, "chain": -1},
	"duanyue": {"rect": [-4, -62, 60, 4], "dmg": 1.5, "stop": 5, "chain": -1},
}
const TICK: float = 60.0                    # 设计稿的帧数表按 60 fps 写
## 位移曲线：一帧里的位移在头 1–3 个 tick 走完，第一个 tick 就走掉大半（极致姿势 + 陡峭曲线）
const ADV_CURVE: Array = [[1.0], [0.7, 1.0], [0.6, 0.9, 1.0]]
const RIPOSTE_MULT: float = 1.5             # 架住后的反击（穿林）
const PLUNGE_MULT: float = 1.0              # 断岳的倍数已经写在 BLADE 里
""")

# ---- 变量
rep("""var ai_down: bool = false                   # 自检用：代替“按住下”
""", """var ai_down: bool = false                   # 自检用：代替“按住下”
var ai_up: bool = false                     # 自检用：代替“按住上”
""")
rep("""var _swing_t: float = 0.0
var _swing_hit: Array = []
""", """var _swing_hit: Array = []                  # 这一刀已经砍中的敌人（濡墨鹤靠它判断“一刀只算一块”，别改名）
""")
rep("""var _combo_i: int = 0                       # 现在打到连段的第几下
var _move: String = "attack1"               # 现在这一招
var _move_mult: float = 1.0                 # 这一招额外的伤害倍数（反击）
var _dash_out: float = 0.0                  # 蹬地突进后的刹车起身还剩多久
var _dash_atk_t: float = 0.0                # 突进后还能接扎的时间
var _riposte_t: float = 0.0                 # 架住后还能反击的时间
var _atk_buffer: float = 0.0                # 突进 / 受击硬直里提前按的 J，记这么久
var _air_used: bool = false                 # 这次腾空已经出过空中斩
var _plunging: bool = false
var _slide_v: float = 0.0                   # 出刀瞬间带进来的惯性
var _plunge_land: float = 0.0               # 坠刺落地后扎在地上的时间
var _combo_queued: bool = false
var _combo_keep_t: float = 0.0
var _parry_out: float = 0.0                 # 收刀那两拍
""", """var _move: String = ""                      # 现在这一招（BLADE 的键）
var _move_mult: float = 1.0                 # 这一招额外的伤害倍数（反击）
var _mv: Dictionary = {}                    # 每招的时间表：{start 每帧从第几 tick 起, ticks, adv, total, hit [[从, 到]], turn}
var _mv_t: float = 0.0                      # 这一招打了多久（秒，游戏时间：顿帧、慢镜时跟着慢）
var _mv_tick: int = 0                       # 这一物理帧是这一招的第几个 tick
var _mv_frame: int = -1                     # 现在放到第几帧
var _mv_adv: float = 0.0                    # 这一招已经把人往前推了多少像素
var _mv_vx: float = 0.0                     # 这一物理帧招式带来的水平速度
var _mv_face: int = 1                       # 出招时的朝向（回马收招时人会转身，位移和判定框还按出招时的朝向算）
var _mv_seg: int = 0                        # 踏云：0 = 第一刀，1 = 第二刀
var _hang_t: float = 0.0                    # 踏云砍中后的滞空还剩多久
var _dash_out: float = 0.0                  # 蹬地突进后的刹车起身还剩多久
var _dash_atk_t: float = 0.0                # 影穿收尾后还能接回马的时间
var _riposte_t: float = 0.0                 # 架住后还能反击的时间
var _atk_buffer: float = 0.0                # 突进 / 受击硬直里提前按的 J，记这么久
var _air_used: bool = false                 # 这次腾空已经出过踏云
var _combo_queued: bool = false             # 这一招里又按过 J
var _parry_out: float = 0.0                 # 收刀那两拍
""")
rep("""var stats: Dictionary = {"parry_ok": 0, "parry_late": 0, "perfect": 0, "hits_taken": 0, "hits_dealt": 0}
""", """var stats: Dictionary = {"parry_ok": 0, "parry_late": 0, "perfect": 0, "hits_taken": 0, "hits_dealt": 0}
var move_log: Array[String] = []            # 最近出过的招（自检看按键出的是不是该出的那一招）
var hit_log: Array = []                     # 最近砍中的：[招, 第几个 tick, 敌人在出招朝向的前面还是后面（+1 / -1）]
""")

# ---- _ready：读时间表；去掉 anim_finished
rep("""	actor.anim_finished.connect(_on_anim_finished)
	actor.root_pulled.connect(_on_root_pulled)
""", """	actor.root_pulled.connect(_on_root_pulled)
	_load_moves()
""")
rep("""func _on_anim_finished(name: String) -> void:
	if swinging and name == _move and is_on_floor():
		swinging = false
		actor.fps_scale = 1.0
		_combo_keep_t = combo_keep if bool(MOVES[_move]["chain"]) else 0.0


## 攻击收招时动作里身子往回收了几像素，主角就真的往前挪几像素：前脚不动，后脚跟上来。
func _on_root_pulled(px: float) -> void:
	if control_locked or _dead:
		return
	move_and_collide(Vector2(float(facing) * px, 0.0))
""", """## 把帧表里九招的 ticks / adv_px 整理成时间表。
func _load_moves() -> void:
	for name: String in BLADE:
		if not actor.anims.has(name):
			push_error("hero/hero_sprites.json 里没有「%s」这一招，请检查工程是否完整" % name)
			continue
		var a: Dictionary = actor.anims[name]
		var ticks: Array = a["ticks"]
		var kinds: Array = a.get("kinds", [])
		var start: Array[int] = []
		var hit: Array = []
		var t: int = 0
		for i: int in range(ticks.size()):
			start.append(t)
			var k: String = String(kinds[i]) if i < kinds.size() else ""
			if k == "hit":
				hit.append([t, t + int(ticks[i])])
			elif k == "land":
				hit.append([t, t + 2])          # 断岳：只有落地那一下
			t += int(ticks[i])
		_mv[name] = {"start": start, "ticks": ticks, "adv": a.get("adv_px", []), "total": t, "hit": hit,
			"turn": int(a.get("turn_at", -1))}


## 旧动作（12-16 的劈 / 撩 / 力劈）收招时身子往回收了几像素，主角就往前挪几像素。九招不走这里（位移写在帧表里）。
func _on_root_pulled(px: float) -> void:
	if control_locked or _dead:
		return
	move_and_collide(Vector2(float(facing) * px, 0.0))
""")

# ---- 按键
rep("""func _down_held() -> bool:
	if demo or use_ai_axis:
		return ai_down
	return Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) \\
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.5
""", """func _down_held() -> bool:
	if demo or use_ai_axis:
		return ai_down
	return Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) \\
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) > 0.5


func _up_held() -> bool:
	if demo or use_ai_axis:
		return ai_up
	return Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP) \\
		or Input.get_joy_axis(0, JOY_AXIS_LEFT_Y) < -0.5
""")
rep("""			KEY_SPACE, KEY_W, KEY_UP:
				do_jump()
""", """			KEY_SPACE:
				do_jump()                   # 12-17：W / ↑ 不再是跳，留给惊鸿（上 + J）
""")

# ---- 动作
rep("""func do_jump() -> void:
	if _busy() or swinging or _parry_pose > 0.0 or _plunge_land > 0.0:
		return
""", """func do_jump() -> void:
	if _busy() or swinging or _parry_pose > 0.0:
		return
""")
a0 = s.index("func do_attack() -> void:")
a1 = s.index("func do_dodge() -> void:")
s = s[:a0] + """func do_attack() -> void:
	if _dead or control_locked:
		return
	if _hurt_t > 0.0 or _dodge_t >= 0.0:
		_atk_buffer = 0.2               # 硬直 / 突进里提前按：记住，能动了马上出
		return
	if swinging:
		_combo_queued = true            # 这一招里又按了一下：到点接下一招
		return
	if not is_on_floor():
		if _down_held():
			_start_move("duanyue", PLUNGE_MULT)
		elif not _air_used:
			_air_used = true
			_start_move("tayun")
		return
	if _riposte_t > 0.0:
		# 架住之后：反击。身子已经蓄好了，跳过蓄势那一帧直接贯出去
		_start_move("chuanlin", RIPOSTE_MULT, 1)
		return
	if _parry_pose > 0.0:
		return
	if _dash_atk_t > 0.0:
		_start_move("huima")            # 影穿收尾：回身横抽，打身后
		return
	_start_move(_ground_move("duanshui"))


## 地面上这一下 J 出哪一招：按住上 = 惊鸿，按住下 = 穿林，跑着 = 掠影，否则是 normal（连段里该出的那一招）。
func _ground_move(normal: String) -> String:
	if _up_held():
		return "jinghong"
	if _down_held():
		return "chuanlin"
	if normal == "duanshui" and running and _axis() != 0.0:
		return "lueying"
	return normal


func _start_move(move: String, mult: float = 1.0, from_frame: int = 0) -> void:
	if not _mv.has(move):
		return
	var a: float = _axis()
	if a != 0.0 and move != "huima":
		_set_facing(int(signf(a)))      # 回马不许转向：它打的就是身后
	var m: Dictionary = _mv[move]
	_move = move
	_move_mult = mult
	_combo_queued = false
	_dash_atk_t = 0.0
	_dash_out = 0.0
	_riposte_t = 0.0
	_atk_buffer = 0.0
	_parry_pose = 0.0
	_parry_out = 0.0
	_land_t = 0.0
	_hang_t = 0.0
	swinging = true
	_swing_hit.clear()
	_mv_face = facing
	_mv_seg = 0
	_mv_t = float(m["start"][from_frame]) / TICK
	_mv_tick = int(m["start"][from_frame])
	_mv_frame = from_frame
	_mv_adv = float(m["adv"][from_frame - 1]) if from_frame > 0 else 0.0
	_mv_vx = 0.0
	move_log.append(move)
	if move_log.size() > 32:
		move_log.pop_front()
	# 刀光这次不做（12-17 制作人：后面他自己做）。颜色先照旧设好，以后接刀光时直接能用
	actor.set_slash_color(Palette.c("vfx_parry_gold") if (crit_ready or mult > 1.0) else Palette.c("vfx_blade_edge"))
	actor.fps_scale = 1.0
	actor.show_frame(move, from_frame)


func _end_move() -> void:
	swinging = false
	_mv_frame = -1
	_mv_vx = 0.0
	_hang_t = 0.0
	_combo_queued = false
	actor.frozen_pose = -1


## 断岳还没到能动的时候（悬停、贯落、落地头 6 个 tick）：这时候影穿也打断不了。
func _locked_in_move() -> bool:
	return swinging and _move == "duanyue" and _mv_frame < 4


## 每个物理帧走一步招式：现在是第几个 tick、该放哪一帧、这一帧把人往前推多少。
func _step_move(delta: float) -> void:
	_mv_vx = 0.0
	if not swinging:
		return
	var m: Dictionary = _mv[_move]
	var start: Array = m["start"]
	var tick: int = int(floor(_mv_t * TICK + 0.001))
	if _move == "tayun" and _mv_seg == 0:
		if tick >= int(start[2]) + 1 and tick < int(start[3]) and _combo_queued:
			# 第一刀收招时又按了一下：接第二刀
			_combo_queued = false
			_mv_seg = 1
			_swing_hit.clear()
			tick = int(start[3])
			_mv_t = float(tick) / TICK
		elif tick >= int(start[3]):
			tick = int(start[6])            # 没再按：跳过第二刀，直接落下
			_mv_t = float(tick) / TICK
			_mv_seg = 1
	elif _move == "duanyue" and tick >= int(start[3]) and _mv_frame <= 2:
		tick = int(start[1])                # 还没落地：贯落那两帧来回放
		_mv_t = float(tick) / TICK
	if tick >= int(m["total"]):
		var again: bool = _combo_queued
		_end_move()
		if again:
			do_attack()                     # 收尾招里提前按的那一下：收完马上出
		return
	_mv_tick = tick
	var f: int = start.size() - 1
	while f > 0 and int(start[f]) > tick:
		f -= 1
	if f != _mv_frame:
		_mv_frame = f
		actor.show_frame(_move, f)
		if _move == "jinghong" and f == 1:
			velocity.y = -rise_speed        # 惊鸿：出刀这一帧人跟着挑起来
	if int(m["turn"]) >= 0 and f >= int(m["turn"]) and facing == _mv_face:
		_set_facing(-_mv_face)              # 回马收刀：人转过来面对身后的敌人
	if _move == "duanyue":
		return                              # 断岳的位移归悬停 / 贯落的速度管
	var adv: Array = m["adv"]
	var n: int = clampi(int(m["ticks"][f]), 1, 3)
	var k: int = clampi(tick - int(start[f]) + 1, 1, n)
	var prev: float = float(adv[f - 1]) if f > 0 else 0.0
	var target: float = lerpf(prev, float(adv[f]), float(ADV_CURVE[n - 1][k - 1]))
	var dx: float = target - _mv_adv
	_mv_adv = target
	if dx > 0.0:
		dx = minf(dx, _room_ahead(_mv_face))
	_mv_vx = float(_mv_face) * dx / maxf(delta, 0.0001)


## 往 dir 那边冲的时候，离最近的敌人身子还有多少像素的空当（已经贴着或者已经在它身子里的不算）。
func _room_ahead(dir: int) -> float:
	var room: float = 9999.0
	var me: Rect2 = hurt_rect()
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var r: Rect2 = e.hurt_rect()
		if r.size.x <= 0.0 or r.end.y < me.position.y or r.position.y > me.end.y:
			continue
		var gap: float = (r.position.x - position.x) if dir > 0 else (position.x - r.end.x)
		if gap > 0.0:
			room = minf(room, maxf(gap - body_gap, 0.0))
	return room


"""+ s[a1:]

rep("""	if _busy() or _dodge_cd > 0.0 or _plunging:
		return
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	if swinging:
		swinging = false            # 任何一招都能被影穿打断
		actor.fps_scale = 1.0
	_combo_keep_t = 0.0
	_parry_pose = 0.0
""", """	if _busy() or _dodge_cd > 0.0 or _locked_in_move():
		return
	if swinging:
		_end_move()                 # 任何一招都能被影穿打断（回马收招时人已经转过身，按现在的朝向穿）
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
	_parry_pose = 0.0
""")
rep("""	if _busy() or swinging or _parry_cd > 0.0 or _plunging or _plunge_land > 0.0 or not is_on_floor():
		return
	_parry_t = 0.0
	_parry_cd = PARRY_CD[stage]
	_parry_pose = 0.22
	_parry_out = 0.0
	_combo_keep_t = 0.0
	_dash_out = 0.0
""", """	if _busy() or swinging or _parry_cd > 0.0 or not is_on_floor():
		return
	_parry_t = 0.0
	_parry_cd = PARRY_CD[stage]
	_parry_pose = 0.22
	_parry_out = 0.0
	_dash_out = 0.0
""")

# ---- 主循环
rep("""	var a: float = _axis()
	if (swinging and is_on_floor()) or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0 or _plunge_land > 0.0:
		a = 0.0
""", """	_step_move(delta)
	var a: float = _axis()
	# 出招时不能走（踏云在空中还能左右带一点）
	if (swinging and _move != "tayun") or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0:
		a = 0.0
""")
rep("""	elif _plunging:
		velocity = Vector2(float(facing) * 30.0, plunge_speed)
	elif _hurt_t > 0.0 or _dash_out > 0.0 or _plunge_land > 0.0:
		# 硬直 / 突进后前脚刹住 / 坠刺扎在地上：只剩惯性
		velocity.x = move_toward(velocity.x, 0.0, (900.0 if _dash_out > 0.0 else 500.0) * delta)
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	else:
		running = _wants_run(a)
		_slide_v = move_toward(_slide_v, 0.0, 420.0 * delta) if (swinging and is_on_floor()) else 0.0
		velocity.x = a * (run_speed if running else walk_speed) + _push_v + _slide_v
		if is_on_floor():
			_coyote = coyote_time
			velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
		else:
			_coyote -= delta
			velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if a != 0.0 and _dodge_t < 0.0 and not _plunging:
		_set_facing(int(signf(a)))
	if is_on_floor():
		_air_used = false
		if _plunging:
			_plunge_hits()
			_plunging = false
			_plunge_land = 0.26
			velocity = Vector2.ZERO
			_burst(position + Vector2(float(facing) * 12.0, -1.0), Palette.c("ground_wet_edge"), 8, 70.0)
			if fx:
				fx.shake(2.0)
		elif swinging and _move == "air_slash":
			swinging = false            # 空中斩落地：收招
			actor.fps_scale = 1.0
			_land_t = 0.2
	if _plunging:
		_plunge_hits()
	if swinging:
		_swing_t += delta
		_swing_hits()
		if _combo_queued and _swing_t >= combo_chain_at and bool(MOVES[_move]["chain"]):
			_combo_i += 1
			_start_attack(STRING[mini(_combo_i, STRING.size() - 1)])
	elif _atk_buffer > 0.0 and _hurt_t <= 0.0 and _dodge_t < 0.0:
		do_attack()
""", """	elif swinging and _move == "duanyue" and _mv_frame <= 2:
		# 断岳：先在空中悬停几帧（猛禽收翼），再斜着贯落
		velocity = Vector2.ZERO if _mv_frame == 0 else Vector2(float(_mv_face) * plunge_forward, plunge_speed)
	elif _hurt_t > 0.0 or _dash_out > 0.0:
		# 硬直 / 突进后前脚刹住：只剩惯性
		velocity.x = move_toward(velocity.x, 0.0, (900.0 if _dash_out > 0.0 else 500.0) * delta)
		velocity.y = minf(velocity.y + gravity * delta, 520.0)
	else:
		running = _wants_run(a)
		velocity.x = a * (run_speed if running else walk_speed) + _push_v + _mv_vx
		if is_on_floor():
			_coyote = coyote_time
			velocity.y = maxf(velocity.y, 0.0) if velocity.y > 0.0 else velocity.y
		else:
			_coyote -= delta
			if _hang_t > 0.0:
				velocity.y = 0.0            # 踏云砍中：在空中顿一下
			else:
				velocity.y = minf(velocity.y + gravity * delta, 520.0)
	move_and_slide()
	# 节点位置保持浮点（物理要用），只有画出来的角色贴整数像素
	actor.position = position.round() - position
	if a != 0.0 and _dodge_t < 0.0 and not swinging:
		_set_facing(int(signf(a)))
	if is_on_floor():
		_air_used = false
		if swinging and _move == "duanyue" and _mv_frame <= 2:
			# 断岳落地：这一下才把刀抡下来（判定只在这一帧）
			_mv_tick = int(_mv["duanyue"]["start"][3])
			_mv_t = float(_mv_tick) / TICK
			_mv_frame = 3
			actor.show_frame("duanyue", 3)
			velocity = Vector2.ZERO
			_burst(position + Vector2(float(_mv_face) * 14.0, -1.0), Palette.c("ground_wet_edge"), 8, 70.0)
			if fx:
				fx.shake(2.0)
		elif swinging and _move == "tayun":
			_end_move()                 # 踏云落地：收招
			_land_t = 0.2
		elif swinging and _move == "jinghong" and _mv_frame >= 2:
			_end_move()
	if swinging:
		_move_hits()
		_mv_t += delta
		_chain_moves()
	elif _atk_buffer > 0.0 and _hurt_t <= 0.0 and _dodge_t < 0.0:
		do_attack()
""")

rep("""	_parry_pose = maxf(_parry_pose - delta, 0.0)
	_combo_keep_t = maxf(_combo_keep_t - delta, 0.0)
	_land_t = maxf(_land_t - delta, 0.0)
""", """	_parry_pose = maxf(_parry_pose - delta, 0.0)
	_hang_t = maxf(_hang_t - delta, 0.0)
	_land_t = maxf(_land_t - delta, 0.0)
""")
rep("""	_atk_buffer = maxf(_atk_buffer - delta, 0.0)
	_plunge_land = maxf(_plunge_land - delta, 0.0)
	_hurt_t = maxf(_hurt_t - delta, 0.0)
""", """	_atk_buffer = maxf(_atk_buffer - delta, 0.0)
	_hurt_t = maxf(_hurt_t - delta, 0.0)
""")

# ---- 姿势
rep("""	actor.fx.visible = swinging
	if _plunging:
		actor.show_frame("plunge", int(Time.get_ticks_msec() / 80) % 2)
		return
	if _plunge_land > 0.0:
		actor.show_frame("plunge", 2 if _plunge_land > 0.1 else 3)
		return
	if swinging:
		return
""", """	actor.fx.visible = swinging
	if swinging:
		return                          # 九招的帧由 _step_move 按 tick 翻
""")

# ---- 打人
b0 = s.index("func attack_rect() -> Rect2:")
b1 = s.index("# ---------------- 挨打 / 影穿 / 架刀 ----------------")
s = s[:b0] + """func attack_rect() -> Rect2:
	if BLADE.has(_move):
		var b: Dictionary = BLADE[_move]
		return _rect_of(b["rect2"] if (_move == "tayun" and _mv_seg == 1 and _mv_frame >= 3 and _mv_frame <= 5) else b["rect"])
	return _rect_of([0, -50, 64, -8])


## 判定框从“相对脚底、朝前为正”换成世界坐标（按出招时的朝向）。
func _rect_of(r: Array) -> Rect2:
	var x0: float = float(r[0])
	var x1: float = float(r[2])
	var left: float = position.x + (x0 if _mv_face > 0 else -x1)
	return Rect2(left, position.y + float(r[1]), x1 - x0, float(r[3]) - float(r[1]))


func hurt_rect() -> Rect2:
	return Rect2(position + Vector2(-7, -54), Vector2(14, 54))


## 这一个 tick 在不在判定窗口里：在就按这一招的判定框打。
func _move_hits() -> void:
	var b: Dictionary = BLADE[_move]
	for w: Array in _mv[_move]["hit"]:
		if _mv_tick >= int(w[0]) and _mv_tick < int(w[1]):
			_hit_in(attack_rect(), swing_damage * float(b["dmg"]) * _move_mult, int(b["stop"]))
			return


## 收招时又按过 J：断水 → 逆鳞 → 折竹；按着上 / 下就改接惊鸿 / 穿林；惊鸿腾空后接踏云（按着下 = 断岳）。
func _chain_moves() -> void:
	if not swinging or not _combo_queued:
		return
	var b: Dictionary = BLADE[_move]
	var hit: Array = _mv[_move]["hit"]
	var after: int = _mv_tick - int(hit[hit.size() - 1][1])    # 判定结束后过了几个 tick
	if _move == "jinghong":
		if after >= 0 and not is_on_floor():
			if _down_held():
				_start_move("duanyue", PLUNGE_MULT)
			else:
				_air_used = true
				_start_move("tayun")
		return
	if int(b["chain"]) < 0 or after < int(b["chain"]) or not is_on_floor():
		return
	_start_move(_ground_move(String(b.get("next", "duanshui"))))


func _hit_in(r: Rect2, base_dmg: float, stop_ticks: int = 3) -> void:
	for e: Node in get_tree().get_nodes_in_group("enemy"):
		if e in _swing_hit or not e.has_method("hurt_rect") or not e.is_hittable():
			continue
		var er: Rect2 = e.hurt_rect()
		if r.intersects(er):
			_swing_hit.append(e)
			var dmg: float = base_dmg
			var crit: bool = crit_ready
			if crit:
				dmg *= crit_mult
				crit_ready = false
			# 这一刀把它往哪边打：按它在我的哪一边算（回马打的是身后）
			var side: float = er.get_center().x - position.x
			var dir: int = _mv_face if absf(side) < 1.0 else int(signf(side))
			e.take_hit(dmg, dir, crit)
			stats["hits_dealt"] += 1
			hit_log.append([_move, _mv_tick, dir * _mv_face])
			if hit_log.size() > 32:
				hit_log.pop_front()
			if _move == "tayun" and not is_on_floor():
				_hang_t = hang_time         # 踏云砍中：滞空一下
				velocity.y = 0.0
			var heavy: bool = crit or base_dmg > swing_damage
			if fx:
				fx.hitstop(float(stop_ticks) / TICK + (0.03 if crit else 0.0))
				fx.shake(3.0 if heavy else 1.5)


""" + s[b1:]

# ---- 挨打 / 重来
rep("""	swinging = false
	_plunging = false
	_plunge_land = 0.0
	_dash_out = 0.0
	_dash_atk_t = 0.0
	_riposte_t = 0.0
	_combo_keep_t = 0.0
	_parry_pose = 0.0
""", """	_end_move()
	_dash_out = 0.0
	_dash_atk_t = 0.0
	_riposte_t = 0.0
	_parry_pose = 0.0
""")
rep("""	crit_ready = false
	swinging = false
	_plunging = false
	_plunge_land = 0.0
	_dash_out = 0.0
	_atk_buffer = 0.0
	_combo_keep_t = 0.0
	actor.frozen_pose = -1
""", """	crit_ready = false
	_end_move()
	_dash_out = 0.0
	_atk_buffer = 0.0
	actor.frozen_pose = -1
""")
for bad in ("_plunging", "_plunge_land", "_combo_keep_t", "_slide_v", "_combo_i", "MOVES[", "STRING", "_swing_t", "swing_hit_from", "_start_attack", "swing_reach", "_plunge_hits", "_swing_hits"):
    assert bad not in s, bad
open(path, "w", encoding="utf-8", newline="").write(s)
print("ok", len(s.splitlines()), "行")
