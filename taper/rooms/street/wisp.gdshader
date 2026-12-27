shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 横着飘的一片雾：淡淡一层，没有边，人在它前头走。
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 mist = vec3(0.5);
uniform float dense = 0.3;
uniform vec2 size = vec2(0.030, 0.085);
uniform float pace = 0.010;
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = at.xy * size + vec2(at.z * 0.13, at.z * 0.29);
	vec2 w = texture(noise, p * 0.7 + vec2(-TIME * pace * 0.3, 0.2)).rg - 0.5;
	float n = texture(noise, p + vec2(-TIME * pace, 0.0) + w * 0.35).r * 0.6 + texture(noise, p * 2.2 + vec2(-TIME * pace * 1.5, 0.5) + w * 0.5).g * 0.4;
	float e = smoothstep(0.0, 0.25, UV.y) * smoothstep(1.0, 0.65, UV.y) * smoothstep(0.0, 0.08, UV.x) * smoothstep(1.0, 0.92, UV.x);
	ALBEDO = mist;
	ALPHA = clamp(dense * e * smoothstep(0.38, 0.72, n), 0.0, 1.0);
}
