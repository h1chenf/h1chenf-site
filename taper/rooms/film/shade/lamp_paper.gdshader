shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
// 点着的灯罩：火苗后头最亮，往四边暗下去；纸有纹。全画面最亮的就是这一块。
uniform vec3 warm : source_color = vec3(1.0, 0.70, 0.36);
uniform float power = 5.0;
void fragment() {
	vec2 q = UV - vec2(0.5, 0.42);
	float core = exp(-dot(q * vec2(1.7, 1.25), q * vec2(1.7, 1.25)) * 7.0);
	float flick = 0.94 + 0.04 * sin(TIME * 7.3) + 0.02 * sin(TIME * 17.1);
	float fibre = 0.94 + 0.06 * sin(UV.x * 90.0 + sin(UV.y * 23.0) * 2.0);
	vec3 c = mix(warm * vec3(1.0, 0.86, 0.66), vec3(1.0, 0.80, 0.50), core);
	ALBEDO = c * (0.30 + core) * power * flick * fibre;
}
