shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"

uniform vec3 tint = vec3(0.045, 0.048, 0.060);
varying float world_z;

void vertex() {
	world_z = (MODEL_MATRIX * vec4(VERTEX, 1.0)).z;
}

void fragment() {
	ALBEDO = into_mist(tint, world_z, SCREEN_UV);
}
