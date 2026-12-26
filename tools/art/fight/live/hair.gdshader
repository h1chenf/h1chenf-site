shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled;
//#include common
// 鹤边上岔出去的细毛。身子往前扎，毛尖往后留一点（trail：身子这一格往哪边走了多少，取反）。
uniform vec3 ink = vec3(0.071, 0.063, 0.067);
uniform vec3 trail = vec3(0.0);
void vertex() {
	VERTEX += trail * UV.x * 6.0;
}
void fragment() {
	ALBEDO = ink;
}
