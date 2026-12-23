// 天边的火星：一颗颗按用户图上的位置放，慢慢往上飘，飘到顶从天边重新起来。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform float speed = 0.0105;        // 一秒飘过画面几成高
varying float fade;
varying vec3 tint;
void vertex() {
	float r = UV2.x, top = VERTEX.y;                       // 模型里 Y、Z 对调过：VERTEX = (x, 随机, -y)
	vec2 at = vec2(VERTEX.x, -VERTEX.z);
	float v = speed * (0.6 + 0.9 * r);
	float home = hy - at.y;                                // 图上离天边多高
	float climb = mod(home + TIME * v, home * 0.55 + 0.32);
	float sway = sin(TIME * (0.35 + r) + r * 40.0) * 0.0035 + sin(TIME * 0.21 + r * 91.0) * 0.004 * climb;
	vec2 q = vec2(at.x + sway, hy - climb);
	q = (q - frame.yw) / frame.xz;                         // 图上位置 → 画面位置
	vec2 e = (UV - 0.5) * 2.0 * UV2.y * vec2(768.0 / 1344.0, 1.0) * (0.85 + 0.3 * sin(TIME * (2.0 + 3.0 * r) + r * 60.0)) / frame.xz;
	POSITION = vec4((q.x + e.x) * 2.0 - 1.0, (1.0 - (q.y - e.y) * 2.0) * sign(PROJECTION_MATRIX[1].y), -0.99999, 1.0);        // 这个渲染器画的时候上下是反的，跟着投影矩阵走
	fade = COLOR.a * smoothstep(0.0, 0.03, climb) * smoothstep(home * 0.55 + 0.32, home * 0.7 + 0.10, climb) * (0.75 + 0.25 * sin(TIME * (1.1 + 2.3 * r) + r * 77.0));
	tint = COLOR.rgb;
}
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	q *= 0.75 + 0.7 * wave(q * 1.6 + tint.gb * 90.0 + fade * 3.0);        // 灰屑不是正圆的
	float f = exp(-dot(q, q) * 3.4) * max(fade, 0.0);
	vec3 c = tint * (f * 0.95 + f * f * 0.45);
	ALBEDO = pow(max(c * dim, 0.0), vec3(1.0 / 2.2)) * smoothstep(0.0, 0.06, f);
}
