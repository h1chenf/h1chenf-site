shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled, depth_draw_never, blend_add;
uniform vec4 tint = vec4(1.0, 0.6, 0.23, 1.0);
void fragment() {
	vec2 d = (UV - 0.5) * 2.0;
	ALBEDO = tint.rgb * max(exp(-dot(d, d) * 4.5) - 0.011, 0.0) * tint.a;
}
