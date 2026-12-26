// 真布撕口上的软边和纱：实的都画完了再画（worn.gdshaderinc 里说了为什么），不占深度。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "worn.gdshaderinc"

void fragment() {
	float away = away_(UV);
	float a = cover(away, UV.y);
	if (a < 0.02 || a >= 0.99) {
		discard;
	}
	ALBEDO = look(away, UV2, CAMERA_POSITION_WORLD, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = a;
}
