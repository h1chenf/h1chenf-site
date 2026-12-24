// 戏台的面：光已经烘在图里，这里只贴图，再按离镜头多远混一层雾。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495); // 线性
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压

void fragment() {
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
