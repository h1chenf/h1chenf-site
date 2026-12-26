// 天：一张全景图贴在一个大球里头，跟着镜头走。
shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled, depth_draw_never, fog_disabled;
#include "common.gdshaderinc"
#include "day.gdshaderinc"
uniform sampler2D sky : filter_linear, repeat_enable;
uniform float low = -0.33; // 图的最底下一行是往下看多少（÷ 180 度）
varying vec3 world;

void vertex() {
	world = VERTEX;
	POSITION = PROJECTION_MATRIX * vec4(mat3(VIEW_MATRIX) * VERTEX, 1.0);
}

void fragment() {
	vec3 d = normalize(world);
	vec2 uv = round_uv(d);
	uv.y = uv.y / (0.5 - low);
	vec3 c = to_linear(textureLod(sky, vec2(uv.x, min(uv.y, 0.9995)), 0.0).rgb);
	ALBEDO = finish(c * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
