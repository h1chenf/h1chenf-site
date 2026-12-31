shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// 灯的玻璃：自己几乎看不见，只在斜着看的边上亮一线，被里头的火映得发暖。

uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.30);
uniform float inside : hint_range(0.0, 4.0) = 0.35;      // 里头的火映在玻璃上多亮

void fragment() {
	float edge = pow(1.0 - abs(dot(normalize(NORMAL), VIEW)), 3.0);
	ALBEDO = vec3(0.0);
	ROUGHNESS = 0.05;
	SPECULAR = 0.5;
	EMISSION = warm * inside * (0.25 + 0.75 * edge);
	ALPHA = 1.0;
}
