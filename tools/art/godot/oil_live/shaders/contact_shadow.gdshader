// 接触阴影：平放在地面上的一块板，中间暗、四周软软化开。给实时画的 3D 物件（石堆模型）落地用，免得像浮在画上。
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float strength = 0.55;
uniform vec3 shade = vec3(0.03, 0.03, 0.035);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float n = texture(noise_tex, UV * vec2(3.0, 1.3) + 0.17).r;
	float r = length(p * vec2(1.0, 1.0)) + (n - 0.5) * 0.25;
	ALBEDO = shade;
	ALPHA = strength * (1.0 - smoothstep(0.35, 1.0, r));
}
