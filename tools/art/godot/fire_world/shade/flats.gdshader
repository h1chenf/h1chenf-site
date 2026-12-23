// 裂地：一条条立着的地、一堆堆碎石，全拼在一张图上，从远到近叠着画。a 是盖住几成；图里发红的地方跟着火苗一亮一暗。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec4 t = texture(tex, UV, -0.5);
	float hot = smoothstep(0.03, 0.30, t.r - 1.3 * t.b);
	float beat = wave(vec2(wp.x * 1.1 + wp.z * 3.0, TIME * 0.9)) * 0.7 + wave(vec2(wp.x * 5.0, TIME * 3.1 + wp.z)) * 0.3;
	ALBEDO = to_screen(t.rgb * (1.0 + hot * (beat - 0.42) * 0.65) * pow(dim, 1.0 / 2.2) + speck(FRAGCOORD.xy) / 255.0);
	ALPHA = t.a;
}
