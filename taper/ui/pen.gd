extends Control
## 屏幕上写字画条的底子：一份字体，几个小工具。字号按 1080p 写，窗口大小变了自己跟着变。

const PAPER: Color = Color(0.86, 0.87, 0.86)
const DIM: Color = Color(0.60, 0.63, 0.65)
const PLATE: Color = Color(0.05, 0.055, 0.065, 0.80)
## 写在黑里的字底下垫的一圈黑，从外往里 [几成字号宽, 多实]。脚底下那条黑要是水、是湿石头，映着天的地方会亮，字也看得清；真在黑里看不出来。
const RIM: Array[Vector2] = [Vector2(0.44, 0.16), Vector2(0.28, 0.28), Vector2(0.16, 0.40)]

static var _font: Font


static func font() -> Font:
	if _font == null:
		var f: SystemFont = SystemFont.new()
		f.font_names = PackedStringArray(["Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Zen Hei", "SimHei"])
		_font = f
	return _font


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func wide(s: String, px: int) -> float:
	return font().get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x


## 写一行（at = 左上角），返回写到哪儿了。亮的字底下垫一圈暗边，后面是亮的雾也看得清。
func write(at: Vector2, s: String, px: int, c: Color = PAPER) -> float:
	if c.v > 0.5:
		draw_string_outline(font(), at + Vector2(0.0, font().get_ascent(px)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, maxi(4, px / 4), Color(PLATE, 0.45))
	draw_string(font(), at + Vector2(0.0, font().get_ascent(px)), s, HORIZONTAL_ALIGNMENT_LEFT, -1, px, c)
	return at.x + wide(s, px)
