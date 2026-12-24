"""把裁缝接进游戏工程：在别人也在改的几个脚本里按“锚点”插几行，不整份覆盖。

用法：patch_game.py 工程目录 [--test]
  不带 --test  改 player.gd（投技抓人、封能力），room.gd、rooms.gd（房间可以指定自己的油画场地、自己的图清单），art_cache.gd（认得 boss/ 里的图）
  --test       再加一个云端试打用的房间（借残亭那一屏），不给用户装
重复跑没事：已经插过的跳过。找不到锚点就停下来报错，不乱改。
"""

import shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "game"
MARK = "12-22 裁缝"

PLAYER = [
    (
        "var _early: bool = false ",
        "before",
        'var sealed: String = ""                     # 12-22 裁缝剪断了腕上哪根线：dodge 影穿 / parry 架刀 / skill 技能；空 = 没有\n',
    ),
    (
        "func do_dodge(again: bool = false) -> void:\n",
        "after",
        '	if _cut_off("dodge", again):                # 12-22 裁缝\n		return\n',
    ),
    (
        "func do_parry(again: bool = false) -> void:\n",
        "after",
        '	if _cut_off("parry", again):                # 12-22 裁缝\n		return\n',
    ),
    (
        "	if _in_recovery() and _axis() != 0.0:\n		_end_move()                         # 12-18 收招那几帧按方向：直接走开\n",
        "before",
        '	if skills.want != "" and _cut_off("skill", false):      # 12-22 裁缝\n		skills.want = ""\n',
    ),
    (
        "			var from_front: bool = (src_x - position.x) * float(facing) > 0.0\n",
        "before",
        '			if bool(a.get("grab", false)):          # 12-22 裁缝的投技：架不住，碰到手就被请走\n'
        "				if _invuln <= 0.0:\n"
        "					e.on_grab(self)\n"
        "				continue\n",
    ),
    (
        "	crit_ready = false\n	_stop = 0.0\n",
        "before",
        '	sealed = ""                                 # 12-22 裁缝\n',
    ),
]

PLAYER_END = """

# ---------------- 12-22 裁缝（boss/tailor）：被请住、被剪断一项能力 ----------------

## 这一项被她剪断了：按了没反应，腕上的断线头抖一下。
func _cut_off(what: String, again: bool) -> bool:
	if sealed != what:
		return false
	if not again and not _dead and not control_locked:
		_burst(position + Vector2(float(facing) * 6.0, -30.0), Palette.c("ink_player"), 4, 30.0)
	return true


## 她碰到手了：自己动不了，由她摆位置，直到 let_go。
func held_by(by: Node) -> void:
	_hit_by = by                               # 剪下去的时候，“是谁打的”要认她，不能还记着上一局那个
	control_locked = true
	_end_move()
	_leave_loco()
	loco.ask = 0
	_dodge_t = -1.0
	_parry_t = -1.0
	_dodge_buf = 0.0
	_parry_buf = 0.0
	velocity = Vector2.ZERO
	actor.play("hurt", true)
	actor.frozen_pose = 1


func held_at(at: Vector2, face: int) -> void:
	position = position.lerp(at, 0.3)
	_set_facing(face)


func let_go(dmg: int, from_x: float) -> void:
	control_locked = false
	actor.frozen_pose = -1
	take_damage(dmg, from_x)


## 一口气抡过来的几刀，头一刀架住了，后面几刀接着磕在刀上：火星，人往后蹭半步，不掉血。
func clash(e: Node) -> void:
	_push_v = -float(facing) * PARRY_PUSH[0] * 0.7
	_parry_pose = 0.16
	_flash_t = 0.12
	var at: Vector2 = Vector2(position.x + float(facing) * 12.0, position.y - randf_range(28.0, 44.0))
	_burst(at, Palette.c("vfx_parry_gold"), 7, 85.0)
	if Feel.on:
		Strike.parried(self, e, at)
		_stop = minf(_stop, 0.05)
"""

ROOM = [
    (
        "		oil = OilRoom.new()\n",
        "replace",
        '		oil = (load(str(def["oil_script"])) as GDScript).new() if def.has("oil_script") else OilRoom.new()      # 12-22 裁缝：场地可以自己指定\n',
    ),
]

ROOMS = [
    (
        "		return OilRoom.art_list()\n",
        "replace",
        '		return (load(str(d["oil_script"])) as GDScript).call("art_list") if d.has("oil_script") else OilRoom.art_list()      # 12-22 裁缝：场地自己报要用哪些图\n',
    ),
]

CACHE = [
    (
        'const DIRS: PackedStringArray = ["oil/", "acts/", "loco/", "hero/"]',
        "replace",
        'const DIRS: PackedStringArray = ["oil/", "acts/", "loco/", "hero/", "boss/"]',
    ),
    (
        '	return n.begins_with("oil/art/painted/") or n.begins_with("oil/art/brush")\n',
        "replace",
        '	return n.begins_with("oil/art/painted/") or n.begins_with("oil/art/brush") or n.begins_with("boss/")      # 12-22 裁缝的贴图贴在 3D 身子上，也是缩小着看\n',
    ),
]

ROOMS_TEST = [
    (
        '	"canting": {\n',
        "before",
        '	"tailor_test": {                             # 12-22 裁缝：云端试打用，不给用户装\n'
        '		"name": "试打裁缝", "x0": 4762.0, "x1": 5283.0, "cap_x": 5040.0,\n'
        '		"cam_min": 4700.0, "cam_max": 4700.0, "cam_y": [30.0], "layers": [], "strips": false, "exits": [], "want": [],\n'
        '		"oil": true, "oil_x0": 4700.0, "oil_script": "res://boss/tailor/stage/tailor_stage.gd",\n'
        "	},\n",
    ),
]

MAIN_TEST = [
    (
        '	var oi: int = args.find("--oiltest")',
        "before",
        '	if args.has("--tailor"):                    # 12-22 裁缝：云端试打（zz_test/tailor_test.gd）\n'
        '		var tt: Node = load("res://zz_test/tailor_test.gd").new()\n'
        "		tt.main = self\n"
        "		add_child(tt)\n",
    ),
]


def patch(p, edits, end=""):
    s = p.read_text(encoding="utf-8")
    if MARK in s:
        print("已经接过", p.name)
        return
    for a, how, b in edits:
        if s.count(a) != 1:
            sys.exit(f"{p.name}：锚点出现 {s.count(a)} 次，要正好 1 次，没改。\n{a}")
        s = s.replace(a, {"before": b + a, "after": a + b, "replace": b}[how])
    p.write_text(s + end, encoding="utf-8")
    print("改好", p.name)


def main():
    P = Path(sys.argv[1])
    patch(P / "player.gd", PLAYER, PLAYER_END)
    patch(P / "room.gd", ROOM)
    patch(P / "rooms.gd", ROOMS + (ROOMS_TEST if "--test" in sys.argv else []))
    patch(P / "art_cache.gd", CACHE)
    shutil.copytree(HERE / "boss", P / "boss", dirs_exist_ok=True)
    if "--test" in sys.argv:
        patch(P / "main.gd", MAIN_TEST)
        shutil.copytree(HERE / "zz_test", P / "zz_test", dirs_exist_ok=True)
        t = (P / "rooms/canting.tscn").read_text(encoding="utf-8")
        (P / "rooms/tailor_test.tscn").write_text(t.replace("canting", "tailor_test"), encoding="utf-8")


main()
