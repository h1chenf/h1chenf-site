// 灯罩底下那团暖光：他的图减去空场，加在上头。慢慢明暗一点点，像火苗在喘气。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
void fragment() {
	float beat = 0.97 + 0.03 * sin(TIME * 1.1) * sin(TIME * 0.37 + 1.0);
	vec3 c = texture(tex, UV).rgb * pow(dim, 1.0 / 2.2) * beat;
	ALBEDO = to_screen(max(c + speck(FRAGCOORD.xy) * 1.4 / 255.0, 0.0));
}
