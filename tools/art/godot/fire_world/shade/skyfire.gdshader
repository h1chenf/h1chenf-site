// 天边那一排火，和它映在地上的一道金光。用户的图减去空天、空地，剩下的存成一条，加在上头：火顺着往上窜的热气晃，金光随着地走一闪一闪。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear, repeat_disable;
uniform vec2 strip = vec2(0.390625, 0.80729);       // 这一条在图上从多高到多高
uniform vec4 lens = vec4(900.0, 3.57, 0.0, 0.0);    // 焦距、镜头离地几米
varying vec2 q;
void vertex() {
	q = vec2(UV.x, mix(strip.x, strip.y, UV.y));
	vec2 s = (q - frame.yw) / frame.xz;
	POSITION = vec4(s.x * 2.0 - 1.0, (1.0 - s.y * 2.0) * sign(PROJECTION_MATRIX[1].y), -0.99999, 1.0);
}
void fragment() {
	float up = clamp((hy - q.y) / (hy - strip.x), 0.0, 1.0), below = (q.y - hy) * 768.0;
	vec2 n = vec2(wave(vec2(q.x * 150.0, q.y * 90.0 + TIME * 2.6)), wave(vec2(q.x * 60.0 + 7.0, q.y * 40.0 + TIME * 1.7))) - 0.5;
	float lick = smoothstep(14.0, 4.0, below);          // 火在晃，地上的光不晃
	vec2 u = q + vec2(n.x * 0.0030 + n.y * 0.0050, (n.y * 0.05 + n.x * 0.03) * 0.18) * (0.15 + up) * lick;
	float beat = 0.80 + 0.45 * wave(vec2(q.x * 26.0, TIME * 1.3));
	if (below > 0.0) {
		float d = lens.x * lens.y / max(below, 1.0), x = CAMERA_POSITION_WORLD.x + (q.x - 0.5) * 1344.0 * d / lens.x;
		beat *= mix(0.35 + 1.5 * wave(vec2(x * 90.0 / sqrt(d) * 0.12 + below * 0.7, TIME * 0.8 + below * 0.31)), 1.0, lick);
	}
	vec3 c = texture(tex, clamp(vec2(u.x, (u.y - strip.x) / (strip.y - strip.x)), 0.001, 0.999)).rgb * beat * pow(dim, 1.0 / 2.2);
	ALBEDO = mix(c, to_screen(c), smoothstep(0.0, 0.012, c));          // 暗处会被压黑，补回来；全黑的地方不能补，不然四边看得见一个框
}
