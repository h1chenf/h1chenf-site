shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, blend_mix, depth_draw_never;
// 虚影球：只有一圈边
uniform vec4 tint : source_color = vec4(0.86, 0.84, 0.78, 0.5);
varying vec3 wp;
varying vec3 core;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; core = MODEL_MATRIX[3].xyz; }
void fragment() {
	float e = 1.0 - max(dot(normalize(wp - core), normalize(CAMERA_POSITION_WORLD - wp)), 0.0);
	ALBEDO = tint.rgb;
	ALPHA = tint.a * (0.10 + 0.90 * smoothstep(0.45, 0.95, e));
}
