// 天边的火星：从用户图上一簇簇抠下来的，在原来的位置上下一小段里慢慢往上飘，飘到头淡掉、从底下重新起来。
// 每一刻看上去都跟图上一样密。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear, repeat_disable;
uniform float speed = 0.013;        // 一秒飘过画面几成高
uniform float span = 0.13;          // 飘多高算一趟
varying float glow;
void vertex() {
	float r = VERTEX.y;                                    // 模型里 Y、Z 对调过：VERTEX = (x, 随机, -y)
	float t = fract(r * 7.31 + TIME * speed * (0.6 + 0.9 * r) / span);
	vec2 q = vec2(VERTEX.x, -VERTEX.z);
	q.y -= (t - 0.5) * span * smoothstep(0.02, 0.20, hy - q.y);        // 贴着天边的少飘一点，不从地底下冒出来
	q.x += sin(TIME * (0.35 + r) + r * 40.0) * 0.0022 + sin(TIME * 0.21 + r * 91.0) * 0.0018;
	q = (q - frame.yw) / frame.xz;                         // 图上位置 → 画面位置
	POSITION = vec4(q.x * 2.0 - 1.0, (1.0 - q.y * 2.0) * sign(PROJECTION_MATRIX[1].y), -0.99999, 1.0);        // 这个渲染器画的时候上下是反的，跟着投影矩阵走
	glow = smoothstep(0.0, 0.16, t) * smoothstep(1.0, 0.80, t) * (1.10 + 0.25 * sin(TIME * (1.1 + 2.3 * r) + r * 77.0));
}
void fragment() {
	vec3 c = texture(tex, UV).rgb * glow * pow(dim, 1.0 / 2.2);
	ALBEDO = mix(c, to_screen(c), smoothstep(0.0, 0.012, c));
}
