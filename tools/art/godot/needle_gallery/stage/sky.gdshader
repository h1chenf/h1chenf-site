// 天：一张整圈的图贴在 260 米的大球里面。球不跟着镜头走，人往前跑，云会慢慢往后挪一点。
// 别关深度写入：关了引擎会把它当透明的画，盖到线的前头去。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "color.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear, repeat_enable;
varying vec3 way;

void vertex() {
	way = VERTEX;
}

void fragment() {
	vec3 d = normalize(way);
	vec2 at = vec2(0.5 - atan(-d.z, d.x) / TAU, 0.5 - asin(clamp(d.y, -1.0, 1.0)) / PI);
	ALBEDO = color_out(tex_in(textureLod(tex, at, 0.0).rgb, OUTPUT_IS_SRGB), OUTPUT_IS_SRGB);
}
