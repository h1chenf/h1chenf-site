shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"

void fragment() {
	ALBEDO = mist(SCREEN_UV);
}
