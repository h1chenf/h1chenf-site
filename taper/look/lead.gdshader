shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

// 引线的颜色、多实都写在顶点上。不进雾：线就在主角身边，不会往后退
void fragment() {
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a;
}
