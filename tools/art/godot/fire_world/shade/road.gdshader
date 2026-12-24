// 长路的路面、路沿、沿外的尖石：用户图上的石头，接成循环铺在路上。同一块石头离得越远越亮几倍，查 gain_tex（横：车道，竖：远近取对数）。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D gain_tex : filter_linear, repeat_disable;
uniform vec2 reach = vec2(10.5, 3000.0);      // gain_tex 从几米到几米
uniform int kind = 0;                         // 0 路面，1 路沿的斜面，2 立着的尖石
uniform float path = 0.0;                     // 路中间磨亮的那一道，黑主角走在上头才看得见
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 v = CAMERA_POSITION_WORLD - wp;
	vec4 t = texture(tex, UV, kind == 2 ? -0.5 : -0.3 + 2.0 * smoothstep(30.0, 120.0, v.z));
	if (kind == 1) { t.a = max(t.a, 1.0 - smoothstep(0.25, 0.40, UV.x)); }          // 靠路那头总是实的，免得跟路面之间漏一条缝
	vec3 g = texture(gain_tex, vec2(kind == 0 ? UV.x : 0.5, log(max(v.z, reach.x) / reach.x) / log(reach.y / reach.x))).rgb;
	float hot = smoothstep(0.10, 0.45, t.r - 1.2 * t.b);
	float beat = wave(vec2(wp.z * 1.3 + wp.x * 3.0, TIME * 0.8)) * 0.7 + wave(vec2(wp.z * 6.0, TIME * 2.7 + wp.x)) * 0.3;
	vec3 s = t.rgb * mix(g * g * 8.0, vec3(1.0), hot * 0.8);          // 火不跟着远近变亮，石头才变
	float m = max(s.r, max(s.g, s.b));
	s *= m > 0.8 ? (1.0 - 0.2 * exp((0.8 - m) / 0.2)) / m : 1.0;
	vec3 c = lin(s * (1.0 + hot * (beat - 0.42) * 0.6));
	if (path > 0.0) {
		float k = dot(t.rgb, vec3(0.33)) / 0.075;
		c += vec3(1.0, 0.92, 0.82) * path * clamp(0.35 + 0.65 * k * k, 0.0, 2.5) * exp(-wp.x * wp.x / 2.4 - max(v.z - 13.0, 0.0) / 26.0);
	}
	ALBEDO = show(c, FRAGCOORD.xy);
	ALPHA = t.a;
	if (kind == 1) {          // 斜面离远了压成一片毛边：外头那半淡掉，让立着的尖石来
		ALPHA *= (1.0 - smoothstep(0.80, 0.95, UV.x)) * (1.0 - smoothstep(0.42, 0.60, UV.x) * smoothstep(18.0, 34.0, v.z));
	}
}
