// 天和雨雾：一块很远的大板，雾色，上暗下亮，带大笔触和很慢的云动。钉在世界里（跟着最远一层的视差）。
shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D brush_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 mist_color : source_color = vec3(0.53, 0.54, 0.56);
uniform float top_dark = 0.16;
uniform float horizon_y = 0.62;      // UV.y：雾最亮的那一带
uniform vec2 glow_uv = vec2(0.52, 0.55);
uniform float glow = 0.11;
uniform float t_override = -1.0;

void fragment() {
	float t = t_override >= 0.0 ? t_override : TIME;
	vec2 uv = UV;
	float b = texture(brush_tex, uv * vec2(9.0, 3.2)).r;
	float cloud = texture(noise_tex, uv * vec2(1.4, 2.6) + vec2(t * 0.004, 0.0)).r;
	float cloud2 = texture(noise_tex, uv.yx * vec2(2.2, 1.1) + vec2(0.3, t * 0.002)).r;
	float g = 1.0 - top_dark * smoothstep(horizon_y, 0.0, uv.y);
	g *= 1.0 + 0.10 * (b - 0.5) + 0.12 * (cloud * cloud2 * 2.0 - 0.5) * smoothstep(horizon_y + 0.1, 0.0, uv.y);
	g += 0.05 * exp(-pow((uv.y - horizon_y) / 0.10, 2.0));
	vec2 gd = (uv - glow_uv) / vec2(0.11, 0.32);
	g += glow * exp(-dot(gd, gd)) * (0.85 + 0.3 * b);
	ALBEDO = mist_color * g;
}
