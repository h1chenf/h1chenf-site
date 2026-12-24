// 风里的线：一条条带子，每一节两个点叠在一处，这里朝着镜头撑开。
// 法线 = 线的走向；UV = (半径（分米）, 哪一边)；顶点色 = 颜色（显示值），a = 随风摆多大。
// 远处的线不到一个像素粗，直接画会断成一截一截；最细画一个像素，再按真实粗细调淡。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform float wind = 1.0;
uniform float gone = 0.0;
uniform float turned = 0.0; // 转到侧面几成了：横拉在两排柱子之间的线，靠镜头那头没处系了，往镜头这边淡掉
const float BEHIND = 0.66; // 线后面多半是天，线性
varying float cover;

void vertex() {
	vec3 p = VERTEX;
	float a = p.x * 0.42 + p.z * 0.31 + p.y * 0.23, t = TIME * 2.1;
	p += wind * COLOR.a * vec3(0.10 * sin(t * 0.8 + a), 0.20 * sin(t + a * 1.7) + 0.07 * sin(t * 2.3 + a * 5.1), 0.16 * sin(t * 0.9 + a * 1.3 + 1.7) + 0.05 * sin(t * 2.7 + a * 4.3));
	vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	vec3 side = normalize(cross(mat3(VIEW_MATRIX) * NORMAL, v));
	float r = UV.x * 0.1;
	float px = -v.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float w = max(r, px * 0.5);
	cover = r / w * (1.0 - gone) * (1.0 - turned * smoothstep(0.6, 2.4, p.z));
	VERTEX = p + mat3(INV_VIEW_MATRIX) * side * (UV.y * 2.0 - 1.0) * w;
}

void fragment() {
	vec3 c = mix(to_linear(COLOR.rgb), fog, haze(length(VERTEX)));
	ALBEDO = color_out(c, OUTPUT_IS_SRGB);
	float g = dot(c, vec3(0.2126, 0.7152, 0.0722)), back = to_srgb(vec3(BEHIND)).x, own = to_srgb(vec3(g)).x;
	// 兼容模式按显示值混透明，深色的细线会显得太重；按光混该是多亮，倒推该多浓
	ALPHA = OUTPUT_IS_SRGB && abs(back - own) > 0.05 ? clamp((back - to_srgb(vec3(mix(BEHIND, g, cover))).x) / (back - own), 0.0, 1.0) : cover;
}
