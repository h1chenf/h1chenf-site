shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
// 参考线和虚影球：贴着台呢的一层淡光，颜色写在顶点上
void fragment() {
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a;
}
