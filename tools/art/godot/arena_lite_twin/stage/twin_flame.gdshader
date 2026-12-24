// 白蜡双拱大殿的烛火：火心发白，边上淡金。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "color.gdshaderinc"
const vec3 HEART = vec3(2.6, 2.571, 2.455); // 线性
const vec3 EDGE = vec3(2.512, 1.987, 1.277);

void fragment() {
	float w = 1.0 - pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.72);
	ALBEDO = color_out(mix(HEART, EDGE, w), OUTPUT_IS_SRGB);
}
