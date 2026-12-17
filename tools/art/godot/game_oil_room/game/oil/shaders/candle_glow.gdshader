// 烛火周围加上去的一点光（12-17）：火苗外面一小圈光晕、雨雾里很淡的一团、湿石地上拉长的一道倒影，都用这个。
// 圆形（板是扁的就成了椭圆），中心最亮、往外按 power 收到 0；breakup > 0 时被噪声打碎（湿地上的倒影）。
// 加得很少：docs/08 的 Shader 红线不许泛光糊掉剪影，这几团都在主角后面（3D 里），主角的剪影盖在上面。
shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 color = vec3(1.0, 0.72, 0.38);
uniform float strength = 0.1;          // 中心往画面上加多少（屏幕上的数，0–1）
uniform float power = 2.2;
uniform float breakup = 0.0;
uniform float seed = 0.0;

vec3 undo_toe(vec3 c) {
	vec3 y = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
	vec3 x = c + 0.03;
	for (int i = 0; i < 4; i++) {
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float f = pow(clamp(1.0 - length(q), 0.0, 1.0), power);
	if (breakup > 0.0) {
		float n = texture(noise_tex, vec2(UV.x * 0.35 + seed, UV.y * 1.7 + seed * 0.37 + TIME * 0.05)).r;
		f *= mix(1.0, clamp(n * 2.2 - 0.3, 0.0, 1.6), breakup);
	}
	ALBEDO = undo_toe(color * strength * f);
}
