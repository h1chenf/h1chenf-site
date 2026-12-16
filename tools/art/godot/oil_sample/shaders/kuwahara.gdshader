// 轻 Kuwahara：只过背景（放在角色之前画），四象限取方差最小的均值，再和原图按 amount 混。
// 作用是把雨线、渲染残留的硬边和接缝揉成一块块“颜料面”，主角不过这一步，所以刀和剪影保持清楚。
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform int radius = 3;
uniform float amount = 0.55;

void fragment() {
	vec2 ps = SCREEN_PIXEL_SIZE;
	vec3 mean[4];
	vec3 sq[4];
	for (int k = 0; k < 4; k++) { mean[k] = vec3(0.0); sq[k] = vec3(0.0); }
	float n = float((radius + 1) * (radius + 1));
	for (int j = 0; j <= radius; j++) {
		for (int i = 0; i <= radius; i++) {
			float fi = float(i); float fj = float(j);
			vec3 c0 = texture(screen_tex, SCREEN_UV + vec2(-fi, -fj) * ps).rgb;
			vec3 c1 = texture(screen_tex, SCREEN_UV + vec2( fi, -fj) * ps).rgb;
			vec3 c2 = texture(screen_tex, SCREEN_UV + vec2(-fi,  fj) * ps).rgb;
			vec3 c3 = texture(screen_tex, SCREEN_UV + vec2( fi,  fj) * ps).rgb;
			mean[0] += c0; sq[0] += c0 * c0;
			mean[1] += c1; sq[1] += c1 * c1;
			mean[2] += c2; sq[2] += c2 * c2;
			mean[3] += c3; sq[3] += c3 * c3;
		}
	}
	float best = 1e9;
	vec3 res = vec3(0.0);
	for (int k = 0; k < 4; k++) {
		vec3 m = mean[k] / n;
		vec3 v = abs(sq[k] / n - m * m);
		float s = v.r + v.g + v.b;
		if (s < best) { best = s; res = m; }
	}
	vec3 orig = texture(screen_tex, SCREEN_UV).rgb;
	COLOR = vec4(mix(orig, res, amount), 1.0);
}
