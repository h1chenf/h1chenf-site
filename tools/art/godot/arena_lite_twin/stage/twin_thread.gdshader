// 白蜡双拱大殿的垂线：又细又直、背后又亮，锯齿最显眼，所以不靠 MSAA，自己算每个像素离线的正中多远，边上淡出去。
// 顶点色是烘好的颜色（存的显示值），UV.x 是半径（分米），UV.y 是天光收掉以后剩几倍。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
uniform vec3 cool = vec3(1.0);
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869); // 线性
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform float behind = 0.6; // 线后面一般有多亮
uniform float night_behind = 0.09;
varying vec3 world;
varying vec3 axis; // 线的正中（镜头坐标）
varying float one; // 一个像素有多宽（米）
varying float radius; // 线的半径（米）

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	radius = UV.x * 0.1;
	vec3 n = normalize(NORMAL);
	axis = (MODELVIEW_MATRIX * vec4(VERTEX - n * radius, 1.0)).xyz;
	one = -axis.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); // 引擎把画面上下翻着画，[1][1] 是负的
	VERTEX += n * (max(radius + 0.5 * one, one) * 1.42 - radius); // 四棱的管子：平的一面朝镜头时也要够宽
}

void fragment() {
	vec3 x = dFdx(axis);
	vec3 y = dFdy(axis);
	vec3 along = dot(x, x) > dot(y, y) ? x : y;
	float d = abs(dot(VERTEX - axis, normalize(cross(along, axis)))) / one; // 离正中几个像素
	float thick = radius / one;
	float cover = thick > 0.5 ? clamp(thick + 0.5 - d, 0.0, 1.0) : 2.0 * thick * clamp(1.0 - d, 0.0, 1.0);
	float g = gone(world, CAMERA_POSITION_WORLD);
	vec3 c = to_linear(COLOR.rgb) * mix(vec3(1.0), UV.y * cool, g);
	c = mix(c, mix(fog, night_fog, g), haze(length(VERTEX), fog_start, fog_half)) * dim;
	ALBEDO = color_out(c, OUTPUT_IS_SRGB);
	ALPHA = see_through(c, cover, mix(behind, night_behind, g) * dim, OUTPUT_IS_SRGB);
}
