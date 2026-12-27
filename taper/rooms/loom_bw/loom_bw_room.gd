extends "res://rooms/twolook/loom_two.gd"
## 裁缝的戏台，黑白片：整屏没有颜色，只有黑、白、灰。拱窗外头是白的，人是黑影。


func _init() -> void:
	super()
	title = "裁缝的戏台（黑白片）"
	home_dir = "res://rooms/loom_bw/art/"
	look = {
		"shaft": 0.0, "beam": 0.0, "pool": 0.0, "shaft_mirror": 0.0,
		"ink": Vector3(0.052, 0.052, 0.052), "mirror": 1.5, "shine": 0.95, "amb": Vector3(0.030, 0.030, 0.030),
		"mist": Vector3(0.74, 0.74, 0.74), "mist_far": 0.70, "mist_near": 0.40, "mist_sides": 0.0,
		"air": Vector3(0.50, 0.50, 0.50), "gone": 1.0, "behind": Vector3(0.009, 0.009, 0.009),
		"cloth": {"dark": Vector3(0.012, 0.012, 0.012), "through": Vector3(0.20, 0.20, 0.20), "skim": Vector3(0.05, 0.05, 0.05), "catch_": 0.0},
		"metal": {"dark": Vector3(0.0065, 0.0065, 0.0065), "skim": Vector3(0.10, 0.10, 0.10), "catch_": 0.0},
		"her": {"dark": Vector3(0.015, 0.015, 0.015), "pale_col": Vector3(0.070, 0.070, 0.070), "skim": Vector3(0.035, 0.035, 0.035), "catch_": 0.0, "shade": Vector3(0.085, 0.085, 0.085)},
		"lines": 0.0, "drain": 1.0, "punch": 0.15, "corners": 0.42, "grain": 0.022,
	}
