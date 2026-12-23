// 贴着地飘的薄烟：几层竖着的片子，站在人身后，黑主角走在黑地上才看得出来。天边那堆大火底下，烟被照得暖一点、亮一点。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_enable;        // 红：浓淡，绿：亮暗
uniform vec3 col = vec3(0.078, 0.071, 0.065);
uniform vec3 warm = vec3(0.070, 0.044, 0.018);      // 大火底下多出来的那点光
uniform float at = 0.488;           // 大火在图上的左右
uniform float most = 0.50;          // 最浓盖掉几成
varying vec3 wp;
varying float tall;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; tall = UV.x; }
void fragment() {
	float k = wp.z * 0.37, x = (on_sky(SCREEN_UV).x - at) / 0.16;
	vec2 a = texture(tex, vec2(wp.x / 17.0 + k + TIME * 0.007, -wp.y / 7.0 + k * 1.7 + TIME * 0.004)).rg;
	vec2 b = texture(tex, vec2(wp.x / 7.5 + k * 2.3 - TIME * 0.009, -wp.y / 3.6 + k + TIME * 0.010)).rg;
	float n = a.r * 0.65 + b.r * 0.35, h = max(wp.y, 0.0) / tall;
	ALBEDO = show((col + warm * exp(-x * x)) * mix(0.55, 1.45, a.g * 0.6 + b.g * 0.4), FRAGCOORD.xy);
	ALPHA = most * smoothstep(0.22, 0.80, n + 0.20 - h * 0.7) * smoothstep(1.0, 0.45, h) * smoothstep(-0.12, 0.30, wp.y);
}
