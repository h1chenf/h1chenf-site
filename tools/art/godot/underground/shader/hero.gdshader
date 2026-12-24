// 比大小、试走用的主角剪影：跑、走、站的一张张图排成格子（tools/art/underground/hero_sheet.py 出的）。图里存的是离边多远，不是透明度。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_always, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform vec2 grid = vec2(6.0, 8.0);
uniform float cell = 0.0;
uniform float flip = 0.0; // 1 = 朝左

void fragment() {
	vec2 q = vec2(mix(UV.x, 1.0 - UV.x, flip), UV.y);
	float a = smoothstep(0.14, 0.34, texture(tex, (q + vec2(mod(cell, grid.x), floor(cell / grid.x))) / grid).r);
	ALBEDO = finish(vec3(0.0046, 0.0046, 0.0054), OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
