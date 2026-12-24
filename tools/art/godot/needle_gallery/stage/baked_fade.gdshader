// 同 baked，多一样：转镜头时能隐掉。靠镜头那排、两个方向各烘一份的件用。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float gone = 0.0;
uniform bool flip = false;

void fragment() {
	if (vanish(FRAGCOORD.xy, TIME, gone, flip)) {
		discard;
	}
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
}
