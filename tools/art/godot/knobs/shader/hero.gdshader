// 主角的剪影：跑、走、站的一张张图排成格子。红是离边多远，绿是刀（blade.py 认出来的，朝上那侧亮）。
// 走透明那一趟再画，自己写远近：描线那一片看不见他，他身上就没有线，也没有白边。
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_always, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(6.0, 8.0);
uniform float cell = 0.0;
uniform float flip = 0.0; // 1 = 朝左
uniform float edge = 0.0; // 刀口那道线多亮
uniform vec3 edge_col = vec3(0.70, 0.74, 0.78);

void fragment() {
	vec2 q = vec2(mix(UV.x, 1.0 - UV.x, flip), UV.y);
	vec4 t = texture(tex, (q + vec2(mod(cell, grid.x), floor(cell / grid.x))) / grid);
	if (t.r < 0.24) {
		discard;
	}
	vec3 ink = finish(vec3(0.0046, 0.0046, 0.0054), OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALBEDO = mix(ink, edge_col, edge * smoothstep(0.52, 0.66, t.g));
	ALPHA = 1.0;
}
