shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled;
// 一笔实的：细丝、芒、石头渣。颜色写在每个点上。
void fragment() {
	ALBEDO = COLOR.rgb;
}
