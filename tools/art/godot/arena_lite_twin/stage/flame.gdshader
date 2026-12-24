// 灯芯上的火：正中亮，往边上转红。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "color.gdshaderinc"

void fragment() {
	float w = 1.0 - pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.6);
	ALBEDO = color_out(mix(vec3(1.0, 0.80, 0.36), vec3(1.0, 0.34, 0.05), w), OUTPUT_IS_SRGB);
}
