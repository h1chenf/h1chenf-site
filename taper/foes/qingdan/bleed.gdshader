shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled, depth_draw_never, blend_mix;
// 墨往外洇的一圈边：把身子往外鼓一层，只画背着镜头的那一面，露出来的就是轮廓外头的一圈。
// 鼓得一处多一处少，慢慢地变；几圈叠起来，里头浓外头淡。
uniform sampler2D noise : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform float far = 0.03;            // 鼓出去多少米
uniform float strong = 0.4;
uniform vec3 stain = vec3(0.085, 0.092, 0.105);
varying vec2 at;
varying float thin;                   // 灯笼的骨架不洇，不然灯笼外头糊一团黑

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = textureLod(noise, w.xy * vec2(0.55, 0.40) + vec2(0.0, TIME * 0.010), 0.0).g;
	VERTEX += normalize(NORMAL) * far * (0.35 + 1.3 * k);
	at = w.xy;
	thin = 1.0 - COLOR.b;
}

void fragment() {
	float k = texture(noise, at * vec2(1.7, 0.9) + vec2(TIME * 0.006, TIME * 0.021)).b;
	ALBEDO = stain;
	ALPHA = strong * thin * smoothstep(0.20, 0.75, k + 0.18);
}
