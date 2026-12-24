// 石柱在灰海里的倒影：同一张画面翻到水下，糊一点、晃一点，越往下越淡。画在海上头、路底下，不查远近。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, fog_disabled, blend_mix;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform float sea = 0.0;
uniform float most = 0.5;           // 最浓几成
uniform float fade = 9.0;           // 离水面几米以上淡掉
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float down = max(sea - wp.y, 0.0);
	vec2 u = UV + vec2((wave(vec2(wp.y * 5.0, TIME * 0.5 + wp.x)) - 0.5) * 0.02 * smoothstep(0.0, 2.0, down), 0.0);
	vec4 t = textureLod(tex, u, 1.5 + min(down, 3.0) * 0.7);
	ALBEDO = to_screen(t.rgb * 0.5 * pow(dim, 1.0 / 2.2));
	ALPHA = t.a * most * exp(-down / fade);
}
