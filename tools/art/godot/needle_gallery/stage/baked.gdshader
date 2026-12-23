// 长廊的面：光已经烘在图里，这里只贴图，再按离镜头多远混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;

void fragment() {
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
}
