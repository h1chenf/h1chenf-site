shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 天和最远的那片雾：一张缓缓的底子，上头一缕一缕的云慢慢挪。跟着镜头走，永远在最后头。
uniform sampler2D sky : filter_linear, repeat_disable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float cloud = 0.1;           // 云的深浅差多少
uniform vec2 grain = vec2(1.0, 1.0); // 云丝左右、上下多大
uniform float pace = 0.0012;
uniform float band = 0.7;            // 底下那片雾里云丝剩几成

void fragment() {
	vec3 c = texture(sky, UV).rgb;
	vec2 p = vec2(UV.x * 1.6, UV.y) * vec2(grain.x, grain.y);
	vec2 w = texture(noise, p * 0.45 + vec2(-TIME * pace * 0.4, 0.31)).rg - 0.5;
	float n = texture(noise, p + vec2(-TIME * pace, 0.0) + w * vec2(0.22, 0.30)).r * 0.65 + texture(noise, p * vec2(2.3, 2.6) + vec2(-TIME * pace * 1.7, 0.4) + w * 0.4).g * 0.35;
	ALBEDO = clamp(c * (1.0 + cloud * 2.0 * (n - 0.5) * mix(1.0, band, smoothstep(0.35, 0.6, UV.y))), 0.0, 1.0);
}
