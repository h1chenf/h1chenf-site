shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_add, depth_draw_never;
// 塔顶那点火外头的一圈亮。火不晃、不灭、照到的地方没有影子（设定 01），所以这里不许用 TIME。

void fragment() {
	ALBEDO = vec3(1.0, 0.80, 0.48) * 0.55 * pow(max(1.0 - length(UV * 2.0 - 1.0), 0.0), 2.4);
}
