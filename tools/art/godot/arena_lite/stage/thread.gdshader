// 线：顶点色是烘好的颜色（存的显示值），UV.x 是半径（分米）。
// 远处的线不到一个像素粗，直接画会断成一截一截；这里最细画到一个像素出头，再按真实粗细调淡。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495); // 线性
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float behind = 0.015; // 线后面一般有多亮
varying float cover;

void vertex() {
	float r = UV.x * 0.1;
	float px = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); // 引擎把画面上下翻着画，[1][1] 是负的
	float w = max(r, px * 0.71); // 四棱的管子，平的一面朝镜头时宽是它的 1.41 倍，正好一个像素
	VERTEX += normalize(NORMAL) * (w - r);
	cover = r / w;
}

void fragment() {
	vec3 c = mix(to_linear(COLOR.rgb), fog, haze(length(VERTEX), fog_start, fog_half)) * dim;
	ALBEDO = color_out(c, OUTPUT_IS_SRGB);
	ALPHA = see_through(c, cover, behind * dim, OUTPUT_IS_SRGB);
}
