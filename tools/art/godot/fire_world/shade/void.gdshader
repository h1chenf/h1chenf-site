// 球桌间的黑：他图上天边往上那一片，跟着天边一起上下挪；再往上就是最顶上那一行的黑。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "ashroom.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform float ref_hy = 0.334;        // 他图上天边在多高
uniform float rows = 0.39;           // 这张图只存了上头几成
uniform vec3 top_col = vec3(0.006);  // 图到顶了，再往上是哪种黑
varying vec2 lm;                    // 灯偏了多少、雾有几成：那片朦胧的亮跟着灯走
void vertex() {
	lm = lamp_mist(PROJECTION_MATRIX, VIEW_MATRIX, CAMERA_POSITION_WORLD);
	POSITION = vec4(VERTEX.xy, -0.999999, 1.0);
}
void fragment() {
	vec2 q = on_sky(SCREEN_UV);
	float x = q.x - lm.x, y = ref_hy + q.y - hy, over = smoothstep(0.12, 0.0, y);        // 图到顶了就越往上越糊，不拉出一道道竖纹
	vec3 c = lin(textureLod(tex, vec2(clamp(x, 0.01, 0.99), clamp(y, 0.05 * over, ref_hy) / rows), over * 5.0).rgb);
	c = mix(c, top_col, smoothstep(0.10, -0.12, y));
	float up = (hy - q.y) / 0.30;
	c += lm.y * exp(-up * up) * far_mist(x, up, CAMERA_POSITION_WORLD.x);
	ALBEDO = show(c, FRAGCOORD.xy);
}
