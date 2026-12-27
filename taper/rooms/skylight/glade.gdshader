shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 远处一根发白的大东西照在河里：一道碎开的灰白，近处宽、远处窄，水一荡就断成一截一截。
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;                 // 一小块笔触，四边接得上，平均是 0.5
uniform vec3 tint = vec3(0.46, 0.53, 0.50);
uniform float strength = 0.6;
uniform float slow = 0.010;          // 水走多快
uniform float lean = 0.0;            // 往哪边歪

void fragment() {
	float near = UV.y;               // 上沿是远处
	float x = UV.x - 0.5 - lean * (near - 0.5);
	float row = pow(near, 0.7);
	float a = texture(grain, vec2(UV.x * 0.10 + TIME * slow, row * 1.9 - TIME * slow * 0.6)).r;
	float b = texture(grain, vec2(UV.x * 0.05 - TIME * slow * 0.7 + 0.37, row * 0.9 + TIME * slow * 0.3)).g;
	float wave = (a * 0.6 + b * 0.4 - 0.5) * 2.0;
	float wide = mix(0.24, 0.33, near) + wave * 0.16;
	float on = smoothstep(wide, wide * 0.45, abs(x)) * smoothstep(-0.10, 0.22, wave);
	ALBEDO = tint;
	ALPHA = on * strength * smoothstep(0.0, 0.16, near) * smoothstep(1.0, 0.72, near);
}
