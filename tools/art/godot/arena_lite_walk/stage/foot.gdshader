// 人脚下那一小团影子：正中深、边上化开。只给试看用
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform float dark = 0.5;

void fragment() {
	float d = clamp(1.0 - length(UV - 0.5) * 2.0, 0.0, 1.0);
	ALBEDO = vec3(0.10, 0.11, 0.15);
	ALPHA = dark * d * d * (3.0 - 2.0 * d);
}
