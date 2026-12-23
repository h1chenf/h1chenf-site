// 裂地远处：一道道压平的黑石头，低处反一点天边的火光。火那一柱的倒影总在画面同一处（火在天边，人横着走它不动）。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 30.0;
uniform vec3 base = vec3(0.006);
uniform float shine = 0.35;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 u = vec2(wp.x, -wp.z);
	float d = length(CAMERA_POSITION_WORLD - wp);
	vec4 a = texture(tex, u / vec2(tile * 1.7, tile * 1.1)), b = texture(tex, u / vec2(tile * 5.0, tile * 7.0) + 0.3);
	float wet = smoothstep(0.52, 0.72, a.g * 0.55 + b.g * 0.45);
	float streak = smoothstep(0.35, 0.85, a.b * 0.6 + b.b * 0.5);
	vec3 c = base * (0.55 + 1.1 * streak) + haze_at(SCREEN_UV) * shine * (0.10 * streak + 0.75 * wet);
	float off = (SCREEN_UV.x - 0.488) / 0.05;
	c += vec3(1.0, 0.62, 0.28) * 0.30 * exp(-off * off) * smoothstep(0.35, 0.75, streak * 0.7 + a.r);
	ALBEDO = show(airy(c, SCREEN_UV, d, 0.0), FRAGCOORD.xy);
}
