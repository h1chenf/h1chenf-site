shader_type canvas_item;
render_mode unshaded;
// 白蜡纸。最亮只到八成多，不是一块白光。
#include "res://ui/map/sheet.gdshaderinc"

void fragment() {
	float y = sheet(UV) * 0.988 + 0.012;
	COLOR = vec4(vec3(y + grain(UV, y, 0.015)), 1.0);
}
