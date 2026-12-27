shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, depth_test_disabled, blend_mix;
// 整张画面最外头一层：四边压暗，加一点点颗粒。颗粒一秒换几回，淡得看不出来，只是不让缓的渐变露出台阶。
uniform float edge = 0.4;            // 四角压到剩几成
uniform vec2 from_to = vec2(0.40, 1.02);
uniform float grit = 0.02;

void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
}

float dice(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	float r = length((SCREEN_UV - vec2(0.5, 0.48)) * vec2(2.0, 1.9)) / 1.414;
	float a = 1.0 - pow(1.0 - edge * smoothstep(from_to.x, from_to.y, r), 0.4545);
	ALBEDO = vec3(0.0);
	ALPHA = clamp(a + grit * dice(floor(FRAGCOORD.xy) + floor(TIME * 12.0) * 17.0), 0.0, 1.0);
}
