"""把“走、跑、停、转身、影穿”这一套接进可玩版（12-22）。

    python patch_game.py 工程目录 --art 烘好的图     改 player.gd / hero_actor.gd / art_cache.gd / oil/oil_room.gd / luobiying.gd、
                                                   两份自检、怎么玩.txt；拷进 game/ 里的新脚本和 loco/（bake_loco.py --out 出的那个目录）
    python patch_game.py 工程目录 --check            只看能不能改，不写

每处都是“找到原来那几行（必须正好出现一次）→ 换成新的”。找不到就报出是哪一处、什么都不写：
多半是别的线程刚改过同一段，照着它现在的样子改这份脚本再来。改过一次的工程再跑会直接说已经改过。
"""
import argparse
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "hero_loco.gd"

PLAYER = [
    # ---- 头
    ('''const SkillBook: GDScript = preload("res://skill_book.gd")
''', '''const SkillBook: GDScript = preload("res://skill_book.gd")
const HeroLoco: GDScript = preload("res://hero_loco.gd")
'''),
    ('''## 任何一招都能被影穿打断（断岳要等刀插进地里以后）；过冲之后的收招那几帧，按方向、空格、J 都能直接打断。
''', '''## 任何一招都能被影穿打断（断岳要等刀插进地里以后）；过冲之后的收招那几帧，按方向、空格、J 都能直接打断。
## 12-22 走、跑、停、转身、影穿换成一整套连续运动（hero_loco.gd + loco/）：起步要蹬、停下要刹、回头要转过去，
##   往前走多少跟着动作走，踩着地的脚不滑。刹车、转身、影穿落地随时能被 J、影穿、跳、架刀打断；
##   玩法上的朝向（facing）还是按下就换，画出来的朝向（actor.facing）转到一半才翻。
'''),
    ('''@export var walk_speed: float = 68.0        # px/s，约 2 米/秒（走的动作 10 拍两步，一步约 0.8 米）
@export var run_speed: float = 150.0        # px/s，约 4.4 米/秒（12-16 加跑步前只有一档 108）
@export var run_anim_scale: float = 1.25    # 跑的动作放到 15 fps，步子才跟得上速度
''', '''@export var walk_speed: float = 68.0        # px/s，约 2 米/秒。12-22 起地上走多快写在动作里（同样是 68），这个数只管半空
@export var run_speed: float = 150.0        # px/s，约 4.4 米/秒。同上，地上跑多快写在动作里（同样是 150）
'''),
    ('''@export var dodge_time: float = 0.22
@export var dodge_speed: float = 300.0      # 一次约 66px，能从落壁影身子里穿过去
''', '''@export var dodge_time: float = 0.22        # 这么久里刀砍不到、也不能干别的。位移写在动作里：一次约 69px，能从落壁影身子里穿过去
'''),
    ('''var actor: Node2D
var facing: int = 1
''', '''var actor: Node2D
var loco: RefCounted                        # 12-22 基础动作（hero_loco.gd）
var facing: int = 1
'''),
    ('''var _dash_out: float = 0.0                  # 蹬地突进后的刹车起身还剩多久
''', '''var _dash_out: float = 0.0                  # 半空里影穿完，惯性还收多久（地上的刹车起身在动作里）
var _jumping: bool = false                  # 起跳了还没落地
'''),
    # ---- 建
    ('''	actor = HeroActor.new()
	add_child(actor)
''', '''	loco = HeroLoco.new()
	loco.load_px()
	actor = HeroActor.new()
	add_child(actor)
	if OS.get_cmdline_user_args().has("--locotest"):
		var t: Node = load("res://loco_test.gd").new()      # 不开窗口的走跑影穿自检，正式玩的时候不会加载
		t.p = self
		add_child(t)
'''),
    # ---- 跳
    ('''	if is_on_floor() or _coyote > 0.0:
		velocity.y = -jump_speed
		_coyote = 0.0
''', '''	if is_on_floor() or _coyote > 0.0:
		velocity.y = -jump_speed
		_coyote = 0.0
		_jumping = true
		_leave_loco()
'''),
    # ---- 出招
    ('''	if a != 0.0 and move != "huima":
		_set_facing(int(signf(a)))      # 回马不许转向：它打的就是身后
''', '''	if a != 0.0 and move != "huima":
		_set_facing(int(signf(a)))      # 回马不许转向：它打的就是身后
	_leave_loco()                       # 刹车、转身做到一半也直接出招
'''),
    # ---- 影穿
    ('''		_end_move()                 # 任何一招都能被影穿打断（回马收招时人已经转过身，按现在的朝向穿）
	var a: float = _axis()
	if a != 0.0:
		_set_facing(int(signf(a)))
''', '''		_end_move()                 # 任何一招都能被影穿打断（回马收招时人已经转过身，按现在的朝向穿）
	var a: float = _axis()
	if a != 0.0:
		facing = int(signf(a))      # 往身后闪：身子由动作转过去，不当场翻过来
	loco.dodge(facing)
'''),
    ('''	_dash_atk_t = 0.0
	actor.frozen_pose = -1
	actor.fps_scale = 2.0           # 抬刀要快：第 2 拍（0.04 秒）刀已经竖在身前
''', '''	_dash_atk_t = 0.0
	_leave_loco()
	actor.frozen_pose = -1
	actor.fps_scale = 2.0           # 抬刀要快：第 2 拍（0.04 秒）刀已经竖在身前
'''),
    ('''func _set_facing(f: int) -> void:
	if f != facing:
		facing = f
		actor.set_facing(facing)


''', '''func _set_facing(f: int) -> void:
	facing = f
	if not loco.active and actor.facing != f:
		actor.set_facing(f)                 # 归基础动作管的时候，画出来的朝向由它转


# ---------------- 走、跑、停、转身、影穿（12-22） ----------------

## 现在身子归基础动作管：站在地上，没在出招、架刀、受击；影穿（半空里也算）全归它。
func _on_foot(a: float) -> bool:
	if swinging or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0 or (_parry_out > 0.0 and a == 0.0):
		return false
	if _dodge_t >= 0.0:
		return true
	if _jumping or (not is_on_floor() and _air_t >= 0.06):
		return false
	return not (_land_t > 0.0 and a == 0.0)     # 落地缓冲还是原来那几张


## 这一个物理帧往前走多快（px/s）。归基础动作管：动作里这一格走了多少就是多少；不归它管：左右键直接给速度。
func _walk(a: float, delta: float) -> float:
	if _hurt_t <= 0.0 and (a != 0.0 or _dodge_t < 0.0):     # 影穿半路松一下方向键，连点出来的“跑”还留着
		running = _wants_run(a)
	if not _on_foot(a):
		_leave_loco()
		return a * (run_speed if running else walk_speed)
	var dir: int = int(signf(a))
	if _dodge_t < 0.0 and dir != 0 and _wall_ahead(dir):
		dir = 0                                 # 顶着墙：站住，不在原地蹬腿
	var air: bool = _dodge_t >= 0.0 and not test_move(global_transform, Vector2(0.0, 4.0))
	if not loco.active:
		var landing: bool = actor.anim in ["jump_up", "jump_top", "fall", "land"] and absf(velocity.x) > 40.0 and velocity.x * a > 0.0
		_land_t = 0.0
		loco.enter(actor.anim, actor.pose_i, actor.facing, dir, running, facing, landing, air)
	if dir == 0 and loco.ask == 0:
		loco.look = facing                      # 点一下反方向：身子也转过去
	var dx: float = loco.step(dir, running, delta, not air)
	if actor.facing != loco.face:
		actor.set_facing(loco.face)
	var up: float = -get_floor_normal().y if is_on_floor() else 1.0
	return dx / maxf(delta, 0.0001) / maxf(up, 0.5)     # 石阶上（斜面）：横着挪的还是动作里那么多，脚不滑


func _wall_ahead(dir: int) -> bool:
	var hit: KinematicCollision2D = KinematicCollision2D.new()
	return test_move(global_transform, Vector2(1.5 * float(dir), 0.0), hit) and absf(hit.get_normal().x) > 0.8


## 身子交给别的动作（出招、架刀、跳、受击）：朝向马上对齐。
func _leave_loco() -> void:
	if loco.active:
		loco.active = false
		if actor.facing != facing:
			actor.set_facing(facing)


'''),
    # ---- 主循环
    ('''	if (swinging and _move != "tayun") or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0:
		a = 0.0
	if _dodge_t >= 0.0:
		# 蹬地突进：先蓄 0.04 秒几乎不动，然后一下蹬出去，越往后越慢（连刹车一共约 66px，和原来一样远）
		_dodge_t += delta
		var load_t: float = 0.04
		var v: float = dodge_speed * 0.15
		if _dodge_t > load_t:
			var k: float = clampf((_dodge_t - load_t) / maxf(dodge_time - load_t, 0.001), 0.0, 1.0)
			v = lerpf(dodge_speed * 1.62, dodge_speed * 0.5, k)
		velocity = Vector2(float(facing) * v, 0.0)
		if _dodge_t >= dodge_time:
			_dodge_t = -1.0
			_dodge_cd = dodge_cd
			_dash_out = 0.2
			_dash_atk_t = dash_attack_window
			velocity.x = float(facing) * dodge_speed * 0.3
''', '''	if (swinging and _move != "tayun") or _parry_pose > 0.0 or _hurt_t > 0.0 or _dash_out > 0.0:
		a = 0.0
	var vx: float = _walk(a, delta)
	if _dodge_t >= 0.0:
		# 影穿：蹬地、贴着地掠出去、前脚落地，每个物理帧走多少跟着动作；不往下掉
		_dodge_t += delta
		velocity = Vector2(vx, 0.0)
		if _dodge_t >= dodge_time:
			_dodge_t = -1.0
			_dodge_cd = dodge_cd
			_dash_atk_t = dash_attack_window
			if not is_on_floor():
				_dash_out = 0.2             # 半空里闪完：惯性慢慢收掉，人往下落
'''),
    ('''	else:
		running = _wants_run(a)
		velocity.x = a * (run_speed if running else walk_speed) + _push_v + _mv_vx
''', '''	else:
		velocity.x = vx + _push_v + _mv_vx
'''),
    ('''	actor.position = position.round() - position
	if a != 0.0 and _dodge_t < 0.0 and not swinging:
''', '''	actor.position = position.round() - position
	if loco.active:
		actor.position.x = loco.draw_x(position.x) - position.x     # 踩着地的脚钉在同一列像素上
	if is_on_floor() and velocity.y >= 0.0:
		_jumping = false
	if a != 0.0 and _dodge_t < 0.0 and not swinging:
'''),
    # ---- 画
    ('''	if _dodge_t >= 0.0:
		# 蹬地突进：蓄 → 蹬 → 滑
		actor.show_frame("dash", 0 if _dodge_t < 0.04 else (1 if _dodge_t < 0.13 else 2))
		return
	if _dash_out > 0.0:
		# 前脚落地刹住 → 起身
		actor.show_frame("dash", 3 if _dash_out > 0.11 else (4 if _dash_out > 0.05 else 5))
		return
	actor.frozen_pose = -1
	actor.fps_scale = 1.0
	if not on_floor and _air_t >= 0.06:
''', '''	if loco.active:
		actor.show_loco(loco)               # 走、跑、停、转身、影穿
		return
	actor.frozen_pose = -1
	actor.fps_scale = 1.0
	if not on_floor and (_air_t >= 0.06 or _jumping):
'''),
    ('''	_land_t = 0.0
	if a == 0.0:
		actor.play("idle")
	elif running:
		actor.fps_scale = run_anim_scale
		actor.play("run")
	else:
		actor.play("walk")
''', '''	_land_t = 0.0
	actor.frozen_pose = actor.pose_i        # 刚收招、刚落地的这一帧：先停在这一张，下一个物理帧由 _walk 接过去
'''),
    # ---- 受击、翻窗、重来
    ('''	_hurt_t = 0.3
	_end_move()
''', '''	_hurt_t = 0.3
	_end_move()
	_leave_loco()
	loco.ask = 0
'''),
    ('''func vault_begin() -> void:
	actor.frozen_pose = -1
''', '''func vault_begin() -> void:
	_leave_loco()
	actor.frozen_pose = -1
'''),
    ('''	_end_move()
	_dash_out = 0.0
	_atk_buffer = 0.0
	actor.frozen_pose = -1
''', '''	_end_move()
	_leave_loco()
	loco.ask = 0
	_jumping = false
	_dash_out = 0.0
	_atk_buffer = 0.0
	actor.frozen_pose = -1
'''),
]

ACTOR = [
    ('''var pack: RefCounted = null         # 现在放的是哪个动作包；null = 放的是大图集里的动作
''', '''var pack: RefCounted = null         # 现在放的是哪个动作包；null = 放的是大图集里的动作
var loco: RefCounted = null         # 12-22 现在画的是基础动作（hero_loco.gd 自己的图）；null = 不是
'''),
    ('''func show_pack(a: RefCounted, i: int) -> void:
	pack = a
''', '''func show_pack(a: RefCounted, i: int) -> void:
	pack = a
	loco = null
'''),
    ('''func _show() -> void:
	if sprite == null or not anims.has(anim):
		return
	if pack != null:                        # 从动作包回到大图集
		pack = null
''', '''## 12-22 走、跑、停、转身、影穿：画基础动作现在这一格。anim 还是报 idle / walk / run / dash 这几个老名字。
func show_loco(l: RefCounted) -> void:
	loco = l
	pack = null
	anim = l.kind()
	finished = false
	frozen_pose = 0
	pose_i = 0
	l.show_px(self)


func _show() -> void:
	if sprite == null or not anims.has(anim):
		return
	if pack != null or loco != null:        # 从动作包、基础动作回到大图集
		pack = null
		loco = null
'''),
    ('''	if name == anim and not restart:
		return
''', '''	if name == anim and not restart and loco == null:
		return
'''),
    ('''	if anim != name:
		anim = name
		_accum = 0.0
		finished = false
	frozen_pose = i
''', '''	if anim != name or loco != null:
		anim = name
		_accum = 0.0
		finished = false
	frozen_pose = i
'''),
]

CACHE = [
    ('''	if name.begins_with("oil/") or name.begins_with("acts/"):
		return "res://" + name + ".png"     # 12-17 残亭（油画房间）的图在 oil/art/ 下，名字带路径；12-22 动作包的图在 acts/ 下
''', '''	if name.begins_with("oil/") or name.begins_with("acts/") or name.begins_with("loco/"):
		return "res://" + name + ".png"     # 12-17 残亭（油画房间）的图在 oil/art/ 下，名字带路径；12-22 动作包的图在 acts/ 下，走跑影穿的在 loco/ 下
'''),
]

OIL = [
    ('''	hero_refl.material = _refl_mat()
''', '''	_refl_sheet = _refl_mat()
	_refl_loco = _refl_mat()
	_refl_loco.shader = preload("res://oil/shaders/loco_reflect.gdshader")
	hero_refl.material = _refl_sheet
'''),
    ('''var hero_refl: Sprite2D
''', '''var hero_refl: Sprite2D
var _refl_sheet: ShaderMaterial
var _refl_loco: ShaderMaterial              # 12-22 走、跑、影穿那套图的倒影
'''),
    ('''	else:
		_show_sheet(act)
	var m: ShaderMaterial = hero.material
''', '''	else:
		_show_sheet(act)
	hero_refl.material = _refl_loco if act.loco != null else _refl_sheet
	var m: ShaderMaterial = hero.material
'''),
    ('''	names.append_array(SkillBook.oil_art())       # 12-22 绑了键的技能（acts/）
''', '''	names.append_array(SkillBook.oil_art())       # 12-22 绑了键的技能（acts/）
	names.append_array(HeroLoco.oil_names())      # 12-22 走、跑、停、转身、影穿（loco/）
'''),
    ('''		for a: String in (meta as Dictionary)["anims"]:
			names.append("oil/art/hero/" + a)
''', '''		for a: String in (meta as Dictionary)["anims"]:
			if a in ["walk", "run", "dash"]:
				continue                          # 12-22 换成 loco/ 里那套了
			names.append("oil/art/hero/" + a)
'''),
    ('''	var act: Node2D = player.actor
	if act.pack != null:
''', '''	var act: Node2D = player.actor
	if act.loco != null:
		_anim = "loco:" + act.anim
		act.loco.show_oil(self)                   # 12-22 走、跑、停、转身、影穿（hero_loco.gd）
	elif act.pack != null:
'''),
    ('''	m.set_shader_parameter("light_dir", Vector2(0.35 * float(player.facing), 0.6))    # 精灵左右翻了，光还是从同一边来
''', '''	m.set_shader_parameter("light_dir", Vector2(0.35 * float(act.facing), 0.6))    # 精灵左右翻了，光还是从同一边来
'''),
    ('''	var face: float = float(player.facing) if player != null else 1.0
	var hf: Vector2 = project(B(hero_x, py, hero_z))
''', '''	var face: float = float(player.actor.facing) if player != null else 1.0      # 12-22 画出来的朝向：转身转到一半才翻
	var hf: Vector2 = project(B(hero_x, py, hero_z))
'''),
]

# 新的刹车会滑到敌人跟前：落壁影的判定框没写“出手的人在哪”，按框的中心算会把正面当成背后，架刀失灵（别的敌人都写了）
FOE = [
    ('''"rect": Rect2(x, ground_y - 52.0, w, 44.0), "dmg": 1, "heavy": false}]''',
     '''"rect": Rect2(x, ground_y - 52.0, w, 44.0), "dmg": 1, "heavy": false, "from_x": px}]     # 12-22 from_x：贴着它站也算正面'''),
    ('''"rect": Rect2(x2, ground_y - 42.0, push_range, 30.0), "dmg": 1, "heavy": false}]''',
     '''"rect": Rect2(x2, ground_y - 42.0, push_range, 30.0), "dmg": 1, "heavy": false, "from_x": px}]'''),
]

# 原来的自检里有三处等的是老样子：往回走现在先转身再迈步（十来帧），待机的图换了地方
SELFTEST = [
    ('''				elif _k1 >= 0 and _fr >= _k1 + 3:
					var back: bool = false
''', '''				elif _k1 >= 0 and _fr < _k1 + 16:
					if _fr >= _k1 + 2 and not p.swinging:
						_cnt = 1                    # 12-22 一按方向招就断了；身子先转过去再迈步，所以多等十来帧再看走没走
				elif _k1 >= 0:
					var back: bool = false
'''),
    ('''_check(not p.swinging and p.velocity.x < 0.0, "收招时按方向''', '''_check(_cnt == 1 and not p.swinging and p.velocity.x < 0.0, "收招时按方向'''),
]
SKILLTEST = [
    ('''	await _frames(2)
	_check(not p.swinging and p.velocity.x < 0.0 and p.actor.pack == null, "收招时按方向：不等收完直接走开")
''', '''	await _frames(2)
	var off: bool = not p.swinging and p.actor.pack == null
	await _frames(14)                           # 12-22 身子先转过去再迈步
	_check(off and p.velocity.x < 0.0, "收招时按方向：不等收完直接走开")
'''),
    ('''	_check(oil.hero.texture == oil.tex("hero/idle"), "残亭里放完技能：换回待机的图")
''', '''	_check(p.actor.loco != null and oil.hero.texture != null and oil.hero_refl.material == oil._refl_loco, "残亭里放完技能：换回待机的图")      # 12-22 待机在 loco/ 里
'''),
]

HOWTO = [
    ('''  F1 / F2           开关雨 / 开关前景压边
''', '''  F1 / F2           开关雨 / 开关前景压边

走、跑、停、转身、影穿（12-22 换成一整套连续运动，1/60 秒一张图。图和“怎么接”的表在 loco 文件夹，代码在 hero_loco.gd）：
  速度没变（走约 2 米/秒，跑约 4.4 米/秒）。起步先压身子再蹬出去；跑着松手要刹一下，再滑 0.4–0.9 米站住；跑着按反方向，先刹、转过身再跑回来。
  踩着地的脚不滑。刹车、转身、影穿落地，随时能被 J、K、空格、L 打断，不用等它做完。
  影穿是蹬地贴着地掠出去约 2 米，前脚落地刹住。刀砍不到的时间（0.22 秒）、冷却和原来一样。按住身后的方向再按 K：拧过身往回掠。
  跳起来以后影穿：平着掠一段再往下落。起跳、下落、落地还是原来的动作。
'''),
    ('''技能单独有一套：godot --headless --path . -- --skilltest（acts 里每一招都绑上放一遍，加了新招不用改它）
''', '''技能单独有一套：godot --headless --path . -- --skilltest（acts 里每一招都绑上放一遍，加了新招不用改它）
走、跑、停、转身、影穿也单独有一套：godot --headless --path . -- --locotest
'''),
]


def book_line(s):
    """SkillBook 那行 preload 后面加一行 HeroLoco。"""
    k = [ln for ln in s.split("\n") if "SkillBook" in ln and "preload" in ln]
    if len(k) != 1:
        raise SystemExit("oil_room.gd 里 SkillBook 的 preload 找不到或者不止一行")
    return s.replace(k[0], k[0] + '\nconst HeroLoco: GDScript = preload("res://hero_loco.gd")')


def apply(path, edits, first=None):
    with open(path, "rb") as f:
        raw = f.read()
    s = raw.decode("utf-8")
    crlf = "\r\n" in s
    s = s.replace("\r\n", "\n")
    if first:
        s = first(s)
    bad = []
    for old, new in edits:
        n = s.count(old)
        if n != 1:
            bad.append("%s：这一段出现了 %d 次\n---\n%s---" % (os.path.basename(path), n, old))
            continue
        s = s.replace(old, new)
    return (s.replace("\n", "\r\n") if crlf else s).encode("utf-8"), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--art")
    ap.add_argument("--check", action="store_true")
    q = ap.parse_args()
    at = lambda nm: os.path.join(q.root, *nm.split("/"))
    jobs = [("player.gd", PLAYER, None), ("hero_actor.gd", ACTOR, None), ("art_cache.gd", CACHE, None), ("oil/oil_room.gd", OIL, book_line),
            ("luobiying.gd", FOE, None), ("selftest.gd", SELFTEST, None), ("skill_test.gd", SKILLTEST, None), ("怎么玩.txt", HOWTO, None)]
    with open(at("player.gd"), encoding="utf-8") as f:
        if MARK in f.read():
            raise SystemExit("这份工程已经改过了")
    out, bad = {}, []
    for nm, edits, first in jobs:
        out[nm], b = apply(at(nm), edits, first)
        bad += b
    if bad:
        raise SystemExit("\n".join(bad) + "\n一共 %d 处对不上，什么都没写" % len(bad))
    if q.check:
        print("能改", "、".join(out))
        return
    for nm, b in out.items():
        with open(at(nm), "wb") as f:
            f.write(b)
    new = []
    for d, _, fs in os.walk(os.path.join(HERE, "game")):
        for f in fs:
            r = os.path.relpath(os.path.join(d, f), os.path.join(HERE, "game")).replace(os.sep, "/")
            os.makedirs(os.path.dirname(at(r)), exist_ok=True)
            shutil.copyfile(os.path.join(d, f), at(r))
            new.append(r)
    if q.art:
        os.makedirs(at("loco"), exist_ok=True)
        for f in sorted(os.listdir(q.art)):
            shutil.copyfile(os.path.join(q.art, f), at("loco/" + f))
            new.append("loco/" + f)
        open(at("loco/.gdignore"), "w").close()                 # 不走编辑器导入，运行时直接读 PNG（同 hero/、acts/）
    print("改好了", "、".join(out))
    print("新加了", "、".join(sorted(new)))


if __name__ == "__main__":
    main()
