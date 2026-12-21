"""云端自查用（不进交付物）：给 <工程>/selftest.gd 加一个截图器，自检跑的时候每条刀痕截两帧（约 50ms 和 120ms）。
   python3 add_recorder.py <工程目录> <输出目录>"""
import sys
d, out = sys.argv[1], sys.argv[2]
p = d + "/selftest.gd"
raw = open(p, "rb").read()
bom = raw.startswith(b"\xef\xbb\xbf")
s = raw.decode("utf-8-sig")
crlf = "\r\n" in s
s = s.replace("\r\n", "\n")
anchor = "## 12-17 刀谱九招每一步开头"
assert s.count(anchor) == 1
rec = '''var _rec_busy: bool = false
var _rec_done: Dictionary = {}


func _process(_d: float) -> void:
	var p: CharacterBody2D = main.player
	if p == null or p.wakes.is_empty() or _rec_busy:
		return
	var w: Dictionary = p.wakes[p.wakes.size() - 1]
	var id: int = int(w["id"])
	var stage: int = int(_rec_done.get(id, 0))
	var age: float = float(w["age"])
	if not ((stage == 0 and age >= 0.045) or (stage == 1 and age >= 0.115)):
		return
	_rec_done[id] = stage + 1
	_rec_busy = true
	var oil: bool = main.room_id == "canting"
	var c: Vector2 = main.room.oil._w2s(w["pos"]) if oil else Vector2(w["pos"]) + main.world.position
	var key: String = "%02d_%04d_%s_%d_%03d_f%d_x%d_y%d" % [_step, id, String(w["move"]), stage, int(round(age * 1000.0)), int(w["face"]), int(c.x), int(c.y)]
	await RenderingServer.frame_post_draw
	var img: Image = main.get_viewport().get_texture().get_image()
	if oil:
		var r: Rect2i = Rect2i(int(c.x) - 560, int(c.y) - 600, 1120, 720).intersection(Rect2i(0, 0, img.get_width(), img.get_height()))
		if r.size.x > 200 and r.size.y > 200:
			img = img.get_region(r)
	DirAccess.make_dir_recursive_absolute("OUT")
	img.save_png("OUT/%s.png" % key)
	_rec_busy = false


'''.replace("OUT", out)
s = s.replace(anchor, rec + anchor)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write((b"\xef\xbb\xbf" if bom else b"") + s.encode("utf-8"))
print("recorder added")
