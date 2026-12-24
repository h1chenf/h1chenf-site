// 灯罩：薄薄一层，越靠边越看得见。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
const vec3 GLOW = vec3(0.30, 0.18, 0.078); // 线性

void fragment() {
	float a = mix(0.03, 0.60, 1.0 - pow(clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 0.6));
	ALBEDO = color_out(GLOW, OUTPUT_IS_SRGB);
	ALPHA = see_through(GLOW, a, 0.010, OUTPUT_IS_SRGB);
}
