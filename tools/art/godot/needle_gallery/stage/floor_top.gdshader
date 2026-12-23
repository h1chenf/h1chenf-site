// 照图上的角度烘的那份地面：盖在照侧面烘的那份上头，转镜头时淡掉。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float gone = 0.0;

void vertex() {
	VERTEX.y += 0.002;
}

void fragment() {
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
	ALPHA = 1.0 - gone;
}
