shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_add, depth_draw_never, skip_vertex_transform;
#include "res://world/air.gdshaderinc"
// 灯的光晕：一团暖的，永远正对着镜头，隔着雾也看得见一点。

uniform float wide = 5.2;
uniform float power = 1.0;               // 能点的灯：0 没点、1 点着
varying float left_;

void vertex() {
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	left_ = 1.0 - 0.62 * veil(VERTEX, eye);
	VERTEX = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz + vec3((UV - 0.5) * wide, 0.0);
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	ALBEDO = vec3(1.0, 0.66, 0.30) * pow(max(1.0 - length(UV - 0.5) * 2.0, 0.0), 2.6) * 0.62 * left_ * power;
}
