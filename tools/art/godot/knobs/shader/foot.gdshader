// 人脚下那一小团影子：正中深、边上化开。
shader_type spatial;
render_mode unshaded, blend_mul, cull_disabled, shadows_disabled, depth_draw_never, fog_disabled;
uniform float dark = 0.62;

void fragment() {
	float d = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0);
	ALBEDO = vec3(1.0 - dark * d * d * (3.0 - 2.0 * d));
}
