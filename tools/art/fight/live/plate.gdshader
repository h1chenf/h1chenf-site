shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled;
//#include common
//#include paper
// 背景。画钉在打架的那个面上：镜头左右挪、被刀顶一下，它跟着脚下的地走。

void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, -0.99999, 1.0);
}

void fragment() {
	float grain = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
	ALBEDO = painted(SCREEN_UV * map.xy + map.zw, 0.0) + grain / 255.0;
}
