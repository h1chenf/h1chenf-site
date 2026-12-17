"""把“洇影批量（12-17）”的改动按锚点打进可玩版工程（烛城开场灰盒_落壁影）。可以重复跑（已经打过的段落跳过）。

  python3 patch_game.py 工程目录

改的文件：
  oil/oil_room.gd  残亭往右接两屏（生产线验证画好的 R1、R2 + 挡墙条），走过鹤身后镜头拉回游戏镜头往右卷；
                   远景板往右卷时淡入去过残影的 far_clean；新怪（oil/foes/）在这里生、画。
  room.gd          残亭房间把新怪也加进房间（进 enemy 组）。
  main.gd          （CRLF）进房间时给新怪 player / fx，开打时显示血条。
  rooms.gd         残亭 x1 往右挪到第二屏尽头。
  level.gd         地面折线往右接长。
"""
import os
import sys

ROOT = sys.argv[1]


def patch(rel, edits, crlf=False):
    p = os.path.join(ROOT, rel)
    raw = open(p, "rb").read().decode("utf-8")
    nl = "\r\n" if crlf or "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    done = 0
    for tag, old, new in edits:
        if tag in s:
            continue
        if old not in s:
            raise SystemExit("%s：找不到锚点：%r" % (rel, old[:80]))
        s = s.replace(old, new, 1)
        done += 1
    open(p, "wb").write(s.replace("\n", nl).encode("utf-8"))
    print("%-18s 改了 %d 处" % (rel, done))


# ---------------------------------------------------------------- oil_room.gd
OR = []
OR.append(("FOES_BATCH_12_17", '''const CraneView: GDScript = preload("res://oil/crane_view.gd")
''', '''const CraneView: GDScript = preload("res://oil/crane_view.gd")
const FoeView: GDScript = preload("res://oil/foes/foe_view.gd")     # FOES_BATCH_12_17 洇影批量
const FoeRoster: GDScript = preload("res://oil/foes/roster.gd")
'''))
OR.append(("SCROLL_FROM", '''const PAN_MAX: float = 0.6''', '''const SCROLL_FROM: float = 3.2             # 12-17 走过鹤身后（鹤最多退到 2.3 米）：镜头拉回游戏镜头，跟着往右卷进接出来的两屏
const SCROLL_FULL: float = 6.4             # 走到这里镜头完全跟主角走
const FAR_CLEAN_FROM: float = 0.7          # 镜头往右卷过这里，远景板淡入去过残影的那张（残亭原来的取景里它不出现，原画一个像素不变）
const FAR_CLEAN_TO: float = 2.2
const PAN_MAX: float = 0.6'''))
OR.append(("var foes: Array", '''var S: Dictionary
var L: Dictionary
''', '''var foes: Array = []                       # 12-17 洇影批量：残亭往右那两屏的杂兵 / 精英（oil/foes/roster.gd 定谁站哪）
var foe_views: Array = []
var x_max: float = 9.4                     # 画到哪儿（米）：接了右边两屏 = 28.15
var _far_clean_mat: ShaderMaterial = null
var S: Dictionary
var L: Dictionary
'''))
OR.append(("FoeRoster.art_list()", '''	for c: String in Crane.clip_names():
		names.append("oil/art/crane/" + c)
''', '''	for c: String in Crane.clip_names():
		names.append("oil/art/crane/" + c)
	names.append_array(FoeRoster.art_list())
	names.append_array(PackedStringArray(["oil/art/painted/far_clean", "oil/art/painted/near_R1", "oil/art/painted/near_R2", "oil/art/painted/ground_strip_R"]))
'''))
OR.append(("FoeRoster.spawn(", '''	crane_target.position = Vector2(crane_target.px, GROUND_PX)
''', '''	crane_target.position = Vector2(crane_target.px, GROUND_PX)
	foes = FoeRoster.spawn(X0_PX, GROUND_PX)
'''))
# 画层：接两屏
OR.append(("near_cards", '''	var cards: Array = [
		["far", z0 + 9000.0, false, Rect2(0, 0, SW, SH)],
		["tower", float(S["tower_depth"]), true, Rect2(tb[0] / ks, tb[1] / ks, (tb[2] - tb[0]) / ks, (tb[3] - tb[1]) / ks)],
		["near", z0, true, Rect2(0, 0, SW, SH)],
	]
	var order: int = 0
	for cfg: Array in cards:
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = preload("res://oil/shaders/paint_card.gdshader")
		m.set_shader_parameter("tex", tex("painted/" + str(cfg[0])))
		m.set_shader_parameter("use_alpha", cfg[2])
		m.render_priority = order
		order += 1
		var d: float = cfg[1]
		var r: Rect2 = cfg[3]
		add_child(quad(screen_to_world(r.position.x, r.position.y, d), screen_to_world(r.end.x, r.position.y, d),
				screen_to_world(r.end.x, r.end.y, d), screen_to_world(r.position.x, r.end.y, d), m))
''', '''	# 12-17：去过残影的 far_clean 叠在原来的远景板上，往右卷时淡入；它四边放宽一点（往右卷两屏时远景只挪十几个像素，不露边）
	var fpad: float = float(L.get("far_pad", 0.0))
	var far_r: Rect2 = Rect2(-SW * fpad, -SH * fpad, SW * (1.0 + 2.0 * fpad), SH * (1.0 + 2.0 * fpad))
	var cards: Array = [
		["far", z0 + 9000.0, false, Rect2(0, 0, SW, SH), 0.0, ""],      # 原来的远景板一个像素不动
	]
	if L.has("far_clean"):
		cards.append([str(L["far_clean"]), z0 + 9000.0, true, far_r, 0.0, "far_clean"])
	cards.append(["tower", float(S["tower_depth"]), true, Rect2(tb[0] / ks, tb[1] / ks, (tb[2] - tb[0]) / ks, (tb[3] - tb[1]) / ks), 0.0, ""])
	cards.append(["near", z0, true, Rect2(0, 0, SW, SH), 0.0, ""])
	# 接出来的屏（生产线验证 1 画的，按画它的镜头 cam_x 摆在活动层纵深上）：先左右屏，最后贯穿各屏的挡墙条（kind = ground）
	var extra: Array = []
	for nc: Dictionary in L.get("near_cards", []):
		var bx: Array = nc["box"]
		extra.append([str(nc["file"]).get_basename(), z0, true, Rect2(bx[0], bx[1], float(bx[2]) - float(bx[0]), float(bx[3]) - float(bx[1])),
				float(nc["cam_x"]), str(nc.get("kind", ""))])
	extra.sort_custom(func(p: Array, q: Array) -> bool: return int(p[5] == "ground") < int(q[5] == "ground"))
	cards.append_array(extra)
	x_max = float(L.get("x_range", [-9.4, 9.4])[1])
	var order: int = 0
	for cfg: Array in cards:
		var m: ShaderMaterial = ShaderMaterial.new()
		m.shader = preload("res://oil/shaders/paint_card.gdshader")
		m.set_shader_parameter("tex", tex("painted/" + str(cfg[0])))
		m.set_shader_parameter("use_alpha", cfg[2])
		m.render_priority = order
		order += 1
		if str(cfg[5]) == "far_clean":
			_far_clean_mat = m
			m.set_shader_parameter("fade", 0.0)
		var d: float = cfg[1]
		var r: Rect2 = cfg[3]
		var off: Vector3 = Vector3(float(cfg[4]), 0, 0)
		add_child(quad(screen_to_world(r.position.x, r.position.y, d) + off, screen_to_world(r.end.x, r.position.y, d) + off,
				screen_to_world(r.end.x, r.end.y, d) + off, screen_to_world(r.position.x, r.end.y, d) + off, m))
'''))
OR.append(("foe_views.append", '''	crane_view = CraneView.new()
	crane_view.crane = crane_target
	crane_view.room = self
	root2d.add_child(crane_view)
''', '''	crane_view = CraneView.new()
	crane_view.crane = crane_target
	crane_view.room = self
	root2d.add_child(crane_view)
	for f: Node2D in foes:
		var fv: Node2D = FoeView.new()
		fv.foe = f
		fv.room = self
		fv.edge_eat = float(f.get("view_edge_eat")) if f.get("view_edge_eat") != null else 1.6
		root2d.add_child(fv)
		foe_views.append(fv)
'''))
OR.append(("fv.front", '''	root2d.add_child(crane_view.front)
''', '''	root2d.add_child(crane_view.front)
	for fv: Node2D in foe_views:
		root2d.add_child(fv.front)
'''))
OR.append(("fv.layout(clip_y)", '''	crane_view.layout(clip_y)
''', '''	crane_view.layout(clip_y)
	for fv: Node2D in foe_views:
		fv.layout(clip_y)
	if _far_clean_mat != null:
		_far_clean_mat.set_shader_parameter("fade", smoothstep(FAR_CLEAN_FROM, FAR_CLEAN_TO, cam_x))
'''))
# 镜头：走过鹤身后往右卷
OR.append(("scroll_w", '''	var want: float = smoothstep(ZOOM_FROM, ZOOM_TO, hero_x)
''', '''	# 12-17 往右接的两屏：走过鹤身后（SCROLL_FROM 往右），镜头拉回游戏镜头，跟着主角往右卷
	var scroll_w: float = smoothstep(SCROLL_FROM, SCROLL_FULL, hero_x) if x_max > 9.5 else 0.0
	var want: float = smoothstep(ZOOM_FROM, ZOOM_TO, hero_x) * (1.0 - scroll_w)
'''))
OR.append(("hi = cam_x", '''	var want_x: float = (hero_x - float(S["hero_x"])) * CAM_FOLLOW
	cam_x = clampf(want_x if snap else lerpf(cam_x, want_x, 1.0 - exp(-delta * 4.0)), -lim, lim)
''', '''	var want_x: float = (hero_x - float(S["hero_x"])) * CAM_FOLLOW
	var hi: float = lim
	if scroll_w > 0.0:
		hi = maxf(lim, x_max - vw * 0.5)
		want_x = lerpf(clampf(want_x, -lim, lim), clampf(hero_x + 1.0, -lim, hi), scroll_w)
	elif cam_x > lim and not snap:
		hi = cam_x                             # 从右边两屏往回走：镜头慢慢回到残亭的取景，不跳
		want_x = clampf(want_x, -lim, lim)
	cam_x = clampf(want_x if snap else lerpf(cam_x, want_x, 1.0 - exp(-delta * 4.0)), -lim, hi)
'''))

# 画层 shader：加一个整体淡入淡出（默认 1 = 原样）
PC = [("uniform float fade", '''uniform bool use_alpha = false;
''', '''uniform bool use_alpha = false;
uniform float fade = 1.0;                 // 12-17 远景板换去过残影的那张时淡入用（默认 1 = 原样）
'''), ("c.a * fade", '''		ALPHA = c.a;
''', '''		ALPHA = c.a * fade;
''')]

# selftest.gd：刀谱那几步之后回残亭，把新怪一只只打一遍
ST = [('var _foes: Array', 'var _cnt2: int = 0\n', 'var _cnt2: int = 0\nvar _foes: Array = []           # 12-17 洇影批量：残亭往右两屏的新怪（按遇到的顺序）\nvar _fi: int = 0\nvar _sub: int = 0\nvar _ts: float = 0.0\nvar _seen_atk: bool = false\n'), ('12-17 洇影批量：回残亭', '\t\t\t\t\te.passive = false\n\t\t\t\t\t_finish()\n', '\t\t\t\t\te.passive = false\n\t\t\t\t\t_next()\n\t\t28:  # 12-17 洇影批量：回残亭（直接换房间），往右接的两屏里站着的新怪\n\t\t\tif not _did:\n\t\t\t\t_did = true\n\t\t\t\tp.use_ai_axis = true\n\t\t\t\tp.ai_axis = 0.0\n\t\t\t\tp.ai_up = false\n\t\t\t\tmain._enter_room("canting")\n\t\t\t\tp.position = Vector2(4720, 329)\n\t\t\t\tp.velocity = Vector2.ZERO\n\t\t\t\tmain._place_camera(true)\n\t\t\telif _t > 1.2 and main.room_id == "canting" and main.room.oil != null:\n\t\t\t\tmain.enemy.passive = true\n\t\t\t\t_foes = main.room.foes.duplicate()\n\t\t\t\tvar names: Array = []\n\t\t\t\tfor f0: Node2D in _foes:\n\t\t\t\t\tnames.append(f0.foe_name)\n\t\t\t\t\tf0.passive = true\n\t\t\t\t_check(_foes.size() >= 5 and main.room.oil.foe_views.size() == _foes.size(),\n\t\t\t\t\t"残亭往右两屏站了 %d 只新怪：%s" % [_foes.size(), "、".join(names)])\n\t\t\t\t_check(main.room.oil.x_max > 28.0, "残亭往右接了两屏（画到 %.1f 米）" % main.room.oil.x_max)\n\t\t\t\t_fi = 0\n\t\t\t\t_sub = -1\n\t\t\t\t_next()\n\t\t\telif _t > 6.0:\n\t\t\t\t_check(false, "6 秒没回到残亭")\n\t\t\t\t_finish()\n\t\t29:  # 一只只打：醒 → 出招有判定框 →（精英：二阶段机制 / 打断）→ 压血砍死、化墨\n\t\t\tif _fi >= _foes.size():\n\t\t\t\t_finish()\n\t\t\t\treturn\n\t\t\tvar f: Node2D = _foes[_fi]\n\t\t\tvar nm: String = str(f.foe_name)\n\t\t\tp.hp = maxi(p.hp, 3)\n\t\t\t_ts += real\n\t\t\tif _sub == -1:\n\t\t\t\tfor g: Node2D in _foes:\n\t\t\t\t\tg.passive = g != f\n\t\t\t\tp.position = Vector2(f.px - 3.0 * 34.285714, 329)\n\t\t\t\tp.velocity = Vector2.ZERO\n\t\t\t\tp.ai_axis = 0.0\n\t\t\t\tp._set_facing(1)\n\t\t\t\tmain.room.oil.snap_to_player()\n\t\t\t\tif f.has_method("selftest_prep"):\n\t\t\t\t\tf.call("selftest_prep")\n\t\t\t\t_sub = 0\n\t\t\t\t_ts = 0.0\n\t\t\t\t_seen_atk = false\n\t\t\telif _sub == 0:\n\t\t\t\tif f.is_combat():\n\t\t\t\t\t_check(true, "%s 走近就醒" % nm)\n\t\t\t\t\t_sub = 1\n\t\t\t\t\t_ts = 0.0\n\t\t\t\telif _ts > 3.0:\n\t\t\t\t\t_check(false, "%s 3 秒没醒（%s）" % [nm, f.state])\n\t\t\t\t\t_sub = 2\n\t\t\t\t\t_ts = 0.0\n\t\t\telif _sub == 1:\n\t\t\t\tp.ai_axis = 0.0\n\t\t\t\tif int(f.stats["attacks"]) >= 1 and not f.active_attacks().is_empty():\n\t\t\t\t\t_seen_atk = true\n\t\t\t\tif _seen_atk:\n\t\t\t\t\t_check(true, "%s 出招，招有判定框（第一招 %s）" % [nm, f.clip])\n\t\t\t\t\t_sub = 10 if f.has_method("selftest_phase2") else (20 if f.has_method("selftest_break") else 2)\n\t\t\t\t\t_ts = 0.0\n\t\t\t\t\t_did = false\n\t\t\t\telif _ts > 6.0:\n\t\t\t\t\t_check(false, "%s 6 秒没出招（%s）" % [nm, f.state])\n\t\t\t\t\t_sub = 2\n\t\t\t\t\t_ts = 0.0\n\t\t\telif _sub == 10:  # 滞渡：摆成二阶段 → 划冲到缆绳尽头绷停 → 去砍木桩 3 刀 → 断缆侧翻\n\t\t\t\tif not _did:\n\t\t\t\t\tif f.state == "idle" or f.state == "walk":\n\t\t\t\t\t\t_did = true\n\t\t\t\t\t\tf.call("selftest_phase2")\n\t\t\t\t\t\tp.position = Vector2(f.px - 3.0 * 34.285714, 329)\n\t\t\t\t\t\tp.velocity = Vector2.ZERO\n\t\t\t\t\t\tp._set_facing(1)\n\t\t\t\t\t\t_ts = 0.0\n\t\t\t\t\telif _ts > 4.0:\n\t\t\t\t\t\t_check(false, "滞渡 4 秒没回到待机，摆不了二阶段（%s）" % f.state)\n\t\t\t\t\t\t_sub = 2\n\t\t\t\t\t\t_ts = 0.0\n\t\t\t\telif f.state == "beng" or (_flag and int(f.phase) == 2):\n\t\t\t\t\t_flag = true\n\t\t\t\t\tvar sx: float = 4700.0 + (float(f.call("stake_stand_m")) + 9.4) * 34.285714\n\t\t\t\t\tif absf(p.position.x - sx) > 4.0:\n\t\t\t\t\t\tp.position = Vector2(sx, 329)\n\t\t\t\t\t\tp.velocity = Vector2.ZERO\n\t\t\t\t\tvar stx: float = float(f.stake.px) if f.stake != null else f.px\n\t\t\t\t\tp._set_facing(1 if stx > p.position.x else -1)\n\t\t\t\t\tp.do_attack()\n\t\t\t\tif int(f.phase) == 3:\n\t\t\t\t\t_check(f.state == "fan" or f.state == "fan_hold", "滞渡二阶段：冲到缆绳尽头被扯住，砍木桩断缆，船侧翻瘫痪（%s）" % f.state)\n\t\t\t\t\t_flag = false\n\t\t\t\t\t_sub = 2\n\t\t\t\t\t_ts = 0.0\n\t\t\t\telif _ts > 8.0:\n\t\t\t\t\t_check(false, "滞渡二阶段 8 秒没断缆（%s，phase %d）" % [f.state, int(f.phase)])\n\t\t\t\t\t_flag = false\n\t\t\t\t\t_sub = 2\n\t\t\t\t\t_ts = 0.0\n\t\t\telif _sub == 20:  # 倾担：举平倒墨那一下，原地上挑打中脊 → 歪担倒地\n\t\t\t\tif not _did:\n\t\t\t\t\tif f.state == "idle" or f.state == "walk":\n\t\t\t\t\t\t_did = true\n\t\t\t\t\t\tp.position = Vector2(f.position.x + float(f.facing) * 1.0 * 34.285714, 329)     # 重头那边 1 米\n\t\t\t\t\t\tp.velocity = Vector2.ZERO\n\t\t\t\t\t\tp._set_facing(1 if f.position.x > p.position.x else -1)\n\t\t\t\t\t\tf.call("selftest_break")\n\t\t\t\t\t\t_ts = 0.0\n\t\t\t\t\t\t_n0 = 0\n\t\t\t\t\telif _ts > 4.0:\n\t\t\t\t\t\t_check(false, "倾担 4 秒没回到待机，摆不了换秤（%s）" % f.state)\n\t\t\t\t\t\t_sub = 2\n\t\t\t\t\t\t_ts = 0.0\n\t\t\t\telse:\n\t\t\t\t\tif _ts > 0.35 and _n0 == 0:\n\t\t\t\t\t\t_n0 = 1\n\t\t\t\t\t\tp.ai_up = true\n\t\t\t\t\t\tp.do_attack()\n\t\t\t\t\t\tp.ai_up = false\n\t\t\t\t\tif f.state == "break" and int(f.stats["breaks"]) == 1:\n\t\t\t\t\t\t_check(true, "倾担举平倒墨时跳起上挑打中脊：歪担倒地")\n\t\t\t\t\t\t_sub = 2\n\t\t\t\t\t\t_ts = 0.0\n\t\t\t\t\telif _ts > 2.5:\n\t\t\t\t\t\t_check(false, "倾担上挑没打断换秤（%s，breaks %d）" % [f.state, int(f.stats["breaks"])])\n\t\t\t\t\t\t_sub = 2\n\t\t\t\t\t\t_ts = 0.0\n\t\t\telif _sub == 2:\n\t\t\t\tf.hp = minf(f.hp, 2.0)\n\t\t\t\t_sub = 3\n\t\t\t\t_ts = 0.0\n\t\t\telif _sub == 3:\n\t\t\t\tvar gap: float = float(f.call("selftest_gap")) if f.has_method("selftest_gap") else 1.2\n\t\t\t\tvar side: float = signf(f.position.x - p.position.x)\n\t\t\t\tif side == 0.0:\n\t\t\t\t\tside = 1.0\n\t\t\t\tvar want: float = f.position.x - side * gap * 34.285714\n\t\t\t\tif f.state != "gone" and not f.is_dead():\n\t\t\t\t\tif absf(want - p.position.x) > 8.0:\n\t\t\t\t\t\tp.ai_axis = signf(want - p.position.x)\n\t\t\t\t\telse:\n\t\t\t\t\t\tp.ai_axis = 0.0\n\t\t\t\t\t\tp._set_facing(int(side))\n\t\t\t\t\t\tp.do_attack()\n\t\t\t\telse:\n\t\t\t\t\tp.ai_axis = 0.0\n\t\t\t\tif f.state == "gone":\n\t\t\t\t\t_check(not f.visible, "%s 压血后砍死、化墨、没了（%.1f 秒）" % [nm, _ts])\n\t\t\t\t\t_fi += 1\n\t\t\t\t\t_sub = -1\n\t\t\t\telif _ts > 8.0:\n\t\t\t\t\t_check(false, "%s 8 秒没砍死（%s，血 %.1f）" % [nm, f.state, f.hp])\n\t\t\t\t\tf.passive = true\n\t\t\t\t\t_fi += 1\n\t\t\t\t\t_sub = -1\n')]

# crane_figure.gdshader：亮部按渲染亮度留下来的开关（默认 0 = 鹤原样；新怪 foe_view 设 0.85）
CF = [("bright_keep", '''uniform float bot_y = 1.0;
''', '''uniform float bot_y = 1.0;
// 12-17 洇影批量：亮部（封条、核光、晕边最亮那一圈）按渲染亮度留下来，不被压成墨（鹤是 0 = 原样）
uniform float bright_keep = 0.0;
uniform float bright_lo = 0.12;
uniform float bright_hi = 0.22;
uniform float luma_k = 0.82;
'''), ("t.r / luma_k", '''	vec3 col = mix(ink, t.r * tint, keep_shading);
''', '''	vec3 col = mix(ink, t.r * tint, keep_shading);
	col = mix(col, t.r / luma_k * tint, smoothstep(bright_lo, bright_hi, t.r) * bright_keep);
''')]

# art_cache.gd：新怪的动作图集和鹤一样是灰度+透明编码
AC = [("oil/art/foes/", '''	if n.begins_with("oil/art/crane/") and img.get_format() == Image.FORMAT_LA8:''',
       '''	if (n.begins_with("oil/art/crane/") or n.begins_with("oil/art/foes/")) and img.get_format() == Image.FORMAT_LA8:     # 12-17 洇影批量的图集同一编码''')]

OR.append(("_draw_haze", """	root2d.add_child(rain_far)
	rains.append(rain_far)
""", """	root2d.add_child(rain_far)
	rains.append(rain_far)
	if x_max > 9.5:
		# 12-17 接出来的两屏：石头脚下一层贴地雨雾，托出墨黑的主角和洇影（ground_haze.gdshader）
		haze = Node2D.new()
		_haze_mat = ShaderMaterial.new()
		_haze_mat.shader = preload("res://oil/shaders/ground_haze.gdshader")
		_haze_mat.set_shader_parameter("noise_tex", _noise)
		_haze_mat.set_shader_parameter("mist_color", MIST)
		_haze_mat.set_shader_parameter("len_m", x_max + 1.0 - HAZE_FROM)
		_haze_mat.set_shader_parameter("top_m", HAZE_TOP)
		haze.material = _haze_mat
		haze.draw.connect(_draw_haze)
		root2d.add_child(haze)
"""))
OR.append(("haze.queue_redraw()", """	crane_view.layout(clip_y)
	for fv: Node2D in foe_views:""", """	crane_view.layout(clip_y)
	if haze != null:
		haze.queue_redraw()
		_haze_mat.set_shader_parameter("t", clock)
	for fv: Node2D in foe_views:"""))
OR.append(("func _draw_haze", """## 像素世界的一点 → 屏幕
""", """func _draw_haze() -> void:
	var py: float = S["play_y"]
	var x1: float = x_max + 1.0
	var pts: PackedVector2Array = PackedVector2Array([project(B(HAZE_FROM, py, HAZE_TOP)), project(B(x1, py, HAZE_TOP)),
			project(B(x1, py, 0.0)), project(B(HAZE_FROM, py, 0.0))])
	var c: Color = Color(1, 1, 1, 1)
	haze.draw_polygon(pts, PackedColorArray([c, c, c, c]),
			PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]))


## 像素世界的一点 → 屏幕
"""))
OR.append(("HAZE_FROM: float", """const FAR_CLEAN_TO: float = 2.2
""", """const FAR_CLEAN_TO: float = 2.2
const HAZE_FROM: float = 5.4               # 贴地雨雾从这里（米）开始淡入：残亭推近取景最右只到 5.3 米，看不到它
const HAZE_TOP: float = 2.8
"""))
OR.append(("var haze: Node2D", """var _far_clean_mat: ShaderMaterial = null
""", """var _far_clean_mat: ShaderMaterial = null
var haze: Node2D = null                    # 接出来的两屏的贴地雨雾
var _haze_mat: ShaderMaterial = null
"""))

# ---------------------------------------------------------------- room.gd
RM = [("for f: Node2D in oil.foes", '''		enemy = oil.crane_target        # main.gd 给它 player / fx，开打时显示主角血条
''', '''		enemy = oil.crane_target        # main.gd 给它 player / fx，开打时显示主角血条
		for f: Node2D in oil.foes:      # 12-17 洇影批量：残亭往右两屏的杂兵 / 精英
			add_child(f)
			foes.append(f)
'''), ("var foes: Array", '''var oil: Node3D = null''', '''var oil: Node3D = null
var foes: Array = []                # 12-17 除了 enemy 以外，这个房间里别的敌人（油画房间的洇影批量）''')]

# ---------------------------------------------------------------- main.gd（CRLF）
MN = [("for f: Node2D in room.foes", '''		enemy.risen.connect(_on_enemy_risen)
	if hp_hud != null:''', '''		enemy.risen.connect(_on_enemy_risen)
	for f: Node2D in room.foes:         # 12-17 洇影批量：房间里别的敌人也要 player / fx
		f.player = player
		f.fx = self
		f.passive = capture_dir != ""
		f.risen.connect(_on_enemy_risen)
	if hp_hud != null:''')]

# ---------------------------------------------------------------- rooms.gd
RS = [("5955.0", '''		"x0": 4640.0, "x1": 5118.0, "cap_x": 5040.0,''', '''		"x0": 4640.0, "x1": 5955.0, "cap_x": 5040.0,     # 12-17 往右接了两屏（洇影批量的场地）：右头 27.2 米，原来 5118''')]

# ---------------------------------------------------------------- level.gd
LV = [("Vector2(6300, LOW_G)", '''Vector2(4800, LOW_G), Vector2(5400, LOW_G),''', '''Vector2(4800, LOW_G), Vector2(5400, LOW_G), Vector2(6300, LOW_G),''')]

if __name__ == "__main__":
    patch("oil/oil_room.gd", OR)
    patch("room.gd", RM)
    patch("main.gd", MN, crlf=True)
    patch("rooms.gd", RS)
    patch("level.gd", LV)
    patch("oil/shaders/paint_card.gdshader", PC)
    patch("art_cache.gd", AC)
    patch("oil/shaders/crane_figure.gdshader", CF)
    patch("selftest.gd", ST)
