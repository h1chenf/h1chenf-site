// 纵深压平以后，地面和水面从侧面看只剩一条线，底下是空的：垫一片剖开的暗土、暗水，越往下越黑。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
varying float down;

void vertex() {
	down = UV.y; // 离地面几米
}

void fragment() {
	ALBEDO = finish(mix(vec3(0.0085, 0.0095, 0.0105), vec3(0.0030, 0.0033, 0.0036), smoothstep(0.0, 2.6, down)), OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
