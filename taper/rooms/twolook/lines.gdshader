shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 裁缝身上的线：颜色照旧由线自己带着；暗的那种画法里，黑线在黑里看不见，给它垫一点亮，进了那道光再亮些。
uniform float lift = 0.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	ALBEDO = max(COLOR.rgb, scr(shaft_col * (lift + shaft(wp.xy, 0.3) * lift * 9.0)));
	ALPHA = COLOR.a;
}
