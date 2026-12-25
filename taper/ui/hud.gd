extends "res://ui/pen.gd"
## 屏幕左下角：现在是哪一档、哪一版，按什么能换。练功房开着的时候只留第一行。

var main: Node3D


func _draw() -> void:
	var h: float = size.y
	var x: float = 48.0
	var y: float = h - (92.0 if main.lab.on else 196.0)
	var s: Dictionary = main.cam.SIZES[main.cam.size_index]
	for part: Array in [["人的大小：", s.name, "F1"], ["动作：", main.every_name(), "F2"],
			[main.hero.moves.title(main.hero.last_move) + "：", main.version_name(), "R"]]:
		x = write(Vector2(x, y), part[0], 28, DIM)
		x = write(Vector2(x, y), part[1], 28)
		x = write(Vector2(x + 8.0, y + 6.0), part[2], 20, DIM) + 44.0
	if main.lab.on:
		return
	y += 48.0
	write(Vector2(48.0, y), "A D 走，连按两下跑　空格 跳　J 砍　W+J　S+J　跑着 J　空中 J J　空中 S+J　K 闪　L 架　E 让木桩抡一下", 21, DIM)
	write(Vector2(48.0, y + 32.0), "U 缠丝　I 翻鹞　O 穿针　H 回风　N 裂碑　M 一闪　Y 飞梭　G 剪烛　P 回针　B 摇烛", 21, DIM)
	write(Vector2(48.0, y + 64.0), "F3 记下你挑的　Tab 练功房（慢放、一格一格走）　Z 摆回原位　F11 全屏　Esc 菜单和退出", 21, DIM)
