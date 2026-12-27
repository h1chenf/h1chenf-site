extends "res://rooms/twolook/town_two.gd"
## 开局小镇，黑白片：整屏没有颜色，只有黑、白、灰。人是黑影，靠身后亮的那一块认出来。


func _init() -> void:
	super()
	title = "开局小镇（黑白片）"
	home_dir = "res://rooms/town_bw/art/"
	look = {
		"ink": Vector3(0.052, 0.052, 0.052), "mirror": 0.95, "shine": 1.15, "streak": 0.05, "sky_band": Vector2(-8.0, 12.0),
		"lamp_col": Vector3(1.0, 1.0, 1.0), "hot": Vector3(1.0, 1.0, 1.0), "breath": 0.0, "halo": 0.012, "core": 0.9,
		"mist": Vector3(0.62, 0.62, 0.62), "mist_dense": 0.22,
		"valley_dense": 0.40, "valley_low": Vector3(0.40, 0.40, 0.40), "valley_high": Vector3(0.74, 0.74, 0.74),
		"rain": 0.15, "rain_col": Vector3(0.80, 0.80, 0.80), "rain_lamp": 0.0, "cast": 0.0, "drain": 1.0, "punch": 0.35, "corners": 0.42, "grain": 0.022,
	}
