shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_add, depth_draw_never;
// 灯火外头那一圈亮。灯是静的，不闪。

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	ALBEDO = vec3(1.0, 0.66, 0.30) * (0.16 * pow(max(1.0 - d, 0.0), 2.2) + 0.55 * pow(max(1.0 - d * 6.0, 0.0), 2.0));
}
