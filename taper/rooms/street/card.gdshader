shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 远处一层一张卡：山、烛塔、谷里的屋、船。卡跟卡之间有雾慢慢淌，淌得厚的地方这一层就淡一点。
uniform sampler2D paint : filter_linear_mipmap, repeat_disable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float flow = 0.0;            // 雾淌过去最多盖掉几成
uniform vec2 size = vec2(1.6, 3.0);
uniform float pace = 0.002;
uniform float strength = 1.0;

void fragment() {
	vec4 c = texture(paint, UV);
	float n = texture(noise, UV * size + vec2(-TIME * pace, TIME * pace * 0.2)).r * 0.6 + texture(noise, UV * size * 2.3 + vec2(-TIME * pace * 1.8, 0.37)).g * 0.4;
	ALBEDO = c.rgb;
	ALPHA = clamp(c.a * strength * (1.0 - flow * smoothstep(0.42, 0.72, n)), 0.0, 1.0);
}
