// 天，加上天边那一排火：火是从用户图里分出来的一条，顺着往上窜的热气晃。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D fire_tex : filter_linear, repeat_disable;
uniform vec2 strip = vec2(0.39, 0.573);         // 那一条在图上从多高到多高
uniform float fire = 1.0;
void vertex() { POSITION = vec4(VERTEX.xy, -0.999999, 1.0); }
void fragment() {
	vec2 q = on_sky(SCREEN_UV);
	vec3 c = lin(textureLod(tex, vec2(q.x, min(q.y, hy)), 0.0).rgb);
	float v = (q.y - strip.x) / (strip.y - strip.x);
	if (v > 0.0 && v < 1.0) {
		float up = clamp((hy - q.y) / (hy - strip.x), 0.0, 1.0);
		vec2 n = vec2(wave(vec2(q.x * 150.0, q.y * 90.0 + TIME * 2.6)), wave(vec2(q.x * 60.0 + 7.0, q.y * 40.0 + TIME * 1.7))) - 0.5;
		vec2 u = vec2(q.x + (n.x * 0.0030 + n.y * 0.0050) * (0.15 + up), v + (n.y * 0.05 + n.x * 0.03) * (0.25 + up));
		float beat = 0.80 + 0.45 * wave(vec2(q.x * 26.0, TIME * 1.3));
		c += lin(texture(fire_tex, clamp(u, 0.002, 0.998)).rgb) * beat * fire * smoothstep(1.0, 0.985, v);
	}
	ALBEDO = show(c, FRAGCOORD.xy);
}
