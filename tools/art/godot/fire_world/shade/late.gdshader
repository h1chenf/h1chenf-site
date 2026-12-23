// 和 baked 一样，只是离得远时看不见，走近了才从雾里显出来（路旁后来的石柱）。
shader_type spatial;
render_mode unshaded, depth_draw_always, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fire_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform float gain = 1.0;
uniform vec2 come = vec2(90.0, 60.0);          // 几米开外看不见、几米以内看得清
uniform float gloss = 0.0;          // 天边那团光在石面上反多亮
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
	float q = fire > 0.0 ? texture(fire_tex, UV).r * 1.6 * fire : t.a * fire_a;
	float beat = 0.88 + 0.12 * sin(TIME * 1.7 + wp.x * 1.3 + wp.z * 0.9) * sin(TIME * 0.61 + wp.z * 0.4);
	c += blaze(q * beat);
	ALPHA = smoothstep(come.x, come.y, length(CAMERA_POSITION_WORLD - wp));
	ALBEDO = show(airy(c, SCREEN_UV, length(CAMERA_POSITION_WORLD - wp), wp.y), FRAGCOORD.xy);
}
