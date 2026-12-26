// 真布（幕、裙子）：形和光都照着存好的放（playing.gdshaderinc）。UV.x 是离撕口多远（米，负的撕掉了），UV.y 是透过去几成，UV2 是在布上第几米。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "worn.gdshaderinc"

void fragment() {
	float away = away_(UV);
	if (cover(away, UV.y) < 0.99) {
		discard;
	}
	ALBEDO = look(away, UV2, CAMERA_POSITION_WORLD, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
