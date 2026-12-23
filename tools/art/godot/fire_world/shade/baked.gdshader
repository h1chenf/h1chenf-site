// 光已经画在图里的东西：石路、石柱、石头、桌子。a 通道：多光滑（gloss>0 时）或者火（fire_a>0 时）。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fire_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform float gain = 1.0;
uniform float gloss = 0.0;          // 天边那团光在石面上反多亮
uniform vec4 column = vec4(0.488, 0.045, 0.0, 0.62);      // 天边最大那堆火映在地上的一道：画面上哪儿、多宽、多亮、往下到多低
uniform float path = 0.0;           // 路中间磨亮的那一道：把天边的光拖到人脚下
uniform float fire = 0.0;           // 裂缝里的火多亮（fire_tex 有图时）
uniform float fire_a = 0.0;         // 火存在 a 通道里时用这个
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
uniform vec3 fire_lo = vec3(1.0, 0.42, 0.09);      // 火暗处、亮处的颜色
uniform vec3 fire_hi = vec3(1.0, 0.78, 0.42);
vec3 blaze(float q) { return fire_lo * pow(q, 1.6) * 0.55 + fire_hi * pow(max(q - 0.32, 0.0), 1.4) * 1.9; }
void fragment() {
	vec4 t = texture(tex, UV);
	vec3 c = lin(t.rgb) * gain;
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (gloss > 0.0) { float g = 1.0 - max(dot(n, v), 0.0); c += haze_at(SCREEN_UV) * gloss * t.a * pow(g, 6.0); }
	if (path > 0.0) { float s = v.y / length(v.xz); c += vec3(1.0, 0.93, 0.84) * path * t.a * t.a * (0.50 * exp(-s / 0.09) + 0.85 * exp(-s / 0.80)); }
	if (column.z > 0.0) {
		float down = clamp((SCREEN_UV.y - hy) / column.w, 0.0, 1.0);
		float off = (SCREEN_UV.x - column.x) / (column.y * (1.0 + 1.6 * down));
		c += vec3(1.0, 0.62, 0.28) * column.z * exp(-off * off) * (1.0 - down) * (1.0 - down) * (0.12 + t.a) * smoothstep(0.35, 0.9, wave(vec2(wp.x * 1.3, wp.z * 5.0)) * 0.6 + dot(t.rgb, vec3(1.3)));
	}
	float q = fire > 0.0 ? texture(fire_tex, UV).r * 1.6 * fire : t.a * fire_a;
	float beat = 0.88 + 0.12 * sin(TIME * 1.7 + wp.x * 1.3 + wp.z * 0.9) * sin(TIME * 0.61 + wp.z * 0.4);
	c += blaze(q * beat);
	ALBEDO = show(airy(c, SCREEN_UV, length(CAMERA_POSITION_WORLD - wp), wp.y), FRAGCOORD.xy);
}
