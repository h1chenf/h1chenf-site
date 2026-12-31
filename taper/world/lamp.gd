extends MeshInstance3D
## 一盏能点的油灯：外头的光晕是自己，灯笼那几个面在地图的网格里，跟着一起亮。没点的时候没有光晕，灯笼是冷的。
## world.gd 照 lamps.gd 那张表摆；点没点由 main 照存档说。

const LIGHT: float = 27.0            ## 点着用几格
const SWAY: float = 72.0             ## 晃一下用几格
const GASP: float = 26.0             ## 点不着：窜一下又灭，用几格

var id: String = ""
var at: Vector3                      ## 灯笼正中，地图上的位置
var lit: bool = false
var _ink: ShaderMaterial             # 灯笼在的那块网格的料子
var _glow: ShaderMaterial            # 光晕的料子，空的 = 这间房里不画光晕
var _on: float = 0.0                 # 0 没点、1 点着
var _sway: float = SWAY
var _gasp: float = GASP


func setup(name_: String, where: Vector3, ink: ShaderMaterial, glow: ShaderMaterial) -> void:
	id = name_
	at = where
	_ink = ink
	_glow = glow
	add_to_group("lamp")
	_show()


## 换进这间房的时候：点过的一上来就亮着。
func be(on: bool) -> void:
	lit = on
	_on = float(on)
	_show()


## 他点灯、歇脚，或者在这儿醒来：没亮的亮起来，亮着的火晃一下。
func touch() -> void:
	if lit:
		_sway = 0.0
	lit = true


## 正打着，歇不了：没点的窜一下又灭，点着的晃一下。
func refuse() -> void:
	if lit:
		_sway = 0.0
	else:
		_gasp = 0.0


func step() -> void:
	if _sway >= SWAY and _gasp >= GASP and _on == float(lit):
		return
	_on = move_toward(_on, float(lit), 1.0 / LIGHT)
	_sway = minf(_sway + 1.0, SWAY)
	_gasp = minf(_gasp + 1.0, GASP)
	_show()


## 这会儿多亮，0 到 1。
func power() -> float:
	var s: float = _sway / 60.0
	return maxf(_on * (1.0 - (0.55 * exp(-s * 4.0) * absf(cos(s * 11.0)) if _sway < SWAY else 0.0)), 0.45 * sin(PI * _gasp / GASP) if _gasp < GASP else 0.0)


func _show() -> void:
	_ink.set_shader_parameter("lamp_on", power())
	visible = _glow != null and power() > 0.0
	if _glow != null:
		_glow.set_shader_parameter("power", power())
