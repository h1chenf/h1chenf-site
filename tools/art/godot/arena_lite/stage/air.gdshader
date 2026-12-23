// 雾片：顶点色存浓淡，自己也按远近混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
uniform vec3 col = vec3(0.1595, 0.1801, 0.2233); // 线性
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495);
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float behind = 0.025; // 身后常见的底色有多亮
uniform float flicker = 0.0; // 每一块自己忽明忽暗多少（烛火外头那圈晕用）

void fragment() {
	vec3 c = mix(col, fog, haze(length(VERTEX), fog_start, fog_half)) * dim;
	float a = clamp(COLOR.r / 0.6 * (1.0 + flicker * waver(UV.x, TIME)), 0.0, 1.0);
	ALBEDO = color_out(c, OUTPUT_IS_SRGB);
	ALPHA = see_through(c, a, behind * dim, OUTPUT_IS_SRGB);
}
