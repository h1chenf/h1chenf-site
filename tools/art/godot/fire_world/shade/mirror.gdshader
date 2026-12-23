// 倒影：把东西翻到水面底下，再顺着视线压平在水面上。石柱这种几根的用它，便宜。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, blend_mix;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
uniform float sea = 0.0;
uniform float most = 0.5;           // 最浓几成
uniform float fade = 9.0;           // 离水面几米以上淡掉
uniform vec3 tint = vec3(0.02);
uniform float keep = 0.5;           // 留几成原来的颜色
varying float up;
varying vec3 wp;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = w.y - sea;
	w.y = sea - max(up, 0.0);
	vec3 e = CAMERA_POSITION_WORLD;
	w = e + (w - e) * ((e.y - sea - 0.012) / (e.y - w.y));
	wp = w;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}
void fragment() {
	vec3 c = mix(tint, lin(texture(tex, UV).rgb), keep);
	ALBEDO = show(airy(c, SCREEN_UV, length(CAMERA_POSITION_WORLD - wp), 0.0), FRAGCOORD.xy);
	ALPHA = most * exp(-up / fade) * step(0.0, up);
}
