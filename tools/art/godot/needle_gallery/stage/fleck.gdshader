// 风里卷着的蜡屑。UV = (自己中心的 X, 随机数)。顺着风飘一段，两头淡出，再从头来。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform float wind = 1.0;
const vec3 WAY = vec3(-0.8, -0.12, -0.55);
const float LONG = 9.0; // 飘多远
varying float show;

void vertex() {
	float s = fract(TIME * wind * (0.35 + 0.25 * UV.y) + UV.y * 7.0 + UV.x * 0.13);
	VERTEX += WAY * (s - 0.5) * LONG;
	show = smoothstep(0.0, 0.2, s) * smoothstep(1.0, 0.8, s);
}

void fragment() {
	ALBEDO = color_out(mix(vec3(0.80, 0.81, 0.83), fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
	ALPHA = show;
}
