// 天：铺满画面的一张图，永远在最后头。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
void vertex() { POSITION = vec4(VERTEX.xy, -0.999999, 1.0); }        // 兼容渲染器里 −1 是最远
void fragment() {
	vec2 q = on_sky(SCREEN_UV);
	ALBEDO = show(lin(textureLod(tex, vec2(q.x, min(q.y, hy)), 0.0).rgb), FRAGCOORD.xy);
}
