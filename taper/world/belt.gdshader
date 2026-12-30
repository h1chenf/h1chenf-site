shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "res://world/air.gdshaderinc"
// 从塔腰横穿过去的那一层云（设定 04）。

uniform vec3 mid = vec3(0.0);                // 云的正中
uniform vec2 span = vec2(520.0, 46.0);       // 半长、半厚

varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec2 p = (at.xy - mid.xy) / span;
	float n = cloud(vec2(p.x * 5.2 + 3.0, p.y * 1.7));
	float sag = 0.34 * (cloud(vec2(p.x * 3.1, 7.0)) - 0.5);
	float band = 1.0 - smoothstep(0.10, 0.92, abs(p.y - sag));
	float ends = 1.0 - smoothstep(0.35, 1.0, abs(p.x));
	ALBEDO = grained(MIST * vec3(0.94, 0.96, 1.0) * (0.66 + 0.34 * n), SCREEN_UV);
	ALPHA = clamp(band * ends * smoothstep(0.26, 0.60, n + band * 0.20) * 0.95, 0.0, 1.0);
}
