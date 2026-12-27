extends "res://rooms/twolook/loom_two.gd"
## 裁缝的戏台，一道光：台上是暗的，一道光从破了的顶上斜着落到台中间，要看的都在那一处。


func _init() -> void:
	super()
	title = "裁缝的戏台（一道光）"
	home_dir = "res://rooms/loom_lamp/art/"
	look = {
		"shaft": 1.0, "beam": 0.255, "pool": 0.60, "shaft_mirror": 0.10,
		"ink": Vector3(0.036, 0.040, 0.050), "mirror": 1.4, "shine": 0.85, "amb": Vector3(0.0075, 0.0095, 0.0125),
		"mist": Vector3(0.350, 0.370, 0.400), "mist_far": 0.42, "mist_near": 0.70, "mist_sides": 0.0,
		"air": Vector3(0.044, 0.050, 0.060), "gone": 1.25, "behind": Vector3(0.0035, 0.0042, 0.0055),
		"cloth": {"dark": Vector3(0.0052, 0.0064, 0.0084), "through": Vector3(0.020, 0.026, 0.034), "skim": Vector3(0.010, 0.013, 0.017), "catch_": 0.62},
		"metal": {"dark": Vector3(0.0034, 0.0040, 0.0050), "skim": Vector3(0.014, 0.018, 0.024), "catch_": 0.34},
		"her": {"dark": Vector3(0.0125, 0.0150, 0.0190), "pale_col": Vector3(0.039, 0.044, 0.051), "skim": Vector3(0.018, 0.023, 0.030), "catch_": 0.85, "shade": Vector3(0.060, 0.066, 0.078)},
		"lines": 0.012, "drain": 0.0, "punch": 0.0, "corners": 0.28, "grain": 0.022,
	}
