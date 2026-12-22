#!/usr/bin/env python3
"""把“透明刀痕”（空间波动的刀路，不是白光）打进已经装了九招的可玩工程。

    python3 patch_wake.py <工程目录>

改 player.gd（出刀那一帧记一道刀痕）、oil/oil_room.gd（残亭里也画）、selftest.gd（加检查）、怎么玩.txt。
新文件 blade_wake.gd、shaders/blade_wake.gdshader 和带 wake 的 hero/hero_sprites.json 另外拷（见 README）。
每一处都按原文精确匹配，对不上就停，不会改出半截。换行符、BOM 照原文件的来。
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])


def load(rel):
    raw = (root / rel).read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    txt = raw.decode("utf-8-sig")
    crlf = "\r\n" in txt
    return txt.replace("\r\n", "\n"), bom, crlf


def save(rel, txt, bom, crlf):
    if crlf:
        txt = txt.replace("\n", "\r\n")
    (root / rel).write_bytes((b"\xef\xbb\xbf" if bom else b"") + txt.encode("utf-8"))


def sub(txt, old, new, rel):
    if txt.count(old) != 1:
        sys.exit("%s：这一段应该正好出现一次，实际 %d 次：\n%s" % (rel, txt.count(old), old))
    return txt.replace(old, new)


# ---------------------------------------------------------------- player.gd
rel = "player.gd"
s, bom, crlf = load(rel)
if "wakes" in s:
    sys.exit("player.gd 里已经有刀痕了，不重复打")
s = sub(s, '''const Palette: GDScript = preload("res://palette.gd")
''', '''const Palette: GDScript = preload("res://palette.gd")
const BladeWake: GDScript = preload("res://blade_wake.gd")
''', rel)
s = sub(s, '''var _fx_node: Node2D
''', '''var _fx_node: Node2D
## 刀痕（12-17）：挥刀不出白光，出刀那一帧在刀扫过的地方留一道透明的波动（blade_wake.gd 照这张表画）。
## 每条 {id, move, frame, pos 像素世界里的位置（= 主角的 position，不是屏幕位置：镜头会动）, face, age 秒, gain 强弱, ribbons 帧表里的 wake, follow}
var wakes: Array[Dictionary] = []
@export var wake_keep: float = 0.6          ## 一道刀痕在表里留多久（秒，游戏时间）；要比 blade_wake 的 sweep + life 长
@export var wake_crit: float = 1.4          ## 暴击 / 架刀反击那一刀的刀痕强多少倍
var wake_view: Node2D                       # 像素房间里画刀痕的那一层
var wake_count: int = 0                     # 一共出过几道刀痕（自检用）
''', rel)
s = sub(s, '''	_fx_node.draw.connect(_draw_fx)
	hp = MAX_HP[stage]
''', '''	_fx_node.draw.connect(_draw_fx)
	# 刀痕画在像素世界里（留在出刀的地方，不跟着主角走）：盖在敌人和背景上面、主角下面，主角自己不被折
	wake_view = BladeWake.new()
	wake_view.player = self
	wake_view.pixel = true
	wake_view.z_index = z_index
	_mount_wake_view.call_deferred()
	hp = MAX_HP[stage]
''', rel)
s = sub(s, '''	# 刀光这次不做（12-17 制作人：后面他自己做）。颜色先照旧设好，以后接刀光时直接能用
	actor.set_slash_color(Palette.c("vfx_parry_gold") if (crit_ready or mult > 1.0) else Palette.c("vfx_blade_edge"))
	actor.fps_scale = 1.0
	actor.show_frame(move, from_frame)
''', '''	# 不出白刀光（12-17 制作人）：出刀那一帧留一道透明的刀痕，见 _wake_at。颜色照旧设好，哪天要接刀光直接能用
	actor.set_slash_color(Palette.c("vfx_parry_gold") if (crit_ready or mult > 1.0) else Palette.c("vfx_blade_edge"))
	actor.fps_scale = 1.0
	actor.show_frame(move, from_frame)
	_wake_at(from_frame)
''', rel)
s = sub(s, '''		_mv_frame = f
		actor.show_frame(_move, f)
''', '''		_mv_frame = f
		actor.show_frame(_move, f)
		_wake_at(f)
''', rel)
s = sub(s, '''			_mv_frame = 3
			actor.show_frame("duanyue", 3)
''', '''			_mv_frame = 3
			actor.show_frame("duanyue", 3)
			_wake_at(3)
''', rel)
s = sub(s, '''	_check_enemy_attacks()
	_pose(a)
''', '''	_check_enemy_attacks()
	_pose(a)
	_follow_wakes()
''', rel)
s = sub(s, '''	_update_sparks(delta)
	# 受伤后的无敌时间里一明一暗。''', '''	_update_sparks(delta)
	_age_wakes(delta)
	# 受伤后的无敌时间里一明一暗。''', rel)
s = sub(s, '''	crit_ready = false
	_end_move()
	_dash_out = 0.0
''', '''	crit_ready = false
	_end_move()
	wakes.clear()
	_dash_out = 0.0
''', rel)
s = sub(s, '''## 断岳还没到能动的时候（悬停、贯落、落地头 6 个 tick）：这时候影穿也打断不了。
''', '''## 画刀痕的那一层挂在主角旁边、排在主角前面（同一层里先画的在下面）。
func _mount_wake_view() -> void:
	var p: Node = get_parent()
	p.add_child(wake_view)
	p.move_child(wake_view, get_index())


## 这一招放到第 frame 帧：帧表里这一帧有 wake（刀扫过的那片空间）就留一道刀痕。
func _wake_at(frame: int) -> void:
	var a: Dictionary = actor.anims.get(_move, {})
	var table: Dictionary = a.get("wake", {})
	var key: String = str(frame)
	if not table.has(key):
		return
	wake_count += 1
	wakes.append({"id": wake_count, "move": _move, "frame": frame, "pos": position, "face": _mv_face, "age": 0.0,
		"gain": wake_crit if (crit_ready or _move_mult > 1.0) else 1.0, "ribbons": table[key], "follow": true})


## 刀痕按游戏时间变老（顿帧时跟着停住），到时候拿掉。
func _age_wakes(delta: float) -> void:
	var i: int = wakes.size() - 1
	while i >= 0:
		wakes[i]["age"] = float(wakes[i]["age"]) + delta
		if float(wakes[i]["age"]) > wake_keep:
			wakes.remove_at(i)
		i -= 1


## 出刀那一帧人还在往前送，刀痕跟着人走；这一帧一过就留在原地（空气不跟人走）。
func _follow_wakes() -> void:
	for w: Dictionary in wakes:
		if not bool(w["follow"]):
			continue
		if swinging and _move == String(w["move"]) and _mv_frame == int(w["frame"]):
			w["pos"] = position
		else:
			w["follow"] = false


## 断岳还没到能动的时候（悬停、贯落、落地头 6 个 tick）：这时候影穿也打断不了。
''', rel)
save(rel, s, bom, crlf)

# ---------------------------------------------------------------- oil/oil_room.gd
rel = "oil/oil_room.gd"
s, bom, crlf = load(rel)
s = sub(s, '''const CraneView: GDScript = preload("res://oil/crane_view.gd")
''', '''const CraneView: GDScript = preload("res://oil/crane_view.gd")
const BladeWake: GDScript = preload("res://blade_wake.gd")
''', rel)
s = sub(s, '''var sparks: Node2D ''', '''var wake: Node2D                           # 12-17 刀痕：透明的空间波动（blade_wake.gd），照 player.wakes 画
var sparks: Node2D ''', rel)
s = sub(s, '''	root2d.add_child(drop)

	hero = Sprite2D.new()
''', '''	root2d.add_child(drop)

	# 刀痕在主角下面、鹤和远处的雨上面：背后的山、雨丝、鹤被折一下，主角自己不被折
	wake = BladeWake.new()
	wake.pixel = false
	wake.place = _w2s
	wake.amp_px = 1.5
	wake.sheen = 0.05
	root2d.add_child(wake)

	hero = Sprite2D.new()
''', rel)
s = sub(s, '''	drop.visible = fall < 0.98
	sparks.queue_redraw()
''', '''	drop.visible = fall < 0.98
	wake.player = player
	wake.unit = ppm / PX_PER_M
	sparks.queue_redraw()
''', rel)
save(rel, s, bom, crlf)

# ---------------------------------------------------------------- selftest.gd
rel = "selftest.gd"
s, bom, crlf = load(rel)
s = sub(s, '''var _fx_k: int = 0 ''', '''var _wk_moves: Dictionary = {}   # 12-17 刀痕：哪几招的哪一帧留过刀痕（"招/帧" → 几条带子）
var _wk_pix: int = 0             # 像素房间那一层最多同时画过几条
var _wk_oil: int = 0             # 残亭那一层最多同时画过几条
var _wk_pix_in_oil: int = 0      # 人在残亭里时像素那一层画了几条（应该是 0）
var _wk_old: float = 0.0         # 见过的刀痕里最久的一道留了多久（秒）
var _fx_k: int = 0 ''', rel)
s = sub(s, '''		_oil_anims[String(main.room.oil._anim)] = true
	match _step:
''', '''		_oil_anims[String(main.room.oil._anim)] = true
	# 12-17 刀痕：每个物理帧看一眼主角留着哪些刀痕、两层各画了几条（最后一步一起查）
	if p != null and p.wake_view != null:
		for w: Dictionary in p.wakes:
			var ribbons: Array = w["ribbons"]
			_wk_moves["%s/%d" % [String(w["move"]), int(w["frame"])]] = ribbons.size()
			_wk_old = maxf(_wk_old, float(w["age"]))
		if main.room_id == "canting":
			_wk_pix_in_oil = maxi(_wk_pix_in_oil, p.wake_view.live())
			if main.room != null and main.room.oil != null and main.room.oil.wake != null:
				_wk_oil = maxi(_wk_oil, main.room.oil.wake.live())
		else:
			_wk_pix = maxi(_wk_pix, p.wake_view.live())
	match _step:
''', rel)
s = sub(s, '''					_check(_flag and not p.is_on_floor(), "W 不再是跳，空格才是")
''', '''					_check(_flag and not p.is_on_floor(), "W 不再是跳，空格才是")
					# 12-17 刀痕（透明的空间波动，不出白光）
					var want: Array[String] = ["duanshui/1", "nilin/1", "zhezhu/1", "jinghong/1", "chuanlin/1", "lueying/1", "huima/1", "tayun/1", "tayun/4", "duanyue/3"]
					var miss: Array[String] = []
					for k: String in want:
						if not _wk_moves.has(k):
							miss.append(k)
					var slam: int = int(_wk_moves.get("duanyue/3", 0))
					_check(miss.is_empty() and slam == 3, "九招出刀那一帧都留了刀痕（踏云两刀各一道；断岳落地 = 一道弧 + 贴地两圈，共 %d 条）%s" % [slam, "" if miss.is_empty() else "，缺 " + str(miss)])
					_check(_wk_pix > 0 and _wk_pix_in_oil == 0 and p.wake_view.get_parent() == p.get_parent() and p.wake_view.get_index() < p.get_index(),
						"像素房间的刀痕画出来了、画在主角下面；人在残亭时这一层不画（最多同时 %d 条，残亭里 %d 条）" % [_wk_pix, _wk_pix_in_oil])
					_check(_wk_oil > 0, "残亭里砍鹤的刀痕由油画那一层画（最多同时 %d 条）" % _wk_oil)
					_check(_wk_old > 0.3 and _wk_old <= p.wake_keep + 0.05, "刀痕到时间就收掉（最久的一道留了 %.2f 秒，上限 %.1f 秒）" % [_wk_old, p.wake_keep])
''', rel)
save(rel, s, bom, crlf)

# ---------------------------------------------------------------- 怎么玩.txt
rel = "怎么玩.txt"
s, bom, crlf = load(rel)
s = sub(s, '''姿势是验收过的第七版关键姿势；这一版先不带刀光）：''', '''姿势是验收过的第七版关键姿势。
挥刀不出白刀光：出刀那一帧，刀扫过的那片空间像隔着一层水看一样轻轻折一下、荡开、不到半秒消失，是透明的，不加任何颜色）：''', rel)
s = sub(s, '''九招这一版不带刀光（刀光后面单独做）。''', '''九招不出白刀光，刀路用“刀痕”表示：
  刀扫过的那片空间把背后的画面（墙、雨丝、敌人、远山）折一下再荡平，主角自己不被折；暴击和架刀反击那一刀更明显；断岳落地另有贴地往两边荡开的两圈。
  强弱是暂定的，都在 blade_wake.gd 顶上那几个 @export（像素房间）和 oil/oil_room.gd 里 wake.amp_px、wake.sheen 两行（残亭）；把 on 关掉就完全不画。''', rel)
save(rel, s, bom, crlf)
print("刀痕已打进", root)
