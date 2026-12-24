// 又细又密的石条：烘好的颜色存在顶点上（存的显示值），这里按离镜头多远混一层雾。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495); // 线性
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float room = 1.0; // 存的时候整个除以这么多：云比白还亮，直接存会被削平

void fragment() {
	vec3 c = to_linear(COLOR.rgb * room);
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
