extends RefCounted
## 图标：工程里写的那几个文件都在，任务栏、桌面要的大小一张不缺，最小那张上火也看得见。

func run(t: Node) -> void:
	var at: String = ProjectSettings.get_setting("application/config/icon")
	var big: Image = Image.load_from_file(ProjectSettings.globalize_path(at))
	t.ok(big != null and big.get_size() == Vector2i(256, 256), "窗口的图标，256 见方", at)
	var bar: Dictionary[int, Color] = _read(ProjectSettings.get_setting("application/config/windows_native_icon"))
	t.ok(bar.keys() == [16, 20, 24, 32, 40, 48, 64], "Windows 的窗口、任务栏用的，最大到 64", bar.keys())
	var exe: Dictionary[int, Color] = _read("res://icon.ico")
	t.ok(exe.keys() == [16, 20, 24, 32, 40, 48, 64, 128, 256], "双击的那个文件用的，从 16 到 256", exe.keys())
	t.ok(exe.values().all(func(c: Color) -> bool: return c.r > 0.9 and c.r - c.b > 0.1), "每一张上火都是亮的、黄的", exe)


## 图标文件里有哪几张：多大 → 火苗上最亮那一点什么颜色。每张是没压过的，一点四个数：蓝、绿、红、透不透。
func _read(path: String) -> Dictionary[int, Color]:
	var out: Dictionary[int, Color] = {}
	var f: FileAccess = FileAccess.open(path, FileAccess.READ)
	if f == null or f.get_16() != 0 or f.get_16() != 1:
		return out
	var many: int = f.get_16()
	for i: int in many:
		f.seek(6 + i * 16)
		var n: int = f.get_8()
		n = 256 if n == 0 else n
		f.seek(6 + i * 16 + 12)
		f.seek(f.get_32() + 40)
		var dots: PackedByteArray = f.get_buffer(n * n * 4)
		var best: Color = Color.BLACK
		for y: int in range(int(n * 0.5), int(n * 0.85)):               # 从下往上存的，针眼在上半截
			for x: int in [n / 2 - 1, n / 2]:                           # 小的那几张，针站在正中偏左的那一格上
				var k: int = (y * n + x) * 4
				var c: Color = Color8(dots[k + 2], dots[k + 1], dots[k])
				best = c if c.r > best.r else best
		out[n] = best
	return out
