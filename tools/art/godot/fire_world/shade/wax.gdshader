// 白岸的蜡地。两张图：镜头停在最左边时是用户那张图的地（tex），往右走开就换成纹路横着淌的（tex2）。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D tex2 : filter_linear_mipmap_anisotropic, repeat_disable;
void fragment() {
	vec3 c = mix(texture(tex, UV, -0.4).rgb, texture(tex2, UV, -0.4).rgb, smoothstep(1.5, 9.0, CAMERA_POSITION_WORLD.x));
	ALBEDO = to_screen(c * pow(dim, 1.0 / 2.2) + speck(FRAGCOORD.xy) / 255.0);
}
