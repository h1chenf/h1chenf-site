extends "res://rooms/twolook/town_two.gd"
## 开局小镇，一道光：底子是暗的，只有一处亮，要看的东西都在那一处。


func _init() -> void:
	super()
	title = "开局小镇（一道光）"
	home_dir = "res://rooms/town_lamp/art/"
	look = {
		"ink": Vector3(0.036, 0.040, 0.050), "mirror": 0.95, "shine": 0.85, "streak": 0.30, "sky_band": Vector2(-8.0, 12.0),
		"lamp_col": Vector3(1.0, 0.87, 0.68), "hot": Vector3(1.0, 0.96, 0.84), "breath": 0.10, "halo": 0.27, "core": 1.0,
		"mist": Vector3(0.305, 0.335, 0.375), "mist_dense": 0.37,
		"valley_dense": 0.40, "valley_low": Vector3(0.12, 0.14, 0.165), "valley_high": Vector3(0.24, 0.275, 0.32),
		"rain": 0.035, "rain_col": Vector3(0.42, 0.48, 0.55), "rain_lamp": 0.55, "cast": 1.0, "drain": 0.0, "punch": 0.0, "corners": 0.28, "grain": 0.022,
	}
