// 竖着的碎石：光和火光都算在顶点色里，再乘一张石纹。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float gain = 1.0;
uniform vec3 shine_col = vec3(0.13, 0.124, 0.138);        // 湿亮的棱反什么颜色
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float g = texture(grain, UV).r * 2.0;
	vec3 c = lin(COLOR.rgb) * gain * mix(1.0, g, 0.85) + COLOR.a * shine_col * smoothstep(0.9, 1.6, g);
	ALBEDO = show(airy(c, SCREEN_UV, length(CAMERA_POSITION_WORLD - wp), wp.y), FRAGCOORD.xy);
}
